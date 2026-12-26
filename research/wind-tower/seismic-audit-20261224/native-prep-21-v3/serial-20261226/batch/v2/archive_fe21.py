"""Lossless archival of named FE21 ODBs, serialized and read-only on source."""
import ctypes
import datetime
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import shutil
import time
import uuid
import zipfile
import zlib

ROOT = Path('D:/WT52/FE21')
OUT = ROOT / 'ODB_Archive_20261226'
RECEIPTS = OUT / 'receipts.jsonl'
CASES = ['A','A120','B','B120','R','R120','R/savedF','H120']
FLOOR = 7 * 1024**3
BLOCK = 2 * 1024**2
LEVEL = 3


def require(flag, msg):
    if not flag:
        raise RuntimeError(msg)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def log(*info):
    print(utc(), *info, flush=True)


def free():
    return shutil.disk_usage(OUT).free


def wait_space():
    if free() >= FLOOR:
        return
    log("WAIT_SPACE", free(), "bytes")
    while free() < FLOOR:
        time.sleep(30)
    log("RESUMED", free(), "bytes")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(BLOCK), b''):
            h.update(b)
    return h.hexdigest()


def source(case):
    p = ROOT / case / 'cont.odb'
    require(p.resolve() == p and p.is_file() and not p.is_symlink(), p)
    require(not p.with_suffix('.lck').exists(), 'Active ODB ' + case)
    return p


def signature(p):
    s = p.stat()
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)


def archive(case, i):
    src = source(case)
    member = src.relative_to(ROOT).as_posix()
    before = signature(src)
    final = OUT / ('FE21_' + case.replace('/','_') + '_cont.zip')
    creating = not final.exists()
    path = OUT / ('.' + final.name + '.' + uuid.uuid4().hex + '.partial') if creating else final
    require(path.resolve() == path and not path.is_symlink(), path)
    wait_space()
    start = time.monotonic()
    log("START", i, case, before[2], "bytes", "write" if creating else "verify existing")
    original = hashlib.sha256()
    size = crc = 0

    def stream(dst=None):
        nonlocal size, crc
        with src.open("rb") as f:
            for k, data in enumerate(iter(lambda: f.read(BLOCK), b'')):
                if k % 8 == 0:
                    wait_space()
                size += len(data)
                crc = zlib.crc32(data, crc)
                original.update(data)
                if dst is not None:
                    dst.write(data)
                if (k + 1) % 128 == 0:
                    log("READ", case, size, "/", before[2])
    if creating:
        with path.open('xb') as raw:
            with zipfile.ZipFile(raw, 'w', compression=zipfile.ZIP_DEFLATED,
                                 compresslevel=LEVEL, allowZip64=True) as z:
                with z.open(member, 'w', force_zip64=True) as dst:
                    stream(dst)
            raw.flush()
            os.fsync(raw.fileno())
    else:
        stream()
    require(before == signature(src) and size == before[2], 'Source changed')
    log("VERIFY", case, path.stat().st_size)
    restored = hashlib.sha256()
    checksize = checkcrc = 0
    with zipfile.ZipFile(path, 'r') as z:
        require(z.namelist() == [member], 'Unexpected archive members')
        entry = z.getinfo(member)
        require(entry.file_size == size and entry.CRC == crc, 'Bad ZIP directory')
        with z.open(member, 'r') as f:
            for data in iter(lambda:f.read(BLOCK), b''):
                checksize += len(data)
                checkcrc = zlib.crc32(data, checkcrc)
                restored.update(data)
    require(checksize == size and checkcrc == crc, 'Size/CRC mismatch')
    require(restored.digest() == original.digest(), 'SHA256 mismatch')
    ziphash = sha(path)
    require(before == signature(source(case)), 'Source changed during verification')
    if creating:
        path.rename(final)  # On Windows this fails when the target already exists.
    row = dict(case=case, odb=str(src), source=member, member=member,
               bytes=size, sha256=original.hexdigest(), source_sha256=original.hexdigest(),
               source_bytes=size, source_mtime_ns=before[-1],
               member_sha256=restored.hexdigest(), member_bytes=checksize, crc32='%08x'%crc,
               zip=str(final), archive=final.relative_to(ROOT).as_posix(),
               zip_sha256=ziphash, zip_bytes=final.stat().st_size, zip_crc_ok=True,
               verified=True, verified_at=utc(), elapsed_s=round(time.monotonic()-start,3))
    with RECEIPTS.open('ab') as out:
        out.write((json.dumps(row,ensure_ascii=True)+'\n').encode('ascii'))
        out.flush()
        os.fsync(out.fileno())
    log('VERIFIED', i, case, size, row['zip_bytes'], original.hexdigest(), free())


def main():
    require(os.name == 'nt' and OUT.resolve() == OUT == Path.cwd(), 'Unexpected folder')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    require(kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x40), 'Cannot set idle priority')
    with (OUT/'archive.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        done = set()
        if RECEIPTS.exists():
            require(RECEIPTS.resolve() == RECEIPTS and RECEIPTS.read_bytes().endswith(b'\n'), 'Receipt truncated')
            for line in RECEIPTS.read_text(encoding='ascii').splitlines():
                r = json.loads(line)
                require(r['case'] in CASES and r['verified'] and r['case'] not in done, 'Receipt identity')
                a = ROOT / r['archive']
                require(a.resolve().parent == OUT and a.stat().st_size == r['zip_bytes']
                        and sha(a) == r['zip_sha256'], 'Prior archive changed')
                done.add(r['case'])
        todo = sorted((c for c in CASES if c not in done), key=lambda c:source(c).stat().st_size)
        log("IDLE_QUEUE", os.getpid(), todo, 'free_bytes', free())
        for i,case in enumerate(todo, len(done)+1):
            archive(case, i)
        log("COMPLETE", len(CASES))


if __name__ == '__main__':
    main()


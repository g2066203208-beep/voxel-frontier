from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
b=b''.join((p/'flange'/'parts'/f'part-{i:02d}.bin').read_bytes() for i in range(10))
assert len(b)==11741420 and hashlib.sha256(b).hexdigest()=='cf0a27940aa21bcaf71f4640689455892fa952a064cfdb6c93437ccd071b2ef4'
(p/'R57_flange_fatigue_W_E_WE_20261208.pdf').write_bytes(b)
print('PDF SHA-256 verified')

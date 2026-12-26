"""Extend the report with the native pause/resume logs and matched critical tensors."""
import sys
sys.argv[:]=['pack_stage2.py','pt']
from pack_stage2 import P,pack,logs
files=[p for p in P().iterdir() if p.is_file() and (p.suffix in ('.csv','.py','.ps1','.md','.svg','.pdf') or p.name.startswith(('pt_','c31_')) and p.suffix=='.json')]
for sub in ('P99','P101'):
 files.extend(P(sub)/x for x in logs+['initial.npz','local.npz','extract.log'])
files+=[P(n) for n in ('paired.out','paired.err','resume.out','resume.err','extr.out','extr.err','pt_common.npz')]
pack('report',sorted(files))


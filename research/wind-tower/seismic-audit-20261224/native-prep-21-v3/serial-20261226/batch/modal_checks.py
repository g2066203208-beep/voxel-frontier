"""Reconcile the printed DAT modal mass totals and the ODB support reaction."""
from pathlib import Path
import json,re
from wind_read import fsha
s=Path('run.dat').read_text(encoding='latin1')
mass=float(re.search(r'TOTAL MASS OF MODEL\s+([0-9.ED+]+)',s)[1])
rows=s.split('E F F E C T I V E   M A S S')[-1].splitlines()
tot=next(r for r in rows if r.strip().startswith('TOTAL'))
eff=list(map(float,tot.split()[1:4]))
initial=json.load(open('verified/initial.json'))
freq=initial['modal_frequencies_Hz']
assert len(freq)==30 and all(f>0 for f in freq)
inp=Path('run.inp').read_text('latin1')
grav=float(re.search(r', GRAV, ([\d.]+), 0., -1., 0.',inp)[1])
support=initial['total_gravity_reactions_N_Nm'][1]
msg=Path('run.msg').read_text(encoding='latin1')
fields=['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS','WARNING MESSAGES DURING USER INPUT PROCESSING','CUTBACKS IN AUTOMATIC INCREMENTATION']
counts={k:int(re.search(r'(?m)^\s*(\d+) +'+k,msg)[1]) for k in fields}
assert list(counts.values())==[0,0,12,0]
out=dict(solver='Abaqus 2025',wallclock_seconds=float(re.findall(r'WALLCLOCK TIME \(SEC\) =\s+([\d.]+)',msg)[-1]),
        counts=counts,total_model_mass_kg=mass,gravity_mps2=grav,weight_N=mass*grav,support_Y_N=support,abs_difference_N=abs(support-mass*grav),
        mode_count=len(freq),first_four_Hz=freq[:4],effective_mass_kg_XYZ=eff,percent_of_printed_total_mass_XYZ=[x*100/mass for x in eff],
        modal_note='Denominator is the total mass printed by Abaqus. This ratio is a screening diagnostic. No effective mass limit or modal convergence is asserted.',
        material_damping_keywords=inp.count('*Damping, alpha=0.014523, beta=0.00342442'),
        damping_note='Material-level coefficients are recorded as supplied. The composite modal damping column alone does not establish the effective damping of this SIM transient.',
        evidence={k:fsha(k) for k in ['run.sta','run.msg','run.dat','solve_console.log','verified/initial.json']})
Path('modal_checks.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out))


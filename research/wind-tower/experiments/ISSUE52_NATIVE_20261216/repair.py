from pathlib import Path
for name,folder in [('SPIN_ONLY','spin'),('GRAVITY_SPIN','gravity')]:
    src=Path('RNA_SHAFT_'+name+'.inp').read_text()
    assert src.count('4.4604000000000e+5')==1
    src=src.replace('4.4604000000000e+5','446039.')
    marker='*End Part'
    src=src.replace(marker,'''** One kilogram of stationary nacelle mass, centered on its fully fixed RP.
*Node
9800001,-0.5,160.449387,2.68700004
9800002, 0.5,160.449387,2.68700004
*Element,type=T3D2,elset=FIXED_MASS_CARRIER
9800001,9800001,9800002
*Solid Section,elset=FIXED_MASS_CARRIER,material=FIXED_CARRIER_MAT
0.000125,
'''+marker)
    src=src.replace('*End Assembly','''*MPC
BEAM,RNA_FLEX_DPM-1.9800001,RNA_FLEX_DPM-1.900002
BEAM,RNA_FLEX_DPM-1.9800002,RNA_FLEX_DPM-1.900002
*End Assembly
*Material,name=FIXED_CARRIER_MAT
*Density
8000.
*Elastic
2.0e11,0.3''')
    src=src.replace('*End Step','*Output, history, frequency=1\n*Energy Output\nALLKE, ALLIE, ALLWK, ETOTAL, ALLVD\n*End Step')
    Path(folder,'native.inp').write_text(src)

from odbAccess import openOdb
import sys
db=openOdb(path=sys.argv[1],readOnly=True)
for name,st in db.steps.items():
    print(name,len(st.frames),st.frames[-1].frameValue)
    if st.frames:
        print(st.frames[-1].fieldOutputs.keys())
    if name=='Gravity' or name in ('E07','R4_EQ05_ONLY'):
        print(st.historyRegions.keys()[:3])
        for fr in [st.frames[0],st.frames[-1]]:
            if 'S' not in fr.fieldOutputs.keys():continue
            for b in fr.fieldOutputs['S'].bulkDataBlocks:
                if b.instance and b.instance.name in ['FLANGE_SOLID-1','PT_36X15P2-1','CSEG_31-1','SSEG_01-1']:
                    print(b.instance.name,b.data.shape,b.data[0].tolist()[:2])
db.close()

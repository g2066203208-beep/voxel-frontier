"""Independent rotor operating condition review. One paired realization per setting."""
from transfer import inertial_loads,RATED
from bf8_pair import np,table,check,zipfile,hashlib,Path,argparse,json
import struct
def read(b):
    t,y=inertial_loads(b)
    _,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',b)
    sc,off=np.frombuffer(b,'<f4',2*n,28).astype(float).reshape(2,n)
    start=28+8*n
    start+=4+struct.unpack_from('<i',b,start)[0]
    nm,un=np.frombuffer(b,'S%d'%width,2*n+2,start).reshape(2,n+1)
    names=[s.decode().strip() for s in nm]
    raw=np.frombuffer(b,'<i2',n*nt,start+2*(n+1)*width).reshape(nt,n)[:-1]
    def get(name,unit):
        i=names.index(name)
        check(un[i].decode().strip()==unit and sc[i-1]!=0,name)
        return (raw[:,i-1].astype(float)-off[i-1])/sc[i-1]
    return t,dict(u_m_s=get('Wind1VelX','(m/s)'),rpm=get('RotSpeed','(rpm)'),
        pitch_deg=get('BldPitch1','(deg)'),power_MW=get('GenPwr','(kW)')/1000,
        hub_axial_MN=get('RtAeroFxh','(N)')/1e6,global_x_MN=y[:,0]/1e6)
def operating(root,rated,output,controls=False):
    output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for speed in (['11.4'] if controls else ['9.343881','11.4','19.20214']):
        for turb in ('NTM','1ETM'):
            if speed=='11.4':
                with zipfile.ZipFile(rated/('r47b-'+turb+'-outputs.zip')) as z:
                    b=z.read('case/DTU_10MW_RWT.outb')
                expected=RATED[turb]
            else:
                k=root/('native-full-'+speed+'-'+turb)
                b=(k/'case/DTU_10MW_RWT.outb').read_bytes()
                expected=json.loads((k/'fast.json').read_bytes())['outb_sha256']
            check(hashlib.sha256(b).hexdigest()==expected,'OUTB digest')
            t,channels=read(b)
            for name,lo,hi in [('full',0,12000),('common',600,2200)]:
                # Discrete 20 Hz samples in [0,600) and [30,110) on the structural time axis.
                r=dict(speed_mps=speed,turbulence=turb,window=name,samples=hi-lo,OUTB_sha256=expected)
                for tag,values in channels.items():
                    x=values[lo:hi]
                    check(np.all(np.isfinite(x)),tag)
                    for label,f in [('mean',np.mean),('min',np.min),('max',np.max),('std_population',np.std)]:
                        r[tag+'_'+label]=float(f(x))
                r['samples_u_gt_25']=int(np.count_nonzero(channels['u_m_s'][lo:hi]>25))
                rows.append(r)
                print(speed,turb,name,*[round(r[tag+'_mean'],4) for tag in channels],flush=True)
    table(output/'operating.csv',rows)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for opt in ('root','rated','output'):a.add_argument(opt,type=Path)
    a.add_argument('--controls',action='store_true')
    operating(**vars(a.parse_args()))

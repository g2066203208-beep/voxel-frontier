"""Synthetic arithmetic tests only; no tower response is fabricated."""
import csv,json,math,os,tempfile,unittest
from pathlib import Path
import numpy as np
from flange_section_geometry import IPS_NAT,NODES_NAT,ip_geometry
from flange_section_postprocess import decompose,mises,tensor,components,frame_rows,process

class Tests(unittest.TestCase):
    def setUp(self):
        self.thick=.1
        self.y=np.array([lo+(1+sg/math.sqrt(3))/2*(self.thick/3) for lo in [0,self.thick/3,2*self.thick/3] for sg in [-1,1]])
        self.w=np.full(6,self.thick/6);self.z=self.y-self.thick/2;self.q=np.eye(3)
    def eval(self,s,q=None):return decompose(s,self.y,self.w,0,self.thick,self.q if q is None else q)
    def test_uniform(self):
        a=np.array([60.,10,3,8,5,-4]);r=self.eval(np.tile(a,(6,1)))
        np.testing.assert_allclose(r['membrane'],a,atol=1e-12);np.testing.assert_allclose(r['bending_top'],0,atol=1e-12)
    def test_linear_bending(self):
        m=np.array([30.,-2,10,3,0,0]);b=np.array([120.,-20,6,5,2,1])
        r=self.eval(m+2*self.z[:,None]/self.thick*b)
        np.testing.assert_allclose(r['membrane'],m,atol=1e-12);np.testing.assert_allclose(r['bending_top'],b,atol=1e-12)
        np.testing.assert_allclose(r['sampled_residual_abs_peak'],0,atol=1e-12)
    def test_quadratic_residual(self):
        s=np.zeros((6,6));s[:,0]=self.z**2
        r=self.eval(s);self.assertAlmostEqual(r['membrane'][0],self.thick**2/12,places=14);self.assertAlmostEqual(r['bending_top'][0],0,places=14)
    def test_rotation(self):
        a=.73;Q=np.array([[math.cos(a),0,math.sin(a)],[math.sin(a),0,-math.cos(a)],[0,1,0]])
        s=np.tile([80.,-10,15,6,3,7],(6,1));r=self.eval(s,Q)
        np.testing.assert_allclose(mises(r['local_samples']),mises(s),rtol=1e-14);self.assertAlmostEqual(np.linalg.det(Q),1)
    def test_mises_not_scalar_summed(self):
        m=np.array([100.,0,0,0,0,0]);b=-m
        self.assertEqual(float(mises(m+b)),0);self.assertEqual(float(mises(m)+mises(b)),200)
    def test_integration_point_numbering(self):
        p,j=ip_geometry(NODES_NAT.copy());np.testing.assert_allclose(p,IPS_NAT,atol=1e-15)
        self.assertLess(p[2,0],0);self.assertGreater(p[2,1],0);self.assertGreater(p[5,0],0);self.assertLess(p[5,1],0);self.assertGreater(p[5,2],0)
        np.testing.assert_allclose(j,1,atol=1e-15)
    def test_missing_length(self):
        with self.assertRaises(ValueError):decompose(np.zeros((5,6)),self.y,self.w,0,.1,np.eye(3))
    def test_nonorthogonal(self):
        with self.assertRaises(ValueError):self.eval(np.ones((6,6)),np.ones((3,3)))
    def test_duplicate_point(self):
        r={'step':'S','frame_index':'0','step_time_s':'0','element':'1','integration_point':'1','section_point':'0','stress_basis':'global',**{'total_'+k+'_MPa':'0' for k in ['S11','S22','S33','S12','S13','S23']}}
        with self.assertRaises(ValueError):list(frame_rows([r,r]))
    def test_nonglobal_basis(self):
        r={'step':'S','frame_index':'0','step_time_s':'0','element':'1','integration_point':'1','section_point':'0','stress_basis':'unknown'}
        with self.assertRaises(ValueError):list(frame_rows([r]))
    @unittest.skipUnless(os.environ.get('SECTION_PLAN'),'Real geometric plan is supplied by CI')
    def test_complete_csv_round_trip(self):
        p=Path(os.environ['SECTION_PLAN']);plan=json.loads(p.read_text())
        points={(v['element'],v['integration_point'],v['section_point']):v for line in plan['paths'] for v in line['points']}
        self.assertEqual(len(points),96)
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);f=d/'SYNTHETIC_ARITHMETIC_TEST_ONLY.csv'
            with f.open('w',newline='',encoding='utf-8-sig') as h:
                names=['step','frame_index','step_time_s','element','integration_point','section_point','stress_basis']+['total_'+c+'_MPa' for c in ['S11','S22','S33','S12','S13','S23']]+['total_mises_MPa']
                w=csv.writer(h);w.writerow(names)
                for fi in range(2):
                    for key,v in sorted(points.items()):
                        z=v['position_m'][1]-112.05;s=[50+fi+100*z,10,2,3,1,4]
                        w.writerow(['SYNTHETIC_TEST_ONLY',fi,float(fi),*key,'global',*s,float(mises(s))])
            receipt=process(p,f,d/'output')
            self.assertEqual(receipt['frames'],2);self.assertEqual(receipt['paths'],16)
            rows=list(csv.DictReader((d/'output/section_components.csv').open()))
            self.assertEqual(len(rows),32)
            self.assertTrue(all(float(r['force_residual_MN_per_m'])<1e-10 for r in rows))

if __name__=='__main__':unittest.main(verbosity=2)

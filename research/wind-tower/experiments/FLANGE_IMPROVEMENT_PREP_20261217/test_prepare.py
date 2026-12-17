"""Synthetic unit tests only; no native ODB or solver result is fabricated."""
import csv,json,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import clipped_shape
from read_control_frames import pick_frame,read_stress,process_csv,GLOBAL

class Field:
    componentLabels=list(GLOBAL)
    def __init__(self):self.calls=[]
    def getSubset(self,region,position,readOnly):
        self.calls.append((region.label,position,readOnly))
        return NS(values=[NS(elementLabel=region.label,integrationPoint=i,position=position,sectionPoint=None,data=np.array([100e6,0,0,0,0,0])) for i in range(1,9)])
class TestPreparation(unittest.TestCase):
    def test_shape_limits(self):
        self.assertEqual(clipped_shape(1.75),0);self.assertEqual(clipped_shape(2.121),1);self.assertEqual(clipped_shape(2.445),0)
        self.assertEqual(clipped_shape(2.34-1e-8),0)
    def test_shape_continuous(self):
        for r in [1.82,1.985,2.22,2.34]:self.assertLess(abs(clipped_shape(r-2e-6)-clipped_shape(r+2e-6)),1e-4)
    def test_exact_saved_frame(self):
        frames=[NS(frameValue=t,fieldOutputs={'S':1}) for t in [0.,28.,29.]]
        i,f=pick_frame(NS(frames=frames),28.);self.assertEqual(i,1)
        with self.assertRaises(ValueError):pick_frame(NS(frames=frames),28.5)
    def test_missing_stress_not_filled(self):
        with self.assertRaises(ValueError):pick_frame(NS(frames=[NS(frameValue=28.,fieldOutputs={})]),28.)
    def test_only_requested_elements(self):
        field=Field();inst=NS(elements=NS(getFromLabel=lambda x:NS(label=x)))
        a=read_stress(NS(fieldOutputs={'S':field}),inst,[1474,3778,6082],('IP','ON'))
        self.assertEqual(len(a),24);self.assertEqual(field.calls,[(1474,'IP','ON'),(3778,'IP','ON'),(6082,'IP','ON')]);self.assertTrue(np.allclose(a[(6082,6,0)],[100,0,0,0,0,0]))
    def test_same_point_output_and_projection(self):
        plan=json.loads(Path(os.environ['CONTROL_PLAN']).read_text());case='EQ04';target=next(x for x in plan['control_points'] if x['case']==case)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.csv';out=Path(d)/'output';out.mkdir()
            with p.open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['step','frame_index','step_time_s','element','integration_point','section_point','stress_basis']+['total_'+s+'_MPa' for s in GLOBAL])
                for e in target['column_bottom_to_top']:
                    for ip in range(1,9):w.writerow([target['dynamic_step'],28,28.,e,ip,0,'global',100,0,0,0,0,0])
            res=process_csv(plan,case,p,out);self.assertEqual(len(res),4)
            for x in res:self.assertAlmostEqual(x['membrane_mises'],100,places=8);self.assertLess(np.max(np.abs(x['bending_top'])),1e-7)
if __name__=='__main__':unittest.main(verbosity=2)

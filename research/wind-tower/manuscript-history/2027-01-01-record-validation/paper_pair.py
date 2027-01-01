"""Build and read back independent numeric releases, excluding raw ODB and private decks."""
from pathlib import Path as P
from pack90 import archive
import sys
if __name__=='__main__':
 stem=sys.argv[1]
 models=sys.argv[2:]
 assert models[0]=='A90' and stem==''.join(models[1:])+'_all'
 f=[]
 for part in ['effects','slices','terms','concrete','tensors','azimuth','rivals','rival_points','projected','sign','sign_summary','review_envelope','review_joint','review_paired','review_sign_examples','review_rotation']:
  f.append(P(stem+'_'+part+('.npz'if part=='slices'else '.csv')))
 if len(models)>2:f.append(P(stem+'_factorial.csv'))
 for c in models:
  for gp in ['E','W11','W25','W50']:
   f.extend([P(c+'_'+gp+'_'+z+'.csv') for z in ['angle','angle_layers']])
  f.extend([P(c+'_kinematic_check.json'),P(c+'_modes/proof.json')])
 archive(stem+'_pair.zip',f,False)

from pack90 import *
# Supplemental response data for the Jan 3 meeting. The older raw ODBs are not modified.
def supplement(c,gps):
 files=[P(c+'_'+t+'.csv')for t in ['bend_sections','bend_modes','coefficients']]
 for gp in gps:
  for label in ['rotation','flexure','paired_modes','single_modes']:
   files.append(P(c+'_'+gp+'_'+label+'.csv'))
 return files
def package():
 l=[*supplement('A90',['E']),*supplement('B90',['E','W11','W25','W50'])]
 archive('Sanya_rotation_01.zip',l,False)
def extend(c):
 archive('transfer_'+c+'.zip',supplement(c,['E','W11','W25','W50']),False)
if __name__=='__main__':
 if sys.argv[1]=='meeting':package()
 else:
  for m in sys.argv[1:]:extend(m)

"""Original Fieldline S84. All geometry and atlas pixels authored here; no imported mod assets.
Game axes: +Y up, +Z front; rear axle slightly behind origin. One block = one model unit.
"""
from pathlib import Path
import json,math,uuid,base64,hashlib,random
import numpy as np
from PIL import Image,ImageDraw,ImageFont
O=Path('fieldline-s84');O.mkdir(exist_ok=True);(O/'textures').mkdir(exist_ok=True)
W=256
im=Image.new('RGBA',(W,W),(0,0,0,0));draw=ImageDraw.Draw(im);rng=random.Random(84)
regions={}
colors={'paint':(63,91,78),'paint_dark':(43,64,56),'roof':(218,214,190),'black':(30,33,34),'rubber':(33,35,36),'metal':(157,164,159),'door':(66,94,79),'quarter':(66,94,79),'hood':(66,94,79),'glass':(118,164,172),'seat':(96,72,53),'headlight':(239,226,180),'tail':(151,43,35),'indicator':(221,142,54),'reverse':(215,218,202),'grille':(39,43,43),'dash':(43,47,44),'badge':(213,206,177),'plate':(221,215,188),'canvas':(118,114,81),'seat_dark':(55,46,39),'floor':(43,48,45),'roofstripe':(179,135,72),'metal_dark':(73,80,78),'tyre_side':(33,35,36),'emblem':(62,86,72),'door_inside':(88,74,54),'hub':(198,194,169),'aux':(226,213,166),'wood':(105,79,49),'spare':(51,70,60),'engine':(58,63,60),'stripe':(186,139,72)}
layout={'paint':(0,0,64,48),'paint_dark':(64,0,32,32),'roof':(96,0,64,48),'black':(160,0,32,32),'rubber':(192,0,32,64),'metal':(224,0,32,32),'door':(0,48,64,64),'quarter':(64,48,64,64),'hood':(128,48,64,64),'glass':(192,64,32,64),'seat':(224,32,32,48),'headlight':(224,80,16,16),'tail':(240,80,16,16),'indicator':(224,96,16,16),'reverse':(240,96,16,16),'grille':(0,112,64,24),'dash':(64,112,64,32),'badge':(128,112,32,16),'plate':(160,112,32,16),'canvas':(0,144,64,32),'seat_dark':(64,144,32,32),'floor':(96,144,32,32),'roofstripe':(128,144,64,16),'metal_dark':(192,128,32,32),'tyre_side':(224,128,32,32),'emblem':(128,160,32,16),'door_inside':(0,176,64,48),'hub':(64,176,32,32),'aux':(96,176,16,16),'wood':(96,192,32,32),'spare':(128,176,64,64),'engine':(192,160,32,32),'stripe':(192,208,64,16)}
def cadd(c,d):return tuple(max(0,min(255,v+d)) for v in c)
for name,(x,y,w,h) in layout.items():
 c=colors[name];alpha=85 if name=='glass' else 255
 draw.rectangle((x,y,x+w-1,y+h-1),fill=(*c,alpha));regions[name]=(x,y,w,h)
 for py in range(y+1,y+h-1):
  for px in range(x+1,x+w-1):
   v=rng.choices([0,-5,4],[.84,.08,.08])[0]
   if v:im.putpixel((px,py),(*cadd(c,v),alpha))
 if name not in ('glass','rubber','tyre_side','spare'):
  draw.line((x,y,x+w-1,y),fill=(*cadd(c,18),255));draw.line((x,y+h-1,x+w-1,y+h-1),fill=(*cadd(c,-18),255))
 if name in ('door','quarter'):
  draw.rectangle((x+1,y+13,x+w-2,y+18),fill=(211,202,171,255));draw.line((x+1,y+20,x+w-2,y+20),fill=(171,129,66,255))
  draw.line((x+3,y+25,x+3,y+h-4),fill=(*cadd(c,-14),255))
 if name=='hood':
  for off in [13,48]:draw.line((x+off,y+5,x+off,y+h-5),fill=(*cadd(c,16),255));draw.line((x+off+1,y+5,x+off+1,y+h-5),fill=(*cadd(c,-10),255))
 if name in ('rubber','floor','grille','seat','door_inside','engine'):
  for yy in range(y+4,y+h-2,5):
   draw.line((x+2,yy,x+w-3,yy),fill=(*cadd(c,19 if name=='grille' else 10),255));draw.line((x+2,yy+1,x+w-3,yy+1),fill=(*cadd(c,-13),255))
 if name in ('headlight','aux','tail','indicator','reverse'):
  for xx in range(x+3,x+w-2,3):draw.line((xx,y+2,xx,y+h-3),fill=(*cadd(c,18),255))
  for yy in range(y+4,y+h-2,4):draw.line((x+2,yy,x+w-3,yy),fill=(*cadd(c,-15),255))
 if name=='glass':
  for k in range(3):
   xx=x+4+k*8;draw.polygon([(xx,y+3),(xx+3,y+3),(xx+13,y+24),(xx+10,y+24)],fill=(204,230,230,115))
  draw.line((x+1,y+1,x+w-2,y+1),fill=(216,232,219,160),width=1)
 if name=='canvas':
  for off in [12,48]:draw.rectangle((x+off,y,x+off+3,y+h-1),fill=(55,60,47,255))
 if name=='dash':
  for cx,cy,rr in [(x+13,y+13,9),(x+33,y+13,7),(x+49,y+13,5)]:
   draw.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=(190,190,163,255));draw.ellipse((cx-rr+2,cy-rr+2,cx+rr-2,cy+rr-2),fill=(24,31,28,255));draw.line((cx,cy,cx+3,cy-5),fill=(225,175,84,255),width=1)
 if name=='wood':
  for xx in range(x+2,x+w-2,6):draw.line((xx,y+2,xx,y+h-3),fill=(135,103,64,255))
 if name=='plate':
  draw.rectangle((x+2,y+2,x+w-3,y+h-3),outline=(61,67,59,255));draw.text((x+4,y+4),'S84-01',font=ImageFont.load_default(size=7),fill=(30,41,34,255))
 if name=='badge':draw.text((x+2,y+4),'FIELDLINE',font=ImageFont.load_default(size=6),fill=(47,62,51,255))
 if name=='emblem':draw.text((x+3,y+3),'S84',font=ImageFont.load_default(size=9),fill=(229,221,194,255))
 if name=='spare':
  draw.rectangle((x+3,y+3,x+w-4,y+h-4),outline=(93,113,93,255),width=2)
  draw.polygon([(x+12,y+42),(x+30,y+17),(x+49,y+42)],outline=(218,211,178,255),width=3)
  draw.text((x+10,y+48),'FIELDLINE',font=ImageFont.load_default(size=8),fill=(218,211,178,255))
im.save(O/'textures/fieldline_s84.png')
(O/'textures/atlas_regions.json').write_text(json.dumps({n:{'rect':v,'description':n} for n,v in regions.items()},indent=2))
objects=[];groups={};ns=uuid.UUID('f182b41e-aeba-4bbd-979b-c61020975931')
def group(name,pivot=(0,0,0),purpose='static'):
 groups.setdefault(name,{'name':name,'pivot':list(pivot),'purpose':purpose,'uuid':str(uuid.uuid5(ns,name))})
 return name
for n in ['body','chassis','interior','roof','roof_rack','engine']:group(n)
group('door_left',(0.97,.55,1.88),'hinge about Y');group('door_right',(-.97,.55,1.88),'hinge about Y');group('hood',(0,.87,1.99),'hinge about X');group('tailgate',(0,.25,-1.02),'hinge about X')
for side,s in [('left',1),('right',-1)]:
 for end,z in [('front',2.55),('rear',-.12)]:group('wheel_'+end+'_'+side,(s*1.015,0,z),'roll about X; front steering about Y')
group('spare_wheel',(.28,.61,-1.18),'static mounted spare')

def add(name,g,v,f,tile='paint',face_tiles=None):
 assert g in groups
 vv=np.array(v,float);ff=[list(a) for a in f]
 # Convex primitive normals: orient external caps outwards. Rings are explicitly oriented later in Blender.
 uvs=[];tiles=[]
 for i,face in enumerate(ff):
  pts=vv[face];normal=np.cross(pts[1]-pts[0],pts[2]-pts[0]);axis=int(np.argmax(abs(normal)))
  axes=[j for j in range(3) if j!=axis];coords=pts[:,axes]
  mn=coords.min(0);span=np.maximum(coords.max(0)-mn,1e-8);q=(coords-mn)/span
  # Put Y vertically on side/front faces; horizontal faces use X/Z.
  if axes==[1,2]:q=q[:,[1,0]]
  ti=face_tiles.get(i,tile) if face_tiles else tile
  x,y,w,h=regions[ti];uv=np.column_stack([(x+1+q[:,0]*(w-2))/W,1-(y+1+(1-q[:,1])*(h-2))/W])
  uvs.append(uv.tolist());tiles.append(ti)
 objects.append({'name':name,'group':g,'vertices':vv.tolist(),'faces':ff,'uv':uvs,'tiles':tiles,'uuid':str(uuid.uuid5(ns,name))})
 return objects[-1]
FACES=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(name,g,lo,hi,tile='paint',ft=None):
 a,b,c=lo;d,e,f=hi
 return add(name,g,[(a,b,c),(d,b,c),(d,e,c),(a,e,c),(a,b,f),(d,b,f),(d,e,f),(a,e,f)],FACES,tile,ft)
def beam(name,g,a,b,w,h,tile='metal_dark'):
 a=np.array(a,float);b=np.array(b,float);z=b-a;z/=np.linalg.norm(z);ref=np.array([0,1,0]) if abs(z[1])<.9 else np.array([1,0,0]);x=np.cross(ref,z);x/=np.linalg.norm(x);y=np.cross(z,x)
 v=[a-x*w/2-y*h/2,a+x*w/2-y*h/2,a+x*w/2+y*h/2,a-x*w/2+y*h/2,b-x*w/2-y*h/2,b+x*w/2-y*h/2,b+x*w/2+y*h/2,b-x*w/2+y*h/2]
 return add(name,g,v,FACES,tile)
def profile_x(name,g,x0,x1,yz,tile='paint',ft=None):
 n=len(yz);v=[(x,y,z) for x in [x0,x1] for y,z in yz];f=[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return add(name,g,v,f,tile,ft)
def panel(name,g,v,tile):return add(name,g,v,[list(range(len(v)))],tile)
def ring(name,g,center,axis,profile,n=12,tile='rubber'):
 center=np.array(center);ax=np.array(axis,float);ax/=np.linalg.norm(ax);ref=np.array([0,1,0]);u=np.cross(ax,ref);u/=np.linalg.norm(u);v=np.cross(ax,u)
 verts=[]
 for offset,r in profile:
  for i in range(n):
   t=2*math.pi*i/n;verts.append((center+ax*offset+r*(math.cos(t)*u+math.sin(t)*v)).tolist())
 faces=[]
 for j in range(len(profile)):
  k=(j+1)%len(profile)
  for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,k*n+(i+1)%n,k*n+i))
 return add(name,g,verts,faces,tile)
def cylinder(name,g,center,axis,r,depth,n=12,tile='metal'):
 center=np.array(center);ax=np.array(axis,float);ax/=np.linalg.norm(ax);ref=np.array([0,1,0]) if abs(ax[1])<.9 else np.array([1,0,0]);u=np.cross(ax,ref);u/=np.linalg.norm(u);v=np.cross(ax,u)
 verts=[]
 for t in [-depth/2,depth/2]:
  for i in range(n):
   a=i*2*math.pi/n;verts.append((center+ax*t+r*(math.cos(a)*u+math.sin(a)*v)).tolist())
 faces=[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return add(name,g,verts,faces,tile)

# Separate low-poly chassis and physical silhouette; no rectangular block through wheels.
for s in [-1,1]:box('chassis_rail_'+str(s),'chassis',(s*.60-.055,-.22,-.96),(s*.60+.055,-.05,3.24),'metal_dark')
box('cabin_floor','interior',(-.88,.14,-.91),(.88,.23,1.98),'floor')
for z,label in [(-.12,'rear'),(2.55,'front')]:
 cylinder('axle_'+label,'chassis',(0,-.06,z),(1,0,0),.065,1.95,8,'metal_dark');cylinder('differential_'+label,'chassis',(0,-.075,z),(1,0,0),.15,.30,8,'black')
for s in [-1,1]:
 side='left' if s==1 else 'right';x0,x1=sorted([s*.89,s*.99]);door='door_'+side
 box('rocker_'+side,'body',(x0,.10,.43),(x1,.22,1.99),'paint_dark')
 box('front_fender_top_'+side,'body',(x0,.61,1.98),(x1,.85,3.35),'paint')
 box('rear_quarter_top_'+side,'body',(x0,.62,-1.01),(x1,.86,.49),'quarter')
 box('front_corner_'+side,'body',(x0,.16,3.12),(x1,.79,3.38),'paint')
 box('rear_corner_'+side,'body',(x0,.17,-1.03),(x1,.77,-.73),'paint')
 box('front_arch_innerpost_'+side,'body',(x0,.21,1.96),(x1,.61,2.02),'paint')
 box('rear_arch_innerpost_'+side,'body',(x0,.21,.43),(x1,.62,.49),'paint')
 # Angular wheel-arch strip, 8 facets, with real opening.
 for z,label in [(-.12,'rear'),(2.55,'front')]:
  verts=[]
  for x in [s*.90,s*1.055]:
   for r in [.49,.58]:
    for i in range(9):
     a=i*math.pi/8;verts.append((x,r*math.sin(a)+.005,z+r*math.cos(a)))
  ff=[]
  for i in range(8):ff += [(i,i+1,10+i,9+i),(18+i,27+i,28+i,19+i),(i,18+i,19+i,i+1),(9+i,10+i,28+i,27+i)]
  ff.extend([(0,9,27,18),(8,26,35,17)])
  add('wheel_arch_'+label+'_'+side,'body',verts,ff,'paint_dark')
 # True separate lower door, frame and interior trim.
 box('door_skin_'+side,door,(x0,.22,.50),(x1,.88,1.93),'paint',ft={3:'door',5:'door'})
 inside=s*.875
 panel('door_inner_panel_'+side,door,[(inside,.28,.56),(inside,.28,1.85),(inside,.81,1.85),(inside,.81,.56)],'door_inside')
 beam('door_pull_'+side,door,(inside,.66,.81),(inside,.66,1.09),.025,.035,'black')
 for z in [.71,1.70]:box('door_hinge_'+side,door,(min(s*1.012,s*1.032),.34,z),(max(s*1.012,s*1.032),.43,z+.07),'metal')
 box('door_handle_'+side,door,(min(s*1.01,s*1.045),.70,.64),(max(s*1.01,s*1.045),.755,.86),'metal')
 x=s*.945
 glass=[(x,.93,.56),(x,.93,1.87),(s*.825,1.53,1.59),(s*.89,1.53,.56)]
 panel('translucent_window_door_'+side,door,glass,'glass')
 for i in range(4):beam('door_window_frame_'+side+'_'+str(i),door,glass[i],glass[(i+1)%4],.045,.04,'roof')
 # B pillar, rear side window and C pillar, not a solid cabin cube.
 beam('B_pillar_'+side,'roof',(s*.96,.84,.48),(s*.90,1.60,.48),.07,.07,'roof')
 rear=[(s*.95,.93,-.91),(s*.95,.93,.38),(s*.89,1.53,.38),(s*.89,1.53,-.84)]
 panel('translucent_quarter_window_'+side,'roof',rear,'glass')
 for i in range(4):beam('quarter_frame_'+side+'_'+str(i),'roof',rear[i],rear[(i+1)%4],.065,.065,'roof')
 beam('A_pillar_'+side,'roof',(s*.91,.88,1.99),(s*.84,1.60,1.66),.075,.075,'roof')
 # Two-piece mirror stalk and square mirror.
 beam('mirror_stalk_'+side,door,(s*.99,.91,1.74),(s*1.19,.99,1.72),.035,.04,'metal_dark')
 box('mirror_housing_'+side,door,(min(s*1.19,s*1.29),.94,1.59),(max(s*1.19,s*1.29),1.115,1.75),'black')
 panel('mirror_glass_'+side,door,[(s*1.285,.96,1.59),(s*1.285,1.095,1.59),(s*1.195,1.095,1.59),(s*1.195,.96,1.59)],'metal')
 # A narrow rail below doors, with real supports.
 beam('running_board_'+side,'chassis',(s*1.04,.07,.48),(s*1.04,.07,1.94),.13,.07,'black')

# Hood with bevelled section, engine behind opening lid.
profile_x('hood_main','hood',-.885,.885,[(.79,1.99),(.79,3.35),(.85,3.41),(.935,3.29),(.935,2.10),(.88,1.99)],'paint',ft={4:'hood'})
box('engine_block','engine',(-.43,.28,2.18),(.43,.69,2.96),'engine')
box('engine_cover','engine',(-.31,.69,2.28),(.31,.77,2.83),'metal_dark')
for i in range(6):box('engine_rib_'+str(i),'engine',(-.30,.77,2.31+i*.085),(.30,.795,2.335+i*.085),'metal')
box('battery','engine',(.49,.35,2.18),(.79,.62,2.51),'black')
box('battery_terminal','engine',(.52,.62,2.21),(.58,.65,2.27),'tail')
box('radiator','engine',(-.70,.25,3.13),(.70,.73,3.20),'grille')
box('cowl','body',(-.90,.80,1.89),(.90,.92,2.04),'paint')
# Windscreen planes; fine framing and wipers.
wind=[(-.83,.94,1.98),(.83,.94,1.98),(.79,1.53,1.68),(-.79,1.53,1.68)]
panel('translucent_windscreen','roof',wind,'glass')
beam('windscreen_lower','body',wind[0],wind[1],.045,.045,'black')
beam('windscreen_upper','roof',wind[2],wind[3],.065,.06,'roof')
for x in [-.45,.40]:
 beam('wiper_arm_'+str(x),'body',(x,.95,1.991),(x+.09,1.10,1.92),.014,.016,'black');beam('wiper_blade_'+str(x),'body',(x-.10,1.10,1.926),(x+.30,1.10,1.926),.025,.018,'black')
# Slightly chamfered ivory hardtop.
profile_x('roof_shell','roof',-.965,.965,[(1.55,-1.00),(1.55,1.75),(1.63,1.77),(1.70,1.67),(1.70,-.88),(1.64,-1.00)],'roof')
box('rear_sill','body',(-.94,.18,-1.04),(.94,.29,-.95),'paint_dark')
box('tailgate_panel','tailgate',(-.91,.28,-1.055),(.91,.87,-.97),'quarter')
rear=[(-.87,.94,-1.00),(.87,.94,-1.00),(.85,1.53,-.94),(-.85,1.53,-.94)]
panel('translucent_rear_window','roof',rear,'glass')
for i in range(4):beam('rear_window_frame_'+str(i),'roof',rear[i],rear[(i+1)%4],.055,.055,'roof')
box('tailgate_handle','tailgate',(-.19,.74,-1.09),(.10,.79,-1.06),'metal')
# Front face: panel, grille, square lamps, separate turn signals.
box('front_valance','body',(-.94,.30,3.30),(.94,.86,3.39),'paint')
panel('grille_mesh','body',[(-.54,.43,3.402),(.54,.43,3.402),(.54,.77,3.402),(-.54,.77,3.402)],'grille')
for y in [.415,.79]:beam('grille_frame_'+str(y),'body',(-.55,y,3.412),(.55,y,3.412),.032,.025,'metal')
panel('front_brand','body',[(-.21,.61,3.418),(.21,.61,3.418),(.21,.72,3.418),(-.21,.72,3.418)],'badge')
for s in [-1,1]:
 x=s*.7375
 box('headlight_recess_'+str(s),'body',(x-.155,.46,3.39),(x+.155,.78,3.43),'black')
 panel('&headlight_'+str(s),'body',[(x-.12,.50,3.437),(x+.12,.50,3.437),(x+.12,.74,3.437),(x-.12,.74,3.437)],'headlight')
 panel('&front_indicator_'+str(s),'body',[(x-.13,.355,3.414),(x+.13,.355,3.414),(x+.13,.42,3.414),(x-.13,.42,3.414)],'indicator')
 # visible side repeaters
 panel('&side_indicator_'+str(s),'body',[(s*1.002,.71,2.07),(s*1.002,.71,2.24),(s*1.002,.78,2.24),(s*1.002,.78,2.07)],'indicator')
 x=s*.80
 box('tail_lamp_housing_'+str(s),'body',(x-.105,.39,-1.078),(x+.105,.79,-1.035),'black')
 panel('&tail_lamp_'+str(s),'body',[(x-.075,.51,-1.084),(x+.075,.51,-1.084),(x+.075,.76,-1.084),(x-.075,.76,-1.084)],'tail')
 panel('&reverse_lamp_'+str(s),'body',[(x-.075,.42,-1.084),(x+.075,.42,-1.084),(x+.075,.49,-1.084),(x-.075,.49,-1.084)],'reverse')
box('front_bumper','chassis',(-1.08,.075,3.36),(1.08,.25,3.59),'metal')
box('rear_bumper','chassis',(-1.06,.06,-1.23),(1.06,.23,-1.02),'metal')
for s in [-1,1]:
 box('front_bumper_pad_'+str(s),'chassis',(s*.68-.10,.09,3.585),(s*.68+.10,.28,3.64),'black')
 beam('front_tow_'+str(s),'chassis',(s*.37,.04,3.55),(s*.37,-.04,3.66),.055,.055,'metal_dark')
# License plates are atlas pixels, no high-resolution decal.
panel('front_plate','chassis',[(-.25,.08,3.645),(.25,.08,3.645),(.25,.235,3.645),(-.25,.235,3.645)],'plate')
panel('rear_plate','body',[(-.64,.30,-1.085),(-.20,.30,-1.085),(-.20,.44,-1.085),(-.64,.44,-1.085)],'plate')
# Four independent wheels + mounted rear spare, flat facets and real hub holes.
for g in [n for n in groups if n.startswith('wheel_')]+['spare_wheel']:
 ctr=np.array(groups[g]['pivot']);spare=g=='spare_wheel';ax=np.array([0,0,1]) if spare else np.array([1,0,0])
 radius=.395 if spare else .43
 ring(g+'_tyre',g,ctr,ax,[(-.16,.245),(-.18,.34),(-.115,radius),(.115,radius),(.18,.34),(.16,.245)],12,'rubber')
 cylinder(g+'_rim',g,ctr,ax,.244,.32,12,'hub')
 if spare:
  cylinder(g+'_cover',g,ctr+np.array([0,0,-.185]),ax,.31,.03,12,'spare')
 else:
  s=1 if 'left' in g else -1
  cylinder(g+'_hub',g,ctr+ax*s*.18,ax,.092,.075,8,'metal_dark')
  for k in range(5):
   a=2*math.pi*k/5;pos=ctr+np.array([s*.183,.145*math.cos(a),.145*math.sin(a)])
   box(g+'_lug_'+str(k),g,pos-np.array([.017,.018,.018]),pos+np.array([.017,.018,.018]),'metal')
# Genuine modeled cabin, visible through glass/open doors.
box('dashboard','interior',(-.85,.68,1.55),(.85,.91,1.87),'black')
panel('dashboard_gauges','interior',[(.08,.71,1.545),(.74,.71,1.545),(.74,.89,1.545),(.08,.89,1.545)],'dash')
box('glovebox_trim','interior',(-.78,.71,1.535),(-.12,.87,1.55),'door_inside')
for x,side in [(.48,'driver'),(-.48,'passenger')]:
 box('seat_base_'+side,'interior',(x-.31,.25,.58),(x+.31,.40,1.23),'black')
 box('seat_cushion_'+side,'interior',(x-.31,.40,.57),(x+.31,.55,1.22),'seat')
 profile_x('seat_back_'+side,'interior',x-.31,x+.31,[(.46,.51),(1.05,.41),(1.08,.57),(.49,.70)],'seat')
 box('headrest_'+side,'interior',(x-.20,1.02,.43),(x+.20,1.21,.57),'seat')
box('rear_bench_base','interior',(-.72,.31,-.70),(.72,.52,-.12),'seat')
box('rear_bench_back','interior',(-.72,.49,-.80),(.72,.99,-.65),'seat')
beam('steering_column','interior',(.49,.75,1.60),(.49,.99,1.32),.045,.045,'metal_dark')
ring('$steering_wheel','interior',(.49,1.00,1.30),(0,.55,-.84),[(-.014,.147),(-.014,.18),(.014,.18),(.014,.147)],12,'black')
for a in [0,2*math.pi/3,4*math.pi/3]:
 end=np.array([.49,1.,1.30])+np.array([math.cos(a),.84*math.sin(a),.55*math.sin(a)])*.15
 beam('steering_spoke_'+str(a),'interior',(.49,1.,1.30),end,.023,.02,'metal')
box('console','interior',(-.14,.23,.71),(.14,.47,1.25),'black')
beam('$gearshift','interior',(0,.44,1.05),(0,.72,1.00),.026,.026,'metal')
box('gear_knob','interior',(-.045,.70,.955),(.045,.78,1.045),'black')
for x in [.34,.53,.69]:box('pedal_'+str(x),'interior',(x-.045,.26,1.39),(x+.045,.37,1.44),'metal_dark')
# Compact roof rack, open rails, restrained expedition kit.
for z in [-.62,1.34]:
 for s in [-1,1]:beam('rack_foot_'+str(z)+'_'+str(s),'roof_rack',(s*.73,1.69,z),(s*.73,1.83,z),.045,.045,'metal_dark')
 beam('rack_cross_'+str(z),'roof_rack',(-.88,1.84,z),(.88,1.84,z),.045,.045,'metal_dark')
for x in [-.88,.88]:
 beam('rack_rail_'+str(x),'roof_rack',(x,1.85,-.79),(x,1.85,1.47),.045,.045,'metal_dark')
for z in [-.79,1.47]:beam('rack_end_'+str(z),'roof_rack',(-.88,1.85,z),(.88,1.85,z),.045,.045,'metal_dark')
for x in [-.62,-.31,0,.31,.62]:beam('rack_slat_'+str(x),'roof_rack',(x,1.805,-.67),(x,1.805,1.36),.10,.026,'wood')
box('luggage','roof_rack',(-.64,1.84,-.54),(.25,2.05,.12),'canvas')
for x in [-.44,.05]:box('luggage_strap_'+str(x),'roof_rack',(x-.025,2.049,-.55),(x+.025,2.067,.13),'black')
# Make flat light/window names actual OBJ objects; keep grouping metadata for articulated assemblies.
MODEL={'name':'Fieldline S84','author':'Original procedural model for this project','version':'1.0','coordinate_system':{'up':'+Y','forward':'+Z','right':'+X','units':'blocks/metres','origin':'0.12 m ahead of rear axle centre at wheel-axis height'},'texture':'textures/fieldline_s84.png','texture_size':[256,256],'groups':groups,'objects':objects,'third_party_geometry_or_pixels':False}
(O/'model_source.json').write_text(json.dumps(MODEL,ensure_ascii=False,separators=(',',':')))
# OBJ: actual objects, normals and UVs; no material-only colors.
def obj_export(target,objs,origin=np.zeros(3)):
 lines=['# Fieldline S84 - original mesh; game +Y up, +Z forward','mtllib fieldline_s84.mtl'];index=1
 for ob in objs:
  lines.append('o '+ob['name'])
  vv=np.array(ob['vertices'])-origin
  for face,uv in zip(ob['faces'],ob['uv']):
   pp=vv[face];n=np.cross(pp[1]-pp[0],pp[2]-pp[0]);n/=max(np.linalg.norm(n),1e-12)
   for p in pp:lines.append('v '+' '.join(f'{a:.7f}' for a in p))
   for t in uv:lines.append('vt '+' '.join(f'{a:.8f}' for a in t))
   for _ in pp:lines.append('vn '+' '.join(f'{a:.7f}' for a in n))
   lines.append('usemtl atlas');lines.append('f '+' '.join(f'{k}/{k}/{k}' for k in range(index,index+len(pp))));index+=len(pp)
 target.write_text('\n'.join(lines)+'\n')
obj_export(O/'fieldline_s84.obj',objects)
obj_export(O/'fieldline_s84_body.obj',[o for o in objects if not o['group'].startswith('wheel_')])
obj_export(O/'fieldline_s84_wheel.obj',[o for o in objects if o['group']=='wheel_front_left'],np.array(groups['wheel_front_left']['pivot']))
(O/'fieldline_s84.mtl').write_text('newmtl atlas\nKa 0.7 0.7 0.7\nKd 1 1 1\nKs 0 0 0\nNs 1\nd 1\nmap_Kd textures/fieldline_s84.png\n')
# Editable Blockbench mesh project. A single PNG is embedded; no external dependencies.
texid=str(uuid.uuid5(ns,'texture'));elements=[]
for ob in objects:
 faces={}
 for i,(face,uv) in enumerate(zip(ob['faces'],ob['uv'])):
  faces[str(i)]={'vertices':['v'+str(k) for k in face],'uv':{'v'+str(k):[round(t[0]*W,5),round((1-t[1])*W,5)] for k,t in zip(face,uv)},'texture':0}
 elements.append({'name':ob['name'],'type':'mesh','uuid':ob['uuid'],'origin':[0,0,0],'rotation':[0,0,0],'vertices':{'v'+str(i):[round(v*16,6) for v in xyz] for i,xyz in enumerate(ob['vertices'])},'faces':faces,'color':0,'visibility':True,'export':True})
bb={'meta':{'format_version':'4.10','model_format':'free','box_uv':False},'name':'Fieldline S84','model_identifier':'fieldline_s84','visible_box':[0,0,0],'variable_placeholders':'','resolution':{'width':W,'height':W},'elements':elements,'outliner':[{'name':g['name'],'uuid':g['uuid'],'origin':[v*16 for v in g['pivot']],'rotation':[0,0,0],'export':True,'visibility':True,'children':[ob['uuid'] for ob in objects if ob['group']==g['name']]} for g in groups.values()],'textures':[{'path':'textures/fieldline_s84.png','name':'fieldline_s84.png','folder':'','namespace':'','id':'0','uuid':texid,'width':W,'height':W,'uv_width':W,'uv_height':W,'particle':False,'mode':'bitmap','source':'data:image/png;base64,'+base64.b64encode((O/'textures/fieldline_s84.png').read_bytes()).decode()}]}
(O/'fieldline_s84.bbmodel').write_text(json.dumps(bb,separators=(',',':')))
mount={'wheel_centres':{k:v['pivot'] for k,v in groups.items() if k.startswith('wheel_')},'door_hinges':{k:v['pivot'] for k,v in groups.items() if k.startswith('door_')},'hood_hinge':groups['hood']['pivot'],'seat_centres':[[.48,.43,.95],[-.48,.43,.95],[.43,.48,-.36],[-.43,.48,-.36]],'engine_slot':[0,.48,2.58],'wheel_radius':.43,'coordinate_system':MODEL['coordinate_system'],'status':'Geometric mount points, not a complete running vehicle JSON'}
(O/'iv_mount_points.json').write_text(json.dumps(mount,indent=2))
verts=np.array([v for ob in objects for v in ob['vertices']]);tri=sum(len(f)-2 for o in objects for f in o['faces']);faces=sum(len(o['faces']) for o in objects)
report={'objects':len(objects),'assembly_groups':len(groups),'vertices':len(verts),'polygon_faces':faces,'triangles':tri,'bounds_min':verts.min(0).tolist(),'bounds_max':verts.max(0).tolist(),'dimensions':np.ptp(verts,axis=0).tolist(),'png_size':[W,W],'mesh_finite':bool(np.isfinite(verts).all()),'uv_in_range':all(0<=x<=1 for ob in objects for uv in ob['uv'] for t in uv for x in t),'third_party_asset_bytes_copied':0,'game_tested':False,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.iterdir() if p.is_file()}}
assert report['mesh_finite'] and report['uv_in_range'];assert tri<9000
(O/'build_receipt.json').write_text(json.dumps(report,indent=2));print('ORIGINAL_S84_BUILT',json.dumps(report))

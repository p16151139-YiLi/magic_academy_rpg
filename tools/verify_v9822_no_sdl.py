"""No-SDL audit of actual project geometry, artwork alpha, and real PlayerController update.
A lightweight compatibility stub replaces pygame Rect/Vector2 only; no gameplay
rendering is fabricated. Outputs a JSON evidence report.
"""
import sys,types,math,json,collections
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
class Rect:
 def __init__(self,*args):
  if len(args)==1: args=args[0]
  self.x,self.y,self.width,self.height=map(int,args)
 def copy(self):return Rect(self.x,self.y,self.width,self.height)
 @property
 def left(self):return self.x
 @property
 def right(self):return self.x+self.width
 @property
 def top(self):return self.y
 @property
 def bottom(self):return self.y+self.height
 @property
 def center(self):return (self.x+self.width//2,self.y+self.height//2)
 @center.setter
 def center(self,p):self.x=int(round(p[0]-self.width/2));self.y=int(round(p[1]-self.height/2))
 @property
 def centerx(self):return self.center[0]
 @centerx.setter
 def centerx(self,val):self.x=int(round(val-self.width/2))
 @property
 def centery(self):return self.center[1]
 @centery.setter
 def centery(self,val):self.y=int(round(val-self.height/2))
 def colliderect(self,r):return self.left<r.right and r.left<self.right and self.top<r.bottom and r.top<self.bottom
 def __repr__(self):return f'Rect({self.x},{self.y},{self.width},{self.height})'
class Vec:
 def __init__(self,x=0,y=None):
  if y is None:
   if hasattr(x,'x'):x,y=x.x,x.y
   else:x,y=x
  self.x,self.y=float(x),float(y)
 def __add__(self,other):return Vec(self.x+other.x,self.y+other.y)
 def __sub__(self,other):return Vec(self.x-other.x,self.y-other.y)
 def __mul__(self,k):return Vec(self.x*k,self.y*k)
 def __repr__(self):return f'V({self.x},{self.y})'
 def length_squared(self):return self.x*self.x+self.y*self.y
 def normalize_ip(self):
  d=math.sqrt(self.length_squared());self.x/=d;self.y/=d
 def update(self,x,y):self.x,self.y=x,y
 def copy(self):return Vec(self)
pg=types.ModuleType('pygame');pg.Vector2=Vec;pg.Rect=Rect
pg.K_d,pg.K_RIGHT,pg.K_a,pg.K_LEFT,pg.K_s,pg.K_DOWN,pg.K_w,pg.K_UP=range(8)
sys.modules['pygame']=pg
from systems.collision_grid import (all_world_rects,collision_cells,point_free,
                                    reachable_cells,path_to_radius,load_grid)
from systems.player_controller import PlayerController
from systems.object_occlusion_contract import player_behind_upper_art,furniture_fade_cutoff
from systems.chair_geometry import chair_walking_obstacles
report={'version':'V9.8.22','type':'no-SDL artwork and exact movement audit (NOT gameplay SDL capture)',
        'movement_box':[24,18],'cell_size_for_QA':8,'maps':{},'pixel_geometry_warnings':[], 'failures':[],
        'table_center_protection':[],'recorded_routes':[]}
paths=sorted((ROOT/'data/maps').glob('*.json'))
colors={}
for p in paths:
 m=json.loads(p.read_text('utf8'));id=m['id'];cell=8
 g=collision_cells(m,cell)
 saved=load_grid(m,ROOT/'data/collision_grids'/f'{id}.json')
 if g!=saved:report['failures'].append(f'{id}: saved 8px grid mismatch')
 reachable=reachable_cells(g,*m['spawn_points']['default'],cell)
 free=sum(sum(row) for row in g)
 entry={'free_cells':free,'reachable_cells':len(reachable),'connected_percent':round(len(reachable)/max(free,1)*100,3),
        'npcs':len(m['npcs']),'chairs':len(m.get('chairs',[])),'active_furniture':0,'checked_alpha_segments':0,
        'routes_verified':0,'targets_verified':0,'targets_failed':[]}
 raw_obstacles=all_world_rects(m)
 obstacles=[Rect(*v) for v in raw_obstacles]
 active=[f for f in m['furniture'] if not m.get('background_baked_furniture') or f.get('render_over_baked_background')]
 entry['active_furniture']=len(active)
 for f in active:
  if not f.get('collision_rects'):continue
  image=Image.open(ROOT/f['image']).convert('RGBA').resize((f['width'],f['height']),Image.Resampling.BILINEAR)
  alpha=image.getchannel('A')
  for ix,(x,y,w,h) in enumerate(f['collision_rects']):
   segment=alpha.crop((x,y,x+w,y+h)); cov=sum(v>=65 for v in segment.getdata())/(w*h)
   entry['checked_alpha_segments']+=1
   if cov<.78:report['pixel_geometry_warnings'].append({'map':id,'object':f['id'],'part':ix,'opacity_coverage_pct':round(cov*100,1)})
 # Chairs must be consistent within a map, but only compare if same style.
 by_style=collections.defaultdict(set)
 for c in m.get('chairs',[]):
  by_style[c.get('image')].add((c['width'],c['height']))
 if any(len(sizes)!=1 for sizes in by_style.values()):report['failures'].append(f'{id}: same chair style inconsistent')
 # NPC chairs have physical edges, and NPC head is not part of walking obstacles.
 for c in m.get('chairs',[]):
  if c.get('occupied_by'):
   actual=chair_walking_obstacles(c)
   if c['occupied_by'] and len(c.get('occupied_side_foot_blocks',[]))==2:
    for block in c['occupied_side_foot_blocks']:
     if block not in actual:report['failures'].append(f'{id}: occupied side blocker lost')
 # Need movement-rectangle dynamics, not just grid connectivity.
 source=m['spawn_points']['default']
 # For each target, find a reachable 8px path within its interaction radius.
 targets=[]
 for npc in m['npcs']:
  npos=npc['position']
  if npc.get('pose')=='sit':npos=next((c['seat_anchor'] for c in m.get('chairs',[]) if c.get('occupied_by')==npc['id']),npos)
  targets.append(('NPC:'+npc['id'],npos,int(npc.get('interaction_radius',95))-10))
 for e in m['exits']:
  if e.get('rect'):
   x,y,w,h=e['rect'];targets.append(('EXIT:'+e['id'],(x+w/2,y+h/2),min(110,int(e.get('interaction_padding',76))+18)))
 # BFS from seed to cells and store predecessor to permit original controller walking.
 sx=max(0,min(len(g[0])-1,int(source[0]//cell)));sy=max(0,min(len(g)-1,int(source[1]//cell)))
 if not g[sy][sx]:
  sy,sx=min(((j,i) for j,row in enumerate(g) for i,v in enumerate(row) if v),key=lambda q:(q[1]*8+4-source[0])**2+(q[0]*8+4-source[1])**2)
 start=(sx,sy);pred={start:None};dq=collections.deque([start])
 while dq:
  cx,cy=dq.popleft()
  for pos in ((cx+1,cy),(cx-1,cy),(cx,cy+1),(cx,cy-1)):
   xx,yy=pos
   if 0<=yy<len(g) and 0<=xx<len(g[0]) and g[yy][xx] and pos not in pred:
    pred[pos]=(cx,cy);dq.append(pos)
 for label,(tx,ty),radius in targets:
  candidates=[(i,j) for i,j in pred if (i*8+4-tx)**2+(j*8+4-ty)**2<=radius**2]
  if not candidates:
   entry['targets_failed'].append(label);continue
  goal=min(candidates,key=lambda q: ((q[0]*8+4-tx)**2+(q[1]*8+4-ty)**2, len(candidates)))
  route=[];cur=goal
  while cur is not None:route.append(cur);cur=pred[cur]
  route.reverse()
  # PlayerController exact update code, with a pygame-compatible minimal shim.
  c=PlayerController(*((route[0][0]*8+4,route[0][1]*8+4)))
  for a,b in zip(route,route[1:]):
   dx,dy=b[0]-a[0],b[1]-a[1]
   keys=collections.defaultdict(int)
   if dx==1:keys[pg.K_d]=1
   if dx==-1:keys[pg.K_a]=1
   if dy==1:keys[pg.K_s]=1
   if dy==-1:keys[pg.K_w]=1
   c.update(8.0/260.0,obstacles=obstacles,keys=keys)
   if (c.rect.center!=(b[0]*8+4,b[1]*8+4) or any(c.rect.colliderect(o) for o in obstacles)):
    report['failures'].append(f'{id} real-controller route blocked on {label} at {a}->{b}, got {c.rect.center}')
    break
  else:
   entry['routes_verified']+=1
   report['recorded_routes'].append({'map':id,'target':label,'steps':len(route)-1,'arrival':list(c.rect.center)})
  entry['targets_verified']+=1
 report['maps'][id]=entry
# Confirm every walkable desk center has actual physical footprint (cannot walk through wooden body).
for mapid,ids in {
 'academy_library':['lib13_reading_left','lib13_table_upper_L','lib13_table_upper_R','lib13_librarian_counter'],
 'academy_classroom':['classroom_teacher_desk'],
 'item_shop':['item_shop_counter']}.items():
 m=json.loads((ROOT/'data/maps'/f'{mapid}.json').read_text('utf8'))
 for f in m['furniture']:
  if f['id'] not in ids:continue
  x=f['x']+f['width']//2;y=f['y']+f['height']//2
  hit=not point_free(x,y,all_world_rects(m),half_width=12,half_height=9)
  report['table_center_protection'].append({'map':mapid,'id':f['id'],'center':[x,y],'solid_at_center':hit})
  if not hit:report['failures'].append(f'{mapid}:{f["id"]} open central body (can pass through)')
# Fade policy: tall imagery can fade; tabletop should NEVER.
lib=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
assert all(not f.get('fade_when_overlapping') for f in lib['furniture'] if 'table' in f['id'] or 'reading' in f['id'])
assert all(f.get('fade_when_overlapping') for f in lib['furniture'] if 'stack_' in f['id'] or 'globe_' in f['id'])
report['passed']=not report['failures']
out=ROOT/'docs/visual_qa_v9822/verification.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
print('RESULT', 'PASS' if report['passed'] else 'FAIL','pixel warnings',len(report['pixel_geometry_warnings']))
for mid,e in report['maps'].items():print(mid,'connected',e['connected_percent'],'targets',e['targets_verified'],'routes',e['routes_verified'],'fail',e['targets_failed'])
for v in report['table_center_protection']:print('table',v)
print('failures:',len(report['failures']),report['failures'][:25])
if report['failures']:sys.exit(1)

"""No-SDL QA of the real V9.8.33 wall/column/border/portal integration.
Does NOT claim a real Pygame gameplay run.
"""
from pathlib import Path
import json,sys,math,types
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.map_manager import MapManager
from systems.collision_grid import all_world_rects, load_grid, reachable_cells, path_to_radius, point_free

manager=MapManager(ROOT)
expected={'academy_entrance':7,'item_shop':1,'weapon_shop':2}
reports=[]
for p in sorted((ROOT/'data/maps').glob('*.json')):
 m=manager.load_map(p.stem)
 new=m['architecture_boundary_audit']['new_wall_colliders']
 assert len(new)==expected.get(p.stem,0),(p.stem,len(new))
 assert m['architecture_boundary_audit']['version']=='V9833_ARCHITECTURE_WALL_EXIT_BOUNDARY'
 loaded=manager.get_collisions()
 for entry in new:assert entry['rect'] in loaded,('not used by engine',p.stem,entry)
 colliders=all_world_rects(m)
 grid=load_grid(m,ROOT/'data/collision_grids'/p.name)
 assert grid==manager.get_collision_grid(),p.stem
 for sid,spawn in m['spawn_points'].items():
  assert (12 <= spawn[0] <= m['width']-12 and 9 <= spawn[1] <= m['height']-9), (p.stem,sid,'out of bounds')
  assert point_free(*spawn,colliders),(p.stem,sid,'blocked')
 default=m['spawn_points']['default']
 reached=reachable_cells(grid,*default,8)
 assert reached,('spawn disconnected',p.stem)
 for e in m['exits']:
  x,y,w,h=e['rect'];ex=(x+w/2,y+h/2)
  # Exit interaction checks use an inflatable foot box: must remain reachable from walkable floor.
  approach=e.get('approach_rect')
  if approach:
   a,b,c,d=approach; ex=(a+c/2,b+d/2)
  # Match player_world_bridge.is_player_near_exit: 24x18 foot rectangle,
  # `inflate(padding,padding)` of the exit artwork, or explicit approach area.
  def touching(a,b):
   return (a[0] < b[0]+b[2] and a[0]+a[2] > b[0] and
           a[1] < b[1]+b[3] and a[1]+a[3] > b[1])
  if approach and e.get('id')=='to_hall':
   tx,ty,tw,th=approach
  else:
   padding=max(0,min(int(e.get('interaction_padding',76)),140))
   tx,ty,tw,th=x-padding//2,y-padding//2,w+padding,h+padding
  # A static reachability grid cannot verify pressing E, but it does prove
  # an accessible foot position inside the exact interaction region.
  assert any(touching((i*8+4-12,j*8+4-9,24,18),(tx,ty,tw,th))
             for i,j in reached),(p.stem,e['id'],'door interaction region inaccessible')
 for n in m['npcs']:
  if 'position' in n:
   radius=max(65,int(n.get('interaction_radius',100)))
   assert path_to_radius(reached,n['position'],radius,8),(p.stem,n['id'],'NPC not approachable')
 reports.append((p.stem,len(loaded),len(new),len(reached),len(m['exits']),len(m['npcs'])))

# New obstacle positions grounded in permanent solid wall / pillar pixels.
for name,blocked in {
 'academy_entrance':[(836,155),(380,234),(600,234),(1070,234),(1296,234)],
 'item_shop':[(836,190),(500,210),(1400,190)],
 'weapon_shop':[(400,90),(1400,79)],
}.items():
 m=manager.load_map(name);boxes=all_world_rects(m)
 for xy in blocked: assert not point_free(*xy,boxes),(name,xy,'wall can be passed')

# Pure-Python stand-in for pygame's geometry API; tests the REAL updated controller
# motion code in this project, without pretending a pygame/SDL run succeeded.
class Vec:
 def __init__(self,x=0,y=0):
  self.x=float(x);self.y=float(y)
 def length_squared(self):return self.x*self.x+self.y*self.y
 def normalize_ip(self):
  n=math.sqrt(self.length_squared())
  if n:self.x/=n;self.y/=n
 def __mul__(self,s):return Vec(self.x*s,self.y*s)
 def __sub__(self,o):return Vec(self.x-o.x,self.y-o.y)
 def copy(self):return Vec(self.x,self.y)
 def update(self,x,y):self.x=float(x);self.y=float(y)
class Rect:
 def __init__(self,*args):
  if len(args)==1:args=args[0]
  self.x,self.y,self.width,self.height=map(int,args)
 def copy(self):return Rect(self.x,self.y,self.width,self.height)
 @property
 def left(self):return self.x
 @left.setter
 def left(self,n):self.x=int(n)
 @property
 def top(self):return self.y
 @top.setter
 def top(self,n):self.y=int(n)
 @property
 def right(self):return self.x+self.width
 @property
 def bottom(self):return self.y+self.height
 @property
 def center(self):return (self.centerx,self.centery)
 @center.setter
 def center(self,v):self.centerx,self.centery=v
 @property
 def centerx(self):return self.x+self.width//2
 @centerx.setter
 def centerx(self,n):self.x=int(n)-self.width//2
 @property
 def centery(self):return self.y+self.height//2
 @centery.setter
 def centery(self,n):self.y=int(n)-self.height//2

fake=types.ModuleType('pygame');fake.Vector2=Vec;fake.Rect=Rect
fake.K_d=1;fake.K_RIGHT=2;fake.K_a=3;fake.K_LEFT=4
fake.K_s=5;fake.K_DOWN=6;fake.K_w=7;fake.K_UP=8
fake.key=types.SimpleNamespace(get_pressed=lambda: {})
sys.modules['pygame']=fake
from systems.player_controller import PlayerController
bounds=Rect(0,0,1672,941)
for start,key,axis,wanted in [((18,480),fake.K_a,'x',12),((1654,480),fake.K_d,'x',1660),((836,15),fake.K_w,'y',9),((836,925),fake.K_s,'y',932)]:
 c=PlayerController(*start)
 keys=__import__("collections").defaultdict(bool,{key:True})
 for _ in range(12):c.update(0.1,[],keys,bounds=bounds)
 assert c.rect.left>=0 and c.rect.top>=0 and c.rect.right<=1672 and c.rect.bottom<=941
 actual=c.rect.centerx if axis=='x' else c.rect.centery
 assert actual==wanted,(start,actual,wanted)
 assert c.state=='idle',('walk animation at sealed border',start,c.state)
# solid north wall: cannot cross it, regardless of a relatively large frame delta
c=PlayerController(836,280)
for _ in range(10):c.update(.1,[Rect(700,130,272,130)],__import__("collections").defaultdict(bool,{fake.K_w:True}),bounds=bounds)
assert c.rect.top>=260

print('PASS all 7 map world collision grids and spawn points')
for row in reports:print('MAP',*row)
print('PASS all exits and NPC accessible with 24x18 feet footprint')
print('PASS entrance 4 pillars + sealed north doorway; shop north masonry solid')
print('PASS 4 world boundaries clamp during axis movement; player idle against border')
print('NOT A PYGAME SDL RUNTIME TEST')

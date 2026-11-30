"""Offline guard movement/obstacle routing regression with lightweight pygame shim."""
import sys,types,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
pygame=types.ModuleType('pygame')
class Rect:
 def __init__(self,x,y,w,h):self.x=x;self.y=y;self.w=w;self.h=h
 def contains(self,r):return self.x<=r.x and self.y<=r.y and self.x+self.w>=r.x+r.w and self.y+self.h>=r.y+r.h
 def colliderect(self,r):return self.x<r.x+r.w and self.x+self.w>r.x and self.y<r.y+r.h and self.y+self.h>r.y
class Vector2:
 def __init__(self,x,y=None):
  if y is not None:self.x,self.y=float(x),float(y)
  elif isinstance(x,Vector2):self.x,self.y=x.x,x.y
  else:self.x,self.y=float(x[0]),float(x[1])
 def __iter__(self):return iter((self.x,self.y))
 def __getitem__(self,i):return (self.x,self.y)[i]
 def __add__(self,o):return Vector2(self.x+o.x,self.y+o.y)
 def __sub__(self,o):return Vector2(self.x-o.x,self.y-o.y)
 def __mul__(self,k):return Vector2(self.x*k,self.y*k)
 def __rmul__(self,k):return self.__mul__(k)
 def length_squared(self):return self.x**2+self.y**2
 def distance_squared_to(self,o):return (self.x-o.x)**2+(self.y-o.y)**2
 def distance_to(self,o):return math.sqrt(self.distance_squared_to(o))
 def length(self):return math.hypot(self.x,self.y)
 def normalize(self):return self*(1.0/max(self.length(),1e-9))
 def update(self,o):self.x,self.y=o.x,o.y
pygame.Rect=Rect;pygame.Vector2=Vector2;sys.modules['pygame']=pygame
from systems.npc_ai.ai_controller import Agent,available
m=json.loads((ROOT/'data/maps/academy_entrance.json').read_text(encoding='utf8'))
npc=m['npcs'][0];agent=Agent(npc,m['id'],npc['position'])
obstacles=[Rect(*r) for r in m['collision_rects']];bounds=Rect(0,0,m['width'],m['height'])
start=Vector2(npc['position']);maximum=0.;steps=0
for t in range(1200):
 agent.update(1/60,obstacles,bounds,Vector2(835,700),[agent])
 maximum=max(maximum,agent.pos.distance_to(start))
 if agent.moving:steps+=1
 assert available(agent.pos.x,agent.pos.y,obstacles,bounds),'guard entered obstruction'
assert maximum>35 and steps>60,(maximum,steps)
print('PASS: guard moved',round(maximum,1),'pixels from start, active ticks',steps,'without colliding')

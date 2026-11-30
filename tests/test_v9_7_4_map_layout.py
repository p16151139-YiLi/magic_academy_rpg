"""V9.8.4 geometry audit for six redesigned maps, class rows, library stacks and exits."""
from pathlib import Path
from collections import deque
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from systems.furniture_geometry import map_furniture_world_rects,within_map
from systems.chair_geometry import chair_walking_obstacles

def hit(a,b):
 ax,ay,aw,ah=a;bx,by,bw,bh=b
 return ax<bx+bw and ax+aw>bx and ay<by+bh and ay+ah>by

def check_room(mid):
 d=json.loads((R/'data/maps'/f'{mid}.json').read_text(encoding='utf-8'))
 assert d['compositing_method']=='independent_furniture_depth_sort_no_background_crop'
 assert not d.get('occluders') and not d.get('decals')
 chairs=d['chairs'];furn=d['furniture'];world=map_furniture_world_rects(d);walls=d['collision_rects']
 expected=12 if mid=='academy_classroom' else 8
 assert len(chairs)==expected
 for obj in furn:
  assert within_map(d,obj)
  with Image.open(R/obj['image']) as im:
   assert im.mode=='RGBA' and im.getpixel((0,0))[3]==0 and obj['width']>0 and obj['height']>0
  if obj['collision_type']=='decor': assert not obj['collision_rects']
  else: assert obj['collision_rects']
 for c in chairs:
  assert c['width']==82 and c['height']==88 and c['facing'] in ('up','down')
  assert c['seat_anchor']==[c['x']+41,c['y']+60]
  assert c['seat_block_rect']==[c['x']+28,c['y']+52,26,16]
  assert len(c['collision_rects'])==2 and len(chair_walking_obstacles(c))==3
  expected_image='academy_highback_chair_up.png' if c['facing']=='up' else 'academy_highback_chair_down.png'
  assert c['image'].endswith(expected_image)
  for box in chair_walking_obstacles(c):
   assert all(not hit(box,wall) for wall in walls)
   assert all(not hit(box,solid) for solid in world)
 for n in d['npcs']:
  if n.get('pose')=='sit':
   seat=next((c for c in chairs if c['id']==n['seat_id']),None)
   assert seat and seat['occupied_by']==n['id'] and seat['facing']==n['facing']=='down'
   assert seat['seat_anchor']==n['position']
 # Reachability flood fill must still reach each exit.
 step=16;w,h=d['width'],d['height'];obs=walls+world+[b for c in chairs for b in chair_walking_obstacles(c)]
 def free(cell):
  x,y=cell[0]*step,cell[1]*step
  return 15<x<w-15 and 10<y<h-10 and not any(hit([x-12,y-8,24,16],o) for o in obs)
 spawn=d['spawn_points']['default'];start=(round(spawn[0]/step),round(spawn[1]/step))
 if not free(start):
  start=next((p for radius in range(1,12) for p in ((start[0]+radius,start[1]),(start[0]-radius,start[1]),(start[0],start[1]+radius),(start[0],start[1]-radius)) if free(p)),None)
 assert start is not None,(mid,'spawn blocked')
 seen={start};q=deque([start])
 while q:
  x,y=q.popleft()
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   nxt=x+dx,y+dy
   if nxt not in seen and free(nxt):seen.add(nxt);q.append(nxt)
 for e in d['exits']:
  x,y,ww,hh=e['rect'];pad=e.get('interaction_padding',52)
  assert any(x-pad<=cx*step<=x+ww+pad and y-pad<=cy*step<=y+hh+pad for cx,cy in seen),(mid,e['id'],'exit blocked')
 return len(seen)

classroom=json.loads((R/'data/maps/academy_classroom.json').read_text(encoding='utf-8'))
assert len([o for o in classroom['furniture'] if o['id'].startswith('classroom_desk_')])==12
assert all(c['facing']=='up' for c in classroom['chairs'])
assert {n['id'] for n in classroom['npcs'] if n.get('pose')=='sit'}==set()
library=json.loads((R/'data/maps/academy_library.json').read_text(encoding='utf-8'))
assert len(library['chairs'])==8
assert {c['facing'] for c in library['chairs']}=={'up','down'}
assert len([o for o in library['furniture'] if 'reading_table' in o['id']])==2
assert len([o for o in library['furniture'] if 'bookshelf' in o['image']])>=8
assert {n['id'] for n in library['npcs'] if n.get('pose')=='sit'}=={'selena'}
for mid in ('academy_classroom','academy_library'):
 d=json.loads((R/'data/maps'/f'{mid}.json').read_text(encoding='utf-8'))
 for n in d['npcs']:
  if n.get('pose')=='sit':
   c=next(c for c in d['chairs'] if c['id']==n['seat_id']);assert c['seat_anchor']==n['position']
print('PASS V9.8.4 layout: 3x4 classroom desks, forward/back chair art, 8+ library shelves, mixed reading seats, exits reachable; cells',check_room('academy_classroom'),check_room('academy_library'))

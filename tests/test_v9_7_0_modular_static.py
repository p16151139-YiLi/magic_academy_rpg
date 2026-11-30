"""V9.8.4 mandatory audit: 7 maps, independent furniture/decor, collision and exits."""
import json,sys
from pathlib import Path
from collections import deque
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import furniture_world_rects,map_furniture_world_rects,within_map
from systems.chair_geometry import chair_walking_obstacles,chair_solid_rects
maps={p.stem:json.loads(p.read_text('utf8')) for p in (ROOT/'data/maps').glob('*.json')}
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert len(maps)==7 and sum(len(d['npcs']) for d in maps.values())==16

def hit(a,b):
 ax,ay,aw,ah=a;bx,by,bw,bh=b
 return ax<bx+bw and ax+aw>bx and ay<by+bh and ay+ah>by

def visit(d):
 obs=d['collision_rects']+map_furniture_world_rects(d)+[b for c in d.get('chairs',[]) for b in chair_walking_obstacles(c)]
 step=16;w,h=d['width'],d['height']
 def ok(p):
  x,y=p[0]*step,p[1]*step
  return 15<x<w-15 and 10<y<h-10 and not any(hit([x-12,y-8,24,16],b) for b in obs)
 sp=d['spawn_points']['default'];base=(round(sp[0]/step),round(sp[1]/step))
 if not ok(base):
  base=next((p for radius in range(1,10) for p in ((base[0]+radius,base[1]),(base[0]-radius,base[1]),(base[0],base[1]+radius),(base[0],base[1]-radius)) if ok(p)),None)
 assert base is not None,(d['id'],'spawn trapped')
 seen={base};q=deque([base])
 while q:
  x,y=q.popleft()
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   p=x+dx,y+dy
   if p not in seen and ok(p):seen.add(p);q.append(p)
 for e in d['exits']:
  x,y,ww,hh=e['rect'];pad=e.get('interaction_padding',52)
  assert any(x-pad<=cx*step<=x+ww+pad and y-pad<=cy*step<=y+hh+pad for cx,cy in seen),(d['id'],e['id'],'exit blocked')
 return len(seen)
for name,d in maps.items():
 with Image.open(ROOT/d['background']) as image: assert image.size==(d['width'],d['height']),name
 for n in d['npcs']:
  entry=SPRITES[n['sprite']]
  if entry['mode']=='four_direction_atlas': assert (ROOT/entry['atlas']).is_file()
  else: assert n.get('pose')=='sit' and entry['mode']=='seated_only'
 walls=d['collision_rects'];furniture=map_furniture_world_rects(d)
 for obj in d.get('furniture',[]):
  assert within_map(d,obj)
  with Image.open(ROOT/obj['image']) as image:
   assert image.mode=='RGBA' and image.getpixel((0,0))[3]==0 and obj['width']>0 and obj['height']>0
  if obj['collision_type']=='decor': assert not obj['collision_rects'] and not obj['solid']
  else:
   assert obj['collision_rects'] and obj['solid']
   assert max(c[2] for c in obj['collision_rects'])<=83,(name,obj['id'],'oversized collider')
   assert all(not hit(box,wall) for box in furniture_world_rects(obj) for wall in walls)
 for chair in d.get('chairs',[]):
  assert len(chair_solid_rects(chair))==2 and len(chair_walking_obstacles(chair))==3
  assert all(not hit(box,solid) for box in chair_walking_obstacles(chair) for solid in walls+furniture)
 for n in d['npcs']:
  if n.get('pose')=='sit':
   seats=[c for c in d['chairs'] if c['id']==n['seat_id'] and c['occupied_by']==n['id']]
   assert len(seats)==1 and seats[0]['seat_anchor']==n['position']
   assert (ROOT/'assets/characters/npcs'/f"{n['sprite']}_sitting_{n['facing']}_v969.png").is_file()
  else:
   assert not any(hit([n['position'][0]-10,n['position'][1]-8,20,13],box) for box in walls+furniture),(name,n['id'])
 print('PASS map:',name,'furniture',len(d.get('furniture',[])),'chairs',len(d.get('chairs',[])),'reachable cells',visit(d))
# V9.8.4: the item shop gets a central product display instead of an isolated plant.
shop=maps['item_shop']
center=[x for x in shop['furniture'] if x['id']=='item_shop_center_display']
assert len(center)==1 and center[0]['image']=='assets/maps/furniture/shop_herb_display.png'
assert center[0]['x']==736 and center[0]['y']==525
assert len([x for x in maps['academy_classroom']['furniture'] if x['id'].startswith('classroom_desk_')])==12
assert len(maps['academy_classroom']['chairs'])==12
assert {c['image'] for c in maps['academy_classroom']['chairs']}=={'assets/maps/furniture/academy_highback_chair_up.png'}
assert {c['image'] for c in maps['academy_library']['chairs']}=={'assets/maps/furniture/academy_highback_chair_up.png','assets/maps/furniture/academy_highback_chair_down.png'}
print('PASS V9.8.4 all maps, transparent modular objects, 12 classroom desks/back-view chairs, mixed library chair views, central shop display, collision geometry and exits')

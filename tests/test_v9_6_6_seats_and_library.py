"""V9.8.4: classroom backs face player; library uses separate front/back chair art."""
import json,ast
from pathlib import Path
from PIL import Image
import sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.furniture_geometry import map_furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
rooms={mid:json.loads((R/f'data/maps/{mid}.json').read_text('utf8')) for mid in ('academy_library','academy_classroom')}
assert all(not m.get('occluders') and not m.get('decals') for m in rooms.values())
assert all(set(m['layers'])=={'ground'} for m in rooms.values())
for mid,m in rooms.items():
 with Image.open(R/m['background']) as bg: assert bg.size==(m['width'],m['height'])==(1672,941)
 rects=m['collision_rects']+map_furniture_world_rects(m)
 ids={c['id']:c for c in m['chairs']}
 assert len(ids)==len(m['chairs'])==(12 if mid=='academy_classroom' else 8)
 for c in m['chairs']:
  with Image.open(R/c['image']) as im:
   assert im.mode=='RGBA' and im.getpixel((0,0))[3]==0 and im.size==(82,88)
  x,y,w,h=c['seat_block_rect'];a,b=c['seat_anchor']
  assert x<=a<x+w and y<=b<y+h
  assert len(c['collision_rects'])==2
  for part in c['collision_rects']+[c['seat_block_rect']]:
   for X,Y,W,H in rects:
    assert part[0]+part[2]<=X or part[0]>=X+W or part[1]+part[3]<=Y or part[1]>=Y+H,(mid,c['id'],(X,Y,W,H))
 for n in m['npcs']:
  if n.get('pose')=='sit':
   seat=ids[n['seat_id']]
   assert seat['occupied_by']==n['id'] and n['position']==seat['seat_anchor']
   assert 'seat_sprite_offset_y' not in n and seat['seated_foot_offset_y']==0 and n['facing']==seat['facing']=='down'
   assert (R/f"assets/characters/npcs/{n['sprite']}_sitting_{n['facing']}_v969.png").is_file()
 if mid=='academy_classroom':
  assert all(c['facing']=='up' and c['image'].endswith('academy_highback_chair_up.png') for c in m['chairs'])
  assert len([o for o in m['furniture'] if o['id'].startswith('classroom_desk_')])==12
  assert {n['id'] for n in m['npcs'] if n.get('pose')=='sit'}==set()
 else:
  assert {c['facing'] for c in m['chairs']}=={'up','down'}
  assert len([o for o in m['furniture'] if 'bookshelf' in o['image']])>=8
  assert len([o for o in m['furniture'] if 'reading_table' in o['id']])==2
  assert {n['id'] for n in m['npcs'] if n.get('pose')=='sit'}=={'selena'}
for old in (R/'assets/maps/foreground').glob('academy_library_front_*.png'): raise AssertionError(old)
for old in (R/'assets/maps/foreground').glob('academy_classroom_v965_*.png'): raise AssertionError(old)
for path in (R/'systems/npc_shop_system.py',R/'systems/npc_sprite_library.py'): ast.parse(path.read_text('utf8'))
print('PASS V9.8.4: 12 classroom back-view chairs, 8 mixed-direction library chairs, 8+ shelves, seat bindings and walkable footprints')

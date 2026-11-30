"""V9.8.4 audit: all maps, 16 NPCs, 12 classroom seats and organized library furniture."""
from pathlib import Path
import json,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import map_furniture_world_rects,within_map
from systems.chair_geometry import chair_walking_obstacles
maps={p.stem:json.loads(p.read_text('utf8')) for p in (ROOT/'data/maps').glob('*.json')}
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert len(maps)==7 and sum(len(m['npcs']) for m in maps.values())==16
assert len(set(n['sprite'] for m in maps.values() for n in m['npcs']))==16
for mid in ('academy_classroom','academy_library'):
 m=maps[mid]
 assert m['compositing_method']=='independent_furniture_depth_sort_no_background_crop'
 assert not m['occluders'] and not m['decals']
 assert len(m['chairs'])==(12 if mid=='academy_classroom' else 8)
 assert len(m['furniture'])>=10
 with Image.open(ROOT/m['background']) as bg: assert bg.size==(1672,941)
 for obj in m['furniture']:
  assert within_map(m,obj)
  with Image.open(ROOT/obj['image']) as image:
   assert image.mode=='RGBA' and image.getpixel((0,0))[3]==0
   assert obj['width']>0 and obj['height']>0
  if obj['collision_type']=='decor': assert not obj['collision_rects'] and not obj['solid']
  else: assert obj['collision_rects'] and obj['solid']
 rects=map_furniture_world_rects(m)
 assert len(rects)>50 if mid=='academy_classroom' else len(rects)>=25
 for c in m['chairs']:
  assert len(chair_walking_obstacles(c))==3
  with Image.open(ROOT/c['image']) as image: assert image.mode=='RGBA' and image.getpixel((0,0))[3]==0
 for n in m['npcs']:
  entry=SPRITES[n['sprite']]
  if entry['mode']=='four_direction_atlas': assert (ROOT/entry['atlas']).is_file()
  else: assert n.get('pose')=='sit' and entry['mode']=='seated_only'
  assert n.get('dialogue_profile')
  if n.get('pose')=='sit':
   chosen=[c for c in m['chairs'] if c['id']==n['seat_id'] and c['occupied_by']==n['id']]
   assert len(chosen)==1 and n['position']==chosen[0]['seat_anchor']
   assert (ROOT/'assets/characters/npcs'/f"{n['sprite']}_sitting_{n['facing']}_v969.png").exists()
classroom=maps['academy_classroom']
assert len([o for o in classroom['furniture'] if o['id'].startswith('classroom_desk_')])==12
assert all(c['facing']=='up' and c['image'].endswith('academy_highback_chair_up.png') for c in classroom['chairs'])
assert {n['id'] for n in classroom['npcs'] if n.get('pose')=='sit'}==set()
library=maps['academy_library']
assert len([o for o in library['furniture'] if 'bookshelf' in o['image']])>=8
assert len([o for o in library['furniture'] if 'reading_table' in o['id']])==2
assert {n['id'] for n in library['npcs'] if n.get('pose')=='sit'}=={'selena'}
assert {c['facing'] for c in library['chairs']}=={'up','down'}
print('PASS V9.8.4: 7 maps, 16 NPCs, 12 forward-facing classroom chairs, 8 mixed library chairs, independent transparent props')

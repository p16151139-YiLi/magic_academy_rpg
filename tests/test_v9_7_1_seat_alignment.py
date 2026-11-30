"""V9.8.4 pure-Python audit of all NPC, chair art, seat alignment and modular props."""
from pathlib import Path
import sys,json,ast
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import map_furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
maps={f.stem:json.loads(f.read_text('utf8')) for f in (ROOT/'data/maps').glob('*.json')}
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert len(maps)==7 and sum(len(d['npcs']) for d in maps.values())==16
assert sum(len(d.get('furniture',[])) for d in maps.values())>=60
assert sum(len(d.get('chairs',[])) for d in maps.values())==20
for d in maps.values():
 ids={n['id'] for n in d['npcs']};by_id={c['id']:c for c in d.get('chairs',[])}
 for npc in d['npcs']:
  entry=SPRITES[npc['sprite']]
  if npc.get('pose')=='sit':
   chair=by_id[npc['seat_id']]
   assert chair['occupied_by']==npc['id'] and chair['facing']==npc['facing']
   assert 'seat_sprite_offset_y' not in npc and chair['seated_foot_offset_y']==0
   with Image.open(ROOT/f"assets/characters/npcs/{npc['sprite']}_sitting_{npc['facing']}_v969.png") as art:
    assert art.mode=='RGBA' and art.getpixel((0,0))[3]==0 and art.getchannel('A').getbbox()
  else:
   assert entry['mode']=='four_direction_atlas'
   with Image.open(ROOT/entry['atlas']) as image: assert image.width%4==0 and image.height%4==0
 for chair in by_id.values():
  assert chair['occupied_by'] is None or chair['occupied_by'] in ids
  assert len(chair_walking_obstacles(chair))==3
  with Image.open(ROOT/chair['image']) as img: assert img.mode=='RGBA' and img.getchannel('A').getbbox() and img.getpixel((0,0))[3]==0
 for f in d.get('furniture',[]):
  if f['collision_type']=='decor': assert not f['collision_rects']
  else: assert f['collision_rects'] and max(r[2] for r in f['collision_rects'])<=83
 assert all(len(r)==4 for r in d['collision_rects']+map_furniture_world_rects(d))
classroom=maps['academy_classroom'];library=maps['academy_library']
assert len(classroom['chairs'])==12 and all(c['facing']=='up' for c in classroom['chairs'])
assert len(library['chairs'])==8 and {c['facing'] for c in library['chairs']}=={'up','down'}
assert {n['id'] for n in library['npcs'] if n.get('pose')=='sit'}=={'selena'}
menu=(ROOT/'ui/player_menu.py').read_text('utf8')
assert 'self._info_canvas' in menu and 'logical_x=' in menu and 'logical_y=' in menu
for f in ROOT.rglob('*.py'): ast.parse(f.read_text(encoding='utf8'))
print('PASS V9.8.4: 7 maps, 16 NPCs, 20 chairs, independent front/back chair assets, seat binding and decor/collision semantics')

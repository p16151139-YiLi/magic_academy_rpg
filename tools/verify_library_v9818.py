"""V9.8.18 static audit, independent of pygame; visual acceptance remains pending."""
from pathlib import Path
import json,hashlib,ast
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
SP=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
chairs=M['chairs']; npcs={n['id']:n for n in M['npcs']}
assert len(chairs)==9, 'Expected existing 9 chair placements'
assert {(c['width'],c['height']) for c in chairs}=={(82,88)}, 'All chairs must be 82x88'
for c in chairs:
 im=Image.open(ROOT/c['image'])
 assert im.size==(82,88),c['id']
 assert c['seat_anchor']==[c['x']+41,c['y']+60],c['id']
 assert c.get('collision_rects') and c.get('seat_block_rect'),c['id']
for n in ('nina','selena'):
 actor=npcs[n]
 seat=[c for c in chairs if c.get('id')==actor['seat_id']]
 assert len(seat)==1 and seat[0].get('occupied_by')==n and actor['position']==seat[0]['seat_anchor']
 assert seat[0]['facing']==actor['facing']=='down'
 assert actor['pose']=='sit' and actor['dialogue'] and actor['interaction_radius']>0
 sprite=ROOT/SP[actor['sprite']]['seated_assets']['down']
 assert sprite.is_file(),sprite
 with Image.open(sprite) as img:
  assert img.mode=='RGBA' and img.size[1]==94 and img.getchannel('A').getextrema()==(0,255),sprite
 assert actor['dialogue_profile']
assert next(c for c in chairs if c['occupied_by']=='nina').get('occupied_embedded_art') is True
assert not next(c for c in chairs if c['occupied_by']=='selena').get('occupied_embedded_art',False)
assert sum(1 for c in chairs if c.get('occupied_embedded_art'))==1
assert not any(f['id']=='lib13_left_open_book' for f in M['furniture'])
assert len([f for f in M['furniture'] if f['group']=='tall_bookshelf'])==6
assert len([f for f in M['furniture'] if f['group']=='study_table'])==3
assert M['collision_grid_pending_review'] is True
source=(ROOT/'systems/npc_shop_system.py').read_text('utf8')
assert "if chair.get('occupied_embedded_art') or chair.get('virtual_seat')" in source
assert 'def draw_npcs' in source and 'def interact' in source
assert 'self.sprites.render(screen' in source
for f in M['furniture']:
 assert (ROOT/f['image']).is_file(),f['id']
for n in M['npcs']:
 assert n['dialogue'] and n['interaction_radius']>0,n['id']
# The independent NPC asset is intentionally only visual; collision remains provisional.
for suffix in ('scenes/game_scene.py','systems/npc_shop_system.py','tools/capture_library_v9818_live.py'):
 ast.parse((ROOT/suffix).read_text('utf8'))
print('PASS V9.8.18: chair dimensions 82x88 x9; exactly 1 embedded chair; seated interactive NPCs anchored; no duplicate book; collisions provisional; art paths valid.')

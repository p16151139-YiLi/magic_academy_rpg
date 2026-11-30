"""Verify latest map sprite scale, original asset paths and accurate footprints without Pygame.
These are code/data tests, NOT an SDL gameplay verification.
"""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.collision_grid import load_grid,reachable_cells,path_to_radius
from systems.chair_geometry import chair_walking_obstacles
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert m['background'].startswith('assets/maps/classroom_v9826/')
assert m['background']==m['layers']['ground']
assert Image.open(ROOT/m['background']).size==(1672,941)
assert m.get('background_baked_furniture') is False
assert len(m['furniture'])==6 and {(x['width'],x['height']) for x in m['furniture']}=={(360,144)}
assert len(m['chairs'])==12 and {(x['width'],x['height']) for x in m['chairs']}=={(80,90)}
assert sum(bool(x.get('occupied_by')) for x in m['chairs'])==8
assert sum(not x.get('occupied_by') for x in m['chairs'])==4
assert {(n['id'],n['position'][0],n['position'][1]) for n in m['npcs'] if n['id']=='oscar'}=={('oscar',836,431)}
assert next(n['sprite_scale'] for n in m['npcs'] if n['id']=='oscar')==1.2
assert 'float(scale)' in (ROOT/'systems/npc_sprite_library.py').read_text('utf8')
for ch in m['chairs']:
 assert (ROOT/ch['image']).is_file()
 assert ch['image'].startswith('assets/maps/classroom_v9826/')
 chair_walking_obstacles(ch)
 if ch.get('occupied_by'):
  n=next(n for n in m['npcs'] if n['id']==ch['occupied_by'])
  assert n['seat_id']==ch['id'] and n['position']==ch['seat_anchor'] and n['sprite_scale']==1.05
  assert n['facing']=='up' and n['pose']=='sit'
  png=ROOT/manifest[n['sprite']]['seated_assets']['up'];assert png.is_file() and Image.open(png).mode=='RGBA'
for desk in m['furniture']:
 assert desk['image'].startswith('assets/maps/classroom_v9826/')
 img=Image.open(ROOT/desk['image']).convert('RGBA').resize((desk['width'],desk['height']),Image.Resampling.NEAREST)
 a=np.array(img.getchannel('A'))
 for x,y,w,h in desk['collision_rects']:
  coverage=(a[y:y+h,x:x+w]>32).mean()
  assert coverage>.97,(desk['id'],(x,y,w,h),coverage)
reached=reachable_cells(load_grid(m,ROOT/'data/collision_grids/academy_classroom.json'),*m['spawn_points']['default'],8)
for n in m['npcs']:
 assert path_to_radius(reached,n['position'],int(n['interaction_radius'])-15,8),n['id']
assert path_to_radius(reached,[836,922],100,8)
print('PASS: independent new bg, 6 desks (360x144), 12 chairs (80x90), 8 seated NPCs (~99px), teacher at (836,431), no desk alpha air-wall, 9 NPCs + exit reachable')
print('NOT RUN: Actual pygame/SDL gameplay, NPC dialogue/camera/occlusion verification')

"""Audit library lamp integration and collision QA without pygame."""
from pathlib import Path
import json,sys,math
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from systems.collision_grid import all_world_rects,load_grid,collision_cells,reachable_cells,point_free,path_to_radius,fingerprint
from systems.furniture_geometry import furniture_world_rects
m=json.loads((root/'data/maps/academy_library.json').read_text('utf8'))
g=load_grid(m,root/'data/collision_grids/academy_library.json')
assert g==collision_cells(m,8)
assert point_free(*m['spawn_points']['default'],all_world_rects(m))
reached=reachable_cells(g,*m['spawn_points']['default'],8)
assert len(reached)/sum(map(sum,g))>.99
for n in m['npcs']:
 x,y=n['position'];dist=min(math.hypot(i*8+4-x,j*8+4-y) for i,j in reached)
 assert dist<min(64,n['interaction_radius']/2),(n['id'],dist)
for e in m['exits']:
 x,y,w,h=e['rect'];assert path_to_radius(reached,(x+w/2,y+h/2),e.get('interaction_padding',52),8)
assert len(m['chairs'])==9 and {(c['width'],c['height']) for c in m['chairs']}=={(82,88)}
for f in m['furniture']:
 assert (root/f['image']).is_file(),f['id']
for f in m['furniture']:
 if f['id'] in ('lib13_left_lamp','lib13_upper_L_lamp','lib13_upper_R_lamp'):
  assert f['image'].startswith('assets/maps/library_v9819/independent_new_generated_table_lamp_')
  assert not f['collision_rects']
assert m['collision_grid_pending_review'] is True
print('PASS V9.8.19: new original lamp assets, exact 8px collision grid, connected walkways, NPC access, uniform chairs; live Pygame validation still pending')

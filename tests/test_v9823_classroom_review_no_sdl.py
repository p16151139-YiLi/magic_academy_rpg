"""V9.8.23 classroom preview validation; pygame / SDL is NOT required."""
from pathlib import Path
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.collision_grid import load_grid,all_world_rects,collision_cells,reachable_cells,path_to_radius
from systems.furniture_geometry import furniture_world_rects
m=json.loads((R/'data/maps/academy_classroom.json').read_text(encoding='utf8'))
cs=m['chairs'];ns=m['npcs'];furn=m['furniture']
assert len(cs)==12 and len({(c['width'],c['height']) for c in cs})==1
assert {(c['width'],c['height']) for c in cs}=={(82,88)}
assert len([n for n in ns if n.get('pose')=='sit'])==8
assert len([n for n in ns if n.get('pose')=='stand'])==1
assert len([f for f in furn if f['id'].startswith('classroom_desk_') and not f['id'].endswith('_study_book')])==12
assert all(not f['collision_rects'] for f in furn if f['id'].endswith('_study_book'))
for n in ns:
 if n.get('pose')=='sit':
  seat=[c for c in cs if c.get('occupied_by')==n['id']]
  assert len(seat)==1 and n['position']==seat[0]['seat_anchor']
for f in furn:
 path=R/f['image'];assert path.is_file(),path
 im=Image.open(path).convert('RGBA')
 assert im.size[0]>0 and im.size[1]>0
 furniture_world_rects(f)
for c in cs:assert (R/c['image']).is_file()
assert any(d['id']=='classroom_central_aisle' for d in m['decals'])
assert (R/m['background']).is_file()
verified=load_grid(m,R/'data/collision_grids/academy_classroom.json')
assert verified==collision_cells(m,8)
reach=reachable_cells(verified,*m['spawn_points']['default'],8)
for n in ns:
 assert path_to_radius(reach,n['position'],int(n['interaction_radius'])-10,8),n['id']
assert all((R/'docs/classroom_v9823'/p).exists() for p in [
 'classroom_full_world.png','classroom_actual_spawn_1280x720.png','classroom_exact_collision_overlay_full.png'])
print('PASS V9.8.23: 12 independent same-size chairs, 8 seated/1 standing NPC, project artwork, 8px QA routes, no colliding floor decal')

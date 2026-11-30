from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import load_grid,reachable_cells,path_to_radius
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
assert not any(f['id']=='classroom_teacher_desk' for f in m['furniture'])
assert len([f for f in m['furniture'] if f['id'].startswith('classroom_double_desk_r') and f['id'].endswith(('left','right'))])==6
assert len(m['chairs'])==12 and {(c['width'],c['height']) for c in m['chairs']}=={(82,88)}
reach=reachable_cells(load_grid(m,ROOT/'data/collision_grids/academy_classroom.json'),*m['spawn_points']['default'],8)
for n in m['npcs']:
 assert path_to_radius(reach,n['position'],n.get('interaction_radius',120),8),n['id']
print('PASS V9.8.24 no podium, 6 independent desks, 12 same-size chairs, NPC access')

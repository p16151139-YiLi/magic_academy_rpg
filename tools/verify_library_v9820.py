from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from systems.collision_grid import collision_cells,load_grid,reachable_cells,all_world_rects,point_free
from systems.chair_geometry import chair_walking_obstacles
m=json.loads((root/'data/maps/academy_library.json').read_text('utf8'))
g=load_grid(m,root/'data/collision_grids/academy_library.json');assert g==collision_cells(m,8)
assert len(m['chairs'])==9 and {(c['width'],c['height']) for c in m['chairs']}=={(82,88)}
assert sum(bool(c.get('occupied_side_foot_blocks')) for c in m['chairs'])==2
assert all(len(chair_walking_obstacles(c))==(5 if c.get('occupied_side_foot_blocks') else 3) for c in m['chairs'])
assert point_free(*m['spawn_points']['default'],all_world_rects(m))
print('PASS V9.8.20 static collisions; SDL/Pygame playtest still required')

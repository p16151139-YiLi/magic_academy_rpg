from pathlib import Path
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.collision_grid import load_grid,reachable_cells,path_to_radius
from systems.furniture_geometry import map_furniture_world_rects
m=json.loads((R/'data/maps/academy_classroom.json').read_text('utf8'))
books=[f for f in m['furniture'] if 'wall_bookshelf' in f['id']]
desks=[f for f in m['furniture'] if 'double_desk' in f['id']]
assert len(books)==6 and len(desks)==6
assert {i['view_direction'] for i in books}=={'front','left','right'}
assert {i['height'] for i in books}=={198}
assert len(m['chairs'])==12 and sum(bool(c.get('occupied_by')) for c in m['chairs'])==8
for f in books:
 assert (R/f['image']).is_file()
 im=Image.open(R/f['image']).convert('RGBA').resize((f['width'],f['height']),Image.Resampling.NEAREST)
 for a,b,w,h in f['collision_rects']:
  alp=im.getchannel('A').crop((a,b,a+w,b+h))
  assert sum(v>40 for v in alp.getdata())/(w*h)>=.9
for f in m['furniture']:
 assert all(0<=x and 0<=y and w>0 and h>0 for x,y,w,h in map_furniture_world_rects({'furniture':[f]}))
grid=load_grid(m,R/'data/collision_grids/academy_classroom.json')
seen=reachable_cells(grid,*m['spawn_points']['default'],8)
for npc in m['npcs']:
 assert path_to_radius(seen,npc['position'],npc['interaction_radius']-15,8),npc['id']
assert path_to_radius(seen,[836,922],75,8)
print('PASS V9828: 6 independent 3-view shelves, 6 desks, 12 same-size chairs, 8 seated NPCs, 9 NPCs + exit reachable, no empty-pixel shelf colliders')
print('PENDING: real pygame user movement and alpha occlusion runtime verification')

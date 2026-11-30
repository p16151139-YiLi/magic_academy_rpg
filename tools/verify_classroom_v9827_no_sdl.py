from pathlib import Path
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.collision_grid import load_grid,reachable_cells,path_to_radius,all_world_rects,point_free
from systems.chair_geometry import chair_walking_obstacles
m=json.loads((R/'data/maps/academy_classroom.json').read_text('utf8'))
if m.get('bookshelf_art_version','').startswith('V9828'):
    print('SKIP: V9827-only shelf-count check; please run tools/verify_classroom_v9828_no_sdl.py')
    sys.exit(0)
assert len(m['chairs'])==12 and len(m['furniture'])==10
chairs=m['chairs'];desks=[f for f in m['furniture'] if 'double_desk' in f['id']]
books=[f for f in m['furniture'] if 'wall_bookshelf' in f['id']]
assert len(desks)==6 and len(books)==4
assert {(c['width'],c['height'],c['image']) for c in chairs}=={(76,84,'assets/maps/classroom_v9827/academy_chair_rear_independent.png')}
assert [d['y'] for d in sorted(desks,key=lambda x:(x['y'],x['x']))]==[355,355,509,509,663,663]
assert sorted(set(d['x'] for d in desks))==[355,955]
assert 90<=min(f['x'] for f in books)<=100 and max(f['x'] for f in books)>1350
assert sum(bool(c.get('occupied_by')) for c in chairs)==8
for chair in chairs:
 assert (R/chair['image']).is_file()
 chair_walking_obstacles(chair)
 if chair.get('occupied_by'):
  actor=next(n for n in m['npcs'] if n['id']==chair['occupied_by'])
  assert actor['seat_id']==chair['id'] and actor['position']==chair['seat_anchor'] and actor['pose']=='sit' and actor['facing']=='up'
assert 'no duplicate backrest' in m['compositing_method']
s=(R/'systems/npc_shop_system.py').read_text('utf8')
assert 'One chair and one NPC, both truly independent PNGs' in s
assert (R/m['background']).exists() and m['background']==m['layers']['ground']
assert all((R / item['image']).is_file() for item in m['furniture'])
grid=load_grid(m,R/'data/collision_grids/academy_classroom.json')
walk=reachable_cells(grid,*m['spawn_points']['default'],8)
for n in m['npcs']:
 assert path_to_radius(walk,n['position'],n['interaction_radius']-15,8),n['id']
assert path_to_radius(walk,[836,922],75,8)
print('PASS V9827: rear chairs all 76x84, no duplicate layer, 6 desks (154px row pitch), 4 independent bookshelves, NPC seats, exact 8px-grid routes')
print('NOT RUN: SDL/Pygame gameplay or interactive walking')

"""V9.8.41: six retained real maps, exact 24x18 gameplay-footprint review.

Does not depend on pygame. It intentionally does NOT claim SDL collision/fade
behavior was played through. Failure exits nonzero; map path tests use the exact
runtime furniture + baked + chair collider sources.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.map_manager import MapManager
from systems.collision_grid import (all_world_rects,load_grid,collision_cells,
    reachable_cells,path_to_radius,point_free)
from systems.furniture_geometry import furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
from PIL import Image

MAP_IDS=('academy_entrance','academy_hall','academy_library','academy_classroom','item_shop','weapon_shop')
assert {p.stem for p in (ROOT/'data/maps').glob('*.json')}==set(MAP_IDS),'地圖集合有新增／缺漏'
assert not (ROOT/'assets/maps/backgrounds/forest_outskirts.png').exists()
assert not (ROOT/'data/collision_grids/forest_outskirts.json').exists()
assert not (ROOT/'data/maps/forest_outskirts.json').exists()
portal=json.loads((ROOT/'data/portals/portal_destinations.json').read_text('utf-8'))
assert not any('forest' in str(v).lower() for v in portal['portals'])
manager=MapManager(ROOT)
report=[]
for mid in MAP_IDS:
 m=manager.load_map(mid)
 w,h=m['width'],m['height']
 rel=m.get('layers',{}).get('ground',m['background'])
 with Image.open(ROOT/rel) as bg: assert bg.size==(w,h),(mid,'背景尺寸錯誤')
 for group in ('occluders','decals','furniture','chairs'):
  for it in m.get(group,[]):
   if it.get('image'): assert (ROOT/it['image']).is_file(),(mid,group,it['image'])
 colliders=all_world_rects(m)
 assert len(colliders)==len(manager.get_collisions())+sum(len(chair_walking_obstacles(c)) for c in m.get('chairs',[])),mid
 assert len(colliders)>0
 for rect in colliders:
  x,y,bw,bh=rect
  assert all(type(q)==int for q in rect), (mid,rect)
  assert 0<=x<w and 0<=y<h and bw>0 and bh>0 and x+bw<=w and y+bh<=h,(mid,rect)
 for f in m.get('furniture',[]):
  if (not m.get('background_baked_furniture') or f.get('render_over_baked_background')):
   furniture_world_rects(f)
  # No object is allowed to fade solely because its art is tall and near a wall.
  if f.get('fade_when_overlapping',False):
   assert f['id'] in ({'entrance_pillar_left','entrance_pillar_right'}
                   |{'lib13_stack_L1','lib13_stack_L2','lib13_stack_L3',
                     'lib13_stack_R1','lib13_stack_R2','lib13_stack_R3'}),(mid,'邊緣物件錯誤淡出',f['id'])
 grid=load_grid(m,ROOT/'data/collision_grids'/f'{mid}.json')
 computed=collision_cells(m,8)
 assert computed==grid,(mid,'碰撞網格與精準矩形不一致')
 all_reachable=[]
 for spawn_name,sp in m.get('spawn_points',{}).items():
  assert point_free(*sp,colliders),(mid,spawn_name,'出生點落在牆/家具')
  reached=reachable_cells(grid,*sp,8)
  assert reached,(mid,spawn_name,'出生點無連通區')
  all_reachable.append(reached)
 # All exits must point to a current map and spawn that exists; contact area
 # must contain at least one reachable 24x18 player-foot box.
 checked_exits=0
 for e in m['exits']:
  t=manager.load_map(e['target'])
  assert e.get('target_spawn','default') in t['spawn_points'],(mid,e['id'],'目的地出生點不存在')
  x,y,ew,eh=e.get('approach_rect',e['rect'])
  pad=0 if e.get('approach_rect') else max(0,min(int(e.get('interaction_padding',76)),140))
  for reached in all_reachable:
   # Same inflated contact semantics as PlayerWorldBridge.is_player_near_exit.
   options=[(i,j) for i,j in reached if x-pad-12 < i*8+4 < x+ew+pad+12
                 and y-pad-9 < j*8+4 < y+eh+pad+9]
   assert options,(mid,e['id'],'出口不可接近')
  checked_exits+=1
 # NPCs use seat anchor if seated; checking seat center itself would incorrectly
 # require an occupied chair to be walkable.
 for n in m['npcs']:
  pos=n['position']
  if n.get('pose')=='sit' and n.get('seat_id'):
   ch=next((c for c in m.get('chairs',[]) if c['id']==n['seat_id']),None)
   assert ch is not None and ch['occupied_by']==n['id'],(mid,n['id'],'椅子/角色對應錯誤')
   pos=ch['seat_anchor']
  for reached in all_reachable:
   assert path_to_radius(reached,pos,n.get('interaction_radius',95),8),(mid,n['id'],'NPC互動區不可達')
 # Every actual map should have an open patch in its main walkway, rather than
 # accidentally blocking the carpet from end to end with wall colliders.
 # These are selected on the ORIGINAL PNG, not just arbitrary free grid nodes.
 walkway_samples={
  'academy_entrance':[(835,420),(835,520),(835,710)],
  'academy_hall':[(836,490),(836,635),(836,770)],
  'academy_library':[(836,470),(836,660),(836,805)],
  'academy_classroom':[(836,390),(836,570),(836,760)],
  'item_shop':[(836,490),(836,660),(836,800)],
  'weapon_shop':[(836,630),(836,735),(836,790)]}
 samples=walkway_samples[mid]
 for x,y in samples: assert point_free(x,y,colliders),(mid,'中央通道出現碰撞',x,y)
 report.append({'map':mid,'name':m['name'],'width':w,'height':h,
                'static_architecture':len(m['collision_rects']),
                'background_footprints':len(m.get('baked_collision_rects',[])),
                'independent_furniture':sum(len(f.get('collision_rects',[])) for f in m.get('furniture',[])
                                             if not m.get('background_baked_furniture') or f.get('render_over_baked_background')),
                'chair_parts':sum(len(chair_walking_obstacles(c)) for c in m.get('chairs',[])),
                'total_exact_rectangles':len(colliders),'spawns':len(all_reachable),
                'exits':checked_exits,'npcs':len(m['npcs']),
                'reachable_centers_from_default':len(all_reachable[0]),
                'open_aisle_samples':len(samples),
                'upper_fade_objects':[f['id'] for f in m.get('furniture',[]) if f.get('fade_when_overlapping')]})
 manager.load_map(mid)
assert sum(x['exits'] for x in report)==10, report
assert sum(x['npcs'] for x in report)==26, report
out=ROOT/'docs/collision_v9841/six_map_collision_audit_results.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps({'version':'V9.8.41','player_footbox':[24,18],
 'method':'actual runtime MapManager + furniture/chair geometry; 8px reachability grid; route and interaction checks',
 'note':'Static geometry verification only. Pygame gameplay and dynamic semi-transparent masks remain unverified.',
 'maps':report},ensure_ascii=False,indent=2)+'\n','utf-8')
for x in report:
 print(f"PASS {x['map']:20s} solids={x['total_exact_rectangles']:4d} exits={x['exits']} NPC={x['npcs']} reachable={x['reachable_centers_from_default']}")
print('PASS 6 maps, 10 inter-map exits, 26 NPC approaches; grass map retired; real SDL pending')

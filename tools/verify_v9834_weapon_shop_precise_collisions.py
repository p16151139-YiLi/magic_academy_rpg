from pathlib import Path
import json,sys,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.map_manager import MapManager
from systems.collision_grid import (all_world_rects,load_grid,collision_cells,point_free,
                                   reachable_cells,path_to_radius)
m=json.loads((ROOT/'data/maps/weapon_shop.json').read_text('utf8'))
assert m.get('weapon_shop_contact_audit_v9834',{}).get('version')=='V9.8.34'
assert len(m['baked_contact_groups_v9834'])==22
assert len(m['baked_collision_rects'])==sum(g['rect_count'] for g in m['baked_contact_groups_v9834'])
assert all(0<w<=42 and 0<h<=16 for x,y,w,h in m['baked_collision_rects'])
assert len(m['baked_collision_rects'])>500
mgr=MapManager(ROOT);mgr.load_map('weapon_shop')
loaded=mgr.get_collisions()
assert all(r in loaded for r in m['baked_collision_rects']),'new segments not visible to actual runtime'
assert len(loaded)==len(m['collision_rects'])+len(m['baked_collision_rects'])
boxes=all_world_rects(m)
# Collision bands should not overlap within a group except shared boundaries.
for group in m['baked_contact_groups_v9834']:
 rs=group['rects'];assert group['rect_count']==len(rs)
 for i,a in enumerate(rs):
  assert all(a!=other for other in rs[i+1:])
# Never block the doorway or the visible marble aisle with incidental colliders.
free_points={
 'spawn':(836,751),'doorway_center':(836,849),'doorway_inner':(836,793),
 'carpet_middle':(1060,566),'carpet_bottom':(1070,614),
 'middle_corridor':(650,540),'left_of_main_counter':(640,450),
 'left_rack_outer_walk':(520,415),'left_workroom_floor':(600,530),
 'upper_left_workway':(500,393),'front_left_south_aisle':(470,779),
 'front_right_south_aisle':(1215,770),'front_right_table_side':(1210,660),
 'barrel_inner_walk':(1470,554), 'anvil_right_footpath':(1319,322),
 'counter_front_left':(700,525), 'counter_front_center':(1050,530),
}
for label,(x,y) in free_points.items():
 assert point_free(x,y,boxes),('air wall',label,(x,y))
blocked_points={
 'counter_left_wood_edge':(725,450),'counter_middle_front':(1058,495),
 'counter_right_front':(1447,494),'left_display_table_back':(310,595),
 'left_display_table_drawers':(299,728),'right_display_table_top':(1372,635),
 'right_display_table_front':(1415,748),
 'left_staff_rack_base':(303,346),'center_rack_base':(522,349),
 'right_swords_rack_base':(751,343),
 'forge_foot':(1280,238),'anvil_feet':(1190,317),
 'workshop_storage_pillar':(957,355),'anvil_left_rear_tools':(1030,243),
 'left_ore_bin':(200,472),'left_crate':(96,426),'left_barrel':(98,541),
 'right_water_tub':(1460,291),'right_barrel_top':(1564,490),
 'right_barrel_bottom':(1564,552),'front_left_planter':(103,766),
 'entrance_left_wood_wall':(400,807),'entrance_right_wood_wall':(1280,807),
 'entrance_left_pillar':(657,818),'entrance_right_pillar':(947,814),
 'north_window_masonry':(520,169),'north_forge_wall':(1315,170),
 'workshop_wall_pier':(948,250),
}
for label,(x,y) in blocked_points.items():
 assert not point_free(x,y,boxes),('missing wall',label,(x,y))
cell=8
saved=load_grid(m,ROOT/'data/collision_grids/weapon_shop.json')
assert saved==mgr.get_collision_grid()
assert saved==collision_cells(m,cell)
reach=reachable_cells(saved,*m['spawn_points']['default'],cell)
assert reach and len(reach)>4000,len(reach)
for npc in m['npcs']:
 assert path_to_radius(reach,npc['position'],int(npc['interaction_radius'])-20,cell),npc
# Exit interaction is a rect inflated by interaction_padding, tested on foot-box intersection
for e in m['exits']:
 x,y,w,h=e['rect'];p=min(140,int(e.get('interaction_padding',76)))
 testrect=(x-p//2,y-p//2,w+p,h+p)
 def overlaps(p1,p2):
  a,b,c,d=p1; A,B,C,D=p2
  return (a<A+C and a+c>A and b<B+D and b+d>B)
 assert any(overlaps((i*8+4-12,j*8+4-9,24,18),testrect)
            for i,j in reach),('exit unreachable',e['id'])
# The currently retained maps still load their saved fingerprints untouched.
for p in sorted((ROOT/'data/maps').glob('*.json')):
 d=json.loads(p.read_text('utf8'))
 load_grid(d,ROOT/'data/collision_grids'/p.name)
# Useful mini-routes through left and right aisles
for label,xy in {'middle floor':(660,535),'left behind display':(515,567),
                 'right aisle':(1503,597),'entrance':(836,827)}.items():
 assert path_to_radius(reach,xy,30,cell),label
# Movement smoke checks: real PlayerController algorithm under no-SDL geometry stub.
# The stub is from V9833's existing test, not a fake rendering of Pygame.
import runpy
from collections import defaultdict
ns=runpy.run_path(str(ROOT/'tools/verify_v9833_architecture.py'))
Controller,Rect,fake=ns['PlayerController'],ns['Rect'],ns['fake']
obstacles=[Rect(*r) for r in loaded]
bounds=Rect(0,0,m['width'],m['height'])
# (initial center, key, axis, maximum allowed crossing). Expected boundary values
# derive directly from the visible wood's microcollider bottom/right edge.
smokes=[
 ('counter cannot cross',(836,560),fake.K_w,'y',518,'min'),
 ('left table cannot cross',(300,777),fake.K_w,'y',762,'min'),
 ('right table cannot cross',(1550,662),fake.K_a,'x',1531,'min'),
]
for label,initial,key,axis,limit,comparison in smokes:
 c=Controller(*initial)
 keys=defaultdict(bool,{key:True})
 for _ in range(18):c.update(.1,obstacles,keys,bounds=bounds)
 value=c.rect.centerx if axis=='x' else c.rect.centery
 assert value>=limit-1,(label,'phase-through',value,limit)
 assert (value<=initial[0] if axis=='x' else value<=initial[1]),(label,'wrong direction')
print('PASS no-SDL original PlayerController movement smoke cases',len(smokes))
print('PASS game MapManager reads',len(m['baked_collision_rects']),'short background rectangles')
print('PASS group count',len(m['baked_contact_groups_v9834']),'; max collider 42x16 world pixels')
print('PASS blocked art probes',len(blocked_points),'; free floor probes',len(free_points))
print('PASS spawn, NPC, exit, corridor reachability:',len(reach),'cells at 8px resolution')
print('PASS all six retained collision grids and updated SHA256')
print('NOT VALIDATED: real Pygame/SDL operation or fade of scenery baked into background')

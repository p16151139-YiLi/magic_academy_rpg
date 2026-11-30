"""Executable no-SDL verification of V9.8.39 item's pixel-level obstacle geometry.

Project geometry tests are not a claim that Pygame visual runtime was executed.
"""
from pathlib import Path
import json, sys, runpy
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.map_manager import MapManager
from systems.collision_grid import (all_world_rects, point_free, load_grid,
                                    collision_cells, reachable_cells, path_to_radius)

m=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf8'))
audit=m['item_shop_precise_collision_v9839']
assert audit['version']=='V9.8.39'
assert m['background']=='assets/maps/backgrounds/item_shop_v9836_no_book.png'
assert len(m['baked_contact_groups_v9839'])==26
assert audit['rect_count']==len(m['baked_collision_rects'])
assert sum(g['rect_count'] for g in m['baked_contact_groups_v9839'])==audit['rect_count']
assert all(0<w<=36 and 0<h<=12 for x,y,w,h in m['baked_collision_rects'])
assert len({tuple(v) for v in m['baked_collision_rects']})==len(m['baked_collision_rects'])
assert len(m['npcs'])==2
assert next(n for n in m['npcs'] if n['id']=='erin')['sprite']=='npc_item_shop_witch_counter_v9838'
assert next(n for n in m['npcs'] if n['id']=='berk')['position']==[1460,704]

manager=MapManager(ROOT); manager.load_map('item_shop')
loaded=manager.get_collisions()
assert len(loaded)==len(m['collision_rects'])+len(m['baked_collision_rects']),len(loaded)
for a in m['baked_collision_rects']:assert a in loaded
boxes=all_world_rects(m)

free={
 'spawn':(836,751),'doorway':(836,876),'carpet':(836,600),
 'merchant_front':(836,450),'left_merchant_approach':(592,455),
 'right_merchant_approach':(1129,457),'left_rear_aisle':(427,420),
 'right_rear_aisle':(1226,430),'left_side_aisle':(285,474),
 'right_side_aisle':(1389,453),'left_table_entrance':(494,740),
 'right_table_entrance':(1170,739),'left_table_inner':(679,582),
 'right_table_inner':(977,580),'left_table_outer':(308,475),
 'right_table_outer':(1442,656),'left_south_aisle':(168,698),
 'right_south_aisle':(1512,703),'berk_walkway':(1460,704),
 'counter_left_aisle':(486,402),'counter_right_aisle':(1194,404),
}
blocked={
 'rear_stone_wall':(830,200),'side_left_shelf':(150,442),
 'side_right_shelf':(1518,443),'small_left_shelf':(280,375),
 'small_right_shelf':(1391,375),'rear_left_potions':(553,297),
 'rear_right_crystal_shelf':(1108,297),'rear_middle_cabinet':(833,278),
 'merchant_counter_center':(833,365),'merchant_counter_left':(635,328),
 'merchant_counter_right':(1036,339),'left_blue_crystal_plinth':(581,357),
 'right_blue_crystal_plinth':(1084,359),
 'left_display_top':(481,549),'left_display_front':(481,652),
 'left_display_leg':(360,678),'right_display_top':(1167,550),
 'right_display_front':(1190,651),'right_display_leg':(1063,678),
 'left_barrel':(110,595),'right_crate':(1558,590),
 'left_floor_planter':(277,615),'right_floor_planter':(1380,613),
 'left_wall':(40,719),'right_wall':(1630,717),
 'south_left_wall':(500,850),'south_right_wall':(1250,850),
}
for label,xy in free.items():assert point_free(*xy,boxes),('AIR WALL',label,xy)
for label,xy in blocked.items():assert not point_free(*xy,boxes),('NO CONTACT',label,xy)

saved=manager.get_collision_grid()
assert saved==load_grid(m,ROOT/'data/collision_grids/item_shop.json')
assert saved==collision_cells(m,8)
reach=reachable_cells(saved,*m['spawn_points']['default'],cell=8)
assert len(reach)>5500,len(reach)
for label,xy in free.items():
 assert path_to_radius(reach,xy,32,8),('unreachable path',label)
for npc in m['npcs']:
 r=int(npc.get('interaction_radius',95))
 assert path_to_radius(reach,npc['position'],r-12,8),('unreachable npc',npc['id'])
for exit in m['exits']:
 x,y,w,h=exit['rect'];p=min(int(exit.get('interaction_padding',66)),140)
 r=(x-p//2,y-p//2,w+p,h+p)
 def hit(rect,other):
  x,y,w,h=rect;X,Y,W,H=other
  return x<X+W and x+w>X and y<Y+H and y+h>Y
 assert any(hit((i*8+4-12,j*8+4-9,24,18),r) for i,j in reach),'exit blocked'

# Reuse the actual PlayerController imported in existing architecture smoke test;
# geometry stub only substitutes pygame.Rect/Vector2, NOT the controller algorithm.
ns=runpy.run_path(str(ROOT/'tools/verify_v9833_architecture.py'))
Controller,Rect,fake=ns['PlayerController'],ns['Rect'],ns['fake']
world=Rect(0,0,1672,941)
obstacles=[Rect(*r) for r in loaded]
smokes=[
 ('counter front',(836,445),fake.K_w,'y',412,'min'),
 ('left front display',(480,728),fake.K_w,'y',668,'min'),
 ('right front display',(1168,728),fake.K_w,'y',669,'min'),
 ('left side shelf',(325,450),fake.K_a,'x',247,'min'),
 ('right side shelf',(1343,441),fake.K_d,'x',1421,'max'),
 ('left floor plant',(233,612),fake.K_d,'x',249,'max'),
]
for label,start,key,axis,lim,bound in smokes:
 c=Controller(*start); keys=defaultdict(bool,{key:True})
 for _ in range(12):c.update(.1,obstacles,keys,bounds=world)
 v=c.rect.centerx if axis=='x' else c.rect.centery
 if bound=='min':assert v>=lim-1,(label,'phase through',v,lim)
 else:assert v<=lim+1,(label,'phase through',v,lim)

# No change to remaining 6 maps: every saved 8px/16px grid stays consistent.
for p in sorted((ROOT/'data/maps').glob('*.json')):
 d=json.loads(p.read_text(encoding='utf8'))
 load_grid(d,ROOT/'data/collision_grids'/p.name)

print('PASS shop collision groups=',len(m['baked_contact_groups_v9839']), 'microrects=',len(m['baked_collision_rects']))
print('PASS game MapManager runtime collision load:',len(loaded),'total rectangles')
print('PASS',len(free),'free floor probes;',len(blocked),'blocked physical-object probes')
print('PASS',len(smokes),'real PlayerController axis-collision smoke cases (SDL stub for geometry)')
print('PASS shop reachable cells=',len(reach),'at 8px, both NPC and exit accessible')
print('PASS all 6 retained maps collision grid checksum and format')
print('NOT TESTED actual Pygame rendering, player animation, occlusion, or interactive UI visuals')

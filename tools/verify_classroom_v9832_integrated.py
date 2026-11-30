"""No-SDL tests against the exact loaded V9.8.32 game map and sprites."""
from pathlib import Path
import json,sys
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.map_manager import MapManager
from systems.collision_grid import (all_world_rects,collision_cells,load_grid,
                                    reachable_cells,path_to_radius,point_free)
from systems.chair_geometry import chair_walking_obstacles
from systems.furniture_geometry import map_furniture_world_rects
manager=MapManager(R)
m=manager.load_map('academy_classroom')
assert m['collision_calibration_version']=='V9832_bookshelf_outer_edges_and_desk_verified'
assert len(m['bookshelf_baked_colliders'])==50
assert len(m['collision_rects'])==55
assert m['collision_rects'][5:]==m['bookshelf_baked_colliders']
assert len(m['npcs'])==9 and len(m['chairs'])==12 and len(m['furniture'])==6
# Runtime loader actually sees the newly built collision rects, not stale copies.
load=manager.get_collisions()
for rect in m['bookshelf_baked_colliders']:
 assert rect in load,('not runtime active',rect)
assert manager.get_collision_grid()==collision_cells(m,8)
orig_rear_right=[209,209,207,203,200,202,204,196,191,187,181]
new=m['rear_bookcase_baked_contact_left'];mirror=lambda r:[m['width']-r[0]-r[2],r[1],r[2],r[3]]
assert len(new)==len(orig_rear_right)==11
assert m['rear_bookcase_baked_contact_right']==[mirror(r) for r in new]
assert m['front_bookcase_baked_contact_right']==[mirror(r) for r in m['front_bookcase_baked_contact_left']]
assert any(x+w>r for (x,y,w,h),r in zip(new,orig_rear_right))
assert all(x+w>=r for (x,y,w,h),r in zip(new,orig_rear_right))
# Grounding: each strip is on the brown/gold actual wall furniture, not on
# empty background. RGB classification is only a sanity check, not 3D proof.
bg=Image.open(R/m['background']).convert('RGB')
def wood(r,g,b):return (r>g*1.15 and g>b*1.06 and r>83 and b<147) or (r<100 and g<75 and b<90)
def frac(box):
 x,y,w,h=box
 return sum(wood(*bg.getpixel((a,b))) for b in range(y,y+h) for a in range(x,x+w))/(w*h)
wood_cov=[frac(r) for r in m['bookshelf_baked_colliders']]
assert min(wood_cov)>=0.60,('shelf overlap too much floor',min(wood_cov))
# Explicitly check the previously omitted inward-facing left+right contact lips.
boxes=all_world_rects(m)
edge_tests=0
for i,(x,y,w,h) in enumerate(new[:10]):
 old_end=orig_rear_right[i]; right=x+w
 assert right>old_end
 px=(right+old_end)//2;py=y+h//2
 assert not point_free(px,py,boxes),('left-side lip lets player pass',i,(px,py))
 opposite=m['width']-px
 assert not point_free(opposite,py,boxes),('right-side lip lets player pass',i,(opposite,py))
 edge_tests+=2
# Side corridor stays free beyond visible furniture by a full player half width.
free_around=[(280,308),(1392,308),(280,510),(1392,510),
             (836,570),(836,800),(836,335),(836,922),
             (240,530),(1432,530)]
for x,y in free_around:assert point_free(x,y,boxes),('new airwall',x,y)
# Detailed desk and seat geometry remains independently collision-accurate.
alpha=[]
for desk in m['furniture']:
 assert len(desk['collision_rects'])==9
 im=Image.open(R/desk['image']).convert('RGBA').resize((desk['width'],desk['height']),Image.Resampling.NEAREST).getchannel('A')
 for x,y,w,h in desk['collision_rects']:
  assert 0<=x and 0<=y and x+w<=desk['width'] and y+h<=desk['height']
  cov=sum(v>=128 for v in im.crop((x,y,x+w,y+h)).getdata())/(w*h)
  assert cov>=0.9,(desk['id'],cov)
  alpha.append(cov)
for ch in m['chairs']:
 for a in chair_walking_obstacles(ch):
  for b in map_furniture_world_rects(m):
   x,y,w,h=a;xx,yy,ww,hh=b
   assert (x+w<=xx or xx+ww<=x or y+h<=yy or yy+hh<=y),('seat intersects desk',ch['id'])
# Test all 9 NPC interaction targets and exit with the SAME 24x18 feet model.
reach=reachable_cells(load_grid(m,R/'data/collision_grids/academy_classroom.json'),*m['spawn_points']['default'],8)
assert len(reach)>10000
for npc in m['npcs']:
 assert path_to_radius(reach,npc['position'],npc['interaction_radius']-15,8),npc['id']
assert path_to_radius(reach,(836,922),75,8)
for f in (R/'data/maps').glob('*.json'):
 d=json.loads(f.read_text('utf8'))
 load_grid(d,R/'data/collision_grids'/f'{d["id"]}.json')
print('PASS V9.8.32 actual runtime loader: 50 bookshelf rectangles, 54 unchanged desk parts')
print('PASS 2-sided shelf lips:',edge_tests,'samples; free corridors:',len(free_around))
print('PASS wood contact min:',round(min(wood_cov),3),'desk alpha min:',round(min(alpha),3))
print('PASS: 9 NPC + exit reachable; 6 retained map fingerprints valid, total reachable grid positions:',len(reach))
print('NOT TESTED: Pygame SDL player movement; baked bookshelves cannot independently fade.')

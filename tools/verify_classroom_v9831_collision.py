"""V9.8.31 standalone no-SDL verification against game's loaded JSON and source sprites."""
from pathlib import Path
import sys,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import all_world_rects,point_free,reachable_cells,path_to_radius,load_grid,collision_cells
from systems.furniture_geometry import map_furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
assert len(m['npcs'])==9 and len(m['chairs'])==12 and len(m['furniture'])==6
assert sum(bool(c.get('occupied_by')) for c in m['chairs'])==8
assert len(m['bookshelf_baked_colliders'])==44
assert len(m['rear_bookcase_baked_contact_left'])==len(m['rear_bookcase_baked_contact_right'])==11
assert len(m['front_bookcase_baked_contact_left'])==len(m['front_bookcase_baked_contact_right'])==11
assert m['collision_rects'][5:]==m['bookshelf_baked_colliders']
# Ground-contact strips must actually touch visible shelf wood in source background;
# wood colors provide a sanity check, not a proof of 3D silhouette.
bg=Image.open(ROOT/m['background']).convert('RGB')
def wood_fraction(box):
 x,y,w,h=box
 pixels=(bg.getpixel((xx,yy)) for yy in range(y,y+h) for xx in range(x,x+w))
 n=sum((r>g*1.15 and g>b*1.06 and r>83 and b<147) or (r<100 and g<75 and b<90) for r,g,b in pixels)
 return n/(w*h)
woods=[wood_fraction(r) for r in m['bookshelf_baked_colliders']]
assert min(woods)>=0.57,('Unexpected air collider on bare floor',min(woods))
assert all([m['width']-x-w,y,w,h] in m['bookshelf_baked_colliders'] for x,y,w,h in m['bookshelf_baked_colliders'])
# Cover even the rear table edge that V9830 missed, and avoid empty-alpha pixels.
alpha_results=[]
for desk in m['furniture']:
 parts=desk['collision_rects']
 assert len(parts)==9
 im=Image.open(ROOT/desk['image']).convert('RGBA').resize((desk['width'],desk['height']),Image.Resampling.NEAREST).getchannel('A')
 for x,y,w,h in parts:
  assert 0<=x and 0<=y and x+w<=desk['width'] and y+h<=desk['height']
  samples=im.crop((x,y,x+w,y+h)).getdata()
  cov=sum(a>=128 for a in samples)/(w*h)
  assert cov>=0.9,(desk['id'],[x,y,w,h],cov)
  alpha_results.append(cov)
 # No overlapping distinct desk parts (non-overlap intentional, shared edges okay)
 for i,a in enumerate(parts):
  for b in parts[i+1:]:
   x,y,w,h=a;X,Y,W,H=b
   assert not(x<X+W and X<x+w and y<Y+H and Y<y+h),(a,b)
# Exact game player feet should only collide inside real contacts, not nearby floor.
boxes=all_world_rects(m)
for x,y,w,h in boxes:
 assert x>=0 and y>=0 and x+w<=m['width'] and y+h<=m['height'] and w>0 and h>0
samples={
 'rear_left_shelf_one':((195,247),False),
 'rear_left_shelf_middle':((191,317),False),
 'rear_left_shelf_lower':((160,395),False),
 'rear_right_shelf_one':((m['width']-195,247),False),
 'rear_right_shelf_middle':((m['width']-191,317),False),
 'rear_right_shelf_lower':((m['width']-160,395),False),
 'rear_shelf_outer_floor_left':((273,308),True),
 'rear_shelf_outer_floor_right':((1399,308),True),
 'front_bookcase_left_edge_solid':((110,555),False),
 'front_bookcase_right_edge_solid':((1562,555),False),
 'left_wall_side_walkable':((280,510),True),
 'right_wall_side_walkable':((1392,510),True),
 'teacher_open_floor':((836,335),True),
 'main_aisle':((836,570),True),
 'exit_center':((836,922),True),
}
for desk in m['furniture']:
 x,y=desk['x'],desk['y']
 samples[f'{desk["id"]}_rear_top_solid']=((x+180,y+30),False)
 samples[f'{desk["id"]}_front_solid']=((x+180,y+82),False)
 samples[f'{desk["id"]}_left_leg_solid']=((x+71,y+110),False)
 samples[f'{desk["id"]}_right_leg_solid']=((x+287,y+110),False)
 samples[f'{desk["id"]}_outer_left_floor']=((x+20,y+50),True)
 samples[f'{desk["id"]}_outer_right_floor']=((x+339,y+50),True)
 samples[f'{desk["id"]}_rear_blank_floor']=((x+180,y+3),True)
for name,(position,free) in samples.items():
 got=point_free(*position,boxes)
 assert got==free,(name,position,got,free)
# Both table and chair colliders must agree with drawing: no overlapping solids.
tables=map_furniture_world_rects(m)
for ch in m['chairs']:
 for a in chair_walking_obstacles(ch):
  for b in tables:
   x,y,w,h=a;X,Y,W,H=b
   assert not(x<X+W and X<x+w and y<Y+H and Y<y+h),(ch['id'],a,b)
# Navigation is a *separate* check: every occupied seat, teacher and exit within approach radius.
grid=load_grid(m,ROOT/'data/collision_grids/academy_classroom.json')
assert grid==collision_cells(m,8)
reach=reachable_cells(grid,*m['spawn_points']['default'],8)
assert len(reach)>10000
for npc in m['npcs']:
 assert path_to_radius(reach,npc['position'],npc['interaction_radius']-15,8),npc['id']
assert path_to_radius(reach,(836,922),75,8)
for pt in [(280,510),(1392,510),(836,570),(400,505),(1200,505),(836,800)]:
 assert path_to_radius(reach,pt,25,8),pt
# Seven maps should load their own current grid fingerprints.
for file in (ROOT/'data/maps').glob('*.json'):
 d=json.loads(file.read_text('utf8'))
 load_grid(d,ROOT/'data/collision_grids'/f'{d["id"]}.json')
# Runtime get_collisions must read the exact map collision_rects.
src=(ROOT/'systems/map_manager.py').read_text('utf8')
assert 'return list(self.current_map["collision_rects"]) + furniture' in src
print('PASS V9831: rear shelf',22,'near shelf',22,'desk subrects',len(alpha_results),'samples',len(samples))
print('alpha min',round(min(alpha_results),3),'wood sample min',round(min(woods),3))
print('NPC/exit reachable',len(m['npcs'])+len(m['exits']),'reachable 8px positions',len(reach))
print('NOT VERIFIED: real Pygame/SDL player movement and upper shelf transparency (baked background).')

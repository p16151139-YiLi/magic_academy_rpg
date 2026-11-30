"""V9.8.4: twelve student desks and independently authored back-view chairs."""
from pathlib import Path
import json,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
desks=[o for o in m['furniture'] if o['id'].startswith('classroom_desk_')]
assert len(desks)==12 and len(m['chairs'])==12
assert not m['occluders'] and not m['decals']
for desk,chair in zip(desks,m['chairs']):
 assert 'academy_student_desk' in desk['image']
 assert chair['facing']=='up' and chair['image'].endswith('academy_highback_chair_up.png')
 assert chair['width']==82 and chair['height']==88
 assert abs(chair['x']+41-(desk['x']+desk['width']/2))<=1
 assert chair['y']==desk['y']+70
 assert chair['seat_anchor']==[desk['x']+82,chair['y']+60]
 assert len(desk['collision_rects'])==6 and max(r[2] for r in desk['collision_rects'])<=74
 assert chair['collision_rects']==[[chair['x']+14,chair['y']+68,11,17],[chair['x']+58,chair['y']+68,11,17]]
 assert chair['seat_block_rect']==[chair['x']+28,chair['y']+52,26,16]
 with Image.open(ROOT/chair['image']) as image: assert image.mode=='RGBA' and image.getpixel((0,0))[3]==0
 for box in chair_walking_obstacles(chair):
  assert not any(box[0]<t[0]+t[2] and box[0]+box[2]>t[0] and box[1]<t[1]+t[3] and box[1]+box[3]>t[1] for t in furniture_world_rects(desk))
assert {n['id'] for n in m['npcs'] if n.get('pose')=='sit'}==set()
print('PASS V9.8.4 classroom: 3x4 desks, every chair faces board using separate back-view PNG, segmented desk/leg geometry')

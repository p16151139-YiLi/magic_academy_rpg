"""V9.8.4 regression: two separately authored transparent chair views and world-space feet."""
from pathlib import Path
from PIL import Image
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.chair_geometry import chair_solid_rects,chair_seat_reservation,chair_walking_obstacles
for mid,nchairs in (('academy_classroom',12),('academy_library',8)):
 d=json.loads((ROOT/f'data/maps/{mid}.json').read_text('utf8'))
 assert len(d['chairs'])==nchairs
 assert not d['occluders'] and not d['decals']
 for c in d['chairs']:
  img=Image.open(ROOT/c['image']).convert('RGBA')
  assert img.size==(c['width'],c['height'])==(82,88) and img.getpixel((0,0))[3]==0
  physical=chair_solid_rects(c)
  assert len(physical)==2 and len(chair_walking_obstacles(c))==3
  assert physical[0][0]+physical[0][2]<physical[1][0]
  assert all(r[2]<=14 and r[3]<=30 for r in physical)
  seat=chair_seat_reservation(c)
  assert seat not in physical and seat[2:]==[26,16]
  assert c['seat_anchor']==[c['x']+41,c['y']+60]
  assert c['facing'] in ('up','down')
  expected='academy_highback_chair_up.png' if c['facing']=='up' else 'academy_highback_chair_down.png'
  assert c['image'].endswith(expected)
  ax,ay=c['seat_anchor'];x,y,w,h=seat
  assert x<=ax<x+w and y<=ay<y+h
  for n in d['npcs']:
   if n.get('pose')=='sit' and n.get('seat_id')==c['id']:
    assert c['occupied_by']==n['id'] and n['position']==c['seat_anchor']
 if mid=='academy_classroom': assert {c['facing'] for c in d['chairs']}=={'up'}
 else: assert {c['facing'] for c in d['chairs']}=={'up','down'}
print('PASS V9.8.4 chair art: separate up/down PNGs retained unchanged; world-space two-leg solids and seat reservations')

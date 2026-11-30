"""Grounded overlays: actual project PNG + real runtime JSON geometry."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'/'architecture_v9833';DOC.mkdir(parents=True,exist_ok=True)
names=['academy_entrance','item_shop','weapon_shop','academy_classroom','academy_hall','academy_library']
thumbs=[]
for n in names:
 m=json.loads((ROOT/'data/maps'/f'{n}.json').read_text('utf-8'))
 im=Image.open(ROOT/m['background']).convert('RGBA')
 W,H=im.size
 ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
 # Existing walls red translucent, only new architecture walls in bright blue.
 new=[entry['rect'] for entry in m['architecture_boundary_audit']['new_wall_colliders']]
 existing=m['collision_rects'][:-len(new)] if new else m['collision_rects']
 for x,y,w,h in existing:
  d.rectangle((x,y,x+w-1,y+h-1),fill=(240,52,65,42),outline=(240,52,65,150),width=2)
 for x,y,w,h in new:
  d.rectangle((x,y,x+w-1,y+h-1),fill=(46,196,250,95),outline=(47,231,255,235),width=3)
 for e in m['exits']:
  x,y,w,h=e['rect']
  d.rectangle((x,y,x+w-1,y+h-1),fill=(60,252,100,35),outline=(52,255,90,250),width=4)
  a=e.get('approach_rect')
  if a:
   ax,ay,aw,ah=a
   d.rectangle((ax,ay,ax+aw,ay+ah),outline=(240,238,52,245),width=3)
 for x,y in m['spawn_points'].values():
  d.ellipse((x-7,y-7,x+7,y+7),fill=(63,135,245,220),outline=(255,255,255,220),width=2)
 im=Image.alpha_composite(im,ov).convert('RGB')
 im.save(DOC/f'{n}_architecture_collision_overlay.png',optimize=True)
 thumb=im.resize((680,383),Image.Resampling.LANCZOS)
 thumbs.append((n,thumb))
# 2 columns and 4 rows, atlas.
out=Image.new('RGB',(1360,4*422),(23,19,31));draw=ImageDraw.Draw(out)
for i,(name,t) in enumerate(thumbs):
 x=(i%2)*680;y=(i//2)*422
 draw.text((x+15,y+8),name,fill=(248,238,209))
 out.paste(t,(x,y+34))
out.save(DOC/'all_seven_architecture_collision_overview.jpg',quality=90)
print('Saved', len(thumbs), 'architectural collision overlays')

"""QA only: overlays runtime rectangles over existing real project composite.
Does not create/modify any game art, crop objects, or substitute an AI preview.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,zipfile
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'data/maps/academy_classroom.json').read_text('utf8'))
scene=Image.open(R/'docs/classroom_v9831/classroom_full_world_actual_assets_1672x941.png').convert('RGBA')
with zipfile.ZipFile('/mnt/data/Magic_Academy_RPG_V9_8_31_GitHub_Project_Keep_Existing_Fonts.zip') as z:
 prev=json.loads(z.read('data/maps/academy_classroom.json'))
out=R/'docs/classroom_v9832';out.mkdir(parents=True,exist_ok=True)
scene.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(out/'classroom_actual_project_render_1280x720.png',optimize=True)
now=scene.copy();mask=Image.new('RGBA',scene.size);d=ImageDraw.Draw(mask)
for x,y,w,h in m['bookshelf_baked_colliders']:
 d.rectangle((x,y,x+w-1,y+h-1),outline=(255,184,31,220),fill=(255,184,31,52),width=2)
for f in m['furniture']:
 for x,y,w,h in f['collision_rects']:
  a,b=f['x']+x,f['y']+y
  d.rectangle((a,b,a+w-1,b+h-1),outline=(0,195,240,225),fill=(0,195,240,24),width=2)
for c in m['chairs']:
 for x,y,w,h in c['collision_rects']:
  d.rectangle((x,y,x+w-1,y+h-1),outline=(176,119,247,190),width=1)
now=Image.alpha_composite(now,mask)
now.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(out/'classroom_collision_actual_project_1280x720.png',optimize=True)
# Show the precise side lip changes on same source pixels, not cropped assets.
# Crop only a rendered review window; never re-use these QA crops as sprites.
def panel(region,old_boxes,new_boxes,name):
 sx,sy,ex,ey=region;crop=scene.crop(region)
 cards=[]
 for label,rects,color in [('V9.8.31',old_boxes,(245,71,69,210)),('V9.8.32',new_boxes,(35,226,147,218))]:
  a=crop.copy();lay=Image.new('RGBA',a.size,(0,0,0,0));dv=ImageDraw.Draw(lay)
  for x,y,w,h in rects:
   if x+w<sx or x>ex or y+h<sy or y>ey:continue
   dv.rectangle((x-sx,y-sy,x+w-1-sx,y+h-1-sy),outline=color,fill=(color[0],color[1],color[2],50),width=2)
  a=Image.alpha_composite(a,lay).convert('RGB')
  a=a.resize(((ex-sx)*2,(ey-sy)*2),Image.Resampling.NEAREST)
  card=Image.new('RGB',(a.width,a.height+45),(24,23,30));card.paste(a,(0,45))
  ImageDraw.Draw(card).text((14,14),label,fill=(255,255,255))
  cards.append(card)
 result=Image.new('RGB',(cards[0].width*2+16,cards[0].height),(22,22,30))
 result.paste(cards[0],(0,0));result.paste(cards[1],(cards[0].width+16,0))
 result.save(out/name,optimize=True)
# Left & right rear shelves; show the previously missed outer trim strip.
panel((110,214,273,431),prev['rear_bookcase_baked_contact_left'],m['rear_bookcase_baked_contact_left'],'rear_left_edge_before_after_2x.png')
panel((1399,214,1562,431),prev['rear_bookcase_baked_contact_right'],m['rear_bookcase_baked_contact_right'],'rear_right_edge_before_after_2x.png')
panel((50,398,208,823),prev['front_bookcase_baked_contact_left'],m['front_bookcase_baked_contact_left'],'near_left_base_before_after_2x.png')
print('QA from project asset compositor:',out)

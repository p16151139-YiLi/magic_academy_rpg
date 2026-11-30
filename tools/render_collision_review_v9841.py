"""Render collision overlays over real map PNGs; no image generation or spritesheet slicing."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import validated_baked_colliders
from systems.furniture_geometry import map_furniture_world_rects,baked_standalone_world_rects
from systems.chair_geometry import chair_walking_obstacles
OUT=ROOT/'docs/collision_v9841'
OUT.mkdir(parents=True,exist_ok=True)
IDS=('academy_entrance','academy_hall','academy_library','academy_classroom','item_shop','weapon_shop')
THUMB=[]
for mid in IDS:
 m=json.loads((ROOT/'data/maps'/f'{mid}.json').read_text('utf-8'))
 p=ROOT/m['layers'].get('ground',m['background'])
 im=Image.open(p).convert('RGBA')
 if im.size!=(m['width'],m['height']):
  raise ValueError(f'background mismatch {mid} {im.size} expected {(m["width"],m["height"])}')
 # Composite only independent sprites which the game actually draws (not objects baked into ground).
 for f in sorted(m.get('furniture',[]),key=lambda a:a.get('depth_y',a['y']+a['height'])):
  if m.get('background_baked_furniture') and not f.get('render_over_baked_background',False):
   continue
  sp=ROOT/f['image']
  if not sp.is_file():
   raise FileNotFoundError(sp)
  sprite=Image.open(sp).convert('RGBA')
  dims=int(f['width']),int(f['height'])
  if sprite.size!=dims: sprite=sprite.resize(dims,Image.Resampling.NEAREST)
  im.alpha_composite(sprite,(int(f['x']),int(f['y'])))
 # Independent chairs and their colliders are not baked into the base PNG.
 for ch in m.get('chairs',[]):
  if ch.get('virtual_seat') or ch.get('occupied_embedded_art'): continue
  sp=ROOT/ch['image']
  if sp.is_file():
   sprite=Image.open(sp).convert('RGBA')
   dims=int(ch['width']),int(ch['height'])
   if sprite.size!=dims: sprite=sprite.resize(dims,Image.Resampling.NEAREST)
   im.alpha_composite(sprite,(int(ch['x']),int(ch['y'])))
 ov=Image.new('RGBA',im.size,(0,0,0,0));dr=ImageDraw.Draw(ov)
 for boxes,color in (
    (m['collision_rects'],(225,67,76,195)),
    (validated_baked_colliders(m) if m.get('background_baked_furniture') else [],(246,155,44,165)),
    (baked_standalone_world_rects(m) if m.get('background_baked_furniture') else map_furniture_world_rects(m),(40,209,236,185)),
    ([r for ch in m.get('chairs',[]) for r in chair_walking_obstacles(ch)],(164,106,248,180)),
 ):
  for x,y,w,h in boxes:
   dr.rectangle((x,y,x+w-1,y+h-1),fill=(color[0],color[1],color[2],55),outline=color,width=2)
 review=Image.alpha_composite(im,ov).convert('RGB')
 review.save(OUT/f'{mid}_collision_actual_assets.png',optimize=True)
 # use edge preview resized to 800,450
 t=review.resize((768,432),Image.Resampling.LANCZOS)
 strip=Image.new('RGB',(768,468),'#272439');strip.paste(t,(0,36))
 ImageDraw.Draw(strip).text((18,9),mid,fill='#fbebcb')
 THUMB.append(strip)
contact=Image.new('RGB',(1536,1404),'#221d2c')
for i,t in enumerate(THUMB):contact.paste(t,((i%2)*768,(i//2)*468))
contact.save(OUT/'six_maps_collision_contact_actual_project.jpg',quality=88)
print('rendered',OUT)

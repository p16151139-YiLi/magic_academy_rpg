from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json,zipfile
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.furniture_geometry import furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
O=R/'docs/visual_qa_v9822';O.mkdir(exist_ok=True)
MAPNAMES={'academy_library':'圖書館','academy_classroom':'教室','academy_hall':'大廳','academy_entrance':'學院入口','item_shop':'道具商店','weapon_shop':'武器店'}
name_order=['academy_library','academy_classroom','academy_hall','academy_entrance','item_shop','weapon_shop']
thumbs=[]
for mid in name_order:
 m=json.loads((R/'data/maps'/f'{mid}.json').read_text('utf8'))
 bg=Image.open(R/m.get('background',m['layers']['ground'])).convert('RGBA')
 if bg.size!=(m['width'],m['height']):bg=bg.resize((m['width'],m['height']),Image.Resampling.NEAREST)
 # Only draw independent objects that are not already painted into the background.
 for f in m.get('furniture',[]):
  if m.get('background_baked_furniture') and not f.get('render_over_baked_background'):continue
  im=Image.open(R/f['image']).convert('RGBA')
  if im.size!=(f['width'],f['height']):im=im.resize((f['width'],f['height']),Image.Resampling.NEAREST)
  bg.alpha_composite(im,(int(f['x']),int(f['y'])))
 for c in m.get('chairs',[]):
  if c.get('virtual_seat') or c.get('occupied_embedded_art'):continue
  path=R/c['image'];im=Image.open(path).convert('RGBA').resize((c['width'],c['height']),Image.Resampling.NEAREST)
  bg.alpha_composite(im,(int(c['x']),int(c['y'])))
 ol=Image.new('RGBA',bg.size,(0,0,0,0));d=ImageDraw.Draw(ol,'RGBA')
 # collision on architecture: semi-transparent red, walls are legitimate solids.
 for x,y,w,h in m.get('collision_rects',[]):d.rectangle((x,y,x+w-1,y+h-1),fill=(237,58,62,28),outline=(237,58,62,105),width=2)
 for x,y,w,h in m.get('baked_collision_rects',[]):d.rectangle((x,y,x+w-1,y+h-1),fill=(255,90,90,38),outline=(255,90,90,160),width=2)
 for f in m['furniture']:
  if m.get('background_baked_furniture') and not f.get('render_over_baked_background'):continue
  for x,y,w,h in furniture_world_rects(f):d.rectangle((x,y,x+w-1,y+h-1),fill=(244,159,34,77),outline=(255,186,54,255),width=2)
 for c in m.get('chairs',[]):
  for x,y,w,h in chair_walking_obstacles(c):d.rectangle((x,y,x+w-1,y+h-1),fill=(25,195,239,76),outline=(12,223,250,230),width=2)
  for x,y,w,h in c.get('occupied_side_foot_blocks',[]):d.rectangle((x,y,x+w-1,y+h-1),outline=(250,247,37,255),width=2)
 for n in m.get('npcs',[]):
  x,y=n['position'];d.ellipse((x-9,y-6,x+9,y+6),outline=(211,127,254,255),width=2)
 for x,y in m.get('spawn_points',{}).values():
  d.ellipse((x-7,y-7,x+7,y+7),fill=(30,239,102,110),outline=(30,249,102,255),width=2)
 out=Image.alpha_composite(bg,ol).convert('RGB')
 file=O/f'{mid}_collision_overlay_v9822.png';out.save(file,optimize=True)
 aspect=420/246
 scale=min(420/out.width,246/out.height)
 thumb=out.resize((int(out.width*scale),int(out.height*scale)),Image.Resampling.BICUBIC)
 panel=Image.new('RGB',(440,280),(27,26,38));panel.paste(thumb,((440-thumb.width)//2,10))
 dd=ImageDraw.Draw(panel);dd.text((12,254),f'{mid}   ground / feet / NPC  |  QA',fill=(244,232,218))
 thumbs.append(panel)
board=Image.new('RGB',(440*2,280*4),(19,19,29))
for i,v in enumerate(thumbs):board.paste(v,((i%2)*440,(i//2)*280))
board.save(O/'all_7_maps_collision_audit_v9822.jpg',quality=88)
print('built 7 QA collision maps and board, all source files from project')

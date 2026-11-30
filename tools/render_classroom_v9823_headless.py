from PIL import Image,ImageDraw,ImageFont
import json
from pathlib import Path
import sys
ROOT=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True,parents=True)
d=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf-8'))
manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf-8'))['sprites']
W,H=d['width'],d['height']
view=Image.open(ROOT/d['background']).convert('RGBA').resize((W,H),Image.Resampling.NEAREST)
# Transparent decals are drawn underneath furniture and NPCs.
for dec in d.get('decals',[]):
 im=Image.open(ROOT/dec['image']).convert('RGBA');view.alpha_composite(im,(int(dec['x']),int(dec['y'])))
def load_fit(path,w,h):
 im=Image.open(ROOT/path).convert('RGBA')
 if im.size!=(w,h):im=im.resize((w,h),Image.Resampling.NEAREST)
 return im
entities=[]
for f in d['furniture']:
 im=load_fit(f['image'],int(f['width']),int(f['height']))
 entities.append((float(f.get('depth_y',f['y']+f['height'])),0,'f',im,(int(f['x']),int(f['y']))))
for c in d['chairs']:
 if c.get('occupied_embedded_art') or c.get('virtual_seat'):continue
 im=load_fit(c['image'],int(c['width']),int(c['height']))
 depth=float(c['seat_anchor'][1]-1 if c.get('occupied_by') else c['y']+c['height']-7)
 entities.append((depth,1,'chair',im,(int(c['x']),int(c['y']))))
for npc in d['npcs']:
 name=npc['sprite'];p=npc['position'];pose=npc.get('pose','stand');entry=manifest[name]
 if pose=='sit':
  seat=next(c for c in d['chairs'] if c.get('id')==npc.get('seat_id'))
  path=entry.get('seated_assets',{})[seat['facing']]
  im=Image.open(ROOT/path).convert('RGBA')
  a=im.getchannel('A').point(lambda p:255 if p>=25 else 0)
  bbox=a.getbbox()
  if bbox:im=im.crop(bbox)
  tw=int(round(im.width*94/max(1,im.height)))
  im=im.resize((max(1,tw),94),Image.Resampling.NEAREST)
  yy=int(p[1]+seat.get('seated_foot_offset_y',0));xy=(int(p[0]-im.width//2),int(yy-im.height))
 else:
  atlas=Image.open(ROOT/entry['atlas']).convert('RGBA')
  fw=atlas.width//4;fh=atlas.height//4
  dirs={'down':0,'left':1,'right':2,'up':3};row=dirs.get(npc.get('facing','down'),0)
  im=atlas.crop((0, row*fh,fw,(row+1)*fh))
  bb=im.getchannel('A').getbbox()
  if bb:im=im.crop(bb)
  target=94
  im=im.resize((max(1,round(im.width*target/im.height)),target),Image.Resampling.NEAREST)
  xy=(int(p[0]-im.width//2),int(p[1]-im.height))
 entities.append((float(p[1]+5),2,'npc',im,xy))
for depth,kind,nm,im,(x,y) in sorted(entities,key=lambda a:(a[0],a[1])):
 view.alpha_composite(im,(x,y))
view.save(out/'classroom_full_world.png',optimize=True)
# Camera centered on spawn with map clipping
sx,sy=d['spawn_points']['default'];cw,ch=1280,720
x=max(0,min(W-cw,int(sx-cw/2)));y=max(0,min(H-ch,int(sy-ch/2)))
view.crop((x,y,x+cw,y+ch)).save(out/'classroom_actual_spawn_1280x720.png',optimize=True)
# Fit full map into game review 1280x720 with proportional scaling and side fill
full=Image.new('RGBA',(1280,720),(29,26,43,255));scale=min(1280/W,720/H)
w,h=int(W*scale),int(H*scale);full.alpha_composite(view.resize((w,h),Image.Resampling.LANCZOS),((1280-w)//2,(720-h)//2));full.save(out/'classroom_entire_map_review_1280x720.png')
print('rendered',out, 'NPC',len(d['npcs']), 'furniture',len(d['furniture']), 'chairs',len(d['chairs']), 'camera',x,y)

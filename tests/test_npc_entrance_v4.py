"""V7 geometry and art checks: no Pygame needed.

This validates semantic map data and entrance placement, not interactive rendering.
"""
from pathlib import Path
import json,math
from collections import deque
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
MAPS={p.stem:json.loads(p.read_text(encoding='utf8')) for p in (ROOT/'data/maps').glob('*.json')}
STEP=14

def hit(x,y,r,hw=12,hh=9):
 a,b,w,h=r
 return x+hw>a and x-hw<a+w and y+hh>b and y-hh<b+h

def clear(m,x,y):
 return 12<=x<m['width']-12 and 9<=y<m['height']-9 and not any(hit(x,y,r) for r in m['collision_rects'])

def flood(m):
 x,y=m['spawn_points']['default'];start=(round(x/STEP),round(y/STEP))
 q=deque([start]);seen={start}
 while q:
  x,y=q.popleft()
  for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if (nx,ny) not in seen and clear(m,nx*STEP,ny*STEP):
    seen.add((nx,ny));q.append((nx,ny))
 return [(x*STEP,y*STEP) for x,y in seen]

assert len(MAPS)>=7
sits=[];moves=[];standing=[]
for mid,d in MAPS.items():
 for tag,loc in d['spawn_points'].items():
  assert clear(d,*loc),(mid,'invalid spawn',tag,loc)
 reachable=flood(d)
 for ex in d['exits']:
  a,b,w,h=ex['rect']
  assert 0<a<a+w<d['width'] and 0<b<b+h<d['height'], (mid,ex)
  dest=MAPS[ex['target']]
  assert ex.get('target_spawn','default') in dest['spawn_points'],(mid,ex)
  # At least one foot-sized walkable position must be within E range of door.
  door=(a+w/2,b+h/2)
  assert any(math.dist((x,y),door)<=62 for x,y in reachable), (mid,'no door access',ex['id'],door)
 for npc in d.get('npcs',[]):
  pose=npc['pose']; assert pose in ('stand','sit','roam'),(mid,npc)
  if pose=='roam':
   moves.append(npc['id'])
   assert npc['behavior']=='utility' and 'area' in npc
   assert clear(d,*npc['position']),(mid,'roaming NPC in wall',npc)
  elif pose=='sit':
   sits.append(npc['id'])
   assert npc['behavior']!='utility' and npc.get('seat_id'),(mid,npc)
   assert npc['id'] in ('cora', 'leo', 'selena'), (mid, npc['id'], 'only NPCs with actual purpose-made seat art can sit')
   seated_rel=SPRITES[npc['sprite']]['seated_assets'].get(npc['facing'])
   assert seated_rel,(mid,npc['id'],'missing active seated direction in manifest')
   seated_path=ROOT/seated_rel
   assert seated_path.is_file(),(mid,npc['id'],'missing current dedicated seated sprite')
   with Image.open(seated_path) as art:
    assert art.mode=='RGBA' and art.getchannel('A').getbbox(),(mid,npc['id'],'invalid seated sprite')
  else:standing.append(npc['id'])
  entry=SPRITES[npc['sprite']]
  if entry['mode']=='four_direction_atlas':
   sprite=ROOT/entry['atlas']
   with Image.open(sprite) as im:
    assert im.size==(384,384) and im.mode=='RGBA'
  else:
   assert pose=='sit' and entry['mode']=='seated_only',(mid,npc['id'],entry)
  radius=float(npc.get('interaction_radius',95))
  assert any(math.dist((x,y),npc['position'])<=radius+20 for x,y in reachable), (mid,'NPC cannot talk',npc['name'])
# Check the active hall/entrance foreground assets, not retired V7 bottom-wall crops.
for mid in ('academy_hall','academy_entrance'):
 data=MAPS[mid]
 for item in data.get('occluders',[]):
  path=ROOT/item['image']
  assert path.is_file(),(mid,path)
  with Image.open(path) as art: assert art.mode in ('RGBA','RGB') and art.width>0 and art.height>0
hall_doors=[x for x in MAPS['academy_hall'].get('decals',[]) if x['image'].endswith('flat_2d_academy_door.png')]
assert len(hall_doors)==4 and all((ROOT/x['image']).is_file() for x in hall_doors)
print('PASS: accurate door spaces, all spawns and destinations, walkable NPC talk routes')
print('NPC roles:',len(sits),'seated;',len(standing),'standing;',len(moves),'autonomous')

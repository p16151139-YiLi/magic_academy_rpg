"""V9.8.4 offline regression for independent front/back highback chair PNGs."""
from pathlib import Path
import json,ast
from PIL import Image
R=Path(__file__).resolve().parents[1]
for map_name,n in (('academy_classroom',12),('academy_library',8)):
 d=json.loads((R/'data/maps'/f'{map_name}.json').read_text(encoding='utf8'))
 assert len(d['chairs'])==n
 for chair in d['chairs']:
  assert chair['image'].endswith('_'+chair['facing']+'.png')
  assert chair['facing'] in ('up','down')
  if map_name=='academy_classroom': assert chair['facing']=='up'
  im=Image.open(R/chair['image']).convert('RGBA')
  assert im.size==(chair['width'],chair['height'])==(82,88) and im.getpixel((0,0))[3]==0
  assert im.getpixel((41,35))[3]>100,chair['id']
  legs=chair['collision_rects'];assert len(legs)==2
  for box in legs:
   x,y,w,h=box
   assert (x-chair['x'],y-chair['y'],w,h) in ((14,68,11,17),(58,68,11,17))
   assert im.crop((x-chair['x'],y-chair['y'],x-chair['x']+w,y-chair['y']+h)).getbbox()
 for npc in d['npcs']:
  if npc.get('pose')=='sit':
   matching=[c for c in d['chairs'] if c['id']==npc['seat_id']]
   assert len(matching)==1 and matching[0]['occupied_by']==npc['id'] and matching[0]['facing']==npc['facing']
for fn in ('systems/chair_system.py','systems/npc_shop_system.py'): ast.parse((R/fn).read_text(encoding='utf8'))
a=(R/'systems/npc_shop_system.py').read_text(encoding='utf8')
assert 'backrest = self.chairs.front_backrest(seat)' in a
assert "if npc.get('pose') == 'sit' and direction == 'up':" in a
print('PASS V9.8.4: 20 separate chair PNG placements; classroom uses back view; library uses both views; pixel split collision')

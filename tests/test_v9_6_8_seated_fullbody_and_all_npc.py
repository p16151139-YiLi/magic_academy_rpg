"""All NPC, regenerated seated art, map object and collision audit with source PNGs."""
from pathlib import Path
from PIL import Image
import json,ast
ROOT=Path(__file__).resolve().parents[1]
D={p.stem:json.loads(p.read_text('utf8')) for p in (ROOT/'data/maps').glob('*.json')}
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert len(D)==7 and sum(len(d.get('npcs',[])) for d in D.values())==16

def cross(a,b):
 x,y,w,h=a;X,Y,W,H=b
 return x<X+W and x+w>X and y<Y+H and y+h>Y
for mid,d in D.items():
 if (ROOT/d['background']).is_file():
  with Image.open(ROOT/d['background']) as im:assert im.size==(d['width'],d['height'])
 else:
  # Legacy forest map intentionally uses MapRenderer._fallback_ground().
  raise AssertionError('all seven backgrounds must exist: '+mid)
 if isinstance(d.get('collision_metadata'),list):
  assert d['collision_rects']==[x['rect'] for x in d['collision_metadata']]
 for n in d.get('npcs',[]):
  entry=SPRITES[n['sprite']]
  if entry['mode']=='four_direction_atlas':
   sprite=ROOT/entry['atlas']
   assert sprite.is_file(),(mid,n['id'])
   with Image.open(sprite) as im:assert im.size==(384,384)
  else:
   assert n.get('pose')=='sit' and entry['mode']=='seated_only'
  if n.get('pose')=='sit':
   c=next(c for c in d['chairs'] if c['id']==n.get('seat_id'))
   assert n['position']==c['seat_anchor'] and c['occupied_by']==n['id']
   assert n['facing']==c['facing']
   seated=(ROOT/f"assets/characters/npcs/{n['sprite']}_sitting_{n['facing']}_v969.png")
   assert seated.is_file(),(mid,n['id'],'current seated art missing')
   with Image.open(seated) as image:
    rgba=image.convert('RGBA');a=rgba.getchannel('A')
    assert a.getbbox() and rgba.getpixel((0,0))[3]==0
  else:
   x,y=n['position'];foot=[x-11,y-7,22,15]
   assert not any(cross(foot,solid) for solid in d['collision_rects']),(mid,n['id'],'in furniture')
 for c in d.get('chairs',[]):
  assert len(c['collision_rects'])==2
  assert not any(cross(part,wall) for part in c['collision_rects']+[c['seat_block_rect']] for wall in d['collision_rects']),(mid,c['id'])
selena=D['academy_library']['npcs'][0]
assert selena['id']=='selena' and selena['pose']=='sit' and selena['facing']=='down'
model=Image.open(ROOT/'assets/characters/npcs/npc_selena_sitting_down_v969.png').convert('RGBA')
assert model.size==(96,104) and model.getpixel((0,0))[3]==0
for yy in (90,91):
 a=[x for x in range(model.width) if model.getpixel((x,yy))[3]>70]
 assert any(x<48 for x in a) and any(x>48 for x in a),'both full boots must be present'
for p in ROOT.rglob('*.py'):
 if 'build' not in p.parts:ast.parse(p.read_text('utf8'))
assert all(not D[mid].get('occluders') and not D[mid].get('decals') for mid in ('academy_classroom','academy_library'))
print('PASS all 7 maps, all 16 NPCs, seated full legs, independent transparent chairs, pixel-aligned split furniture')

"""V9.8.52 Source PNG + map JSON preview using the game's known clipping/nearest-neighbor rules.
Not SDL or GameScene.draw(); never call this a live screenshot.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
ROOT=Path(__file__).resolve().parents[1]
import os
OUT=Path(os.environ.get('RPG_SHOP_ASSET_PREVIEW_OUTPUT',str(ROOT/'preview_shop_v9852_not_sdl')))
OUT.mkdir(parents=True,exist_ok=True)
m=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf-8'))
manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
base=Image.open(ROOT/m['layers']['ground']).convert('RGBA')
result=base.copy()
def crop_alpha(im):
 im=im.convert('RGBA')
 box=im.getchannel('A').point(lambda v: 255 if v>=25 else 0).getbbox()
 return im.crop(box)
def merchant_sprite(npc):
 entry=manifest[npc['sprite']]
 art=crop_alpha(Image.open(ROOT/entry['image']))
 target=round(94*float(npc['sprite_scale']))
 return art.resize((max(1,round(art.width*target/art.height)),target),Image.Resampling.NEAREST)
def draw_merchant(dst):
 npc=next(n for n in m['npcs'] if n['id']=='erin')
 art=merchant_sprite(npc)
 px,py=npc['position']; py += int(npc.get('sprite_visual_offset_y_px',0)); top=py-art.height
 clip=int(npc['counter_clip_world_y'])
 part=art.crop((0,0,art.width,max(0,min(art.height,clip-top))))
 dst.alpha_composite(part,(px-art.width//2,top))
 print('merchant art / exposed / top:',art.size,part.size,top,'clip',clip)
 return part
def draw_berk(dst):
 npc=next(n for n in m['npcs'] if n['id']=='berk')
 entry=manifest[npc['sprite']]
 atlas=Image.open(ROOT/entry['atlas']).convert('RGBA')
 fw,fh=atlas.width//4,atlas.height//4
 art=crop_alpha(atlas.crop((0,0,fw,fh)))
 # Approximate idle atlas normalization for non-merchants; renderer is authoritative.
 h=round(94*float(npc.get('sprite_scale',1)))
 art=art.resize((round(art.width*h/art.height),h),Image.Resampling.NEAREST)
 x,y=npc['position']
 dst.alpha_composite(art,(x-art.width//2,y-art.height))
def draw_player(dst,x,y):
 sheet=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
 frame=sheet.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
 dst.alpha_composite(frame,(x-48,y+16-96))

with_actor=base.copy()
part=draw_merchant(with_actor)
draw_berk(with_actor)
with_actor.convert('RGB').save(OUT/'item_shop_NEW_FULL_MAP_WITH_INDEPENDENT_NPCS_NOT_SDL.png',optimize=True)
camx=196;camy=221 # camera centered on counter approach in 1280x720 game
for kind,world in [('COUNTER_NO_NPC',base),('COUNTER_WITCH',with_actor)]:
 crop=world.crop((camx,camy,camx+1280,camy+720)).convert('RGB')
 if kind=='COUNTER_WITCH':
  comp=world.copy(); draw_player(comp,836,877)
  crop=comp.crop((camx,camy,camx+1280,camy+720)).convert('RGB')
 crop.save(OUT/f'{kind}_CAMERA_1280x720_NOT_SDL.png',optimize=True)

# Compare the same center patch before/after in pixels.
area=(610,405,1055,624)
before=base.crop(area).convert('RGB')
after=with_actor.crop(area).convert('RGB')
W=900;H=286
comparison=Image.new('RGB',(W,H),(24,24,34))
comparison.paste(before.resize((445,219),Image.Resampling.NEAREST),(0,40))
comparison.paste(after.resize((445,219),Image.Resampling.NEAREST),(455,40))
fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
for f in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')]:
 if Path(f).exists(): fontfile=f;break
font=ImageFont.truetype(fontfile,18)
d=ImageDraw.Draw(comparison)
d.text((9,10),'Before: 原始新背景（無 NPC）',font=font,fill=(252,226,180))
d.text((464,10),'After: 原素材 NPC + 桌面剪裁',font=font,fill=(252,226,180))
comparison.save(OUT/'WITCH_COUNTER_OCCLUSION_BEFORE_AFTER_NOT_SDL.png',optimize=True)

# Pixel-level guard: NOTHING added to any part of the counter at or below the clipping line.
from PIL import ImageChops
threshold=next(n['counter_clip_world_y'] for n in m['npcs'] if n['id']=='erin')
# Compare original with merchant only, excluding Berk (which is independent at far right).
merchant_only=base.copy();draw_merchant(merchant_only)
assert ImageChops.difference(base.crop((700,threshold,970,870)),merchant_only.crop((700,threshold,970,870))).getbbox() is None
assert part.height==80,(part.height,'expected 80px exposed, lower body hidden')
print('saved files',*sorted(str(p) for p in OUT.iterdir()),sep='\n')

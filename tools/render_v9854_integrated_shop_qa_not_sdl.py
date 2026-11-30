"""Pixel-accurate asset & map placement check of V9.8.54 (not an SDL screenshot).
Uses the actual project PNGs and map JSON; real GameScene.draw review uses the
capture_v9854_shop_real_sdl.py script on a computer/Colab with pygame installed.
"""
from pathlib import Path
from PIL import Image, ImageChops
import json, os
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('RPG_SHOP_QA_OUTPUT',ROOT/'qa_shop_v9854_not_sdl'))
OUT.mkdir(exist_ok=True,parents=True)
m=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf-8'))
man=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
background=Image.open(ROOT/m['background']).convert('RGBA')

def trim_alpha(im):
    im=im.convert('RGBA')
    bbox=im.getchannel('A').point(lambda x:255 if x>=25 else 0).getbbox()
    return im.crop(bbox)

def draw_merchant(dst):
    n=next(n for n in m['npcs'] if n['id']=='erin')
    sprite=trim_alpha(Image.open(ROOT/man[n['sprite']]['image']))
    size_y=round(94*n['sprite_scale'])
    size_x=round(sprite.width*size_y/sprite.height)
    sprite=sprite.resize((size_x,size_y),Image.Resampling.NEAREST)
    x=n['position'][0]
    y=n['position'][1]+n['sprite_visual_offset_y_px']
    top=y-sprite.height
    clip=n['counter_clip_world_y']
    visible=sprite.crop((0,0,sprite.width,max(0,min(size_y,clip-top))))
    dst.alpha_composite(visible,(x-sprite.width//2,top))
    assert top==307,top
    assert clip-top==70,clip-top
    return visible

def draw_berk(dst):
    n=next(n for n in m['npcs'] if n['id']=='berk')
    atlas=Image.open(ROOT/man[n['sprite']]['atlas']).convert('RGBA')
    art=trim_alpha(atlas.crop((0,0,atlas.width//4,atlas.height//4)))
    h=round(94*n['sprite_scale'])
    art=art.resize((round(art.width*h/art.height),h),Image.Resampling.NEAREST)
    x,y=n['position']
    dst.alpha_composite(art,(x-art.width//2,y-art.height))

def draw_player(dst,x,y):
    raw=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
    art=raw.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
    dst.alpha_composite(art,(x-48,y+16-96))

scene=background.copy()
visible=draw_merchant(scene)
draw_berk(scene)
# Crucial: no NPC pixels modify painted counter from its BACK lip down.
merch_only=background.copy();draw_merchant(merch_only)
area=(600,377,1190,575)
assert ImageChops.difference(background.crop(area),merch_only.crop(area)).getbbox() is None
assert visible.size[1]==70
# Player size visible <=90, merchant partial 70 - not false equal height
player_source=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
ps=player_source.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
assert ps.getchannel('A').point(lambda v:255 if v>=25 else 0).getbbox()[3] - ps.getchannel('A').point(lambda v:255 if v>=25 else 0).getbbox()[1] == 90
for label,pos in [('entrance',(836,832)),('counter',(836,645))]:
    img=scene.copy()
    draw_player(img,*pos)
    cropped=img.crop((196,221,1476,941))
    dest=OUT/f'item_shop_{label}_CAMERA_1280x720_NOT_SDL.png'
    cropped.convert('RGB').save(dest,optimize=True)
    print('saved',dest)
scene.convert('RGB').save(OUT/'item_shop_full_world_NPCS_SOURCE_REVIEW_NOT_SDL.png',optimize=True)
print('PASS: 90px player vs 70px exposed NPC; no NPC overdraw in solid counter; actual project assets')

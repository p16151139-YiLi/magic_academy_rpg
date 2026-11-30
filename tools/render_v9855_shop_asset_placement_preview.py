"""Asset-placement preview for V9.8.55. NOT a Pygame runtime screenshot."""
from pathlib import Path
from PIL import Image
import json
R=Path(__file__).resolve().parents[1]
OUT=R/'V9855_ASSET_PLACEMENT_PREVIEW_NOT_SDL';OUT.mkdir(exist_ok=True)
m=json.loads((R/'data/maps/item_shop.json').read_text(encoding='utf-8'))
n=next(n for n in m['npcs'] if n['id']=='erin')
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
bg=Image.open(R/m['background']).convert('RGBA')
source=Image.open(R/manifest[n['sprite']]['image']).convert('RGBA')
box=source.getchannel('A').point(lambda a:255 if a>=25 else 0).getbbox()
sprite=source.crop(box)
h=round(94*n['sprite_scale']);w=round(sprite.width*h/sprite.height)
sprite=sprite.resize((w,h),Image.Resampling.NEAREST)
top=n['position'][1]+n.get('sprite_visual_offset_y_px',0)-h
clip=n['counter_clip_world_y']
shown=sprite.crop((0,0,w,max(0,min(h,clip-top))))
bg.alpha_composite(shown,(n['position'][0]-w//2,top))
# Actual player source frame from project; same 96px game scale as prior audits.
p=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
player_x,player_y=836,620
bg.alpha_composite(p,(player_x-48,player_y+16-96))
# 1280x720 camera crop matching Camera.follow() for player center.
camx=max(0,min(player_x-640,1672-1280));camy=max(0,min(player_y-360,941-720))
view=bg.crop((camx,camy,camx+1280,camy+720))
view.save(OUT/'item_shop_V9855_asset_placement_preview_NOT_SDL.png')
# Full-world version for checking exact map placements.
bg.save(OUT/'item_shop_V9855_full_world_asset_placement_NOT_SDL.png')
print('Saved non-SDL asset placement previews. For real screen capture run tools/capture_v9855_shop_real_sdl.py.')

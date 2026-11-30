"""Capture the actual V9.8.54 GameScene.draw() with Pygame in Colab/PC.
Never confused with PIL asset preview. Outputs PNGs and pixel-level test report.
"""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import sys,json
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from PIL import Image,ImageChops
from ui.font_support import load_cjk_font
from scenes.game_scene import GameScene
OUT=Path(os.environ.get('RPG_SHOP_SDL_OUTPUT',str(ROOT/'V9854_SHOP_REAL_SDL')))
OUT.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    img=font.render(str(value),True,color)
    box=img.get_rect()
    if center:box.center=(x,y)
    else:box.topleft=(x,y)
    screen.blit(img,box)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),
    font_medium=load_cjk_font(28),font_large=load_cjk_font(42),
    draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    m=scene.map_manager.load_map('item_shop')
    scene.map_id='item_shop';scene.map_data=m;scene.spawn=scene.map_manager.get_spawn()
    scene.map_loaded=False;scene._loading_map_ref=None
    scene._loading_npc_queue=[];scene._loading_npc_total=0;scene._loading_npc_done=0
    scene._load_error='';scene._draw_error=''
    scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*scene.spawn))
    scene.player_world.update_camera()
    for _ in range(500):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError(scene._load_error)
        if scene.map_loaded:break
    else:raise AssertionError('map load exceeded 500 frames')
    merchant=next(n for n in m['npcs'] if n['id']=='erin')
    assert round(94*merchant['sprite_scale'])==72
    assert merchant['counter_clip_world_y']==377
    assert merchant['position']==[836,345]
    # Screenshot from open, reachable floor in front of the counter.
    scene.player.controller.teleport(836,645)
    scene.player.controller.direction='up'
    scene.player.animator.set_animation('idle','up')
    scene.player_world.update_camera()
    screen.fill((0,0,0));scene.draw()
    assert not scene._draw_error,scene._draw_error
    assert scene.npc_shop.nearby()['id']=='erin'
    shown=OUT/'item_shop_WITCH_REAL_SDL_1280x720.png'
    pygame.image.save(screen,str(shown))
    camx,camy=int(scene.camera.x),int(scene.camera.y)
    # Render with only the independent merchant removed, holding all other
    # game layers and player camera fixed; must NOT change the solid desk.
    orig=m['npcs'];m['npcs']=[x for x in orig if x['id']!='erin']
    try:
        screen.fill((0,0,0));scene.draw()
        assert not scene._draw_error,scene._draw_error
        hidden=OUT/'item_shop_NO_WITCH_REAL_SDL_1280x720.png'
        pygame.image.save(screen,str(hidden))
    finally:m['npcs']=orig
    a=Image.open(shown).convert('RGB'); b=Image.open(hidden).convert('RGB')
    def region_world(im,rect):
        x,y,w,h=rect
        return im.crop((x-camx,y-camy,x+w-camx,y+h-camy))
    desk=(790,377,95,170)
    assert ImageChops.difference(region_world(a,desk),region_world(b,desk)).getbbox() is None, 'merchant covers baked desk below clipping line'
    exposed=(795,307,85,70)
    assert ImageChops.difference(region_world(a,exposed),region_world(b,exposed)).getbbox() is not None, 'merchant invisible above counter'
    contact=region_world(a,(655,275,360,338)).resize((720,676),Image.Resampling.NEAREST)
    contact.save(OUT/'item_shop_WITCH_COUNTER_CLOSEUP_REAL_SDL.png')
    # Second view from entrance; verifies the relative size of player, NPC,
    # central desk and rear shelving in same draw pipeline.
    scene.player.controller.teleport(836,852)
    scene.player_world.update_camera()
    screen.fill((0,0,0));scene.draw()
    assert not scene._draw_error,scene._draw_error
    entrance=OUT/'item_shop_ENTRANCE_REAL_SDL_1280x720.png'
    pygame.image.save(screen,str(entrance))
    data={
        'release':'V9.8.54','method':'Pygame GameScene.draw(), SDL dummy video',
        'merchant_asset_independent':True,'merchant_art_height_px':72,
        'merchant_clipped_exposure_px':70,'standing_player_alpha_height_px':90,
        'merchant_untouched_counter_pixels_below_clip':True,
        'merchant_visible_above_counter':True,'merchant_front_interaction':True,
        'needs_human_visual_approval':True,
        'files':[shown.name,hidden.name,entrance.name,'item_shop_WITCH_COUNTER_CLOSEUP_REAL_SDL.png'],
    }
    (OUT/'REPORT.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS: actual GameScene.draw counter occlusion, NPC scale, interaction')
    print('PNG files:',*data['files'],sep='\n')
finally:pygame.quit()

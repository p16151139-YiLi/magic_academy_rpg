"""V9.8.52 actual Pygame GameScene screenshot and merchant counter clipping assertions.
Requires pygame-ce and an SDL dummy video driver, e.g. in Google Colab.
This script cannot run in a Python environment without pygame.
"""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from PIL import Image,ImageChops
from ui.font_support import load_cjk_font
from scenes.game_scene import GameScene

OUT=Path(os.environ.get('RPG_SHOP_SDL_OUTPUT',str(ROOT/'V9852_SHOP_REAL_SDL')))
OUT.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    img=font.render(str(value),True,color)
    box=img.get_rect()
    if center: box.center=(x,y)
    else:box.topleft=(x,y)
    screen.blit(img,box)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),font_medium=load_cjk_font(28),font_large=load_cjk_font(42),draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    m=scene.map_manager.load_map('item_shop')
    scene.map_id='item_shop';scene.map_data=m;scene.spawn=scene.map_manager.get_spawn()
    scene.map_loaded=False;scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene._loading_npc_total=0;scene._loading_npc_done=0
    scene._load_error='';scene._draw_error=''
    scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*scene.spawn))
    scene.player_world.update_camera()
    for i in range(500):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError(scene._load_error)
        if scene.map_loaded:break
    else:raise AssertionError('map load exceeded 500 frames')
    # Ensure the camera looks at the NEW forward counter with a legal front-floor player.
    scene.player.controller.teleport(836,877)
    scene.player.controller.direction='up'
    scene.player.animator.set_animation('idle','up')
    scene.player_world.update_camera()
    screen.fill((0,0,0));scene.draw()
    assert not scene._draw_error,scene._draw_error
    assert scene.npc_shop.nearby()['id']=='erin','Merchant must be reachable from the front of counter'
    shown=OUT/'item_shop_WITH_WITCH_REAL_SDL_1280x720.png'
    pygame.image.save(screen,str(shown))
    # Remove the merchant only for a frame, but keep the same real GameScene renderer.
    original=m['npcs']
    m['npcs']=[n for n in original if n['id']!='erin']
    try:
        screen.fill((0,0,0));scene.draw()
        assert not scene._draw_error,scene._draw_error
        hidden=OUT/'item_shop_NO_WITCH_REAL_SDL_1280x720.png'
        pygame.image.save(screen,str(hidden))
    finally:
        m['npcs']=original
    a=Image.open(shown).convert('RGB');b=Image.open(hidden).convert('RGB')
    camera_x,camera_y=scene.camera.x,scene.camera.y
    def crop_world(im, rect):
        x,y,w,h=rect;return im.crop((x-camera_x,y-camera_y,x+w-camera_x,y+h-camera_y))
    # Since the counter is baked into ground and merchant is clipped above world y=552,
    # BOTH frames must be pixel-identical over the entire region of the counter below clip.
    below=(770,552,132,275)
    assert ImageChops.difference(crop_world(a,below),crop_world(b,below)).getbbox() is None,'NPC incorrectly overdraws counter/front cloth'
    upper=(770,472,132,80)
    assert ImageChops.difference(crop_world(a,upper),crop_world(b,upper)).getbbox() is not None,'Merchant is not visible above the counter'
    x,y=scene.camera.world_to_screen(700,440)
    crop=(x,y,x+300,y+235)
    a.crop(crop).resize((600,470),Image.Resampling.NEAREST).save(OUT/'witch_counter_contact_CLOSEUP_REAL_SDL.png')
    result={
      'release':'V9.8.52','method':'actual GameScene.draw() via SDL dummy',
      'background':m['background'],'sprite':next(n for n in original if n['id']=='erin')['sprite'],
      'camera':[camera_x,camera_y],'below_clip_pixels_unchanged':True,
      'upper_head_visible':True,'merchant_interaction_accessible':True,
      'needs_human_visual_review':True,
      'files':[shown.name,hidden.name,'witch_counter_contact_CLOSEUP_REAL_SDL.png'],
    }
    (OUT/'SDL_CAPTURE_RESULTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS: REAL SDL merchant above counter, furniture below cut unchanged, front interaction reachable')
    print('saved',shown,hidden)
finally:
    pygame.quit()

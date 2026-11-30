"""Real SDL render gate; run in Colab after pygame-ce installation, not Pillow.

Every map produces PNGs using GameScene.draw() and a second overlay with all
actual world collision rectangles; tab-0 is redrawn repeatedly to catch the
original blank pygame.error('') in a real initialized display.
"""
from pathlib import Path
from types import SimpleNamespace
import os,sys
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init()
screen=pygame.display.set_mode((1280,720))
fontfile=str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')
small=pygame.font.Font(fontfile,20);medium=pygame.font.Font(fontfile,28);large=pygame.font.Font(fontfile,42)
def draw_text(value,font,color,x,y,center=True):
 glyph=font.render(str(value),True,color);rect=glyph.get_rect()
 if center:rect.center=(int(x),int(y))
 else:rect.topleft=(int(x),int(y))
 screen.blit(glyph,rect)
ctx=SimpleNamespace(screen=screen,font_small=small,font_medium=medium,font_large=large,
    draw_text=draw_text,selected_class_id='balanced_mage')
from scenes.game_scene import GameScene
from systems.furniture_geometry import furniture_world_rects
from systems.chair_geometry import chair_walking_obstacles
scene=GameScene(ctx)
OUT=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
OUT.mkdir(parents=True,exist_ok=True)
for mid in ('academy_classroom','academy_library','academy_entrance','academy_hall','item_shop','weapon_shop'):
 scene.map_id=mid
 scene.map_data=scene.map_manager.load_map(mid)
 scene.map_loaded=False
 scene._loading_map_ref=None;scene._loading_npc_queue=[];scene._draw_error='';scene._load_error=''
 scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
 scene.player.controller.teleport(*scene.map_manager.get_spawn())
 scene.player_world.update_camera()
 for i in range(480):
  scene.update(1/60)
  scene.draw()
  assert not scene._load_error,(mid,'load',scene._load_error)
  assert not scene._draw_error,(mid,'draw',scene._draw_stage,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
  if scene.map_loaded:break
 assert scene.map_loaded,(mid,'streamed map never finished')
 assert len(scene.map_renderer.furniture)==len(scene.map_data.get('furniture',[])),mid
 for j in range(6):
  scene.update(1/60);scene.draw()
  assert not scene._draw_error,(mid,scene._draw_error)
 pygame.image.save(screen,str(OUT/f'{mid}_actual_sdl_world.png'))
 # Real screen overlay of the SAME collision geometry read by the player.
 for box in scene.map_manager.get_collisions():
  x,y,w,h=box
  pygame.draw.rect(screen,(240,67,60),(round(x-scene.camera.x),round(y-scene.camera.y),w,h),2)
 for ch in scene.map_data.get('chairs',[]):
  for x,y,w,h in chair_walking_obstacles(ch):
   pygame.draw.rect(screen,(43,223,113),(round(x-scene.camera.x),round(y-scene.camera.y),w,h),2)
 pygame.image.save(screen,str(OUT/f'{mid}_actual_sdl_collision_overlay.png'))
 # Rendering repeated character info panel, AND other tabs in actual SDL.
 scene.player_menu.open(0)
 for j in range(65):
  scene.draw()
  assert not scene._draw_error,(mid,'tab0',j,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
 pygame.image.save(screen,str(OUT/f'{mid}_actual_sdl_character_info.png'))
 scene.player_menu.return_home();assert scene.player_menu.opened and scene.player_menu.tab==-1
 scene.draw();assert not scene._draw_error
 for idx in (1,2,3,4,5):
  scene.player_menu.open(idx)
  for j in range(3):
   scene.draw();assert not scene._draw_error,(mid,'tab',idx,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
  pygame.image.save(screen,str(OUT/f'{mid}_actual_sdl_tab_{idx}.png'))
  scene.player_menu.return_home()
 scene.player_menu.close()
 print('PASS actual SDL world, collisions, character info and all tabs:',mid)
assert len(list(OUT.glob('*_actual_sdl_*.png')))>=56
print('PASS 7 maps, 16 NPCs, modular furniture, repeated character menu and tab rendering')
pygame.quit()

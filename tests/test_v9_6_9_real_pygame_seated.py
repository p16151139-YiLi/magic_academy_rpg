"""REAL SDL/Pygame predeployment test; MUST NOT substitute Pillow for it."""
import os,json,sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init()
screen=pygame.display.set_mode((1280,720))
font=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
def f(sz):return pygame.font.Font(str(font),sz)
small,medium,large=f(20),f(28),f(42)
def text(msg,ff,color,x,y,center=True):
  glyph=ff.render(str(msg),True,color)
  dst=glyph.get_rect()
  if center:dst.center=(int(x),int(y))
  else:dst.topleft=(int(x),int(y))
  screen.blit(glyph,dst)
ctx=SimpleNamespace(screen=screen,font_small=small,font_medium=medium,font_large=large,
    draw_text=text,selected_class_id='balanced_mage')
from systems.npc_sprite_library import NPCSpriteLibrary
from systems.chair_system import ChairSystem
from scenes.game_scene import GameScene
lib=NPCSpriteLibrary()
shots=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
shots.mkdir(parents=True,exist_ok=True)
# At actual SDL resolution, all seated pictures must be the SAME visible height
# and have transparent outer corners and complete boots.
for sprite,facing in [('npc_cora','down'),('npc_leo','down'),('npc_selena','down')]:
 tile=pygame.Surface((160,160),pygame.SRCALPHA)
 lib.render(tile,sprite,facing,False,0,80,115,pose='sit')
 bbox=tile.get_bounding_rect(min_alpha=25)
 assert 92<=bbox.height<=96,(sprite,facing,bbox,'inconsistent seated scale')
 assert tile.get_at((0,0)).a==0,(sprite,'background not transparent')
 pygame.image.save(tile,str(shots/f'{sprite}_{facing}_real_sdl.png'))
scene=GameScene(ctx)
for mid in ('academy_classroom','academy_library'):
 scene.map_id=mid
 scene.map_data=scene.map_manager.load_map(mid)
 scene.map_loaded=False;scene._draw_error='';scene._load_error=''
 scene._loading_map_ref=None;scene._loading_npc_queue=[]
 scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
 scene.player.controller.teleport(*scene.map_manager.get_spawn())
 scene.player_world.update_camera()
 for frame in range(200):
  scene.update(1/60);scene.draw()
  assert not scene._load_error,(mid,'load',scene._load_error)
  assert not scene._draw_error,(mid,'render',scene._draw_error,getattr(scene,'_last_draw_traceback',''))
  if scene.map_loaded:break
 assert scene.map_loaded,(mid,'did not finish loading')
 for npc in scene.npc_shop.npcs():
  if npc.get('pose')!='sit':continue
  seat=next(c for c in scene.map_data['chairs'] if c['id']==npc['seat_id'])
  assert seat['occupied_by']==npc['id'] and seat['facing']==npc['facing']
  from systems.chair_geometry import chair_walking_obstacles
  assert len(chair_walking_obstacles(seat))==3
  p=scene.npc_shop.pos(npc)
  assert [round(p.x),round(p.y)]==seat['seat_anchor']
  scene.camera.follow(*seat['seat_anchor'],scene.map_data['width'],scene.map_data['height'])
  scene.draw()
  assert not scene._draw_error,(mid,'seat position draw failed',scene._draw_error)
  pygame.image.save(screen,str(shots/f'{mid}_{npc["id"]}_actual_render.png'))
 scene.player_menu.open(0)
 for k in range(150):
  scene.draw()
  assert not scene._draw_error,(mid,'character panel redraw',k,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
 pygame.image.save(screen,str(shots/f'{mid}_character_page_actual_render.png'))
 scene.player_menu.return_home();scene.draw()
 assert scene.player_menu.tab==-1 and not scene._draw_error
 scene.player_menu.close()
print('PASS actual Pygame seated character scale, library/classroom rendering, tab 0 repeatedly, seat collisions')
pygame.quit()

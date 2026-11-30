"""Real SDL dummy render: original fixture stays opaque, only player is translucent.
Must execute on Colab with pygame-ce; NO PIL mock counts as this test.
"""
import os,sys,types
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
import pygame
from systems.npc_shop_system import NPCShopSystem
pygame.init(); screen=pygame.display.set_mode((240,260))
fixture=pygame.Surface((100,160),pygame.SRCALPHA)
# opaque high shelf with transparent corners
pygame.draw.rect(fixture,(35,85,155,255),(20,0,60,160))
base_pixel=fixture.get_at((40,40))
class Player:
 def __init__(self):
  self.rect=pygame.Rect(55,70,24,18)
  self.animator=types.SimpleNamespace(get_frame=lambda: pygame.Surface((64,64),pygame.SRCALPHA))
  pygame.draw.rect(self.animator.get_frame(),(230,200,70),(5,5,54,54))
 def draw(self,target,camera_offset=(0,0)):
  ox,oy=camera_offset
  world_left=self.rect.centerx-48; world_top=self.rect.bottom+7-96
  pygame.draw.rect(target,(230,200,70,255),(round(world_left-ox+20),round(world_top-oy+10),56,75))
player=Player()
# Use real player frame mask (nonzero alpha); no geometry mutation.
frame=pygame.Surface((64,64),pygame.SRCALPHA)
pygame.draw.rect(frame,(230,200,70,255),(5,5,54,54))
player.animator=types.SimpleNamespace(get_frame=lambda:frame)
shop=NPCShopSystem.__new__(NPCShopSystem)
shop.scene=types.SimpleNamespace(map_id='qa',player=player,camera=types.SimpleNamespace(x=0,y=0),
    map_data={'furniture':[{'id':'tall_fixture','fade_when_overlapping':True,'depth_y':170}]},
    map_renderer=types.SimpleNamespace(furniture=[(170,fixture,20,30,'tall_fixture')],occluders=[]))
shop._occlusion_dt=1/60;shop._occluder_masks={}
shop._player_occlusion_alpha=255.0;shop._player_overlay_pending=False;shop._player_fade_surface=None
snapshot=player.rect.copy()
shots=Path(os.environ.get('RPG_VISUAL_OUTPUT',str(R/'V989_Actual_SDL_Screens')))
shots.mkdir(parents=True,exist_ok=True)
assert shop._player_behind_tall_object()
for _ in range(60):
 assert shop._prepare_player_transparency()
 screen.fill((10,15,25));shop._draw_tall_object(screen,fixture,20,30,'tall_fixture',{},170)
 shop.draw_player_transparency_overlay(screen)
assert 127<=shop._player_occlusion_alpha<=129,shop._player_occlusion_alpha
assert fixture.get_at((40,40))==base_pixel
assert player.rect==snapshot
# On overlap area, blend over opaque fixture rather than changing fixture itself.
overlap=screen.get_at((74,65))
assert 35<overlap.r<230,overlap
pygame.image.save(screen,str(shots/'SDL_player_translucent_over_opaque_shelf.png'))
player.rect=pygame.Rect(55,192,24,18)
for _ in range(60): shop._prepare_player_transparency()
assert shop._player_occlusion_alpha==255
assert not shop._player_overlay_pending
screen.fill((10,15,25));shop._draw_tall_object(screen,fixture,20,30,'tall_fixture',{},170)
assert screen.get_at((65,65))==base_pixel
pygame.image.save(screen,str(shots/'SDL_shelf_opaque_player_front.png'))
pygame.quit()
print('PASS V989 SDL: hidden player alpha=128, tall object remains 255, body collider unchanged, restore alpha=255')

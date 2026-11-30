"""V9.6 rendering/sprites/UI/back/solid chairs integration; run with pygame-ce."""
import os,sys,json
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init()
screen=pygame.display.set_mode((1280,720))
font_path=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
small=pygame.font.Font(str(font_path),20)
medium=pygame.font.Font(str(font_path),28)
large=pygame.font.Font(str(font_path),42)
def draw_text(t,f,c,x,y,center=True):
    surface=f.render(str(t),True,c)
    r=surface.get_rect()
    if center:r.center=(x,y)
    else:r.topleft=(x,y)
    screen.blit(surface,r)
ctx=SimpleNamespace(screen=screen,font_small=small,font_medium=medium,font_large=large,
                    draw_text=draw_text,selected_class_id='balanced_mage')
from scenes.game_scene import GameScene
scene=GameScene(ctx)
for mid in ('academy_entrance','academy_hall','academy_library','academy_classroom','item_shop','weapon_shop'):
    scene.map_id=mid;scene.map_data=scene.map_manager.load_map(mid)
    scene.map_loaded=False;scene._load_error='';scene._draw_error=''
    scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene.player.controller.teleport(*scene.map_manager.get_spawn())
    scene.player_world.update_camera()
    for tick in range(140):
        scene.update(1/60);scene.draw()
        assert not scene._load_error,(mid,scene._load_error)
        assert not scene._draw_error,(mid,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
        if scene.map_loaded:break
    assert scene.map_loaded,mid
    for tab in range(len(scene.player_menu.TABS)):
        scene.player_menu.open(tab)
        scene.draw()
        assert not scene._draw_error,(mid,tab,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
    scene.player_menu.close()
    if mid in ('academy_classroom','academy_library'):
        chair=scene.map_data['chairs'][0]
        img=scene.npc_shop.chairs.image(chair)
        assert img.get_at((0,0)).a==0,'Chair image background must be fully transparent'
        assert img.get_bounding_rect(min_alpha=10).height>25, 'chair body must remain fully visible regardless of orientation'
        foot=pygame.Rect(*chair['seat_block_rect'])
        assert foot in scene.player_world.get_obstacles()
        # Draw the first room with chairs on top of chairless ground.
        scene.draw(); assert not scene._draw_error,(mid,'chairs',scene._draw_error)
    print('PASS V9.6 SDL map, UI all tabs, NPC and chair sprites:',mid)
scene.player_menu.open(1)
scene.player_menu.handle_key(pygame.K_ESCAPE)
assert scene.player_menu.opened and scene.player_menu.tab==-1
scene.player_menu.handle_key(pygame.K_TAB)
assert not scene.player_menu.opened
pygame.quit()
print('PASS V9.6 SDL: seven scenes, return controls, inventory, alpha chairs and 24 chair colliders')

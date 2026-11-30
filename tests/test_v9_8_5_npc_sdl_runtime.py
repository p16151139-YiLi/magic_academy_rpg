"""V9.8.5 actual Pygame/SDL runtime camera and seated pose smoke (Colab required)."""
import os,sys,json
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from scenes.game_scene import GameScene
from systems.collision_grid import all_world_rects
from ui.font_support import load_cjk_font
pygame.init()
screen=pygame.display.set_mode((1280,720))
fonts=[load_cjk_font(size) for size in (20,28,42)]
def draw_text(text,font,color,x,y,center=True):
    g=font.render(str(text),True,color); rect=g.get_rect()
    if center: rect.center=(round(x),round(y))
    else: rect.topleft=(round(x),round(y))
    screen.blit(g,rect)
ctx=SimpleNamespace(screen=screen,font_small=fonts[0],font_medium=fonts[1],font_large=fonts[2],draw_text=draw_text,selected_class_id='balanced_mage')
shotdir=Path(os.environ.get('RPG_VISUAL_OUTPUT',str(R/'V985_Actual_SDL_Screens')))
shotdir.mkdir(parents=True,exist_ok=True)
scene=GameScene(ctx)
for mid in ('academy_entrance','academy_hall','academy_classroom','academy_library','weapon_shop','item_shop'):
    scene.map_id=mid;scene.map_data=scene.map_manager.load_map(mid)
    scene.map_loaded=False;scene._load_error='';scene._draw_error='';scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.map_manager.get_spawn());scene.player_world.update_camera()
    for frame in range(280):
        scene.update(1/60);scene.draw()
        assert not scene._load_error,(mid,'load',scene._load_error)
        assert not scene._draw_error,(mid,'draw',scene._draw_error)
        if scene.map_loaded:break
    assert scene.map_loaded,(mid,'loading did not finish')
    for frame in range(12):
        scene.update(1/60);scene.draw();assert not scene._draw_error,(mid,'render',scene._draw_error)
    pygame.image.save(screen,str(shotdir/f'ACTUAL_{mid}.png'))
    # Runtime comparison: capture the exact same rendered scene plus the exact
    # gameplay physical rectangles (NOT a hand-estimated tile collision mask).
    layer=pygame.Surface(screen.get_size(),pygame.SRCALPHA)
    ox,oy=scene.camera.x,scene.camera.y
    for x,y,w,h in all_world_rects(scene.map_data):
        pygame.draw.rect(layer,(235,77,67,45),(round(x-ox),round(y-oy),w,h))
        pygame.draw.rect(layer,(244,104,72,175),(round(x-ox),round(y-oy),w,h),1)
    for item in scene.map_data.get('furniture',[]):
        if scene.map_data.get('background_baked_furniture') and not item.get('render_over_baked_background'):
            continue
        if not any(token in item.get('id','') for token in ('shelf','pillar','book')):
            continue
        for bx,by,bw,bh in item.get('collision_rects',[]):
            pygame.draw.rect(layer,(42,241,231,120),
                (round(item['x']+bx-ox),round(item['y']+by-oy),bw,bh))
    shown=screen.copy();shown.blit(layer,(0,0))
    pygame.image.save(shown,str(shotdir/f'ACTUAL_COLLISION_{mid}.png'))
    for n in scene.map_data.get('npcs',[]):
        if n.get('pose')!='sit':continue
        seat=scene.npc_shop.seat_for_npc(n)
        scene.camera.follow(*seat['seat_anchor'],scene.map_data['width'],scene.map_data['height'])
        scene.draw();assert not scene._draw_error,(mid,n['id'],scene._draw_error)
        pygame.image.save(screen,str(shotdir/f'ACTUAL_{mid}_{n["id"]}_sit.png'))
pygame.quit()
print('PASS V9.8.5 REAL SDL: 6 loaded scenes, seated NPCs, no loading/drawing exceptions, saved actual runtime screenshots')

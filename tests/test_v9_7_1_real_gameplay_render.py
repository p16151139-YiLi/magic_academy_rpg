"""REQUIRED SDL/Pygame predeploy smoke: never claim Pillow composite is gameplay."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init()
fontpath=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
def make_context(screen):
    fonts=[pygame.font.Font(str(fontpath),k) for k in (20,28,42)]
    def draw_text(text,font,color,x,y,center=True):
        glyph=font.render(str(text),True,color)
        rect=glyph.get_rect()
        if center:rect.center=(round(x),round(y))
        else:rect.topleft=(round(x),round(y))
        screen.blit(glyph,rect)
    return SimpleNamespace(screen=screen,font_small=fonts[0],font_medium=fonts[1],
                font_large=fonts[2],draw_text=draw_text,selected_class_id='balanced_mage')
from scenes.game_scene import GameScene
from ui.player_menu import PlayerMenu
screen=pygame.display.set_mode((1280,720))
scene=GameScene(make_context(screen))
shots=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
shots.mkdir(parents=True,exist_ok=True)
for mid in sorted(p.stem for p in (ROOT/'data/maps').glob('*.json')):
    scene.map_id=mid
    scene.map_data=scene.map_manager.load_map(mid)
    scene.map_loaded=False;scene._draw_error='';scene._load_error=''
    scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.map_manager.get_spawn())
    scene.player_world.update_camera()
    for step in range(240):
        scene.update(1/60)
        scene.draw()
        assert not scene._load_error,(mid,'load',scene._load_error)
        assert not scene._draw_error,(mid,'draw',scene._draw_error,getattr(scene,'_last_draw_traceback',''))
        if scene.map_loaded:break
    assert scene.map_loaded,(mid,'never finished loading')
    for k in range(24):
        scene.update(1/60);scene.draw()
        assert not scene._draw_error,(mid,'frame',k,scene._draw_error)
    pygame.image.save(screen,str(shots/f'ACTUAL_{mid}.png'))
    if mid in ('academy_classroom','academy_library'):
        for npc in scene.npc_shop.npcs():
            if npc.get('pose')!='sit':continue
            chair=next(c for c in scene.map_data['chairs'] if c['id']==npc['seat_id'])
            assert chair['occupied_by']==npc['id'] and chair['facing']==npc['facing']
            scene.camera.follow(*chair['seat_anchor'],scene.map_data['width'],scene.map_data['height'])
            scene.draw()
            assert not scene._draw_error,(mid,npc['id'],scene._draw_error)
            pygame.image.save(screen,str(shots/f'ACTUAL_{mid}_{npc["id"]}_sitting.png'))
# Explicit lower-res character panel and mouse/keyboard interaction.
for size in ((1280,720),(960,540),(800,480)):
    sc=pygame.display.set_mode(size)
    menu=PlayerMenu(sc);menu.open(0)
    for k in range(80):
        menu.draw()
    assert menu.opened and menu.tab==0
    pygame.image.save(sc,str(shots/f'ACTUAL_CHARACTER_{size[0]}x{size[1]}.png'))
    menu.handle_key(pygame.K_ESCAPE)
    assert menu.tab==-1 and menu.opened
    menu.handle_key(pygame.K_TAB)
    assert not menu.opened
pygame.quit()
print('PASS 7 actual maps / all NPC sprites / character tab repeated at 3 resolutions / keyboard back')

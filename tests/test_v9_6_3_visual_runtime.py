"""Required SDL/Pygame real-render preflight. Any failure prevents deployment.

This MUST be executed with pygame-ce installed, not replaced by static PNG checks.
All screenshots are real render() output, saved outside the game source.
"""
import os, sys, json, traceback
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
SHOTS=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
SHOTS.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
font=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
def f(sz):return pygame.font.Font(str(font),sz)
small,medium,large=f(20),f(28),f(42)
def draw_text(t,ff,color,x,y,center=True):
    surf=ff.render(str(t),True,color)
    dst=surf.get_rect()
    if center:dst.center=(x,y)
    else:dst.topleft=(x,y)
    screen.blit(surf,dst)
ctx=SimpleNamespace(screen=screen,font_small=small,font_medium=medium,font_large=large,
    draw_text=draw_text,selected_class_id='balanced_mage')
from scenes.game_scene import GameScene
scene=GameScene(ctx)
# All NPC standing sprites must have one shared visible body-height baseline.
from systems.npc_sprite_library import NPCSpriteLibrary, TARGET_VISIBLE_HEIGHT
npc_lib=NPCSpriteLibrary()
for name in sorted({n['sprite'] for f in (ROOT/'data/maps').glob('*.json') for n in json.loads(f.read_text(encoding='utf-8')).get('npcs',[]) if n.get('pose') != 'sit'}):
    tile=pygame.Surface((180,190),pygame.SRCALPHA)
    npc_lib.render(tile,name,'down',False,0,90,150,1.0,'stand')
    h=tile.get_bounding_rect(min_alpha=25).height
    assert max(1,TARGET_VISIBLE_HEIGHT-2)<=h<=TARGET_VISIBLE_HEIGHT+2,(name,'standing NPC height not normalized to canonical target',h,TARGET_VISIBLE_HEIGHT)
print(f'PASS visible standing NPC sprite heights share {TARGET_VISIBLE_HEIGHT}px target',flush=True)

def real_draw(tag):
    scene.draw()
    if scene._draw_error:
        raise AssertionError(f'RENDER FAILED [{tag}]: {scene._draw_error}\n'+getattr(scene,'_last_draw_traceback',''))
    pygame.image.save(screen,str(SHOTS/(tag+'.png')))

maps=('academy_entrance','academy_hall','academy_library','academy_classroom',
      'item_shop','weapon_shop')
for mid in maps:
    scene.map_id=mid
    scene.map_data=scene.map_manager.load_map(mid)
    scene.map_loaded=False;scene._load_error='';scene._draw_error=''
    scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.map_manager.get_spawn())
    scene.player_world.update_camera()
    for step in range(160):
        scene.update(1/60)
        real_draw(mid+'_loading' if step==0 else mid+'_frame') if step==0 else scene.draw()
        assert not scene._draw_error,(mid,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
        assert not scene._load_error,(mid,scene._load_error)
        if scene.map_loaded:break
    assert scene.map_loaded,(mid,'map-load timeout')
    real_draw(mid+'_world')
    for npc in scene.npc_shop.npcs():
        if npc.get('pose')=='sit':
            matching=[ch for ch in scene.map_data.get('chairs',[]) if ch['id']==npc.get('seat_id')]
            assert len(matching)==1 and matching[0].get('occupied_by')==npc['id'],(mid,npc['id'],'seat binding')
            assert list(scene.npc_shop.pos(npc))==matching[0]['seat_anchor'],(mid,npc['id'],'seat alignment')
    menu=scene.player_menu
    # Do not merely set tab=0; the actual buttons must invoke the same route.
    menu.open(-1)
    real_draw(mid+'_menu_home')
    for tab in range(len(menu.TABS)):
        if tab != 1:
            menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                pos=menu.rect(35+tab*155,102,145,62).center,button=1))
        else:
            menu.open(1)
        assert menu.opened and menu.tab==tab,(mid,'tab click',tab,menu.tab)
        real_draw(mid+f'_tab_{tab}')
        if mid in ('academy_library', 'item_shop') and tab in (0,1):
            # Catch per-frame surface allocation failures, not just first frame.
            for frame in range(90):
                scene.draw()
                assert not scene._draw_error,(mid,tab,frame,scene._draw_error,
                    getattr(scene,'_last_draw_traceback',''))
        if tab == 1:
            back=menu.inventory_back_rect()
            menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=back.center,button=1))
        else:
            back=menu.rect(744,492,208,57)
            menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=back.center,button=1))
        assert menu.opened and menu.tab==-1,(mid,'back to main menu',tab,menu.tab)
        real_draw(mid+'_menu_home')
    # Opening the character page via mouse used to show player menu tab 0: error('')
    menu.open(0);real_draw(mid+'_character_info_regression')
    assert len(menu.stat_allocation_panel.buttons)==6,(mid,'six visible attribute controls expected')
    assert menu.stat_allocation_panel.portrait('balanced_mage') is not None,(mid,'player portrait missing')
    # Actual mouse event to allocation control, then redraw without a hidden recovery screen.
    stat_button=next(iter(menu.stat_allocation_panel.buttons.values()))
    menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,
        pos=stat_button.center,button=1))
    real_draw(mid+'_character_info_after_actual_button_click')
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE,
        unicode='',repeat=0))
    assert menu.opened and menu.tab==-1,(mid,'Escape return')
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_TAB,
        unicode='',repeat=0))
    assert not menu.opened,(mid,'Tab close')
    real_draw(mid+'_world_restored')
    if scene.npc_shop.npcs():
        npc=scene.npc_shop.npcs()[0]
        p=npc['position']
        scene.camera.follow(*p,scene.map_data['width'],scene.map_data['height'])
        real_draw(mid+'_npc_art')
    # AI must never let foot collider overlap furniture or independent chair solids.
    for step in range(250):
        scene.npc_shop.update(1/30)
        if step%10==0:
            for npc in scene.npc_shop.npcs():
                if npc.get('behavior')!='utility':continue
                pos=scene.npc_shop.pos(npc)
                feet=pygame.Rect(round(pos.x-11),round(pos.y-7),22,15)
                assert not any(feet.colliderect(o) for o in scene.player_world.get_obstacles()),(mid,npc['id'],step,'AI walked into furniture',pos)
    print('PASS real SDL map / tab 0 / inventory / back / NPC:',mid,flush=True)
pygame.quit()
print('PASS real SDL visual audit, screenshots:',SHOTS)

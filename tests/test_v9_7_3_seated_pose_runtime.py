"""Required SDL test: seated pose direction must override stale/utility AI facing."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scenes.game_scene import GameScene
from systems.npc_sprite_library import DIRECTION_MANIFEST, SEATED_ONLY_SPRITES
pygame.init()
fontpath=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
screen=pygame.display.set_mode((1280,720))
fonts=[pygame.font.Font(str(fontpath),k) for k in (20,28,42)]
def draw_text(text,font,color,x,y,center=True):
    glyph=font.render(str(text),True,color);rect=glyph.get_rect()
    if center:rect.center=(round(x),round(y))
    else:rect.topleft=(round(x),round(y))
    screen.blit(glyph,rect)
ctx=SimpleNamespace(screen=screen,font_small=fonts[0],font_medium=fonts[1],font_large=fonts[2],draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
shots=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
shots.mkdir(parents=True,exist_ok=True)
for mid in ('academy_classroom','academy_library'):
    scene.map_id=mid;scene.map_data=scene.map_manager.load_map(mid)
    scene.map_loaded=False;scene._draw_error='';scene._load_error='';scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene.player_menu.close();scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.map_manager.get_spawn());scene.player_world.update_camera()
    for _ in range(240):
        scene.update(1/60);scene.draw()
        assert not scene._load_error,(mid,scene._load_error)
        assert not scene._draw_error,(mid,scene._draw_error,getattr(scene,'_last_draw_traceback',''))
        if scene.map_loaded:break
    assert scene.map_loaded,mid
    # Loading must dispatch by active pose: dedicated seated assets are
    # warmed before gameplay, while seated-only sprites never enter atlas cache.
    seated=[n for n in scene.map_data.get('npcs',[]) if n.get('pose')=='sit']
    for npc in seated:
        seat=scene.npc_shop.seat_for_npc(npc)
        filename=DIRECTION_MANIFEST['sprites'][npc['sprite']]['seated_assets'][seat['facing']]
        assert (npc['sprite'],seat['facing'],filename) in scene.npc_shop.sprites.seated_cache, (mid,npc['id'],'seated asset not preloaded')
        if npc['sprite'] in SEATED_ONLY_SPRITES:
            assert npc['sprite'] not in scene.npc_shop.sprites.cache, (mid,npc['id'],'seated-only sprite entered standing atlas cache')
    original_agent=scene.npc_shop.agent
    seen=[]
    original_render=scene.npc_shop.sprites.render
    def spy(surface,name,direction,moving,frame,x,y,scale=1.0,pose='stand'):
        seen.append((name,direction,moving,pose))
        return original_render(surface,name,direction,moving,frame,x,y,scale,pose)
    scene.npc_shop.sprites.render=spy
    def reject_seated_agent(npc):
        if npc.get('pose')=='sit':
            raise AssertionError('seated NPC must not request an AI agent for facing/movement')
        return original_agent(npc)
    scene.npc_shop.agent=reject_seated_agent
    assert seated,(mid,'no seated NPC test fixture')
    for npc in seated:
        old_behavior=npc.get('behavior');npc['behavior']='utility'
        seat=next(c for c in scene.map_data['chairs'] if c['id']==npc['seat_id'])
        assert seat['occupied_by']==npc['id']
        scene.camera.follow(*seat['seat_anchor'],scene.map_data['width'],scene.map_data['height'])
        scene.npc_shop.draw_npcs(screen)
        match=[v for v in seen if v[0]==npc['sprite'] and v[3]=='sit']
        assert match and match[-1][1]==seat['facing'] and match[-1][2] is False,(mid,npc['id'],seen)
        npc['behavior']=old_behavior
        scene.camera.follow(*seat['seat_anchor'],scene.map_data['width'],scene.map_data['height'])
        scene.draw();assert not scene._draw_error,(mid,npc['id'],scene._draw_error)
        pygame.image.save(screen,str(shots/f'ACTUAL_V976_{mid}_{npc["id"]}_seated.png'))
    scene.npc_shop.sprites.render=original_render;scene.npc_shop.agent=original_agent
pygame.quit()
print('PASS real SDL V9.7.6: pose-aware preload, seated-only atlas exclusion, chair-facing priority, no seated AI movement, actual scene renders')

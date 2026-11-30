"""Run with Pygame/SDL: genuine GameScene.draw() burst shots in four facings.

Snapshots are collected from a temporary isolated player save. The 650px
collision endpoint is logged whether or not it is in the viewport. The
actual map may include walls and thus shorten the beam; this is intentional.
"""
from pathlib import Path
import os,sys,shutil,json,tempfile,math
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from types import SimpleNamespace
from systems import character_progression as progression
from systems.character_progression import CharacterProgression
from scenes.game_scene import GameScene
from systems.burst_alignment import burst_muzzle, burst_direction, BURST_RING_IN_CELL
from ui.font_support import load_cjk_font

OUT=Path(os.environ.get('RPG_BURST_SDL_OUTPUT',str(ROOT/'V9889_BURST_REAL_GAMESCENE_QA')))
OUT.mkdir(parents=True,exist_ok=True)
DIRECTIONS={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}

with tempfile.TemporaryDirectory(prefix='v9889_burst_real_scene_') as tmp:
    save=Path(tmp)/'data/player/player_data.json'
    save.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy(ROOT/'data/player/player_data.json',save)
    progression.PLAYER=save
    progress=CharacterProgression()
    assert progress.complete_beginner_quest()
    progress.gain_exp(300)
    for sid in ('mana_recovery','mental_strength','magic_bolt'):
        for _ in range(2):assert progress.upgrade_skill(sid)=='upgraded'
    assert progress.beginner_skills_maxed()
    assert progress.complete_breakthrough_quest()
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    def write(value,font,color,x,y):
        g=font.render(str(value),True,color)
        screen.blit(g,g.get_rect(center=(int(x),int(y))))
    ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),
        font_medium=load_cjk_font(28),font_large=load_cjk_font(42),
        draw_text=write,selected_class_id='balanced_mage')
    scene=GameScene(ctx)
    art=scene.combat_render.balanced_art
    art.load()
    assert len(art.burst_combat_actors)==48, 'new 4x12 burst actor not loaded'
    assert len(art.burst_beam_fx)==4, 'new 4-dir beam atlas not loaded'
    assert all(len(v)==12 for v in art.burst_beam_fx.values())
    assert len(art.burst_plasma)==6, 'new luminous beam body not loaded'
    report={'engine':'real pygame SDL GameScene.draw','demo_save_only':True,
            'align_version':'V9.8.89',
            'range_px':650,'width_px':72,'facing':{}}
    try:
        for i in range(1000):
            scene.update(1/60)
            if scene._load_error:raise RuntimeError(scene._load_error)
            if scene.map_loaded:break
        else:raise RuntimeError('GameScene map load timed out')
        def capture(filename):
            scene.draw()
            if scene._draw_error:raise RuntimeError(scene._draw_error)
            pygame.image.save(screen,str(OUT/filename))
            return filename
        report['baseline']=capture('01_REAL_GAMESCENE_BASELINE.png')
        for face,(dx,dy) in DIRECTIONS.items():
            # Release the previous casting animation before starting another.
            for i in range(48):scene.update(1/60)
            c=scene.combat_skills
            c.effects.clear();c.pending.clear();c.visual_actions.clear()
            c.action_lock=0;c.cooldowns.clear()
            c.combo=8;c.spirit=50.;c.combo_remaining=2.5
            scene.player.controller.direction=face
            p=scene.player.rect.center
            aim=(p[0]+dx*650,p[1]+dy*650)
            assert c.cast('balanced_burst',position=p,aim=aim,
                obstacles=scene.player_world.get_obstacles(),targets=[]),c.notice
            scene.player.play_skill_animation('balanced_burst',aim=aim,form='ranged')
            for i in range(8):scene.update(1/60)
            preparing=capture('REAL_'+face.upper()+'_CHARGING.png')
            for i in range(13):scene.update(1/60)
            releasing=capture('REAL_'+face.upper()+'_RELEASE.png')
            beams=[fx for fx in c.effects if fx.get('sid')=='balanced_burst']
            if len(beams)!=1:raise AssertionError('No ray effect at '+face)
            fx=beams[0]
            expected_origin=burst_muzzle(p,face)
            error=math.dist(fx['start'],expected_origin)
            assert error<1e-8, f'{face} portal/ray anchor error {error}px'
            assert fx['direction']==burst_direction(face), f'{face} direction mismatch'
            length=math.dist(fx['start'],fx['end'])
            assert length<=650+1e-7
            assert fx['width']==72
            # Keep the normal REAL GameScene screenshot unchanged. A separate
            # annotated image shows the exact gameplay ray origin overlay.
            scene.draw()
            at=(round(fx['start'][0]-scene.camera.x),
                round(fx['start'][1]-scene.camera.y))
            pygame.draw.circle(screen,(255,207,76),at,6,2)
            pygame.draw.line(screen,(255,207,76),
                (at[0]-10,at[1]),(at[0]+10,at[1]),1)
            pygame.draw.line(screen,(255,207,76),
                (at[0],at[1]-10),(at[0],at[1]+10),1)
            pygame.image.save(screen,str(OUT/f'REAL_{face.upper()}_MUZZLE_OVERLAY.png'))
            # Captures the terminal part of any in-world, wall-clipped beam.
            # A 1280x720 viewport often cannot show a full 650px vertical
            # attack simultaneously with the player in its center.
            orig=(scene.camera.x,scene.camera.y)
            scene.camera.x=fx['end'][0]-screen.get_width()/2
            scene.camera.y=fx['end'][1]-screen.get_height()/2
            endpoint=capture('REAL_'+face.upper()+'_ENDPOINT_VIEW.png')
            scene.camera.x,scene.camera.y=orig
            report['facing'][face]={
                'start':fx['start'],'end':fx['end'],'rendered_ray_length_px':length,
                'width_px':fx['width'],'obstacle_clipped':length<649.999,
                'muzzle_anchor_error_px':error, 'actor_portal_cell_center':BURST_RING_IN_CELL[face],
                'charging':preparing,'release':releasing,'end_view':endpoint,
                'actor_uses_dedicated_new_burst_cast':True,
                'beam_uses_separate_new_plasma':True}
        (OUT/'REAL_GAMESCENE_BURST_REPORT.json').write_text(
            json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
        print(json.dumps(report,indent=2,ensure_ascii=False))
    finally:
        pygame.quit()

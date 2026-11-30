"""TRUE SDL/Pygame GameScene.draw frames. A real renderer is mandatory.

Runs on a TEMPORARY save, and uses completion hooks only for skill preview.
This is a test harness, not actual authored quest gameplay or AI imagery.
"""
import os,sys,json,tempfile,shutil
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from types import SimpleNamespace
from systems import character_progression as progression
from systems.character_progression import CharacterProgression
from scenes.game_scene import GameScene
from ui.font_support import load_cjk_font

OUT=Path(os.environ.get('RPG_SKILL_SDL_OUTPUT',str(ROOT/'V9860_REAL_SDL_SKILL_FRAMES')))
OUT.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='magic_v9860_skill_preview_') as tmp:
    test_save=Path(tmp)/'data/player/player_data.json'
    test_save.parent.mkdir(parents=True)
    shutil.copy(ROOT/'data/player/player_data.json',test_save)
    progression.PLAYER=test_save
    progress=CharacterProgression()
    # These are explicit TEST ONLY triggers, not spontaneous in-game unlocks.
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
    ctx=SimpleNamespace(screen=screen, font_small=load_cjk_font(20),
        font_medium=load_cjk_font(28), font_large=load_cjk_font(42),
        draw_text=write, selected_class_id='balanced_mage')
    scene=GameScene(ctx)
    try:
        for i in range(800):
            scene.update(1/60)
            if scene._load_error:raise RuntimeError('LOAD FAILED: '+scene._load_error)
            if scene.map_loaded:break
        else:raise RuntimeError('map not loaded')
        def capture(label):
            screen.fill((0,0,0));scene.draw()
            if scene._draw_error:raise RuntimeError('DRAW FAILED: '+scene._draw_error)
            dst=OUT/label
            pygame.image.save(screen,str(dst))
            return dst.name
        frames=[]
        frames.append(capture('01_REAL_GAME_WORLD.png'))
        scene.player_menu.open(2)
        frames.append(capture('02_REAL_SKILL_TREE_FIRST_PAGE.png'))
        scene.player_menu.skill_tree_panel.page=1
        frames.append(capture('03_REAL_SKILL_TREE_SECOND_PAGE.png'))
        scene.player_menu.close()
        p=scene.player.rect.center;aim=(p[0]+250,p[1])
        scene.combat_skills.cast('magic_bolt',position=p,aim=aim,
            obstacles=scene.player_world.get_obstacles())
        scene.update(1/60)
        frames.append(capture('04_REAL_MAGIC_BOLT.png'))
        scene.combat_skills.effects.clear();scene.combat_skills.pending.clear()
        scene.combat_skills.action_lock=0
        scene.combat_skills.cooldowns.clear()
        scene.combat_skills.cast('balanced_form',position=p)
        scene.combat_skills.cast('balanced_slash',position=p,aim=aim)
        for _ in range(41):scene.update(1/60)
        frames.append(capture('05_REAL_MELEE_FORM.png'))
        scene.combat_skills.action_lock=0
        scene.combat_skills.cooldowns.clear()
        scene.combat_skills.cast('balanced_form',position=p)
        scene.combat_skills.combo=8;scene.combat_skills.spirit=50
        scene.combat_skills.combo_remaining=2.5
        assert scene.combat_skills.cast('balanced_burst',position=p,aim=aim),scene.combat_skills.notice
        for _ in range(21):scene.update(1/60)
        frames.append(capture('06_REAL_MAGIC_BURST.png'))
        result={'status':'GameScene.draw real SDL frames; visual signoff still required',
                'skill_count':19,'frames':frames,'test_save_only':True}
        (OUT/'RUNTIME_RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        pygame.quit()

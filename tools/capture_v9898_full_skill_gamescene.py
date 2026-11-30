"""Capture skill frames from REAL GameScene.draw(), never Pillow composites.

Requires pygame and SDL. Failure in loading, casting, playing, or drawing is
an error; no report is written claiming a skill passed. All saves are isolated.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from PIL import Image
from scenes.game_scene import GameScene
from systems import character_progression as prog
from systems.character_progression import CharacterProgression
from systems.skill_animation_timeline import BALANCED_TIMELINES, MELEE_TIMELINES, RANGED_TIMELINES
from ui.font_support import load_cjk_font

OUT=Path(os.environ.get('RPG_V9898_SDL_OUTPUT',str(ROOT/'V9898_REAL_GAME_FRAMES')))
FACES={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}
# Every ACTIVE skill, including both valid directions of form change.
# 11 distinct active skills; 14 class/variant captures x 4 facings = 56 cases.
SKILL_CASES={
 'melee_mage':[(s,None) for s in ('magic_bolt','melee_empowered_slash',
                  'melee_mana_fortify','melee_defense_conversion','melee_last_stand')],
 'ranged_mage':[(s,None) for s in ('magic_bolt','ranged_meteor','ranged_mana_shield')],
 'balanced_mage':[(s,f) for s,f in (
        ('magic_bolt',None),('balanced_arrow','ranged'),
        ('balanced_burst','ranged'),('balanced_form','melee'),
        ('balanced_form','ranged'),('balanced_slash','melee'))],
}
PASSIVES={'mana_recovery','mental_strength','ranged_focus',
          'ranged_arcane_power','balanced_drive','balanced_spirit',
          'balanced_lifesteal','balanced_haste'}
EXPECTED_ACTIVE={'magic_bolt','melee_mana_fortify','melee_defense_conversion',
 'melee_empowered_slash','melee_last_stand','ranged_meteor','ranged_mana_shield',
 'balanced_form','balanced_arrow','balanced_burst','balanced_slash'}


def prepare_save(path,cls):
    data={'class_id':cls,'class_name':cls,'level':1,'exp':0,
      'exp_to_next_level':100,'gold':0,'hp':200,'max_hp':200,
      'mp':500,'max_mp':500,'base_stats':prog.defaults(cls),
      'unspent_points':0,'allocated_points':0,
      'skill_schema_version':2,'skill_points':0,'skill_levels':{},
      'unlocked_skills':[],'hidden_talents':{}}
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    prog.PLAYER=path
    p=CharacterProgression()
    assert p.complete_beginner_quest(), f'{cls} beginner quest failed'
    assert p.complete_breakthrough_quest(), f'{cls} breakthrough quest failed'
    return p


def tick(scene,seconds):
    for _ in range(round(seconds*60)):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError(scene._load_error)
        if scene._draw_error:raise RuntimeError(scene._draw_error)


def screenshot(scene,name):
    scene.draw()  # The actual Pygame game world, including UI and occlusion
    if not scene.map_loaded or scene._draw_error:
        raise RuntimeError(f'Cannot capture {name}: {scene._draw_error or "not loaded"}')
    path=OUT/name
    pygame.image.save(scene.ctx.screen,str(path))
    with Image.open(path) as im:
        assert im.size==(1280,720),(name,im.size)
        assert im.convert('RGB').getbbox(), f'Blank frame {name}'
    return {'file':name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def release_state(scene):
    combat=scene.combat_skills
    # Each capture is independent and uses its own class's temporary save.
    progress = combat.progress
    player = progress.reload()
    player['hp'] = player['max_hp']
    player['mp'] = player['max_mp']
    progress.save()
    combat.refresh()
    combat.cooldowns.clear();combat.action_lock=0.
    combat.pending.clear();combat.effects.clear();combat.visual_actions.clear()
    combat.buffs.clear();combat.shield=0.;combat.notice=''
    combat.in_combat=0.
    combat.combo=0;combat.combo_remaining=0.;combat.spirit=0.
    combat.spirit_display=0.;combat.spirit_gain_pulse=0.
    combat.spirit_spent_pulse=0.;combat.spirit_decay_fx_cooldown=0.
    scene.player.animator.cancel_action()
    scene.player._balanced_active_skill=None
    scene.player._balanced_transform_remaining=0.
    scene.player._balanced_arrow_remaining=0.
    scene.player._balanced_slash_remaining=0.
    scene.player.combat_visual_active=False
    scene.player._balanced_combat_visual_remaining=0.
    return combat


def validate_coverage():
    from systems.skill_tree import all_skills
    skills=all_skills()
    actual={key for key,v in skills.items() if v['kind']!='passive'}
    passive={key for key,v in skills.items() if v['kind']=='passive'}
    scheduled={skill for cases in SKILL_CASES.values() for skill,_ in cases}
    assert actual==EXPECTED_ACTIVE==scheduled,(actual,scheduled)
    assert passive==PASSIVES,(passive,PASSIVES)
    assert len(actual)==11 and len(passive)==8 and len(skills)==19


def main():
    validate_coverage()
    OUT.mkdir(parents=True,exist_ok=True)
    pygame.init()
    report={'candidate_version':'V9.8.98','method':'Actual SDL GameScene.draw()',
            'simulated_save_only':True,'real_screenshots':[],
            'active_skill_cases':{},'passive_rules':{},
            'all_screenshots_real_game':True,'full_visual_acceptance':False}
    try:
        screen=pygame.display.set_mode((1280,720))
        small,medium,large=(load_cjk_font(n) for n in (20,28,42))
        def draw_text(text,font,color,x,y):
            obj=font.render(str(text),True,color)
            screen.blit(obj,obj.get_rect(center=(int(x),int(y))))
        with tempfile.TemporaryDirectory(prefix='magic_academy_v9898_') as temp:
            for cls,cases in SKILL_CASES.items():
                p=prepare_save(Path(temp)/cls/'player_data.json',cls)
                context=SimpleNamespace(screen=screen,font_small=small,
                   font_medium=medium,font_large=large,draw_text=draw_text,
                   selected_class_id=cls)
                scene=GameScene(context)
                for i in range(1000):
                    scene.update(1/60)
                    if scene._load_error:raise RuntimeError(scene._load_error)
                    if scene.map_loaded:break
                else:raise RuntimeError(f'GameScene failed to load: {cls}')
                report['real_screenshots'].append(screenshot(scene,f'{cls}_BASELINE_REAL.png'))
                # Passives are event-driven, never cast buttons or faux actions.
                for sid in PASSIVES:
                    if scene.combat_skills.skills[sid]['scope'] not in ('all',cls):continue
                    scene.combat_skills.refresh()
                    assert scene.combat_skills._can(sid) is False,(cls,sid)
                    report['passive_rules'][f'{cls}:{sid}']='passive, direct casting rejected'
                for sid,requested_form in cases:
                    for face,(dx,dy) in FACES.items():
                        tick(scene,.6)
                        combat=release_state(scene)
                        if requested_form is not None:
                            combat.form=('ranged' if requested_form=='melee' else 'melee') if sid=='balanced_form' else requested_form
                        scene.player.form=combat.form
                        scene.player.controller.direction=face
                        combat.direction=(dx,dy)
                        if sid=='balanced_burst':
                            combat.refresh()
                            combat.combo=int(combat.val('balanced_burst','min_combo'))+2
                            combat.spirit=30.;combat.spirit_display=30.;combat.combo_remaining=2.5
                        if sid=='melee_last_stand':
                            saved=p.reload();saved['hp']=saved['max_hp']*.12
                            p.save();combat.refresh()
                        x,y=scene.player.rect.center
                        aim=(x+dx*160,y+dy*160)
                        base=f'{cls}_{sid}_{requested_form or "default"}_{face}'
                        before=screenshot(scene,base+'_BEFORE_REAL.png')
                        ok=combat.cast(sid,position=(x,y),aim=aim,
                          obstacles=scene.player_world.get_obstacles(),targets=[])
                        if not ok:raise AssertionError(f'{base} cast: {combat.notice}')
                        scene.player.form=combat.form
                        if not scene.player.play_skill_animation(sid,aim=aim,form=combat.form):
                            raise AssertionError(f'{base} original in-game actor animation failed')
                        if sid=='balanced_form':
                            assert combat.form==requested_form,(base,combat.form)
                        spec=(MELEE_TIMELINES.get(sid) or RANGED_TIMELINES.get(sid)
                              or BALANCED_TIMELINES.get(sid))
                        event=float(spec.event_time if spec else (.04 if sid=='magic_bolt' else .20))
                        tick(scene,max(.02,event-.07))
                        charge=screenshot(scene,base+'_CHARGE_REAL.png')
                        tick(scene,.12)
                        event_capture=screenshot(scene,base+'_EVENT_REAL.png')
                        tick(scene,.20)
                        recover=screenshot(scene,base+'_RECOVER_REAL.png')
                        # Baseline and action cannot be byte-identical. This is
                        # a weak automatic sanity gate, not aesthetic approval.
                        if before['sha256']==charge['sha256']==event_capture['sha256']:
                            raise AssertionError(f'{base}: animation produced identical game frames')
                        report['real_screenshots']+=([before,charge,event_capture,recover])
                        report['active_skill_cases'][base]={
                            'cast_ok':True,'player_action_ok':True,
                            'event_time':event,'form_after':combat.form,
                            'captured':(before['file'],charge['file'],event_capture['file'],recover['file']),
                            'live_fx':[{'kind':f.get('kind'), 'sid':f.get('sid')}
                                       for f in combat.effects],
                            'live_visual_actions':[a.get('sid') for a in combat.visual_actions]}
                if cls=='balanced_mage':
                    # Actual GameScene render of the combat event-driven HUD,
                    # never an image editor's actor+VFX composite.
                    combat=release_state(scene)
                    combat.form='melee';scene.player.form='melee'
                    combat._on_attack_hit('balanced_slash')
                    tick(scene,.14)
                    shot=screenshot(scene,'balanced_spirit_GAIN_REAL.png')
                    report['real_screenshots'].append(shot)
                    combat.combo_remaining=0.
                    combat.spirit=25.;combat.spirit_display=25.
                    tick(scene,.18)
                    shot=screenshot(scene,'balanced_spirit_DECAY_REAL.png')
                    report['real_screenshots'].append(shot)
                    combat=release_state(scene)
                    combat.form='ranged';scene.player.form='ranged'
                    combat.spirit=36.;combat.spirit_display=36.
                    combat.combo=10;combat.combo_remaining=2.5
                    x,y=scene.player.rect.center
                    self_aim=(x+160,y)
                    assert combat.cast('balanced_burst',position=(x,y),aim=self_aim,
                                       obstacles=scene.player_world.get_obstacles(),targets=[])
                    assert scene.player.play_skill_animation('balanced_burst',aim=self_aim,form='ranged')
                    tick(scene,.10)
                    shot=screenshot(scene,'balanced_spirit_SPEND_REAL.png')
                    report['real_screenshots'].append(shot)
                print('Captured real GameScene:',cls,flush=True)
        assert len(report['active_skill_cases'])==56
        assert len(report['real_screenshots'])==3+56*4+3
        report['full_visual_acceptance']=False  # Human-level visual QA cannot be inferred from code or screenshots alone
        (OUT/'V9898_REAL_GAME_REPORT.json').write_text(
            json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        print(f'REAL GameScene.draw(): {len(report["real_screenshots"])} saved frames; 56 casts + 3 battle-spirit frames; visual review still required')
    finally:
        pygame.quit()

if __name__=='__main__':main()

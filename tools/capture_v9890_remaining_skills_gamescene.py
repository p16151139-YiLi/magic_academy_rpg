"""Real Pygame GameScene.draw screenshots, when run on a machine with pygame.

Isolates character progress in a temp save; never edits the user's normal save.
Does NOT declare success unless the actual SDL capture finishes without error.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from scenes.game_scene import GameScene
from systems import character_progression as prog
from systems.character_progression import CharacterProgression
from ui.font_support import load_cjk_font
from systems.skill_animation_timeline import MELEE_TIMELINES,RANGED_TIMELINES

OUT=Path(os.environ.get('RPG_V9890_SDL_OUTPUT',str(ROOT/'V9890_REAL_GAMESCENE_SKILL_QA')))
OUT.mkdir(parents=True,exist_ok=True)
FACE={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}
BY_CLASS={
 'melee_mage':['melee_empowered_slash','melee_mana_fortify','melee_defense_conversion','melee_last_stand'],
 'ranged_mage':['magic_bolt','ranged_meteor','ranged_mana_shield'],
 'balanced_mage':['balanced_form'],
}

def make_progress(path,cls):
 dat={'class_id':cls,'class_name':cls,'level':1,'exp':0,'exp_to_next_level':100,
      'gold':0,'hp':200,'max_hp':200,'mp':500,'max_mp':500,
      'base_stats':prog.defaults(cls),'unspent_points':0,'allocated_points':0,
      'skill_schema_version':2,'skill_points':0,'skill_levels':{},
      'unlocked_skills':[],'hidden_talents':{}}
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(dat,ensure_ascii=False),encoding='utf8')
 prog.PLAYER=path
 p=CharacterProgression()
 assert p.complete_beginner_quest()
 assert p.complete_breakthrough_quest()
 return p

def capture(scene,name):
 scene.draw()
 if scene._draw_error:raise RuntimeError('GameScene.draw failed: '+scene._draw_error)
 path=OUT/name
 pygame.image.save(scene.ctx.screen,str(path))
 return name

def advance(scene,seconds):
 for _ in range(round(seconds*60)):
  scene.update(1/60)
  if scene._draw_error:raise RuntimeError(scene._draw_error)

pygame.init()
try:
 screen=pygame.display.set_mode((1280,720))
 font_small=load_cjk_font(20)
 font_medium=load_cjk_font(28)
 font_large=load_cjk_font(42)
 def draw_text(text,font,color,x,y):
  obj=font.render(str(text),True,color)
  screen.blit(obj,obj.get_rect(center=(int(x),int(y))))
 report={'version':'V9.8.90','engine':'Pygame SDL real GameScene.draw',
         'simulated_save_only':True,'screenshots':[],'skills':{}}
 with tempfile.TemporaryDirectory(prefix='v9890_gameplay_') as tmp:
  for cls,skills in BY_CLASS.items():
   p=make_progress(Path(tmp)/cls/'player_data.json',cls)
   ctx=SimpleNamespace(screen=screen,font_small=font_small,font_medium=font_medium,
                       font_large=font_large,draw_text=draw_text,
                       selected_class_id=cls)
   scene=GameScene(ctx)
   for i in range(1000):
    scene.update(1/60)
    if scene._load_error:raise RuntimeError(scene._load_error)
    if scene.map_loaded:break
   else:raise RuntimeError(f'{cls} loading did not complete')
   report['screenshots'].append(capture(scene,f'{cls}_00_BASELINE_REAL.png'))
   for sid in skills:
    report['skills'][sid]={}
    for face,(dx,dy) in FACE.items():
     advance(scene,1.0)
     combat=scene.combat_skills
     combat.cooldowns.clear();combat.action_lock=0.;combat.pending.clear()
     combat.effects.clear();combat.visual_actions.clear();combat.buffs.clear()
     scene.player.animator.cancel_action()
     scene.player.controller.direction=face
     combat.form='ranged' if cls=='balanced_mage' else combat.form
     scene.player.form=combat.form
     if sid=='melee_last_stand':
      data=p.reload();data['hp']=data['max_hp']*.12;p.save();combat.refresh()
     pt=scene.player.rect.center
     aim=(pt[0]+dx*160,pt[1]+dy*160)
     obstacles=scene.player_world.get_obstacles()
     success=combat.cast(sid,position=pt,aim=aim,obstacles=obstacles,targets=[])
     if not success:raise AssertionError(f'{sid} {face} failed: {combat.notice}')
     scene.player.form=combat.form
     if not scene.player.play_skill_animation(sid,aim=aim,form=combat.form):
      raise AssertionError(f'original player {sid} {face} cast did not play')
     spec=MELEE_TIMELINES.get(sid) or RANGED_TIMELINES.get(sid)
     event=spec.event_time if spec else (.02 if sid=='magic_bolt' else .22)
     advance(scene,max(.02,event-.11))
     before=capture(scene,f'{cls}_{sid}_{face}_CHARGE_REAL.png')
     advance(scene,.15)
     after=capture(scene,f'{cls}_{sid}_{face}_EVENT_REAL.png')
     report['screenshots'].extend((before,after))
     report['skills'][sid][face]={
      'event_time':event,'captured':(before,after),
      'active_visual_actions':[v['sid'] for v in combat.visual_actions],
      'fx_sid':[fx.get('sid') for fx in combat.effects],
      'buffs':list(combat.buffs),
      'original_player_used':True}
 (OUT/'REPORT_V9890_REAL_GAMESCENE.json').write_text(
  json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print('Actual GameScene screenshots:',len(report['screenshots']))
 print('All requested casts returned success. See REPORT_V9890_REAL_GAMESCENE.json')
finally:
 pygame.quit()

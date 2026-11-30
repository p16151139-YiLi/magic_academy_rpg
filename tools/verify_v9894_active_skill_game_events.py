"""Headless 11-active-skill four-facing gameplay-to-animation event test.

No dependency on Pygame. This DOES NOT assert visual game screenshot quality.
"""
import json, tempfile, sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems import character_progression as progress
from systems.combat_skills import CombatSkills
from systems.skill_tree import all_skills
from systems.skill_animation_timeline import MELEE_TIMELINES,RANGED_TIMELINES,BALANCED_TIMELINES

CASES={
 'melee_mage':['magic_bolt','melee_mana_fortify','melee_defense_conversion','melee_empowered_slash','melee_last_stand'],
 'ranged_mage':['magic_bolt','ranged_meteor','ranged_mana_shield'],
 'balanced_mage':['magic_bolt','balanced_form','balanced_arrow','balanced_burst','balanced_slash']}
DIRECTIONS={'right':(1,0),'down':(0,1),'left':(-1,0),'up':(0,-1)}
EXPECTED_SID={"magic_bolt":"magic_bolt_cast"}

def new_player(cls,path):
 data={'class_id':cls,'class_name':cls,'level':1,'exp':0,'exp_to_next_level':100,
 'gold':0,'hp':200,'max_hp':200,'mp':500,'max_mp':500,
 'base_stats':progress.defaults(cls),'unspent_points':0,'allocated_points':0,
 'skill_schema_version':2,'skill_points':0,'skill_levels':{},
 'unlocked_skills':[],'hidden_talents':{}}
 path.write_text(json.dumps(data,ensure_ascii=False),'utf8')
 pp=progress.CharacterProgression();assert pp.complete_beginner_quest()
 assert pp.complete_breakthrough_quest()
 return pp

def verify():
 attempted=0;active=set()
 for cls,sids in CASES.items():
  for sid in sids:
   for face,vec in DIRECTIONS.items():
    with tempfile.TemporaryDirectory() as tmp:
     path=Path(tmp)/'player.json'
     with patch.object(progress,'PLAYER',path):
      pp=new_player(cls,path)
      c=CombatSkills(pp)
      if sid=='melee_last_stand':
       x=pp.reload();x['hp']=x['max_hp']*.12;pp.save();c.refresh()
      if sid=='balanced_burst':
       c.form='ranged';c.combo=int(c.val('balanced_burst','min_combo'))+2
       c.spirit=27.;c.spirit_display=27.;c.combo_remaining=2.5
      if sid=='balanced_arrow':c.form='ranged'
      if sid=='balanced_slash':c.form='melee'
      origin=(200,240);aim=(200+180*vec[0],240+180*vec[1])
      ok=c.cast(sid,position=origin,aim=aim,targets=[],obstacles=[])
      assert ok,(cls,sid,face,c.notice)
      actual_id=EXPECTED_SID.get(sid,sid)
      if sid=='balanced_form':actual_id='balanced_form_to_melee'
      assert any(a['sid']==actual_id for a in c.visual_actions),(sid,face,c.visual_actions)
      if sid=='balanced_burst':
       assert c.combo==0 and c.spirit==0
       assert any(a['sid']=='balanced_spirit_spend' for a in c.visual_actions)
      if sid=='ranged_meteor':
       source=next(a for a in c.visual_actions if a['sid']==sid)
       assert source['anchor']=='world'
       assert tuple(source['pos'])!=origin
      attempted+=1;active.add(sid)
 assert active=={sid for sid,skill in all_skills().items() if skill['kind']!='passive'}
 report={'version':'V9.8.94','active_skills_executed':len(active),
         'direction_specific_successful_gameplay_cast_cases':attempted,
         'gameplay_visual_action_routing':'PASS',
         'requires_game_scene_sdl_validation':True}
 (ROOT/'V9_8_94_ACTIVE_GAME_EVENT_QA.json').write_text(json.dumps(report,indent=2),'utf8')
 print('PASS',len(active),'active gameplay skills across',attempted,'direction/class combinations')
 return report

if __name__=='__main__':verify()

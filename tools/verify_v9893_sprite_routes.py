"""Strict static game asset QA for V9.8.93. Does not claim SDL visual approval."""
from pathlib import Path
import json
from PIL import Image
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.skill_tree import all_skills
ACTIVE={
'magic_bolt':['assets/effects/skills/v9890/magic_bolt_cast_4dir_12.png',
              'assets/effects/skills/v9890/magic_bolt_projectile_12.png'],
'melee_mana_fortify':['assets/effects/skills/v9890/melee_mana_fortify_4dir_12.png'],
'melee_defense_conversion':['assets/effects/skills/v9890/melee_defense_conversion_4dir_12.png'],
'melee_empowered_slash':['assets/effects/skills/v9890/melee_empowered_slash_4dir_12.png'],
'melee_last_stand':['assets/effects/skills/v9890/melee_last_stand_4dir_12.png'],
'ranged_meteor':['assets/effects/skills/ranged_mage/meteor_rain.png',
                 'assets/effects/skills/v9890/ranged_meteor_impact_12.png'],
'ranged_mana_shield':['assets/effects/skills/ranged_mage/mana_shield.png'],
'balanced_form':['assets/effects/skills/v9890/balanced_form_to_melee_vfx_4dir_12.png',
                 'assets/effects/skills/v9890/balanced_form_to_ranged_vfx_4dir_12.png'],
'balanced_arrow':['assets/characters/sprites/balanced_mage/combat_action_ranged.png',
                  'assets/effects/skills/balanced_mage/arrow_projectile_8.png'],
'balanced_burst':['assets/characters/sprites/balanced_mage/burst_cast_actor_4dir_12.png',
                  'assets/effects/skills/balanced_mage/burst_beam_4dir_12.png',
                  'assets/effects/skills/balanced_mage/burst_plasma_new_6.png'],
'balanced_slash':['assets/characters/sprites/balanced_mage/combat_action_melee.png']}
EXPECTED_ROWS={
    'v9890':4,'combat_action_ranged.png':4,'combat_action_melee.png':4,
    'burst_cast_actor_4dir_12.png':4,'burst_beam_4dir_12.png':4,
    'meteor_rain.png':3,'mana_shield.png':3}

def validate():
    skills=all_skills()
    active={k for k,v in skills.items() if v['kind']!='passive'}
    assert set(ACTIVE)==active and len(active)==11
    missing=[];assets=[]
    for sid,paths in ACTIVE.items():
        for path in paths:
            file=ROOT/path
            if not file.exists():missing.append(path);continue
            with Image.open(file) as img:
                assert img.mode=='RGBA',(path,img.mode)
                assert img.getchannel('A').getbbox() is not None,path
                width,height=img.size
            assets.append({'skill':sid,'path':path,'width':width,'height':height})
    assert not missing,missing
    manifest=json.loads((ROOT/'assets/effects/skills/v9893/manifest.json').read_text('utf8'))
    assert len(manifest['skills'])==6
    for path in manifest['skills']:
        with Image.open(ROOT/path) as im:
            assert im.mode=='RGBA' and im.size==(1536,512),path
            for row in range(4):
                for col in range(12):
                    tile=im.crop((col*128,row*128,(col+1)*128,(row+1)*128))
                    bb=tile.getchannel('A').getbbox()
                    assert bb is not None,(path,row,col)
                    assert 2<=bb[0] and bb[2]<=126 and 2<=bb[1] and bb[3]<=126,(path,row,col,bb)
    assert not any((ROOT/'assets/effects/skills/balanced_mage'/n).exists() for n in
                   ('lifesteal_cast.png','spirit_glow.png','haste_glow.png','drive_glow.png'))
    assert (ROOT/'tools/capture_v9893_full_skill_gamescene.py').exists()
    return {'source_version':'V9.8.92','animation_integration_version':'V9.8.93',
            'active_skills_with_attached_assets':len(active),
            'active_animation_files':assets,
            'new_passive_and_spirit_effect_sheets':manifest['skills'],
            'new_effect_frames':6*4*12,'real_game_sdl_test_executed':False,
            'visual_approval':False,'status':'INTEGRATED CANDIDATE ONLY'}

if __name__=='__main__':
    report=validate()
    path=ROOT/'V9_8_93_ANIMATION_QA.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print('PASS static integrity:',report['active_skills_with_attached_assets'],
          'active skills,',report['new_effect_frames'],'new frames')

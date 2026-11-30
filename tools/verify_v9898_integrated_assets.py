"""V9.8.98 integration QA. Real SDL GameScene screenshot is a separate acceptance gate.

Checks the actual runtime manifest, per-direction frames, source readability,
retained approved actor fingerprints, and gameplay-generated sprite IDs.
This does not pretend a Pillow preview is a Pygame screenshot.
"""
from pathlib import Path
from PIL import Image
import hashlib, json, sys, tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems import character_progression as progression
from systems.combat_skills import CombatSkills
from systems.skill_tree import all_skills

EXPECTED_ACTIVE={'magic_bolt','melee_mana_fortify','melee_defense_conversion',
 'melee_empowered_slash','melee_last_stand','ranged_meteor','ranged_mana_shield',
 'balanced_form','balanced_arrow','balanced_burst','balanced_slash'}
EXPECTED_SPIRIT={'balanced_spirit_gain','balanced_spirit_spend','balanced_spirit_decay',
 'balanced_lifesteal','balanced_haste','balanced_drive'}
ACTOR_OWNED={'balanced_arrow','balanced_slash','balanced_burst'}

def check():
    mpath=ROOT/'assets/effects/skills/v9898/manifest.json'
    manifest=json.loads(mpath.read_text('utf8'))
    items=manifest['sheets']+manifest['spirit_sheets']
    ids={x['skill'] for x in items}
    assert len(items)==len(ids), 'duplicate skill effect entries'
    assert len(manifest['sheets'])==14 and len(manifest['spirit_sheets'])==6
    assert {x['skill'] for x in manifest['spirit_sheets']}==EXPECTED_SPIRIT
    assert not (ACTOR_OWNED & ids)
    assert {sid for sid,sk in all_skills().items() if sk['kind']!='passive'}==EXPECTED_ACTIVE
    allframes=0
    ai=0
    for info in items:
        file=ROOT/info['file']; assert file.is_file(), file
        with Image.open(file) as im:
            im.load()
            w,h=info['frame_size'];n=info['frames_per_direction']
            assert im.mode=='RGBA' and im.size==(w*n,h*4),(info['skill'],im.size)
            for face in range(4):
                hashes=[]
                for i in range(n):
                    cell=im.crop((i*w,face*h,(i+1)*w,(face+1)*h))
                    bbox=cell.getchannel('A').getbbox()
                    assert bbox is not None,(info['skill'],face,i)
                    assert 0<=bbox[0] and bbox[2]<=w and bbox[3]<=h
                    hashes.append(hashlib.sha256(cell.tobytes()).hexdigest());allframes+=1
                assert len(set(hashes))>=min(4,n-1),(info['skill'],face)
            assert info['sha256']==hashlib.sha256(file.read_bytes()).hexdigest()
            if 'AI' in info.get('generation_method',''):ai+=1
    text=(ROOT/'systems/remaining_skill_art.py').read_text('utf8')
    assert "ROOT = BASE/'assets/effects/skills/v9898'" in text
    assert "_SPIRIT = {x['skill']:" in text
    assert "if sid in _ACTOR_OWNED:" in text
    assert "_RUNTIME_MANIFEST['spirit_sheets']" in text
    assert "ROOT/'magic_bolt_projectile_12.png'" in text
    assert "SPIRIT_ROOT = ROOT" in text
    assert 'ranged_mana_shield_sustain' in ids
    assert (ROOT/'assets/effects/skills/v9898/magic_bolt_projectile_12.png').is_file()
    # Preserve confirmed character and projectile/beam pixels exactly from prior version.
    approved=json.loads((ROOT/'data/v9891_approved_source_fingerprints.json').read_text('utf8'))
    checked=0
    for rel,sha in approved.items():
        if rel=='systems/combat_skills.py':continue
        file=ROOT/rel
        if file.is_file():
            assert hashlib.sha256(file.read_bytes()).hexdigest()==sha,rel
            checked+=1
    # Ensure gameplay event IDs are still emitted; not just dead image files.
    with tempfile.TemporaryDirectory() as d:
        save=Path(d)/'p.json'
        pd={'class_id':'balanced_mage','class_name':'均衡型法師','level':1,
          'exp':0,'exp_to_next_level':100,'gold':0,'hp':150,'max_hp':150,
          'mp':500,'max_mp':500,'base_stats':progression.defaults('balanced_mage'),
          'unspent_points':0,'allocated_points':0,'skill_schema_version':2,
          'skill_points':0,'skill_levels':{},'unlocked_skills':[],
          'hidden_talents':{}}
        save.write_text(json.dumps(pd,ensure_ascii=False),'utf8')
        with patch.object(progression,'PLAYER',save):
            pg=progression.CharacterProgression()
            assert pg.complete_beginner_quest() and pg.complete_breakthrough_quest()
            combat=CombatSkills(pg)
            combat.form='melee'
            assert combat.cast('balanced_slash',position=(200,200),aim=(200,110))
            assert any(a['sid']=='balanced_haste' for a in combat.visual_actions)
            assert not any(a['sid']=='balanced_burst' for a in combat.visual_actions)
            combat._on_attack_hit('balanced_slash')
            assert any(a['sid']=='balanced_spirit_gain' for a in combat.visual_actions)
    return {'version':'V9.8.98','runtime_effect_sheets':len(manifest['sheets']),
        'event_effect_sheets':len(manifest['spirit_sheets']),
        'integrated_ai_sheets':ai,'sprite_frame_cells_checked':allframes,
        'approved_files_hash_checked':checked,
        'gameplay_event_to_sprite_id':'PASS','runtime_path':'assets/effects/skills/v9898',
        'actual_pygame_gamescene_executed':False,'actual_game_screenshots_captured':False,
        'visual_acceptance':'PENDING REAL SDL GAME RENDER'}

if __name__=='__main__':
    result=check();out=ROOT/'V9_8_98_INTEGRATION_QA.json'
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

"""Strict headless PNG/route QA; NEVER a substitute for Pygame game screenshots."""
import ast, hashlib, json, math, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.skill_tree import all_skills
from systems.skill_animation_timeline import MELEE_TIMELINES,RANGED_TIMELINES,BALANCED_TIMELINES

EXPECTED_ACTIVE={'magic_bolt','melee_mana_fortify','melee_defense_conversion',
 'melee_empowered_slash','melee_last_stand','ranged_meteor','ranged_mana_shield',
 'balanced_form','balanced_arrow','balanced_burst','balanced_slash'}
EXPECTED_ACTIVE_EFFECTS=(EXPECTED_ACTIVE-{'balanced_form','magic_bolt'})|{
 'balanced_form_to_melee','balanced_form_to_ranged','magic_bolt_cast'}
EXPECTED_EXTRA={'ranged_mana_shield_sustain','ranged_staff_cast',
                'mana_recovery_pulse','ranged_focus','ranged_arcane_power'}
EXPECTED_SPIRIT={'balanced_spirit_gain','balanced_spirit_spend','balanced_spirit_decay',
                 'balanced_lifesteal','balanced_haste','balanced_drive'}
FRAMES=12;FACES=('down','left','right','up')

def verify():
 skills=all_skills()
 active={sid for sid,skill in skills.items() if skill['kind']!='passive'}
 passive={sid for sid,skill in skills.items() if skill['kind']=='passive'}
 assert active==EXPECTED_ACTIVE and len(passive)==8,(active,passive)
 m=json.loads((ROOT/'assets/effects/skills/v9894/manifest.json').read_text('utf8'))
 entries=m['sheets']
 fresh={x['skill'] for x in entries}
 assert fresh==EXPECTED_ACTIVE_EFFECTS|EXPECTED_EXTRA,(fresh,EXPECTED_ACTIVE_EFFECTS|EXPECTED_EXTRA)
 assert len(entries)==17
 checked=0;cells=0;all_hash={}
 for info in entries:
    path=ROOT/info['file']
    assert info['directions']==list(FACES)
    assert info['frames_per_direction']==FRAMES
    with Image.open(path) as im:
        assert im.mode=='RGBA' and im.size==(2304,768),(path,im.mode,im.size)
        assert im.getchannel('A').getextrema()[0]==0,path
        hashes=set()
        for row,face in enumerate(FACES):
            for col in range(FRAMES):
                tile=im.crop((col*192,row*192,(col+1)*192,(row+1)*192))
                a=tile.getchannel('A');box=a.getbbox()
                assert box is not None,(path,face,col)
                assert all(k>=1 for k in box[:2]) and box[2]<=191 and box[3]<=191,(path,face,col,box)
                h=hashlib.sha256(tile.tobytes()).hexdigest()
                hashes.add(h);cells+=1
        # Each sequence genuinely progresses; not the same still repeated 12 times.
        assert len(hashes)>=22,(path,len(hashes))
        checked+=1;all_hash[info['skill']]=hashlib.sha256(path.read_bytes()).hexdigest()

 # All effects have distinct skill identity, not one generic ring duplicated.
 assert len(set(all_hash.values()))==len(all_hash)
 # Scale-safe melee reach geometry; no VFX pixels exceed gameplay 100px radius.
 slash=next(x for x in entries if x['skill']=='melee_empowered_slash')
 with Image.open(ROOT/slash['file']) as source:
    world_size=slash['world_size']
    for row in range(4):
        for i in range(12):
            tile=source.crop((i*192,row*192,(i+1)*192,(row+1)*192))
            box=tile.getchannel('A').getbbox()
            # Relative to the 192px actor center; even the worst corner cannot
            # extend beyond 100px at the declared world scale.
            radius=max(math.hypot(x-96,y-96) for x in (box[0],box[2]) for y in (box[1],box[3]))
            assert radius*(world_size/192.) <= 100.1,(row,i,radius,world_size)

 with Image.open(ROOT/'assets/effects/skills/v9894/magic_bolt_projectile_12.png') as im:
    assert im.mode=='RGBA' and im.size==(960,80)
    assert len({hashlib.sha256(im.crop((i*80,0,i*80+80,80)).tobytes()).hexdigest() for i in range(12)})>=10

 for sid in EXPECTED_SPIRIT:
    p=ROOT/'assets/effects/skills/v9893'/(sid+'_4dir_12.png')
    with Image.open(p) as im:assert im.mode=='RGBA' and im.size==(1536,512)
 for p in ('assets/ui/v9893/spirit_fill_12.png','assets/ui/v9893/spirit_tip_12.png',
           'assets/ui/v9893/spirit_track.png'):
    assert (ROOT/p).is_file(),p

 # Verify the *actual code* routes runtime actions to v9894, and the old
 # radial ranged renderer explicitly returns without drawing old sheets.
 source=(ROOT/'systems/remaining_skill_art.py').read_text('utf8')
 assert "assets/effects/skills/v9894" in source
 assert "SPIRIT_ROOT" in source and "balanced_spirit_gain" in source
 assert "_frame_index" in source and "ranged_mana_shield_sustain" in source
 ranged=ast.parse((ROOT/'systems/ranged_skill_art.py').read_text('utf8'))
 cls=next(node for node in ranged.body if isinstance(node,ast.ClassDef) and node.name=='RangedSkillArtwork')
 dr=next(node for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=='draw')
 assert isinstance(dr.body[0],ast.Return),"old ranged VFX path must not draw alongside the new renderer"
 assert "remaining_art.draw_actions" in (ROOT/'systems/combat_skill_renderer.py').read_text('utf8')
 assert "remaining_art.draw_magic_bolt" in (ROOT/'systems/combat_skill_renderer.py').read_text('utf8')
 assert "self.combat_render.draw_effects" in (ROOT/'scenes/game_scene.py').read_text('utf8')

 # Approved original actor PNG and hit logic must remain byte-for-byte unchanged.
 finger=json.loads((ROOT/'data/v9891_approved_source_fingerprints.json').read_text('utf8'))
 for path,sha in finger.items():
    if path=='systems/combat_skills.py':continue # V9.8.93 already added spirit event rules
    assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha,path

 assert all((ROOT/'assets/characters/sprites/balanced_mage'/f).exists() for f in
     ('combat_action_ranged.png','combat_action_melee.png','burst_cast_actor_4dir_12.png'))
 assert set(MELEE_TIMELINES)=={'melee_mana_fortify','melee_defense_conversion','melee_empowered_slash','melee_last_stand'}
 assert set(RANGED_TIMELINES)=={'ranged_meteor','ranged_mana_shield'}
 assert set(BALANCED_TIMELINES)=={'balanced_arrow','balanced_burst','balanced_slash'}

 report={'version':'V9.8.94','input':'uploaded V9.8.92 with V9.8.93 spirit integration preserved',
         'skill_count_active':len(active),'skill_count_passive':len(passive),
         'fresh_4dir_effect_sheets':checked,'new_animated_frames':cells,
         'integrated_spirit_event_4dir_sheets':len(EXPECTED_SPIRIT),
         'spirit_event_animation_frames':len(EXPECTED_SPIRIT)*48,
         'all_active_skill_ids_covered':sorted(active),
         'previous_approved_character_sources_unchanged':True,
         'all_static_asset_checks_passed':True,
         'actual_sdl_game_scene_executed':False,
         'actual_gameplay_screenshot_verified':False,
         'visual_release_status':'NOT_APPROVED_UNTIL_REAL_GAME_RENDER'}
 p=ROOT/'V9_8_94_ALL_SKILL_QA.json'
 p.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print(json.dumps(report,ensure_ascii=False,indent=2))
 return report

if __name__=='__main__':verify()

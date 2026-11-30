"""V9.9.00 offline sprite/identity/event alignment; not an SDL GameScene screenshot."""
import ast, hashlib, json, runpy
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('/mnt/data/magic_academy_v9899_character_sync') if Path('/mnt/data/magic_academy_v9899_character_sync').exists() else None
# Ensure both types of approved combat action are present unchanged in this release.
required={
    'combat_ready_ranged.png':(1,4),
    'combat_ready_melee.png':(1,4),
    'combat_action_ranged.png':(12,4),
    'combat_action_melee.png':(12,4),
    'combat_cast_ranged.png':(8,4),
    'combat_cast_melee.png':(8,4),
    'burst_cast_actor_4dir_12.png':(12,4),
}
char=ROOT/'assets/characters/sprites/balanced_mage'
checks={}
for name,(cols,rows) in required.items():
    p=char/name
    with Image.open(p) as im:
        assert im.mode=='RGBA' and im.width%cols==0 and im.height%rows==0, name
        assert im.getchannel('A').getbbox(),name
    sha=hashlib.sha256(p.read_bytes()).hexdigest()
    if SOURCE is not None:
        assert sha==hashlib.sha256((SOURCE/'assets/characters/sprites/balanced_mage'/name).read_bytes()).hexdigest(), name
    checks[name]=sha

# Read the actual changed draw branch as Python expression and check its outcomes.
player_ast=ast.parse((ROOT/'systems/player_entity.py').read_text('utf8'))
assigns=[n for n in ast.walk(player_ast) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='allow_combat_actor' for t in n.targets)]
assert len(assigns)==1
expr=compile(ast.Expression(assigns[0].value),'<in-game-combat-draw-branch>','eval')
def selection(form,skill,in_action=False,transition=0):
    class Stub: pass
    avatar=Stub();avatar._balanced_transform_remaining=transition
    return bool(eval(expr,{'__builtins__':{}},dict(combat_form=form,active_skill=skill,in_action=in_action,self=avatar)))
assert selection('melee',None)
assert selection('ranged','balanced_arrow',True)
assert selection('ranged','balanced_burst',True)
assert selection('ranged','balanced_form',True,0.4)
assert selection('ranged','balanced_form',True,0.1)
assert selection('melee','balanced_form',True)
assert not selection('ranged',None,False,0), 'ranged inactive must not show permanent bow'

# Reuse pre-existing project's fake pygame ONLY to verify actual code asset routing;
# it renders an offline sample of the sprite, not a fabricated game screenshot.
context=runpy.run_path(str(ROOT/'tools/verify_v9899_character_effect_sync.py'))
RemainingSkillArtwork=context['RemainingSkillArtwork']; Sprite=context['Sprite']; Camera=context['camera']
under=context['_UNDERLAY']
from PIL import Image
class Capture:
    def __init__(self):self.blits=[]
    def blit(self,im,pos):self.blits.append(im.im)
art=RemainingSkillArtwork()
from systems.remaining_skill_art import FACES
for sid in ('balanced_form_to_melee','balanced_form_to_ranged','balanced_spirit_gain','balanced_spirit_spend','balanced_spirit_decay','balanced_lifesteal','balanced_haste','balanced_drive'):
    assert sid in art.EFFECTS,sid
    # Substitute colors in-memory to detect directional row actually chosen.
    perdir=art.EFFECTS[sid][3]
    shades=((232,12,12,255),(12,232,12,255),(12,12,232,255),(232,232,12,255))
    art.frames[sid]=[Sprite(Image.new('RGBA',(art.EFFECTS[sid][1],art.EFFECTS[sid][2]),shades[j])) for j in range(4) for _ in range(perdir)]
    for face in FACES:
        action={'sid':sid,'pos':(420,300),'anchor':'player','direction':'left','elapsed':.12,'duration':.45}
        actor={'skill':'balanced_slash','face':face,'progress':.4,'is_casting':True,'class_id':'balanced_mage'}
        output=Capture()
        art.draw_actions(output,Camera,[action],(420,300),'under' if sid in under else 'front',actor)
        assert len(output.blits)==1,(sid,face,len(output.blits))
        assert output.blits[0].getpixel((0,0))==shades[FACES.index(face)],(sid,face)

report={'version':'V9.9.00', 'actor_asset_hashes_sha256':checks,
        'approved_bow_and_blade_actions_retained':True,
        'ranged_idle_not_swapped_for_permanent_bow':True,
        'form_switch_never_reverts_to_book_sprite_mid_cast':True,
        'balanced_skill_directional_effect_cases':32,
        'actor_once_contract':'passes existing V9.8.99 QA',
        'pygame_GameScene_live_verified':False}
(ROOT/'V9_9_00_BALANCED_ACTOR_EFFECT_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:v for k,v in report.items() if k!='actor_asset_hashes_sha256'},ensure_ascii=False,indent=2))

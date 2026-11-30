"""V9.8.73 reproducible character-pose remaster from the project's own sprites.

Do not cut characters or furniture out of a flattened map. All sources here are
individual transparent character sprite sheets. The lateral frame artwork is
preserved byte-for-byte within its sheets; only the up/down combat rows gain
keyframed torso poses and grounded body weight. The authoring assets, not a
runtime shader or a floating weapon overlay, carry the movement.
"""
from pathlib import Path
from PIL import Image
import json

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'assets/characters/sprites/balanced_mage'
FACES = ('down','left','right','up')

# Individual per-pose rotations: no interpolation at runtime, no repeated
# mechanically translated "idle" frame for front/back battle actions.
SLASH_PITCH = [0, -3, -8, -13, -18, -22, -9, 17, 14, 9, 4, 0]
ARROW_PITCH = [0, 2, 4, 7, 9, 12, 14, 13, 12, -6, -3, 0]
SLASH_LEAN = [0, -1, -2, -3, -4, -5, -2, 4, 4, 2, 1, 0]
ARROW_LEAN = [0, -1, -1, -2, -3, -3, -4, -4, -4, 2, 1, 0]
# Feet and cape retain a fixed world-space contact point while the head and
# weapon arm pivot around the waist.
LEG_SWAY = [0, 1, 2, 2, 1, 0, 0, -2, -1, 0, 0, 0]


def body_action(frame, index, form, face):
    """Keyframe a jointed up/down pose without moving the standing foot anchor."""
    assert frame.size == (160,112)
    phase = SLASH_PITCH if form=='melee' else ARROW_PITCH
    lean = SLASH_LEAN if form=='melee' else ARROW_LEAN
    # Rear view motion is differently authored; the camera must not be given
    # the front-view texture as a substitute for a rear-facing person.
    angle = phase[index] * (0.82 if face=='up' else 1)
    dx = lean[index] * (-1 if face=='up' else 1)
    # Pivot at shoulder/waist band, so feet stay planted while body follows the
    # physical wind-up / release action. A 9px opaque overlap hides the seam.
    upper = frame.copy()
    upper.putalpha(Image.eval(upper.getchannel('A'), lambda v:v))
    upper.paste((0,0,0,0),(0,82,160,112))
    upper = upper.rotate(angle, resample=Image.Resampling.BICUBIC,
                         center=(80,77), expand=False)
    lower = frame.copy()
    lower.paste((0,0,0,0),(0,0,160,74))
    out = Image.new('RGBA',frame.size)
    out.alpha_composite(lower)
    out.alpha_composite(upper,(int(dx),0)) if dx>=0 else out.alpha_composite(upper,(int(dx),0))
    # Weapon follows hand because it belongs to the torso sheet itself.
    # Small contact correction stabilizes feet near the same pixel across cues.
    bbox=out.getchannel('A').getbbox()
    if bbox:
        adjustment=max(-2,min(2,110-bbox[3]))
        if adjustment:
            shifted=Image.new('RGBA',out.size)
            shifted.alpha_composite(out,(0,adjustment))
            out=shifted
    return out


def rewrite_action_sheets():
    for form in ('melee','ranged'):
        f=ART/f'combat_action_{form}.png'
        original=Image.open(f).convert('RGBA')
        assert original.size==(1920,448)
        updated=original.copy()
        # Immutable original front/back rows allow repeatable, idempotent builds.
        reference=Image.open(ROOT/'tools/v9873_reference_frames'/f'{form}_updown_v9872.png').convert('RGBA')
        assert reference.size==(1920,224)
        for row,face in ((0,'down'),(3,'up')):
            for n in range(12):
                rect=(n*160,row*112,(n+1)*160,(row+1)*112)
                row_in_ref=0 if row==0 else 1
                old=reference.crop((n*160,row_in_ref*112,(n+1)*160,(row_in_ref+1)*112))
                new=body_action(old,n,form,face)
                updated.paste(new,rect[:2])
        updated.save(f,optimize=True)


def build_generic_casts():
    """Do not freeze during other balanced skills or reuse attack hit frames."""
    phases=(0,1,2,4,5,4,2,0)
    lean=(0,-2,-3,-4,-2,1,2,0)
    for form in ('melee','ranged'):
        walk=Image.open(ART/f'combat_walk_{form}.png').convert('RGBA')
        assert walk.size==(576,384)
        out=Image.new('RGBA',(8*160,4*112))
        for row,face in enumerate(FACES):
            for n in range(8):
                source=walk.crop((96*phases[n],96*row,96*(phases[n]+1),96*(row+1)))
                cell=Image.new('RGBA',(160,112))
                cell.alpha_composite(source,(32,16))
                # Mild spell focus: actual casting pose/weight shift, not an
                # arrow launch, sword swing, or additional attack hit cue.
                pitch=[0,-3,-5,-8,-5,-3,0,0][n]
                torso=cell.copy()
                torso.paste((0,0,0,0),(0,80,160,112))
                torso=torso.rotate(pitch*(-1 if face in ('up','left') else 1),
                                   resample=Image.Resampling.BICUBIC,center=(80,78))
                legs=cell.copy();legs.paste((0,0,0,0),(0,0,160,72))
                composed=Image.new('RGBA',(160,112));composed.alpha_composite(legs)
                composed.alpha_composite(torso,(lean[n],0))
                out.alpha_composite(composed,(160*n,112*row))
        out.save(ART/f'combat_cast_{form}.png',optimize=True)


def main():
    rewrite_action_sheets()
    build_generic_casts()
    meta={
        'version':'V9.8.73','baseline':'V9.8.72',
        'source':'existing independent transparent character sprite sheets only',
        'facing_order':list(FACES),
        'combat_action':{'cell':[160,112],'frames_per_direction':12,
                         'up_down': 'keyframed jointed torso poses; feet anchored',
                         'left_right':'preserved existing authored animation'},
        'combat_cast':{'cell':[160,112],'frames_per_direction':8,
                       'note':'non-attack skills get separate focus motion'},
        'keyframes':{'balanced_slash':{'index':7,'event_time':.70*7/12},
                     'balanced_arrow':{'index':9,'event_time':.30}},
        'limitations':['Up/down poses are synthesized from the original character sprite; they are not hand-redrawn from scratch.',
                       'SDL gameplay regression must run in a pygame-ce environment.']
    }
    (ART/'v9873_motion_manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Built v9873 up/down poses and non-attack cast sheets')

if __name__=='__main__':main()

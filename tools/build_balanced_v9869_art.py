"""Build independently compositable blue-magic VFX from approved V1 image animations.

Source PNGs include the concept actor; this builder extracts ONLY their electric-
blue magical pixels, so the actual in-game balanced mage is drawn exactly once.
Image crops use a common origin for every frame (no per-frame re-centering).
"""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image

SRC = Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data/Magic_Academy_Balanced_Animation_V1_Review')
DEST = Path(__file__).resolve().parents[1] / 'assets/effects/skills/balanced_mage'
DEST.mkdir(parents=True,exist_ok=True)
CELL=(112,144)

def extract_blue(img,clip):
    rgba=np.array(img.convert('RGBA'))
    red=rgba[:,:,0].astype(np.int16);green=rgba[:,:,1].astype(np.int16);blue=rgba[:,:,2].astype(np.int16)
    saturation = (blue>135)&(blue>red+24)&(green>red+12)
    electric = (blue>180)&(blue>red+34)&(blue>green-3)
    luminous = (blue>220)&(green>155)&(red<210)
    m=(saturation|electric|luminous)&(rgba[:,:,3]>10)
    x0,y0,x1,y1=clip
    permitted=np.zeros(m.shape,dtype=bool);permitted[y0:y1,x0:x1]=True
    m&=permitted
    rgba[:,:,3]=np.where(m,rgba[:,:,3],0).astype('uint8')
    rgba[:,:,:3]=np.where(m[:,:,None],rgba[:,:,:3],0)
    return Image.fromarray(rgba,'RGBA')

def make_one(source, idx):
    file=SRC / source / 'frames' / f'{idx:02d}.png'
    inp=Image.open(file).convert('RGBA')
    if source=='magic_arrow':
        # Arrow/summon VFX only, not the generated demonstration actor.
        clip=(238,0,inp.width,inp.height)
        scale=.275
        crop=(238,0,inp.width,inp.height)
    else:
        clip=(241,0,inp.width,inp.height)
        scale=.286
        crop=(241,0,inp.width,inp.height)
    blue=extract_blue(inp,clip).crop(crop)
    w=max(1,round(blue.width*scale)); h=max(1,round(blue.height*scale))
    blue=blue.resize((w,h),Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',CELL)
    # Consistent pivot and cropping across entire animation.
    canvas.alpha_composite(blue,((CELL[0]-w)//2,(CELL[1]-h)//2))
    return canvas

def save_sheet(name,frames):
    out=DEST/name
    sheet=Image.new('RGBA',(CELL[0]*len(frames),CELL[1]))
    for i,im in enumerate(frames):sheet.alpha_composite(im,(i*CELL[0],0))
    sheet.save(out,optimize=True)
    return str(out)

base=[make_one('bow_to_blade',i) for i in range(8)]
save_sheet('form_bow_to_blade_fx.png',base)
# V1 reverse is the reversed source sequence; label it accordingly.
save_sheet('form_blade_to_bow_fx.png',list(reversed(base)))
# 12-frame timing: the first visibly released arrow is visual frame 9 (0-based),
# matching the existing 0.300s projectile gameplay event in 0.400s total.
src=[make_one('magic_arrow',i) for i in range(8)]
map12=[0,0,1,1,2,2,3,3,3,4,5,7]
save_sheet('arrow_draw_12_fx.png',[src[i] for i in map12])
save_sheet('bow_ready_energy.png',[base[0]])
manifest={
 'source':'Balanced Animation V1 image-generated sprite frames',
 'sources_are_actor_plus_fx':True,
 'game_art_only_blue_fx':True,
 'actor_used':'assets/characters/sprites/balanced_mage',
 'frame_size':list(CELL),
 'bow_to_blade':{'file':'form_bow_to_blade_fx.png','frames':8,'duration':0.42},
 'blade_to_bow':{'file':'form_blade_to_bow_fx.png','frames':8,'duration':0.42,'note':'reverse playback from original; preliminary'},
 'arrow':{'file':'arrow_draw_12_fx.png','frames':12,'duration':0.40,'event_frame_zero_based':9,'event_seconds':0.30,'source_frame_map':map12},
 'idle_bow':{'file':'bow_ready_energy.png','frames':1},
 'notes':'Only the blue energy was extracted. Directional actor poses remain V9.8.68 four-direction game sprite data.'
}
(DEST/'v9869_asset_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))

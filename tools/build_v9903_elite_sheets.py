"""Reproducibly create 3 distinct elite pixel sprite families from existing
approved normal-enemy atlases. Each frame is generated independently;
no flattened world image, game scene, NPC or furniture is cropped.

Requires Pillow and NumPy only at asset-build time, not at game runtime.
All effects are composed within stable 96x96 animation cells.
"""
from pathlib import Path
import json, math
import numpy as np
from PIL import Image, ImageDraw

BASE=Path(__file__).resolve().parents[1]
SOURCE=BASE/'assets/enemies/v9902'
DEST=BASE/'assets/enemies/v9903'
MAP={
 'elite_training_doll': ('training_doll','three-hit reinforced brass doll'),
 'elite_rune_guard': ('rune_wisp','unstable crimson arcane wisp'),
 'elite_forbidden_arcanist': ('shadow_arcanist','gold-and-void forbidden spellcaster'),
}
# Base 6-frame animation is preserved and recomposed as independent 12-frame
# attack timeline: windup(0..2), active(3..9), recover(10..11).
ATTACK_MAP=[0,1,2,3,4,3,4,2,3,4,5,5]


def tone(frame,kind):
    px=np.asarray(frame.convert('RGBA')).copy().astype(np.float32)
    a=px[:,:,3:4]/255.0
    rgb=px[:,:,:3]
    if kind=='elite_training_doll':
        tint=np.array([244,171,103],dtype=np.float32)
        mix=.18
    elif kind=='elite_rune_guard':
        tint=np.array([245,100,170],dtype=np.float32)
        mix=.25
    else:
        tint=np.array([107,61,151],dtype=np.float32)
        mix=.20
    # Only color-shift existing visible pixels, respecting original alpha.
    rgb[:]=np.clip(rgb*(1-mix)+tint*mix,0,255)
    out=px.astype(np.uint8)
    return Image.fromarray(out,'RGBA')


def effect(frame,kind, face, action, k, spell=None):
    w,h=frame.size
    layer=Image.new('RGBA',(w,h),(0,0,0,0))
    d=ImageDraw.Draw(layer)
    # Direction comes from the same row order used for normal enemies.
    dirx,diry= ((0,1),(-1,0),(1,0),(0,-1))[face]
    if kind=='elite_training_doll':
        # Distinct armored elite: new brass shoulder guards, red alert rune,
        # reinforced arms and a sparkling mechanical chest core.
        d.polygon([(20,36),(13,29),(15,24),(26,23),(31,29),(29,38)],fill=(190,143,74,235),outline=(245,214,132,255))
        d.polygon([(67,36),(73,28),(70,23),(61,24),(58,30),(60,37)],fill=(190,143,74,235),outline=(245,214,132,255))
        d.line((39,42,49,42,54,46),fill=(130,47,32,255),width=2)
        d.polygon([(45,22),(48,17),(51,22),(48,27)],fill=(251,74,67,255))
        d.ellipse((43,40,53,50),fill=(80,31,27,220),outline=(246,194,73,255),width=2)
        d.line([(48,40),(48,49)],fill=(255,87,76,255),width=2)
        if action=='attack' and 3<=k<=9:
            # Three discrete slash peaks are associated with actual combo hits.
            peaks=(3,6,8)
            if min(abs(k-p) for p in peaks)<=1:
                phase= min(peaks,key=lambda p:abs(k-p))
                offs={3:-13,6:0,8:12}[phase]
                if dirx:
                    x=48+30*dirx
                    d.arc((x-14,34+offs//4,x+14,66+offs//4),-60,110,fill=(255,194,74,255),width=3)
                    d.arc((x-10,37+offs//4,x+10,63+offs//4),-60,110,fill=(255,237,183,230),width=2)
                else:
                    y=46+24*diry
                    d.arc((31+offs,y-11,67+offs,y+11),180,350,fill=(255,196,74,255),width=3)
                    d.arc((36+offs,y-8,62+offs,y+8),190,340,fill=(255,239,187,245),width=2)
    elif kind=='elite_rune_guard':
        # Deliberately changed silhouette: core perimeter has 4 large pink
        # glyph plates, with unstable orange center and off-axis orbit shards.
        d.ellipse((37,36,60,59),fill=(151,24,56,210),outline=(248,87,89,255),width=2)
        d.polygon([(48,34),(55,47),(48,59),(41,47)],fill=(245,112,41,255),outline=(255,219,101,255))
        for a0 in (0,math.pi/2, math.pi, math.pi*1.5):
            theta=a0 + k*.15
            cx=48+29*math.cos(theta);cy=47+26*math.sin(theta)
            d.polygon([(cx,cy-7),(cx+5,cy),(cx,cy+7),(cx-5,cy)],fill=(157,76,166,235),outline=(255,149,192,255))
        if action=='attack':
            if k in (3,4,8,9):
                # Backward streaks correspond to two real active dash windows.
                for j in range(3):
                    x=48-dirx*(18+j*8)+(-diry)*(j-1)*7
                    y=48-diry*(18+j*8)+(dirx)*(j-1)*7
                    d.line([(x-4,y-3),(x+3,y+4)],fill=(255,90+j*30,133,220),width=2)
            if k in (7,10):
                d.arc((21,20,76,76),25,165,fill=(255,191,101,255),width=2)
    else:
        # Forbidden caster: layered golden shoulder sigils, deep violet halo
        # and an actual animated overhead eye of the forbidden sigil.
        d.arc((23,17,73,70),190,350,fill=(220,177,100,235),width=2)
        d.polygon([(46,11),(50,6),(54,11),(50,16)],fill=(255,193,124,255))
        d.ellipse((42,4,58,20),outline=(200,115,227,255),width=2)
        d.line((50,8,50,17),fill=(244,221,136,255),width=2)
        d.line((45,12,55,12),fill=(244,221,136,255),width=2)
        for sx in (26,69):
            d.polygon([(sx-3,40),(sx,32),(sx+3,40),(sx,48)],fill=(173,115,195,235),outline=(237,188,118,255))
        if action=='attack' and 3<=k<=9:
            if spell=='elite_fan_bolts':
                # A fan of three distinct charged projectile origins.
                t=(k-3)/6
                for phi in (-.36,0,.36):
                    a=math.atan2(diry,dirx)+phi
                    r=18+16*t
                    cx=48+math.cos(a)*r;cy=45+math.sin(a)*r
                    d.ellipse((cx-3,cy-3,cx+3,cy+3),fill=(235,111,251,250),outline=(255,225,184,255))
            else:
                # Terrain-targeted seal: fixed to caster's ground plane. The
                # real target telegraph remains world-anchored in the engine.
                d.ellipse((22,61,74,83),outline=(224,125,248,255),width=2)
                d.ellipse((27,65,69,79),outline=(245,205,137,255),width=2)
                for qx,qy in ((48,60),(72,72),(48,84),(24,72)):
                    d.polygon([(qx,qy-3),(qx+3,qy),(qx,qy+3),(qx-3,qy)],fill=(255,222,175,255))
    # Alpha composition only; base silhouette and pixels remain intact.
    return Image.alpha_composite(frame,layer)


def generate():
    DEST.mkdir(parents=True,exist_ok=True)
    base_meta=json.loads((SOURCE/'manifest.json').read_text(encoding='utf8'))
    metas={}
    for name,(base,description) in MAP.items():
        m=base_meta[base]
        cell_w,cell_h=m['cell']
        assert (cell_w,cell_h)==(96,96)
        metas[name]={
            'base_kind':base,'description':description,
            'cell':[cell_w,cell_h], 'frames':6,'attack_frames':12,
            'attack_phase_counts':[3,7,2],
            'directions':list(m['directions']),
            'foot_anchor':list(m['foot_anchor']),
            'walk_stride_px':m['walk_stride_px'],
            'status':'independent_elite_atlas_programmatic_variant_real_game_sprite_not_gamescene_qa'
        }
        actions=['move','attack']
        for action in actions:
            source=Image.open(SOURCE/m[action]).convert('RGBA')
            variants=([('move',None)] if action=='move' else
                  ([('attack',None)] if name!='elite_forbidden_arcanist' else
                   [('elite_fan_bolts','elite_fan_bolts'),('elite_forbidden_seal','elite_forbidden_seal')]))
            for key,spell in variants:
                frame_ct=6 if action=='move' else 12
                target=Image.new('RGBA',(cell_w*frame_ct,cell_h*4),(0,0,0,0))
                for face in range(4):
                    for index in range(frame_ct):
                        orig_index=index if action=='move' else ATTACK_MAP[index]
                        src=source.crop((orig_index*cell_w,face*cell_h,(orig_index+1)*cell_w,(face+1)*cell_h))
                        img=effect(tone(src,name),name,face,action,index,spell)
                        target.alpha_composite(img,(index*cell_w,face*cell_h))
                file=f'{name}_{key}_4dir_{frame_ct}.png'
                target.save(DEST/file,optimize=True)
                if action=='move': metas[name]['move']=file
                elif spell is None: metas[name]['attack']=file
                else: metas[name].setdefault('attack_variants',{})[key]=file
        if name=='elite_forbidden_arcanist':
            # Default attack is fan for backwards compatibility with renderers
            metas[name]['attack']=metas[name]['attack_variants']['elite_fan_bolts']
    (DEST/'manifest.json').write_text(json.dumps(metas,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return metas

if __name__=='__main__':
    out=generate()
    print('Generated',len(out),'elite manifests and',len(list(DEST.glob('*.png'))),'PNG atlases',DEST)

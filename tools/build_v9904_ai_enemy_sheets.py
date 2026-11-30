"""Package the user-approved AI enemy ACTION sprites into deterministic 4-direction game atlases.

Eight normal source sheets have 6 columns x 8 illustrated rows (move down/L/R/up,
attack down/L/R/up), with AI-authored nonuniform vertical spacing. Three elite
sources have 6 columns x 4 rows (attack down/L/R/up). Original art is
archived byte-for-byte; this builder only extracts cells, cleans source mattes
and packs gameplay frames. No new drawn effects are synthesized.
"""
from __future__ import annotations
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter1d, label, find_objects, binary_dilation
import numpy as np
import json, shutil

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'assets/enemies/v9904'
NAMES={
 'mana_slime':'魔法藍紫史萊姆八向攻擊動畫圖集.png',
 'training_doll':'魔法訓練木偶八方向動作精靈表.png',
 'runaway_grimoire':'紫霧魔典逃亡者動畫精靈表.png',
 'rune_wisp':'符文靈晶精靈八向攻擊動畫圖集.png',
 'stone_sentinel':'石甲哨兵_行走與重擊動作精靈表.png',
 'shadow_arcanist':'影之秘術師八向施法動畫圖集.png',
 'crystal_hound':'紫晶獵犬奔襲攻擊精靈圖集.png',
 'ancient_construct':'遠古符文機械魔像精靈表.png',
}
ELITES={
 'elite_training_doll':'木偶魔像六連擊像素動畫腳本.png',
 'elite_rune_guard':'紫晶符文守衛攻擊動畫精靈表.png',
 'elite_forbidden_arcanist':'紫晶禁術法師施法動畫精靈表格.png',
}
DIRS=['down','left','right','up']
BIG={'stone_sentinel','crystal_hound','ancient_construct'}


def row_boundaries(source):
    """Find transparent gutters between 8 separately illustrated rows."""
    a=np.asarray(source.getchannel('A'))
    projection=gaussian_filter1d((a>130).sum(axis=1).astype(float),sigma=5)
    dense=projection>24
    transitions=np.diff(np.r_[0,dense.astype(np.int8),0])
    regions=[(int(lo),int(hi)) for lo,hi in zip(np.flatnonzero(transitions==1),np.flatnonzero(transitions==-1)) if hi-lo>15]
    if len(regions)!=8:
        raise ValueError(f'AI sheet row layout unexpected: {regions}')
    # Tight art bands with a small alpha fringe guard keep bottom rows at
    # the same visual scale as the first row, despite AI page margins.
    return [(max(0,lo-14),min(source.height,hi+14)) for lo,hi in regions]


def _remove_matte(sprite, *, high=80, grey_matte=False):
    pixels=np.array(sprite.convert('RGBA'),dtype=np.uint8)
    alpha=pixels[:,:,3].astype(int)
    rgb=pixels[:,:,:3].astype(int)
    keep=(alpha>=high)
    if grey_matte:
        lo=rgb.min(axis=2); saturation=rgb.max(axis=2)-lo
        keep &= ~((lo>=153)&(saturation<65))
    # Prefer subject and immediate attack trails to faint disconnected
    # blobs inherited from AI background artifacts. Only remove tiny islands.
    lab,count=label(keep,np.ones((3,3),dtype=bool))
    for i,sl in enumerate(find_objects(lab),start=1):
        if sl is not None and np.count_nonzero(lab[sl]==i)<11:
            keep[lab==i]=False
    keep=binary_dilation(keep,iterations=1)
    pixels[:,:,3]=np.where(keep,alpha,0).astype(np.uint8)
    return Image.fromarray(pixels,'RGBA')


def _pack(cells, size, frames):
    atlas=Image.new('RGBA',(size*frames,size*4),(0,0,0,0))
    # Crop source to keep original body animation and no invented attack VFX.
    for row in range(4):
        for i in range(frames):
            source=cells[row][i]
            target_w=round(size*.79)
            scale=min(target_w/source.width,round(size*.80)/source.height)
            new_w=max(1,round(source.width*scale));new_h=max(1,round(source.height*scale))
            im=source.resize((new_w,new_h),Image.Resampling.LANCZOS)
            # All frames share feet/bottom alignment (rather than bbox centering).
            dx=i*size+(size-new_w)//2
            dy=row*size+round(size*.89)-new_h
            atlas.alpha_composite(im,(dx,dy))
    return atlas


def _eight_rows(source,kind):
    bounds=row_boundaries(source)
    frames=[[None]*6 for _ in range(8)]
    for row in range(8):
        # Use transparent gutters instead of the old fixed 181px crop pitch.
        top,bottom=bounds[row]
        for col in range(6):
            left=max(0,181*col-2);right=min(1086,181*(col+1)+2)
            crop=source.crop((left,top,right,bottom))
            frames[row][col]=_remove_matte(crop, high=95 if kind=='crystal_hound' else 75,
                                      grey_matte=(kind=='crystal_hound'))
    return frames


def _elite_attack(source,kind):
    # The new elite generator was explicitly prompted for 4x6 directional attack frames.
    result=[]
    for direction in range(4):
        line=[]
        for frame in range(6):
            sprite=source.crop((frame*256,direction*256,(frame+1)*256,(direction+1)*256))
            line.append(_remove_matte(sprite,high=175 if kind=='elite_rune_guard' else 90,
                                      grey_matte=(kind=='elite_rune_guard')))
        result.append(line)
    return result


def build(source_dir=None,out=OUT):
    out=Path(out)
    # Self-contained after ZIP export: rebuild from included original PNGs.
    source_dir=Path(source_dir) if source_dir is not None else out/'original_source'
    out.mkdir(parents=True,exist_ok=True)
    originals=out/'original_source';originals.mkdir(exist_ok=True)
    manifest={}
    for kind,name in NAMES.items():
        raw=source_dir/name
        if not raw.is_file():raise FileNotFoundError(raw)
        if raw.resolve()!=(originals/name).resolve():
            shutil.copy2(raw,originals/name)
        source=Image.open(raw).convert('RGBA')
        if source.size!=(1086,1448):raise ValueError(f'{name}: {source.size}')
        grid=_eight_rows(source,kind)
        size=160 if kind in BIG else 128
        manifest[kind]={
            'cell':[size,size], 'frames':6, 'attack_frames':6,
            'attack_phase_counts':[3,2,1], 'directions':DIRS,
            'foot_anchor':[size//2,round(size*.89)],
            'walk_stride_px':15 if kind in BIG else 10,
            'move':kind+'_move_4dir_6.png',
            'attack':kind+'_attack_4dir_6.png',
            'original_source':'original_source/'+name,
            'status':'AI-generated body animation (move+attack), headless atlas QA only',
        }
        for action,offset in (('move',0),('attack',4)):
            atlas=_pack(grid[offset:offset+4],size,6)
            atlas.save(out/manifest[kind][action],optimize=True)
    # Use the SAME AI-generated elite body for move and attack, otherwise
    # the previous procedural elite body visibly morphs at attack time.
    # Generated six-pose attack is held across 12 phase slots for combo timing.
    frame_holds=[0,0,1,2,3,3,4,4,4,4,5,5]
    for kind,name in ELITES.items():
        raw=source_dir/name
        if not raw.is_file():raise FileNotFoundError(raw)
        if raw.resolve()!=(originals/name).resolve():
            shutil.copy2(raw,originals/name)
        src=Image.open(raw).convert('RGBA')
        if src.size!=(1536,1024):raise ValueError(f'{name}: {src.size}')
        cells=_elite_attack(src,kind)
        size=128
        # preserve attack active phase placement while showing original artist frames
        expanded=[[row[i] for i in frame_holds] for row in cells]
        anim=_pack(expanded,size,12)
        attack_file=kind+'_attack_4dir_12.png'
        anim.save(out/attack_file,optimize=True)
        # The early generated frames show neutral/weight-shift poses. Their
        # reused sequence is intentionally modest, not a manufactured walk.
        move_file=kind+'_move_4dir_6.png'
        move_index=[0,1,2,1,0,5]
        move_cells=[[row[i] for i in move_index] for row in cells]
        _pack(move_cells,size,6).save(out/move_file,optimize=True)
        manifest[kind]={
          'cell':[size,size], 'frames':6, 'attack_frames':12,
          'attack_phase_counts':[3,7,2], 'directions':DIRS,
          'foot_anchor':[size//2,round(size*.89)],'walk_stride_px':10,
          'move':move_file,'attack':attack_file,
          'original_source':'original_source/'+name,
          'status':'same AI-generated body for move and attack; held frames preserve 12-step combo timing',
        }
        if kind=='elite_forbidden_arcanist':
            # Two attacks share approved caster pose; actual projectile/ground
            # spells remain two distinct gameplay hit types.
            manifest[kind]['attack_variants']={
               'elite_fan_bolts':attack_file,
               'elite_forbidden_seal':attack_file,
            }
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return manifest


if __name__=='__main__':
    print(f'Built {len(build())} enemies')

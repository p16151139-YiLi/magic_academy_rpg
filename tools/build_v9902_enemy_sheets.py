"""Rebuild enemy 4-direction move/attack sheets from eight ORIGINAL sprite atlases.

The source illustrations are six columns by eight *illustrated* rows, but
were not packed at 181px pitch. Their effective content pitch is approximately
171x165 with an offset. This crop rect is checked against original art, unlike
V9.9.01's naive equal-grid slicing that truncated last attack rows and caused
strong left/up movement between frames.

No generated or replaced monster designs, no background art, no resynthesized
characters. Output cell size has extra padding to keep FX inside each frame.
"""
from __future__ import annotations
from pathlib import Path
from PIL import Image
import json
import numpy as np
from scipy import ndimage as ndi

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / 'assets/enemies/v9902'
SOURCES = {
    'mana_slime':'魔法史萊姆八向攻擊動畫圖集.png',
    'training_doll':'魔法訓練人偶動作精靈表.png',
    'runaway_grimoire':'失控魔法書八向攻擊精靈圖.png',
    'rune_wisp':'符文魔靈魔法攻擊精靈圖表.png',
    'stone_sentinel':'遺跡石像守衛像素動畫圖集.png',
    'shadow_arcanist':'幽影術士八向攻擊動畫精靈圖.png',
    'crystal_hound':'魔晶獵犬八向攻擊動畫圖集.png',
    'ancient_construct':'遠古奧術構裝體攻擊動畫圖集.png',
}
LARGE = {'stone_sentinel','crystal_hound','ancient_construct'}
SOURCE_LEFT=32
SOURCE_TOP=50
SOURCE_PITCH_X=171
SOURCE_PITCH_Y=165
DIRECTIONS=('down','left','right','up')


def _frame(source, col, row, size, kind):
    box=(SOURCE_LEFT+col*SOURCE_PITCH_X,
         SOURCE_TOP+row*SOURCE_PITCH_Y,
         SOURCE_LEFT+(col+1)*SOURCE_PITCH_X,
         SOURCE_TOP+(row+1)*SOURCE_PITCH_Y)
    crop=source.crop(box).convert('RGBA')
    # Drop the near-transparent blue/chroma cloud from the AI source; the
    # crystal hound source alone has an off-white matte of alpha ~90.
    arr=np.asarray(crop).copy()
    if kind == 'crystal_hound':
        # Hound source was supplied over a translucent grey-white MATTE.
        # Segment the purple-blue body, then close/fill internal crystal
        # highlights so removing the matte does not punch holes in its face.
        rgb=arr[:,:,:3].astype(np.int16)
        light=rgb.min(axis=2)
        saturation=rgb.max(axis=2)-light
        foreground=(arr[:,:,3]>140)&((light<180)|(saturation>45))
        foreground=ndi.binary_fill_holes(ndi.binary_closing(
            foreground,structure=np.ones((9,9),dtype=bool)))
        arr[:,:,3]=np.where(foreground,arr[:,:,3],0)
    else:
        arr[:,:,3]=np.where(arr[:,:,3]>=20,arr[:,:,3],0)
    # Ignore narrow, disconnected effect fragments along the TOP seam.
    # They belong to the previous sprite row in the original AI atlas.
    if row>=4:
        binary=arr[:,:,3]>55
        labels,count=ndi.label(binary,structure=np.ones((3,3),dtype=bool))
        for idx,obj in enumerate(ndi.find_objects(labels),1):
            if obj is None:continue
            yr,xr=obj
            area=int(np.count_nonzero(labels[obj]==idx))
            if yr.start==0 and yr.stop<=30 and xr.stop-xr.start>=20 and area>=200:
                arr[labels==idx,3]=0
    # Attack rows 2-4 in the source inherit a narrow strip from the
    # preceding illustrated row; eliminate that cross-cell ghost image.
    # Body centers start well below this narrow border in all eight originals.
    if row >= 5:
        arr[:24,:,3]=0
    crop=Image.fromarray(arr,'RGBA')
    inner=round(size*0.76)
    scaled=crop.resize((inner,round(inner*SOURCE_PITCH_Y/SOURCE_PITCH_X)),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(size,size),(0,0,0,0))
    result.alpha_composite(scaled,((size-scaled.width)//2,(size-scaled.height)//2))
    return result


def build(root=ROOT):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    originals=root/'original_source';originals.mkdir(exist_ok=True)
    manifest={}
    for kind,name in SOURCES.items():
        source=Image.open(originals/name).convert('RGBA')
        if source.size!=(1086,1448):
            raise ValueError(f'original art size changed for {name}: {source.size}')
        size=128 if kind in LARGE else 96
        manifest[kind]={
            'cell':[size,size], 'frames':6,'directions':list(DIRECTIONS),
            'move':f'{kind}_move_4dir_6.png',
            'attack':f'{kind}_attack_4dir_6.png',
            'original_source':f'original_source/{name}',
            'foot_anchor':[size//2,round(size*.72)],
            'walk_stride_px':10 if kind not in LARGE else 15,
            'status':'repacked_from_original_8row_art_technical_QA_pending_game_scene',
        }
        for animation,row_offset in (('move',0),('attack',4)):
            atlas=Image.new('RGBA',(6*size,4*size),(0,0,0,0))
            for face in range(4):
                for col in range(6):
                    sprite=_frame(source,col,face+row_offset,size,kind)
                    atlas.alpha_composite(sprite,(col*size,face*size))
            atlas.save(root/manifest[kind][animation],optimize=True)
    (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return manifest


if __name__=='__main__':
    print(f'{len(build())} enemies, 16 atlases generated from originals.')

"""Rebuild the 3 playable mage atlases from the THREE user-approved 4x10 poses.

Source files are external art references, NOT included in the compact game ZIP:
  平衡法師四向動畫精靈表.png
  藍金戰鬥法師四向動作精靈表.png
  銀紫星輝遠程法師精靈圖表.png

The input is NOT a precise atlas: pose centers drift, and some backgrounds have
low-alpha colored noise. We isolate complete subject components for each row,
then use a single scale per profession and a stable boot/feet origin.

Runtime uses only the generated PNGs; Pillow/OpenCV are BUILD dependencies.
"""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
    'balanced_mage':'平衡法師四向動畫精靈表.png',
    'melee_mage':'藍金戰鬥法師四向動作精靈表.png',
    'ranged_mage':'銀紫星輝遠程法師精靈圖表.png',
}
DIRECTIONS=('down','left','right','up')
FRAME=64


def isolate_poses(image:Image.Image, role:str):
    """Read 10 distinct figures in each of 4 rows; nominal cell cuts are WRONG."""
    arr=np.array(image.convert('RGBA'))
    height,width=arr.shape[:2]
    threshold={'balanced_mage':130,'melee_mage':90,'ranged_mage':120}[role]
    all_rows=[]
    for row in range(4):
        y0=round(row*height/4);y1=round((row+1)*height/4)
        raw=arr[y0:y1]
        n,labels,stats,centroids=cv2.connectedComponentsWithStats(
            (raw[:,:,3]>threshold).astype('uint8'),8)
        main=[i for i in range(1,n) if int(stats[i,cv2.CC_STAT_AREA])>6000]
        if len(main)!=10:
            raise ValueError(f'{role}/{DIRECTIONS[row]}: expected 10 complete subjects, got {len(main)}')
        main.sort(key=lambda i:float(centroids[i,0]))
        poses=[]
        for i in main:
            component=(labels==i).astype('uint8')
            # Recover soft contour edges without leaking other figures / noise.
            extended=cv2.dilate(component,np.ones((3,3),dtype='uint8'),iterations=1)
            x,y,w,h,_=stats[i]
            left=max(0,int(x)-2);top=max(0,int(y)-2)
            right=min(width,int(x+w)+2);bottom=min(y1-y0,int(y+h)+2)
            cut=raw[top:bottom,left:right].copy()
            selected=extended[top:bottom,left:right]
            orig_alpha=cut[:,:,3].copy()
            cut[:,:,3]=np.where((selected>0)&(orig_alpha>=35),orig_alpha,0)
            # Protect a transparent canvas from undefined pixels.
            cut[cut[:,:,3]==0,:3]=0
            ys,xs=np.where(cut[:,:,3]>80)
            if not len(xs):raise ValueError(f'Empty pose {role}/{row}/{i}')
            # Use lower legs/boots rather than capes or staffs to align feet.
            lower=ys>=ys.max()-10
            feet_x=float(np.median(xs[lower])) if lower.any() else float(np.median(xs))
            feet_y=float(ys.max())
            poses.append((Image.fromarray(cut,'RGBA'),feet_x,feet_y))
        all_rows.append(poses)
    return all_rows


def standardize_subjects(poses,role):
    max_height=max(p[0].height for line in poses for p in line)
    # Maintain one consistent scale throughout the profession and every pose.
    scale=60.0/max_height
    results=[]
    for line in poses:
        frames=[]
        for cut,boot_x,boot_y in line:
            dst_size=(max(1,round(cut.width*scale)),max(1,round(cut.height*scale)))
            scaled=cut.resize(dst_size,Image.Resampling.LANCZOS)
            x=round(32-boot_x*scale)
            y=round(62-boot_y*scale)
            canvas=Image.new('RGBA',(64,64),(0,0,0,0))
            canvas.alpha_composite(scaled,(x,y))
            # Avoid clipping a staff/cape at the frame boundary after anchoring.
            bbox=canvas.getchannel('A').getbbox()
            if bbox is not None:
                correction=(2-bbox[0]) if bbox[0]<2 else ((62-bbox[2]) if bbox[2]>62 else 0)
                if correction:
                    corrected=Image.new('RGBA',(64,64),(0,0,0,0))
                    corrected.alpha_composite(canvas,(correction,0))
                    canvas=corrected
            frames.append(canvas)
        results.append(frames)
    return results


def draw_magic_sword(tile:Image.Image,direction:str,phase:float):
    """Small hand-held blue blade for the close-combat model, absent in raw poses."""
    overlay=Image.new('RGBA',(64,64),(0,0,0,0))
    d=ImageDraw.Draw(overlay)
    # Cross-guard, icy blade and dark outline. Hand points deliberately differ.
    if direction=='down':
        hand=(22,44);tip=(13,57)
    elif direction=='left':
        hand=(32,44);tip=(16,50)
    elif direction=='right':
        hand=(44,43);tip=(58,49)
    else:
        hand=(45,43);tip=(54,54)
    shift=int(round(math.sin(phase)*1.0))
    hand=(hand[0],hand[1]+shift);tip=(tip[0],tip[1]+shift)
    d.line([hand,tip], fill=(25,30,74,255),width=5)
    d.line([hand,tip], fill=(60,146,254,250),width=3)
    d.line([hand,tip], fill=(214,243,255,255),width=1)
    # Grip / gold hilt.
    d.ellipse((hand[0]-2,hand[1]-2,hand[0]+2,hand[1]+2),fill=(212,165,76,255))
    tile.alpha_composite(overlay)
    return tile


def shift(tile,dx=0,dy=0):
    out=Image.new('RGBA',(64,64),(0,0,0,0))
    out.alpha_composite(tile,(int(dx),int(dy)))
    return out


def tint_alpha(tile,color,amount):
    """Tint ONLY existing non-transparent pixels, preserving original silhouette."""
    rgba=np.asarray(tile).copy()
    if amount:
        a=rgba[:,:,3].copy()
        rgb=rgba[:,:,:3].astype('float32')
        rgba[:,:,:3]=np.clip(rgb*(1-amount)+np.asarray(color)*amount,0,255).astype('uint8')
        rgba[:,:,3]=a
    return Image.fromarray(rgba,'RGBA')


def basic_role_action(poses,role,state,direction):
    """Provisional 2D reaction posing; *not* new hand-drawn action keyframes."""
    source=poses[DIRECTIONS.index(direction)]
    if state=='attack':
        idxs=[0,4,5,6,7,0]
        shifts=[(0,0),(-1,0),(-2,0),(2,-1),(1,0),(0,0)]
    elif state=='cast':
        idxs=[0,1,2,3,1,0]
        shifts=[(0,0),(0,-1),(0,-2),(0,-2),(0,-1),(0,0)]
    else:
        idxs=[0,1,0]
        shifts=[(0,0),(-2,1),(0,0)]
    frames=[]
    for i,(ind,(dx,dy)) in enumerate(zip(idxs,shifts)):
        base=source[ind].copy()
        base=shift(base,dx,dy)
        overlay=Image.new('RGBA',(64,64),(0,0,0,0))
        d=ImageDraw.Draw(overlay)
        if state=='attack' and i in (2,3,4):
            color=(117,205,255,190) if role!='ranged_mage' else (193,151,255,150)
            if direction=='down': bbox=(7,30,51,59); angles=(15,130)
            elif direction=='up': bbox=(8,12,55,44);angles=(180,310)
            elif direction=='left':bbox=(0,17,40,56);angles=(65,230)
            else:bbox=(23,17,63,56);angles=(300,470)
            d.arc(bbox,*angles,fill=color,width=2)
        elif state=='cast' and i in (2,3,4):
            c=(108,214,255,220) if role=='balanced_mage' else ((186,158,255,210) if role=='ranged_mage' else (250,209,106,210))
            # Light pulses around emblem/hand, not finished skill VFX.
            points=(((13,33),(49,30)) if direction in ('down','up') else ((12,25),(51,32)))
            for j,(x,y) in enumerate(points):
                d.line([(x,y-3),(x,y+3)],fill=c,width=1)
                d.line([(x-3,y),(x+3,y)],fill=c,width=1)
        elif state=='hurt' and i==1:
            base=tint_alpha(base,(255,153,162),0.4)
        base.alpha_composite(overlay)
        frames.append(base)
    return frames


def save_sheet(frames,where):
    rows=len(frames);cols=len(frames[0]);sheet=Image.new('RGBA',(64*cols,64*rows),(0,0,0,0))
    for r,line in enumerate(frames):
        for c,frame in enumerate(line):
            sheet.alpha_composite(frame,(64*c,64*r))
    where.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(where,optimize=True)
    return sheet


def build(source_dir:Path,output_dir:Path):
    atlas={}
    for role,filename in SOURCES.items():
        src=source_dir/filename
        if not src.is_file():raise FileNotFoundError(f'Missing source: {src}')
        art=Image.open(src)
        poses=standardize_subjects(isolate_poses(art,role),role)
        if role=='melee_mage':
            poses=[[draw_magic_sword(f.copy(),DIRECTIONS[d],j*.56)
                    for j,f in enumerate(line)] for d,line in enumerate(poses)]
        for state,count,start in [('idle',4,0),('walk',6,4)]:
            sheet=save_sheet([line[start:start+count] for line in poses],output_dir/role/(state+'.png'))
            atlas[(role,state)]=sheet
        # Derive *basic, clearly labeled* reaction poses from these actual frames.
        for state in ('attack','cast','hurt'):
            # Avoid double-weapon overlays: the melee base already carries a sword.
            # 'basic_role_action' only adjusts movement and very small skill cues.
            action_source=poses
            sheet=save_sheet([basic_role_action(action_source,role,state,d) for d in DIRECTIONS],
                             output_dir/role/(state+'.png'))
            atlas[(role,state)]=sheet
        print(role,[(state,atlas[(role,state)].size) for state in ('idle','walk','attack','cast','hurt')])
    return atlas


def make_preview(atlas,output):
    roles=('melee_mage','ranged_mage','balanced_mage')
    labels={'melee_mage':'MELEE / SWORD & WARD','ranged_mage':'RANGED / STAFF & ASTRAL','balanced_mage':'BALANCED / BOOK & TWO FORMS'}
    view=Image.new('RGB',(1190,950),(25,27,46))
    draw=ImageDraw.Draw(view)
    for row,role in enumerate(roles):
        y=row*315+18
        draw.text((25,y),labels[role],fill=(248,234,205))
        for facing in range(4):
            # First idle frame at 3x size
            img=atlas[(role,'idle')].crop((0,facing*64,64,(facing+1)*64)).resize((144,144),Image.Resampling.NEAREST)
            x=30+facing*150
            view.paste(img,(x,y+35),img)
            draw.text((x+15,y+189),DIRECTIONS[facing].upper(),fill=(188,195,227))
        for state,row_x in (('attack',650),('cast',820),('walk',990)):
            col=3 if state=='walk' else 3
            pose=atlas[(role,state)].crop((col*64,0,(col+1)*64,64)).resize((134,134),Image.Resampling.NEAREST)
            view.paste(pose,(row_x,y+40),pose)
            draw.text((row_x,y+189),state.upper(),fill=(196,194,232))
    output.parent.mkdir(parents=True,exist_ok=True)
    view.save(output)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sources',type=Path,required=True,help='Directory containing the 3 approved PNGs')
    p.add_argument('--out',type=Path,default=ROOT/'assets/characters/sprites')
    p.add_argument('--preview',type=Path,default=ROOT/'V9_8_63_Profession_Animation_Review.png')
    args=p.parse_args()
    atlas=build(args.sources,args.out)
    make_preview(atlas,args.preview)
    print('Preview:',args.preview)

"""Create additional playable profession sprites from the original two-class turnaround.

Example: python tools/build_v9862_class_sprites.py /path/to/turnaround.png
The two-class turnaround source is packaged with the art review, not the runtime game.
The resulting sprite assets themselves require no other package and are loadable by
systems/player_sprite_loader.py. Portrait art is used for visual design reference.
"""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FRAME = 64
COLS = 4
FACING = ('down', 'left', 'right', 'up')
OUTPUT = ROOT / 'assets/characters/sprites'


def segment_cell(cell: Image.Image) -> Image.Image:
    arr = np.asarray(cell.convert('RGB'))
    h, w = arr.shape[:2]
    low = arr.min(axis=2).astype(np.int16)
    high = arr.max(axis=2).astype(np.int16)
    # Flood fill only the near-white, low-chroma *exterior* of each pose.
    white = ((low >= 240) & ((high-low) <= 28)).astype(np.uint8)
    n, labels = cv2.connectedComponents(white, connectivity=8)
    border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    outside = np.isin(labels, border) & (white > 0)
    fg = (~outside).astype(np.uint8)
    # Eliminate near-white haloes, not the coloured outline or staff detail.
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((2,2), np.uint8))
    alpha = fg.astype(np.float32)*255
    # Tiny feather on original hi-res antialias, subsequently downscaled.
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.55)
    rgba = np.dstack([arr, np.clip(alpha, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, 'RGBA')


def cutout(sheet: Image.Image, role: int, facing: int) -> Image.Image:
    w,h = sheet.size
    x0=round(w*facing/4);x1=round(w*(facing+1)/4)
    y0=round(h*role/2);y1=round(h*(role+1)/2)
    region = segment_cell(sheet.crop((x0,y0,x1,y1)))
    a=np.asarray(region.getchannel('A'))
    yy,xx=np.where(a>70)
    if not len(xx):
        raise RuntimeError(f'No character found at role={role} direction={facing}')
    x0=max(0,int(xx.min())-4);y0=max(0,int(yy.min())-4)
    x1=min(region.width,int(xx.max())+5);y1=min(region.height,int(yy.max())+5)
    reg=region.crop((x0,y0,x1,y1))
    # Equal physical height in every direction and for both professions.
    target_h=59 if role==0 else 60
    scale=min(target_h/reg.height, 61/reg.width)
    tw=max(1,round(reg.width*scale));th=max(1,round(reg.height*scale))
    reg=reg.resize((tw,th), Image.Resampling.LANCZOS)
    # Pixel-editor-compatible 64x64: RGBA transparent, character feet centred.
    tile=Image.new('RGBA',(64,64),(0,0,0,0))
    tile.alpha_composite(reg,((64-tw)//2,61-th))
    return tile


def warp_legs(image: Image.Image, phase: float, direction: str) -> Image.Image:
    """Separate foot swing, avoiding fake horizontal whole-sprite sliding."""
    src = np.asarray(image)
    xx,yy=np.meshgrid(np.arange(64),np.arange(64))
    # Animate boots/skirt below the waist; leave head and face stationary.
    envelope = np.clip((yy-38.0)/21,0,1)
    sway = math.sin(phase)
    if direction in ('down','up'):
        # Left and right feet in opposite phases.
        foot_side = np.where(xx < 32,1.,-1.)
        dx=2.4*envelope*sway*foot_side
        dy=1.6*envelope*math.cos(phase)*foot_side
    else:
        # Side view: front/back foot alternates; body inclines slightly.
        dx=2.4*envelope*sway
        dy=1.6*envelope*math.cos(phase)*np.where(xx<32,1.,-1.)
    mapx=(xx-dx).astype(np.float32)
    mapy=(yy-dy).astype(np.float32)
    warped=cv2.remap(src,mapx,mapy,interpolation=cv2.INTER_NEAREST,
                     borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    return Image.fromarray(warped,'RGBA')


def add_idle_motion(base: Image.Image, idx: int) -> Image.Image:
    """A tiny head and cape breathing cycle, anchored at the feet."""
    if idx == 0:
        return base.copy()
    arr=np.asarray(base)
    xx,yy=np.meshgrid(np.arange(64),np.arange(64))
    # idx=1: bend a pixel left; idx=2: exhale up; idx=3: bend right.
    dx=(1 if idx==1 else -1 if idx==3 else 0)*np.clip((44.-yy)/24,0,1)
    dy=(-1.15 if idx==2 else 0.)*np.clip((45.-yy)/12,0,1)
    transformed=cv2.remap(arr,(xx-dx).astype(np.float32),(yy-dy).astype(np.float32),
       cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    return Image.fromarray(transformed,'RGBA')


def add_walk_motion(base: Image.Image, idx: int, direction: str) -> Image.Image:
    phase=idx*2*math.pi/6
    tile=warp_legs(base,phase,direction)
    # Footsteps: crouch/rise of body <= 1px, no horizontal sprite translation.
    lift=[0,-1,-1,0,0,-1][idx]
    if lift:
        shifted=Image.new('RGBA',(64,64),(0,0,0,0));shifted.alpha_composite(tile,(0,lift))
        tile=shifted
    return tile


def make_sheets(source: Path):
    art=Image.open(source).convert('RGBA')
    print('Input turnaround:',source, art.size)
    preview=[]
    for role,class_id in enumerate(('melee_mage','ranged_mage')):
        originals=[cutout(art,role,d) for d in range(4)]
        tiles={}
        for state,count in (('idle',4),('walk',6)):
            sheet=Image.new('RGBA',(count*64,4*64),(0,0,0,0))
            for direction_idx, direction in enumerate(FACING):
                for i in range(count):
                    tile=(add_idle_motion(originals[direction_idx],i) if state=='idle'
                            else add_walk_motion(originals[direction_idx],i,direction))
                    sheet.alpha_composite(tile,(i*64,direction_idx*64))
            dst=OUTPUT/class_id/f'{state}.png'
            dst.parent.mkdir(parents=True,exist_ok=True)
            sheet.save(dst,optimize=True)
            tiles[state]=sheet
            print(dst.relative_to(ROOT),sheet.size,dst.stat().st_size,'bytes')
        preview.append((class_id,originals,tiles))
    return preview


def preview_image(data, output):
    # Display full-size source cells next to cropped 4-direction animation strips.
    w=1200;h=720
    img=Image.new('RGB',(w,h),(20,21,35))
    draw=ImageDraw.Draw(img)
    ink=(241,233,215);dim=(167,169,198)
    display_names={'melee_mage':'MELEE MAGE','ranged_mage':'RANGED MAGE'}
    for j,(cls,originals,tiles) in enumerate(data):
        sy=30+j*352
        draw.text((42,sy),display_names[cls],fill=ink)
        draw.text((42,sy+22),'4 directions / four-frame idle / six-frame walk',fill=dim)
        for d,spr in enumerate(originals):
            bg=Image.new('RGBA',(144,144),(35,40,57,255))
            big=spr.resize((128,128),Image.Resampling.NEAREST)
            bg.alpha_composite(big,(8,7))
            img.paste(bg.convert('RGB'),(42+d*150,sy+60))
            draw.text((42+d*150,sy+207),FACING[d].upper(),fill=dim)
        draw.text((720,sy+18),'WALK (FRONT) 6 FRAMES',fill=ink)
        strip=tiles['walk'].crop((0,0,384,64)).resize((384,64),Image.Resampling.NEAREST)
        # Checkerboard
        bx,by=720,sy+78
        for xi in range(0,384,16):
            for yi in range(0,64,16):
                color=(45,46,64) if ((xi//16+yi//16)%2==0) else (66,65,83)
                draw.rectangle((bx+xi,by+yi,bx+xi+15,by+yi+15),fill=color)
        img.paste(strip,(bx,by),strip.getchannel('A'))
        draw.text((720,sy+167),'IDLE (FRONT) 4 FRAMES',fill=ink)
        strip=tiles['idle'].crop((0,0,256,64))
        img.paste(strip,(720,sy+209),strip.getchannel('A'))
    img.save(output)
    print('Review:',output)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('--preview',type=Path,default=ROOT/'V9_8_62_SPRITE_ART_REVIEW.png')
    args=p.parse_args()
    results=make_sheets(args.source)
    preview_image(results,args.preview)

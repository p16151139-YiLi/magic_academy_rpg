"""Reproducible V9.8.74 asset repair. No torso rotations or walking legs during casting."""
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'
REF=ROOT/'tools/v9873_reference_frames'

def rebuild():
    for form in ('melee','ranged'):
        path=ART/f'combat_action_{form}.png';out=Image.open(path).convert('RGBA')
        src=Image.open(REF/f'{form}_updown_v9872.png').convert('RGBA')
        for row in (0,3):
            for i in range(12):
                patch=src.crop((i*160,(0 if row==0 else 1)*112,(i+1)*160,(1 if row==0 else 2)*112))
                out.paste(patch,(i*160,row*112))
        ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
        for row in range(4):
            pad=Image.new('RGBA',(160,112))
            pad.alpha_composite(ready.crop((0,row*96,96,(row+1)*96)),(32,16))
            for i in (0,11):out.paste(pad,(i*160,row*112))
        out.save(path,optimize=True)
        cast=Image.new('RGBA',(1280,448))
        for row,face in enumerate(('down','left','right','up')):
            base=ready.crop((0,row*96,96,(row+1)*96))
            cx={'down':105,'left':45,'right':114,'up':109}[face]
            cy={'down':65,'left':52,'right':52,'up':48}[face]
            for i in range(8):
                cell=Image.new('RGBA',(160,112));cell.alpha_composite(base,(32,16))
                if 1<=i<=6:
                    d=ImageDraw.Draw(cell)
                    radius=[0,2,3,5,6,4,3,0][i]
                    col=(52,173,250,150) if form=='ranged' else (83,193,255,160)
                    d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=col,width=1)
                    if i in (3,4,5):
                        d.line((cx-radius-3,cy,cx+radius+3,cy),fill=(165,233,255,100),width=1)
                        d.line((cx,cy-radius-3,cx,cy+radius+3),fill=(165,233,255,100),width=1)
                cast.alpha_composite(cell,(i*160,row*112))
        cast.save(ART/f'combat_cast_{form}.png',optimize=True)
if __name__=='__main__':rebuild()

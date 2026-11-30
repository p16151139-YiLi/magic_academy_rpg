"""Create an honest atlas-only animation QA GIF using the production V9904 PNGs.

This is NOT a GameScene screenshot; intentionally avoids implying Pygame ran.
"""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

BASE=Path(__file__).resolve().parents[1]
ART=BASE/'assets/enemies/v9904'
OUT=BASE/'QA_V9904_Enemy_AI_Move_Attack_4Directions_NOT_GameScene.gif'
M=json.loads((ART/'manifest.json').read_text(encoding='utf8'))
DIRECTIONS=['DOWN','LEFT','RIGHT','UP']
try:
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
    font_small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',10)
except OSError:
    font=ImageFont.load_default();font_small=font

W=1100; ROW=92; H=72+ROW*len(M)
LEFT=175; CELL=115
frames=[]
preloaded={}
for kind,meta in M.items():
    preloaded[kind]={k:Image.open(ART/meta[k]).convert('RGBA') for k in ('move','attack')}

for fi in range(12):
    frame=Image.new('RGBA',(W,H),(27,29,44,255))
    draw=ImageDraw.Draw(frame)
    draw.text((12,11),'V9.9.04 | AI monster BODY motion/attack (4 directions) | ATLAS QA ONLY',font=font,fill=(224,229,240))
    draw.text((12,35),'NOT a real GameScene screenshot.  Original source PNGs packed and routed in game code.',font=font_small,fill=(162,173,194))
    for idx,(kind,meta) in enumerate(M.items()):
        y=72+idx*ROW
        draw.rectangle((0,y,W-1,y+ROW-2),outline=(70,73,88))
        draw.text((8,y+15),kind,font=font_small,fill=(230,233,247))
        draw.text((8,y+42),f'frame {fi+1:02}/12',font=font_small,fill=(142,161,184))
        for action in ('move','attack'):
            mframe=(fi%6) if action=='move' else (fi % meta['attack_frames'])
            for face in range(4):
                group=0 if action=='move' else 4
                x=LEFT+(group+face)*CELL
                w,h=meta['cell']
                src=preloaded[kind][action].crop((mframe*w,face*h,(mframe+1)*w,(face+1)*h))
                src.thumbnail((96,76),Image.Resampling.LANCZOS)
                frame.alpha_composite(src,(x+(CELL-src.width)//2,y+4+(76-src.height)//2))
                draw.text((x+39,y+75),DIRECTIONS[face][0],font=font_small,fill=(170,179,196))
    frames.append(frame.convert('RGB').quantize(colors=95,dither=Image.Dither.NONE))
frames[0].save(OUT,save_all=True,append_images=frames[1:],duration=170,loop=0,optimize=True,disposal=2)
print(OUT,OUT.stat().st_size)

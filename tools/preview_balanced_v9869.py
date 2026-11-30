"""Render actor+VFX source-asset previews (NOT a Pygame screenshot)."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data/Magic_Academy_V9869_Game_Ready_FX_Review')
OUT.mkdir(parents=True,exist_ok=True)
AS=ROOT/'assets/effects/skills/balanced_mage'
PLAYER=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=ImageFont.truetype(FONT,17)

# ROW order from actual data animation_config.json
conf=json.loads((ROOT/'data/characters/animation_config.json').read_text())
print('directions',conf['directions'])

import math

def frame_sheet(name,idx):
    im=Image.open(AS/name).convert('RGBA')
    x=112*idx
    return im.crop((x,0,x+112,144))

def draw_panel(face,sid,frame_i):
    W,H=280,245
    im=Image.new('RGBA',(W,H),(22,25,43,255));d=ImageDraw.Draw(im)
    for j in range(0,H,32):d.line([(0,j),(W,j)],fill=(36,41,64,255),width=1)
    for i in range(0,W,32):d.line([(i,0),(i,H)],fill=(36,41,64,255),width=1)
    # center player (game draws 96x96 from a four-direction 64x64 sheet)
    middle=140;foot=191
    row=conf['directions'].index(face)
    player=PLAYER.crop((0,row*64,64,row*64+64)).resize((96,96),Image.Resampling.NEAREST)
    im.alpha_composite(player,(middle-48,foot-96))
    names={'transform_melee':'form_bow_to_blade_fx.png',
          'transform_ranged':'form_blade_to_bow_fx.png',
          'arrow':'arrow_draw_12_fx.png'}
    v=frame_sheet(names[sid],frame_i)
    if face=='left':v=v.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if sid=='arrow' and face=='up':v=v.rotate(90,expand=True)
    if sid=='arrow' and face=='down':v=v.rotate(-90,expand=True)
    offx=26 if face=='right' else -26 if face=='left' else 13
    offy=6 if face=='down' else -5 if face=='up' else 3
    # player center vs. feet, reflect CombatSkills player actor anchor.
    px=middle+offx;py=(foot-16)-32+offy
    im.alpha_composite(v,(round(px-v.width/2),round(py-v.height/2)))
    d=ImageDraw.Draw(im)
    d.text((12,9),f'{face.upper()}   frame {frame_i:02d}',font=font,fill=(249,229,187,255))
    return im

key=[('transform_melee',0),('transform_melee',3),('transform_melee',7),
     ('transform_ranged',0),('transform_ranged',3),('transform_ranged',7),
     ('arrow',2),('arrow',7),('arrow',9)]
thumb=Image.new('RGB',(280*3,245*3),(18,20,36))
for n,(sid,i) in enumerate(key):
 panel=draw_panel('right',sid,i).convert('RGB');thumb.paste(panel,((n%3)*280,(n//3)*245))
thumb.save(OUT/'keyframes_game_scale.png',optimize=True)

faces=['down','left','right','up']
for sid,i in [('transform_melee',5),('transform_ranged',5),('arrow',9)]:
 test=Image.new('RGB',(280*4,245),(18,21,35))
 for n,face in enumerate(faces):test.paste(draw_panel(face,sid,i).convert('RGB'),(n*280,0))
 test.save(OUT/f'four_facing_{sid}.png',optimize=True)

gif_data=[('transform_melee',8,70),('transform_ranged',8,70),('arrow',12,42)]
for sid,n,ms in gif_data:
 frames=[draw_panel('right',sid,i).convert('P',palette=Image.Palette.ADAPTIVE,colors=180) for i in range(n)]
 frames[0].save(OUT/f'{sid}_game_scale_preview.gif',save_all=True,append_images=frames[1:],duration=ms,loop=0,disposal=2,optimize=False)
print('OUT',OUT)

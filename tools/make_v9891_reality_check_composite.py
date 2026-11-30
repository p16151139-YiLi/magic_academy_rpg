"""QA montage of real 64px in-game actor and VFX; NOT a GameScene screenshot."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
q=BASE/'docs/v9891/V9_8_91_REAL_GAME_ACTOR_PLUS_VFX_PIL_QA_NOT_GameScene.png'
q.parent.mkdir(parents=True,exist_ok=True)
SIZE=370
main=Image.new('RGBA',(SIZE*4,SIZE+54),(20,25,40,255))
atlas=Image.open(BASE/'assets/effects/skills/v9890/melee_empowered_slash_4dir_12.png').convert('RGBA')
actor=Image.open(BASE/'assets/characters/sprites/melee_mage/attack.png').convert('RGBA')
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for row,face in enumerate(('down','left','right','up')):
    off=row*SIZE;d=ImageDraw.Draw(main)
    for n in range(0,SIZE,32):
        d.line([(off+n,0),(off+n,SIZE)],fill=(38,45,62,255),width=1)
        d.line([(off,n),(off+SIZE,n)],fill=(38,45,62,255),width=1)
    x=off+185;y=185
    frame=actor.crop((4*64,row*64,5*64,(row+1)*64)).resize((96,96),Image.Resampling.NEAREST)
    main.alpha_composite(frame,(x-48,y-80)) # actor visible center = foot-32
    effect=atlas.crop((7*256,row*256,8*256,(row+1)*256))
    main.alpha_composite(effect,(x-128,y-128)) # effect hits from foot-centered origin
    d.text((off+12,330),{'down':'向下','left':'向左','right':'向右','up':'向上'}[face],font=font,fill=(243,219,159,255))
    d.text((off+12,360),'100 px / 100 deg | event F08',font=font,fill=(155,218,255,255))
    d.text((off+12,390),'PIL asset overlay - NOT GameScene',font=font,fill=(220,174,168,255))
main.save(q)
print(q)

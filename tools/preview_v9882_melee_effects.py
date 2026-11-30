"""Create pure-effect preview GIFs, no original character cropping/compositing."""
from PIL import Image,ImageDraw
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/melee_mage'
OUT=ROOT/'V9_8_82_Melee_Effects_QA'
OUT.mkdir(exist_ok=True)
SETTINGS=[
 ('強化斬擊','melee_empowered_slash_v9882_fx.png',.70),
 ('防禦轉化','melee_defense_conversion_v9882_fx.png',1.32),
 ('絕地反擊','melee_last_stand_v9882_fx.png',1.68),
 ('魔力強化','melee_mana_fortify_v9882_fx.png',.46),
]
contacts=[]
for label,filename,seconds in SETTINGS:
    sh=Image.open(FX/filename).convert('RGBA')
    images=[]
    for f in range(12):
        bg=Image.new('RGBA',(320,320),(19,27,48,255))
        for i,(x,y) in enumerate(((0,0),(160,0),(0,160),(160,160))):
            tile=sh.crop((f*160,i*160,(f+1)*160,(i+1)*160))
            bg.alpha_composite(tile,(x,y))
        images.append(bg.convert('RGB'))
    out=OUT/(filename.replace('_v9882_fx.png','_4dir_preview.gif'))
    images[0].save(out,save_all=True,append_images=images[1:],duration=max(40,round(seconds*1000/12)),loop=0,optimize=False)
    contacts.append(images[7])
    print('gif',out)
for bg_name,bg_color in [('dark',(19,27,48)),('light',(230,235,241))]:
    qa=Image.new('RGBA',(640,640),bg_color+(255,))
    for s,(_,fname,_) in enumerate(SETTINGS):
        sh=Image.open(FX/fname).convert('RGBA')
        for face in range(4):
            tile=sh.crop((7*160,face*160,8*160,(face+1)*160))
            qa.alpha_composite(tile,((s%2)*320+(face%2)*160,(s//2)*320+(face//2)*160))
    qa.convert('RGB').save(OUT/f'QA_frame_F08_{bg_name}.png')

"""Source-frame visual QA of three elite sprites. NOT an in-game screenshot.

Reads the actual PNGs used by the production Pygame renderer and calls the
production pure frame-selector to validate movement and attack phase indexing.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import json,sys
from types import SimpleNamespace
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from systems.enemy_animation import choose_enemy_frame
ROOT=BASE/'assets/enemies/v9903'
ORDER=['elite_training_doll','elite_rune_guard','elite_forbidden_arcanist']
FACES=['down','left','right','up']
MOVES={
'elite_training_doll':{'id':'elite_doll_combo','windup':.70,'active':.65,'recovery':1.0},
'elite_rune_guard':{'id':'elite_rune_double_dash','windup':.65,'active':.65,'recovery':1.1},
'elite_forbidden_arcanist':{'id':'elite_fan_bolts','windup':.90,'active':.26,'recovery':.90},
}


def generate_gif(dest):
    meta=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))
    atlas={}
    for name in ORDER:
        for action in ['move','attack']:
            atlas[name,action]=Image.open(ROOT/meta[name][action]).convert('RGBA')
    cards=[]
    for direction,face in enumerate(FACES):
        for idx in range(18):
            move_stage=idx<6
            canvas=Image.new('RGB',(1030,335),(29,29,46))
            dr=ImageDraw.Draw(canvas)
            dr.text((20,14),'V9.9.03  ELITE ENEMY ANIMATION QA  -  NOT A GameScene screenshot',fill=(235,239,252))
            dr.text((20,38),f'FOUR-DIRECTION SOURCE ATLAS  |  {face.upper()}  |  '+('MOVE' if move_stage else 'ATTACK'),fill=(129,198,233))
            for col,name in enumerate(ORDER):
                x=15+col*341;y=68
                dr.rounded_rectangle((x,y,x+328,322),radius=13,fill=(48,45,68),outline=(82,87,112),width=2)
                dr.text((x+14,y+12),name,fill=(233,230,242))
                info=meta[name]
                if move_stage:
                    enemy=SimpleNamespace(phase='approach',current_move=None,walk_distance=idx*info['walk_stride_px'],phase_elapsed=0)
                else:
                    j=idx-6
                    if j<3:phase='telegraph';pct=j/3
                    elif j<10:phase='active';pct=(j-3)/7
                    else:phase='recover';pct=(j-10)/2
                    move=MOVES[name]
                    enemy=SimpleNamespace(phase=phase,current_move=move,phase_elapsed=float(move[{'telegraph':'windup','active':'active','recover':'recovery'}[phase]])*pct,walk_distance=0)
                action,n=choose_enemy_frame(enemy,info)
                w,h=info['cell']
                src=atlas[name,action].crop((n*w,direction*h,(n+1)*w,(direction+1)*h))
                # NEAREST maintains actual game pixel artwork, not an AI poster.
                scaled=src.resize((w*2,h*2),Image.Resampling.NEAREST)
                canvas.paste(scaled,(x+164-scaled.width//2,y+28),scaled)
                dr.text((x+14,y+225),f'{action}  frame {n+1}/{6 if action=="move" else 12}',fill=(194,222,238))
            cards.append(canvas.quantize(colors=96,method=Image.Quantize.FASTOCTREE))
    path=Path(dest)
    path.parent.mkdir(parents=True,exist_ok=True)
    cards[0].save(path,save_all=True,append_images=cards[1:],loop=0,duration=145,disposal=2,optimize=True)
    return path


def generate_contact(dest):
    meta=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))
    out=Image.new('RGBA',(1200,880),(29,29,46,255))
    d=ImageDraw.Draw(out)
    d.text((20,12),'V9.9.03 Elite source sprites | Move, three-hit/double-dash, fan and seal | NOT GameScene',fill=(243,243,250))
    for row,name in enumerate(ORDER):
        top=40+row*280
        d.text((20,top+10),name,fill=(255,232,201))
        data=meta[name]
        samples=[('move',data['move'],(0,2,4)),('attack',data['attack'],(3,6,8))]
        if name=='elite_forbidden_arcanist':
            samples[1]=('fan / seal',data['attack_variants']['elite_fan_bolts'],(3,6,8))
        for column,(title,path,frames) in enumerate(samples):
            img=Image.open(ROOT/path).convert('RGBA')
            left=10+column*580
            d.text((left+60,top+35),title,fill=(188,208,235))
            for dir_idx in range(4):
                for c,k in enumerate(frames):
                    tile=img.crop((k*96,dir_idx*96,(k+1)*96,(dir_idx+1)*96))
                    out.alpha_composite(tile,(left+c*130,top+58+dir_idx*47)) if False else None
                    # For compact static preview show first two directions.
                    if dir_idx<2:
                        out.alpha_composite(tile,(left+50+c*143,top+68+dir_idx*96))
    out.convert('RGB').save(dest)
    return dest

if __name__=='__main__':
    qa=BASE/'qa';qa.mkdir(exist_ok=True)
    print(generate_gif(qa/'v9903_elite_move_attack_four_direction_NOT_GameScene.gif'))
    print(generate_contact(qa/'v9903_elite_source_atlas_contact_NOT_GameScene.png'))

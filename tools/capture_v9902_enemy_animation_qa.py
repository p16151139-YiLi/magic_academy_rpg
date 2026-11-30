"""Build transparent source-animation QA preview with Pillow; NOT GameScene.

The frame selector is production `systems.enemy_animation.choose_enemy_frame`.
No game backgrounds, map objects, original players, or fake screenshots.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from types import SimpleNamespace
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
ASSETS=BASE/'assets/enemies/v9902'
NAMES=['mana_slime','training_doll','runaway_grimoire','rune_wisp',
       'stone_sentinel','shadow_arcanist','crystal_hound','ancient_construct']
FACES=['down','left','right','up']


def generate(path):
    from systems.enemy_animation import choose_enemy_frame
    meta=json.loads((ASSETS/'manifest.json').read_text(encoding='utf8'))
    sheets={(n,a):Image.open(ASSETS/meta[n][a]).convert('RGBA') for n in NAMES for a in ('move','attack')}
    tiles=[]
    for face_idx,face in enumerate(FACES):
        for action in ('move','attack'):
            for frame_idx in range(6):
                canvas=Image.new('RGBA',(1040,400),(31,30,45,255))
                d=ImageDraw.Draw(canvas)
                d.text((18,8),'V9.9.02 Enemy sprite animation QA   |   NOT AN IN-GAME SCREENSHOT',fill=(240,240,244))
                d.text((18,27),f'DIRECTION: {face.upper()}    ACTION: {action.upper()}    FRAME {frame_idx+1}/6',fill=(158,203,248))
                for k,n in enumerate(NAMES):
                    x=12+(k%4)*256;y=53+(k//4)*173
                    d.rounded_rectangle((x,y,x+244,y+165),radius=10,fill=(55,52,70),outline=(79,78,96),width=1)
                    d.text((x+10,y+8),n,fill=(236,237,247))
                    if action=='move':
                        mob=SimpleNamespace(phase='approach',current_move=None,phase_elapsed=0,
                                           walk_distance=frame_idx*meta[n]['walk_stride_px'])
                    else:
                        phase,elapsed=(('telegraph',frame_idx*0.2) if frame_idx<=2
                                       else ('active',(frame_idx-3)*0.56) if frame_idx<=4
                                       else ('recover',.1))
                        mob=SimpleNamespace(phase=phase,current_move={'windup':.6,'active':.56,'recovery':.2},
                                           phase_elapsed=elapsed,walk_distance=0)
                    which,index=choose_enemy_frame(mob,meta[n])
                    cell=meta[n]['cell'][0]
                    src=sheets[(n,which)].crop((index*cell,face_idx*cell,(index+1)*cell,(face_idx+1)*cell))
                    src=src.resize((int(cell*1.08),int(cell*1.08)),Image.Resampling.NEAREST)
                    canvas.alpha_composite(src,(x+122-src.width//2,y+30+(138-src.height)//2))
                tiles.append(canvas.convert('P',palette=Image.Palette.ADAPTIVE,colors=128,dither=Image.Dither.NONE))
    out=Path(path);out.parent.mkdir(parents=True,exist_ok=True)
    tiles[0].save(out,format='GIF',save_all=True,append_images=tiles[1:],
                  loop=0,duration=145,optimize=True,disposal=2)
    return out


if __name__=='__main__':
    path=BASE/'qa/v9902_enemy_move_attack_4direction_preview_NOT_GameScene.gif'
    print(generate(path))

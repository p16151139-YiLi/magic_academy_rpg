"""Pillow-only design preview, NOT an SDL screenshot.

Composes exactly the map ground, mapped independent props, player frame,
and their depth order. Fade surfaces follow V9.8.8 128/255 opacity target.
"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,os
R=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('RPG_FADE_PREVIEW_OUTPUT',str(R/'docs/visual_qa_v988')))
OUT.mkdir(parents=True,exist_ok=True)
font_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if not Path(font_path).is_file():font_path=str(R/'assets/fonts/NotoSansTC-Regular.ttf')
font=ImageFont.truetype(font_path,25)
small=ImageFont.truetype(font_path,18)
player_atlas=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
player=player_atlas.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)


def scene(mid,fixture_name,feet,fade):
    m=json.loads((R/f'data/maps/{mid}.json').read_text(encoding='utf-8'))
    base=Image.open(R/m.get('layers',{}).get('ground',m['background'])).convert('RGBA')
    fixture=next(o for o in m['furniture'] if o['id']==fixture_name)
    hero_x=fixture['x']+fixture['width']//2
    hero_y=feet
    entities=[]
    baked=m.get('background_baked_furniture',False)
    for f in m['furniture']:
        if baked and not f.get('render_over_baked_background'):continue
        obj=Image.open(R/f['image']).convert('RGBA')
        if obj.size!=(f['width'],f['height']):obj=obj.resize((f['width'],f['height']),Image.Resampling.NEAREST)
        if f['id']==fixture_name and fade:
            obj=obj.copy()
            alpha=obj.getchannel('A').point(lambda v: round(v*128/255))
            obj.putalpha(alpha)
        entities.append((float(f['depth_y']),0,obj,(f['x'],f['y'])))
    entities.append((float(feet),1,player,(round(hero_x-48),round(hero_y-96))))
    for _,_,obj,loc in sorted(entities,key=lambda x:(x[0],x[1])):
        base.alpha_composite(obj,loc)
    # camera is a shifted close-up, not a screenshot of real SDL.
    x0=max(0,min(m['width']-530,hero_x-265))
    y0=max(0,min(m['height']-360,feet-165))
    return base.crop((x0,y0,x0+530,y0+360)).convert('RGB')

cases=[('academy_library','library_rear_island_left',478,'圖書館：高書櫃'),
       ('academy_entrance','entrance_pillar_left',622,'學院入口：高石柱')]
canvas=Image.new('RGB',(1120,870),(28,25,40))
d=ImageDraw.Draw(canvas)
for idx,(mid,fixture,feet,label) in enumerate(cases):
    top=20+idx*425
    d.text((24,top),label,font=font,fill=(255,228,173))
    for col,fade in enumerate((False,True)):
        x=20+col*555
        d.text((x,top+36),'高物件完整遮擋（比較）' if not fade else '高物件半透明（修正設計）',
               font=small,fill=(225,225,231))
        image=scene(mid,fixture,feet,fade)
        canvas.paste(image,(x,top+68))
canvas.save(OUT/'V988_Tall_Object_Fade_Before_After.png',optimize=True)
print('preview:',OUT/'V988_Tall_Object_Fade_Before_After.png')

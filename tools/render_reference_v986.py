"""Recompose gameplay camera for Colab side-by-side SDL comparison (not an SDL screenshot)."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,math,zipfile
ROOT=Path(__file__).resolve().parents[1]; OUT=Path(__import__('os').environ.get('RPG_REFERENCE_OUTPUT',str(ROOT/'V986_Reference'))); OUT.mkdir(parents=True,exist_ok=True)
MAPDIR=ROOT/'data/maps';manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
ids=['academy_entrance','academy_hall','academy_classroom','academy_library','weapon_shop','item_shop']
labels={'academy_entrance':'學院入口','academy_hall':'學院大廳','academy_classroom':'魔法教室','academy_library':'圖書館','weapon_shop':'武器鋪','item_shop':'道具商店'}
assetcache={}

def image(rel):
    if rel not in assetcache:assetcache[rel]=Image.open(ROOT/rel).convert('RGBA')
    return assetcache[rel]

def visible(im):
    b=im.getchannel('A').getbbox()
    return im.crop(b) if b else im

def fit_visible(im,height=94):
    im=visible(im)
    w=max(1,round(im.width*height/max(1,im.height)))
    return im.resize((w,height),Image.Resampling.LANCZOS)

def npc_image(n):
    sprite=n['sprite']; entry=manifest[sprite]
    if n.get('pose')=='sit':
        return fit_visible(image(entry['seated_assets'][n['facing']]))
    atlas=image(entry['atlas']); fw=atlas.width//4;fh=atlas.height//4
    row={'down':0,'left':1,'right':2,'up':3}[n.get('facing','down')]
    fr=atlas.crop((0,fh*row,fw,fh*(row+1)))
    return fit_visible(fr)

all_screens=[]
for mid in ids:
    mp=json.loads((MAPDIR/(mid+'.json')).read_text(encoding='utf-8'))
    bg=image(mp['background']).copy()
    actors=[]
    for it in mp.get('furniture',[]):
        if not mp.get('background_baked_furniture') or it.get('render_over_baked_background'):
            spr=image(it['image']);spr=spr if spr.size==(it['width'],it['height']) else spr.resize((it['width'],it['height']),Image.Resampling.LANCZOS)
            actors.append((float(it['depth_y']),-2,spr,(it['x'],it['y']),'furniture'))
    for chair in mp.get('chairs',[]):
        if chair.get('occupied_embedded_art') or chair.get('virtual_seat'):continue
        spr=image(chair['image']);spr=spr if spr.size==(chair['width'],chair['height']) else spr.resize((chair['width'],chair['height']),Image.Resampling.LANCZOS)
        dep=chair['seat_anchor'][1]-1 if chair.get('occupied_by') else chair['y']+chair['height']-7
        actors.append((float(dep),-1,spr,(chair['x'],chair['y']),'chair'))
    for npc in mp.get('npcs',[]):
        n=npc.copy();px,py=n['position']
        if n.get('pose')=='sit':
            chair=next(c for c in mp['chairs'] if c['id']==n['seat_id'])
            px,py=chair['seat_anchor'];n['facing']=chair['facing']
            py+=chair.get('seated_foot_offset_y',0)
        im=npc_image(n)
        pos=(round(px-im.width/2),round(py-im.height))
        # Rendering order uses the seat foot depth, not sprite bottom.
        depth=float(npc.get('draw_depth',npc['position'][1]+5))
        actors.append((depth,0,im,pos,'npc'))
    player_sheet=image('assets/characters/sprites/balanced_mage/idle.png')
    player=fit_visible(player_sheet.crop((0,0,64,64)),94)
    px,py=mp['spawn_points']['default']; actors.append((py+7,0,player,(round(px-player.width/2),round(py-player.height)),'player'))
    actors.sort(key=lambda a:(a[0],a[1]))
    for depth,order,im,pos,kind in actors:
        bg.alpha_composite(im,tuple(map(int,pos)))
    full=OUT/f'{mid}_world.png';bg.convert('RGB').save(full,optimize=True)
    sw,sh=1280,720
    ox=max(0,min(round(px-sw/2),bg.width-sw)); oy=max(0,min(round(py-sh/2),bg.height-sh))
    camera=bg.crop((ox,oy,ox+sw,oy+sh)).convert('RGB')
    path=OUT/f'{mid}_camera.png';camera.save(path,optimize=True)
    all_screens.append(camera)

font_path=str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')
font=ImageFont.truetype(font_path,25)
thumbw=720;thumbh=405;cw=760;ch=450
sheet=Image.new('RGB',(cw*2,ch*3),(30,27,43)); d=ImageDraw.Draw(sheet)
for i,(mid,im) in enumerate(zip(ids,all_screens)):
    x=(i%2)*cw+20;y=(i//2)*ch+16
    d.text((x,y),labels[mid],font=font,fill=(254,238,203))
    sheet.paste(im.resize((thumbw,thumbh),Image.Resampling.LANCZOS),(x,y+38))
contact=OUT/'V986_Six_Map_Preview.png';sheet.save(contact,optimize=True)
print('generated:',contact,contact.stat().st_size,'and',len(all_screens),'camera/world files')

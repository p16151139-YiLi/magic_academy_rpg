"""Renders an annotated PIL preview of V9.8.48 actual game assets + JSON layout.
NOT a pygame.GameScene screenshot. Does not modify original sprites or project map.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import json, math, os
ROOT=Path(__file__).resolve().parents[1]
DEST=Path('/mnt/data/Magic_Academy_V9848_Project_Material_Previews_NOT_SDL')
DEST.mkdir(parents=True,exist_ok=True)
MAPS=['academy_classroom','academy_hall','academy_library','item_shop']
LABELS=['教室｜8 位坐姿學生','大廳｜長椅坐姿 NPC','圖書館｜桌後半身 NPC','商店｜櫃台女巫半身']
PLAYERS=[(836,820),(836,755),(820,760),(760,700)]
MANIFEST=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text())['sprites']
PALETTE=(255,234,194)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
for candidate in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')]:
    if Path(candidate).is_file():FONT=candidate;break
font=ImageFont.truetype(FONT,21)
fontsm=ImageFont.truetype(FONT,16)
@lru_cache(None)
def src(path):
    return Image.open(ROOT/path).convert('RGBA')
def visible(im):
    a=im.getchannel('A').point(lambda x: 255 if x >=25 else 0)
    box=a.getbbox()
    return im.crop(box) if box else im

def sprite(npc,dir):
    entry=MANIFEST[npc['sprite']]
    target=max(1,round(94*float(npc.get('sprite_scale',1.0))))
    if npc.get('pose')=='sit':
        f=entry['seated_assets'][dir]
        im=visible(src(f))
        return im.resize((max(1,round(im.width*target/im.height)),target),Image.Resampling.NEAREST)
    if entry.get('mode')=='front_static_png':
        im=visible(src(entry['image']))
    else:
        atlas=src(entry['atlas']);fw,fh=atlas.width//4,atlas.height//4
        row={'down':0,'left':1,'right':2,'up':3}[dir]
        im=visible(atlas.crop((0,row*fh,fw,(row+1)*fh)))
    return im.resize((max(1,round(im.width*target/im.height)),target),Image.Resampling.NEAREST)

def player_sprite():
    sheet=src('assets/characters/sprites/balanced_mage/idle.png')
    im=sheet.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
    return im

def render(mid,player,lab):
    data=json.loads((ROOT/'data/maps'/f'{mid}.json').read_text('utf-8'))
    w,h=1280,720
    camx=min(max(0,int(round(player[0]-w/2))),data['width']-w)
    camy=min(max(0,int(round(player[1]-h/2))),data['height']-h)
    base=src(data['layers']['ground']).crop((camx,camy,camx+w,camy+h))
    image=base.copy()
    def blit(im,x,y,clip_world_bottom=None):
        x,y=round(x-camx),round(y-camy)
        if clip_world_bottom is not None:
            available=clip_world_bottom-camy-y
            if available<=0: return
            im=im.crop((0,0,im.width,min(im.height,int(available))))
        if x>=w or y>=h or x+im.width<=0 or y+im.height<=0: return
        # PIL alpha_composite requires positive coordinates; clip to target.
        dst_left=max(x,0);dst_top=max(y,0)
        dst_right=min(x+im.width,w);dst_bottom=min(y+im.height,h)
        if dst_right>dst_left and dst_bottom>dst_top:
            crop=im.crop((dst_left-x,dst_top-y,dst_right-x,dst_bottom-y))
            image.alpha_composite(crop,(dst_left,dst_top))
    for de in data.get('decals',[]):
        blit(src(de['image']),de['x'],de['y'])
    chairs={c['id']:c for c in data.get('chairs',[])}
    entries=[]
    baked=data.get('background_baked_furniture',False)
    for f in data.get('furniture',[]):
        if not baked or f.get('render_over_baked_background'):
            entries.append((float(f['depth_y']),-2,'furniture',f))
    for c in chairs.values():
        if c.get('virtual_seat') or c.get('occupied_embedded_art'):continue
        # Classroom occupied chair is rendered after its NPC; once only.
        if mid=='academy_classroom' and c.get('occupied_by') and c['facing']=='up' and c.get('chair_art_version','').startswith('V9827'):continue
        depth=c['seat_anchor'][1]-1 if c.get('occupied_by') else c['y']+c['height']-7
        entries.append((float(depth),-1,'chair',c))
    for n in data['npcs']:
        if n.get('requires_quest'): continue
        anchor=chairs[n['seat_id']]['seat_anchor'] if n.get('pose')=='sit' and n.get('seat_id') in chairs else n['position']
        entries.append((float(n.get('draw_depth',anchor[1]+5)),0,'npc',n))
    entries.append((float(player[1]+9+7),0,'player',None))
    entries.sort(key=lambda o:(o[0],o[1]))
    for _,_,kind,item in entries:
        if kind=='furniture':
            im=src(item['image']).resize((item['width'],item['height']),Image.Resampling.NEAREST)
            blit(im,item['x'],item['y'])
        elif kind=='chair':
            im=src(item['image']).resize((item['width'],item['height']),Image.Resampling.NEAREST)
            blit(im,item['x'],item['y'])
        elif kind=='npc':
            n=item
            c=chairs.get(n.get('seat_id')) if n.get('pose')=='sit' else None
            x,y=(c['seat_anchor'] if c is not None else n['position'])
            dir=c['facing'] if c is not None else n.get('facing','down')
            im=sprite(n,dir)
            visual_y=y + (c.get('seated_foot_offset_y',0)+n.get('sprite_pose_adjust_y_px',0) if c else 0)
            blit(im,x-im.width/2,visual_y-im.height,clip_world_bottom=n.get('counter_clip_world_y'))
            if mid=='academy_classroom' and c is not None and c['facing']=='up' and c.get('chair_art_version','').startswith('V9827'):
                # Exactly one chair-back render in front of sitter, as in game draw pass.
                back=src(c['image']).resize((c['width'],c['height']),Image.Resampling.NEAREST)
                blit(back,c['x'],c['y'])
            elif c is not None and c['facing']=='up' and not c.get('occupied_embedded_art'):
                # Chair front rail mask from code: single chair drawn in regular pass, upper overlay limited to lower rail/feet.
                back=src(c['image']).resize((c['width'],c['height']),Image.Resampling.NEAREST)
                mask=Image.new('RGBA',back.size,(0,0,0,0))
                sx,sy=back.width/82,back.height/88
                for rx,ry,rw,rh in ((13,48,57,10),(13,58,14,30),(55,58,15,30)):
                    box=(round(rx*sx),round(ry*sy),round((rx+rw)*sx),round((ry+rh)*sy))
                    mask.alpha_composite(back.crop(box),(box[0],box[1]))
                blit(mask,c['x'],c['y'])
        elif kind=='player':
            im=player_sprite()
            blit(im,player[0]-48,player[1]+9+7-96)
    # Render title/footer OUTSIDE 1280x720 content; game pixels stay unmodified.
    card=Image.new('RGB',(1280,785),(24,23,34))
    card.paste(image.convert('RGB'),(0,42))
    d=ImageDraw.Draw(card)
    d.text((20,7),f'{lab} ｜ V9.8.48 遊戲原始素材',font=font,fill=PALETTE)
    d.text((20,763),'以專案 PNG + 地圖 JSON + 遊戲深度規則重建預覽；非 Pygame 執行截圖',font=fontsm,fill=(231,224,210),anchor='lm')
    out=DEST/f'{mid}_PROJECT_ASSET_PREVIEW_NOT_SDL.png'
    card.save(out,optimize=True)
    print(out)
    return card
cards=[render(m,p,l) for m,p,l in zip(MAPS,PLAYERS,LABELS)]
w=2*640+12
contact=Image.new('RGB',(w,2*401+12),(21,20,31))
for i,c in enumerate(cards):
    panel=c.resize((640,392),Image.Resampling.LANCZOS)
    contact.paste(panel,((i%2)*652,(i//2)*404))
contact_path=DEST/'FOUR_MAPS_PROJECT_ASSET_PREVIEW_NOT_SDL.jpg'
contact.save(contact_path,quality=90)
print('CONTACT',contact_path)

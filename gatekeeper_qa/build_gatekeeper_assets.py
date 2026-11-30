#!/usr/bin/env python3
"""Gatekeeper asset normalization and transparent multi-track preview builder.

Does not present QA composites as actual GameScene screenshots. No pygame required.
"""
from __future__ import annotations
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path
import numpy as np
import json, math, random

OUT=Path(__file__).resolve().parent
RAW=OUT/'sources'
SHEET_DIR=OUT/'assets/characters/gatekeeper/phase1'
FX_DIR=OUT/'assets/effects/gatekeeper'
QA_DIR=OUT/'qa'
for p in (SHEET_DIR,FX_DIR,QA_DIR):p.mkdir(parents=True,exist_ok=True)

SOURCES={
    'charged_slash':'守門者蓄力斬動畫精靈表.png',
    'equipment_break':'裝備破壞_守門騎士符文施放紋理.png',
    'fire_rain':'火焰雨守門騎士動畫精靈表.png',
    'lightning':'機械聖騎士雷擊動畫精靈表.png',
    'binding_strike':'束縛打擊守門騎士動作表.png',
    'core_cycle':'守門騎士核心暴露破壞動畫圖集.png',
    'ultimate_slash_exploration':'守門者極致一刀像素動畫圖集.png',
}
DIRS=['down','left','right','up']
SCALED_CELL=320
SHEET_CELL=256

def alpha_cleanup(tile):
    a=np.asarray(tile.convert('RGBA')).copy()
    x=a[:,:,3].astype('float32')
    # Generated sheets often have low-opacity background/color matte; a threshold
    # removes it without altering source RGB of accepted high-alpha pixels.
    y=np.clip((x-34.0)*255/100.0,0,255).astype('uint8')
    y=np.where(x>220,np.maximum(y,x).astype('uint8'),y)
    a[:,:,3]=y
    return Image.fromarray(a,'RGBA')

def bbox_alpha(img,threshold=110):
    a=np.asarray(img.getchannel('A'))
    yy,xx=np.where(a>threshold)
    if len(xx)==0:return None
    return [int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]

qa={'schema':'gatekeeper_asset_qa_v1','directions':DIRS,'source_grid':'6 columns by 4 direction rows','approved':{},'flags':[], 'note':'Sprite-baked effects in source sheets still need fully separate actor sprites; background cleanup is not sprite-pose approval.'}
for sid,name in SOURCES.items():
    im=Image.open(RAW/name).convert('RGBA')
    if im.size!=(1536,1024):
        qa['flags'].append({'asset':sid,'issue':'invalid_source_grid','size':im.size});continue
    sheet=Image.new('RGBA',(SCALED_CELL*6,SCALED_CELL*4),(0,0,0,0))
    frame_info=[]
    for iy,direction in enumerate(DIRS):
        for ix in range(6):
            rect=(ix*256,iy*256,(ix+1)*256,(iy+1)*256)
            frame=alpha_cleanup(im.crop(rect))
            b=bbox_alpha(frame)
            flags=[]
            if b is None:flags.append('empty')
            elif b[0]<=3 or b[1]<=3 or b[2]>=253 or b[3]>=253:
                flags.append('original_frame_may_touch_edge')
            padded=Image.new('RGBA',(320,320),(0,0,0,0));padded.alpha_composite(frame,(32,32))
            sheet.alpha_composite(padded,(ix*320,iy*320))
            frame_info.append({'direction':direction,'index':ix,'visible_bbox_256':b,'flags':flags})
    # Each cell is padded by 32 px, so previously marginal art cannot overlap the neighbor.
    path=SHEET_DIR/f'{sid}_4dir_6f_rgba.png'
    sheet.save(path,optimize=True)
    qa['approved'][sid]={'status':'structurally_normalized_not_visual_approved','source':name,
                         'output':str(path.relative_to(OUT)),'size':list(sheet.size),
                         'grid':{'rows':4,'columns':6,'cell':[320,320]},'frames':frame_info}
    for f in frame_info:
        if f['flags']:qa['flags'].append({'asset':sid,**f})

# Reusable independent pixel-art VFX atlases; no Boss actor is baked into these.
# Do not oversell as AI-generated VFX: these are procedural, controllable independent assets.
W=160
DEFS={
    'binding_projectile':(160,160),
    'binding_impact':(160,160),
    'lightning_warning':(160,160),
    'lightning_strike':(160,256),
    'fire_warning':(160,160),
    'fire_fall':(160,256),
    'fire_impact':(160,160),
    'equipment_lock':(160,160),
}

def polyline(d,xy,fill,width=3):d.line(xy,fill=fill,width=width,joint='curve')
def glowing(img,draw_fn,radius=8,opacity=90):
    glow=Image.new('RGBA',img.size)
    dd=ImageDraw.Draw(glow)
    draw_fn(dd,(90,202,255,opacity))
    blur=glow.filter(ImageFilter.GaussianBlur(radius))
    img.alpha_composite(blur)
    draw_fn(ImageDraw.Draw(img),(186,240,255,246))

def draw_fx(skill,idx):
    w,h=DEFS[skill]
    im=Image.new('RGBA',(w,h),(0,0,0,0))
    d=ImageDraw.Draw(im)
    t=idx/7
    pulse=math.sin(math.pi*min(1.0,t))
    rng=random.Random(641+idx*37+list(DEFS).index(skill)*113)
    if skill=='binding_projectile':
        r=9+int(3*pulse)
        def action(dd,col):
            dd.ellipse((80-r,80-r,80+r,80+r),outline=col,width=4)
            for a in range(0,360,90):
                theta=math.radians(a+idx*24)
                x=80+math.cos(theta)*27;y=80+math.sin(theta)*27
                dd.rectangle((x-3,y-3,x+3,y+3),outline=col,width=2)
        glowing(im,action)
        d.ellipse((75,75,85,85),fill=(242,254,255,255))
        polyline(d,[(31,84),(49,80),(58,76)],(70,179,255,120),3)
    elif skill=='binding_impact':
        # X-crossed magic straps emerge only when projectile collision has registered.
        k=0.2+0.8*min(1,idx/3)
        left=80-int(44*k);right=80+int(44*k)
        top=80-int(34*k);bottom=80+int(34*k)
        def action(dd,col):
            dd.ellipse((left,top,right,bottom),outline=col,width=3)
            polyline(dd,[(left,top),(right,bottom)],col,3)
            polyline(dd,[(left,bottom),(right,top)],col,3)
            for x,y in [(left,top),(right,top),(left,bottom),(right,bottom)]:
                dd.ellipse((x-4,y-4,x+4,y+4),fill=col)
        glowing(im,action,6)
    elif skill=='lightning_warning':
        r=25+idx*4
        def action(dd,col):
            dd.ellipse((80-r,80-int(r*.47),80+r,80+int(r*.47)),outline=col,width=3)
            dd.line((80-r-9,80,80-r+3,80),fill=col,width=3)
            dd.line((80+r-3,80,80+r+9,80),fill=col,width=3)
            dd.line((80,80-int(r*.47)-9,80,80-int(r*.47)+6),fill=col,width=3)
            dd.line((80,80+int(r*.47)-6,80,80+int(r*.47)+9),fill=col,width=3)
        glowing(im,action)
    elif skill=='lightning_strike':
        # Sky-to-ground bolt, anchored to the targeted ground coordinates.
        y0=8 if idx>=2 else 30
        if idx<5:
            coords=[(80,y0),(70,54),(89,94),(75,139),(87,190),(80,223)]
            def action(dd,col):polyline(dd,coords,col,8)
            glowing(im,action,10,120)
            polyline(d,coords,(235,252,255,255),3)
        r=10+idx*3
        d.ellipse((80-r,225-int(r*.25),80+r,225+int(r*.25)),outline=(104,205,255,240),width=4)
        for a in range(0,360,45):
            theta=math.radians(a)
            sx=80+math.cos(theta)*r;sy=225+math.sin(theta)*r*.38
            d.line((sx,sy,sx+math.cos(theta)*8,sy+math.sin(theta)*7),fill=(164,235,255,200),width=3)
    elif skill=='fire_warning':
        r=22+idx*4
        d.ellipse((80-r,80-int(r*.50),80+r,80+int(r*.5)),outline=(255,107,32,120+idx*15),width=5)
        d.ellipse((80-r+8,80-int(r*.5)+8,80+r-8,80+int(r*.5)-8),outline=(255,191,73,170),width=2)
        for j in range(8):
            a=math.pi*2*j/8
            x=80+math.cos(a)*r;y=80+math.sin(a)*r*.5
            d.line((x,y,x+math.cos(a)*8,y+math.sin(a)*7),fill=(255,143,47,230),width=3)
    elif skill=='fire_fall':
        y=18+int(t*196)
        d.ellipse((63,y-21,97,y+21),fill=(255,87,24,230))
        d.ellipse((69,y-17,91,y+15),fill=(255,199,57,245))
        d.polygon([(70,y-13),(80,y-48),(92,y-14)],fill=(255,106,17,175))
        for j in range(8):
            dx=rng.randint(-16,16)
            d.rectangle((80+dx,y-36-j*5,83+dx,y-34-j*5),fill=(255,169,55,max(50,210-j*20)))
        d.ellipse((54,224,106,238),outline=(255,95,27,160+int(t*70)),width=4)
    elif skill=='fire_impact':
        r=12+idx*6
        d.ellipse((80-r,90-int(r*.37),80+r,90+int(r*.37)),outline=(255,139,41,max(32,255-idx*23)),width=6)
        for j in range(10):
            a=math.pi*2*j/10
            sx=80+math.cos(a)*r*.4;sy=85+math.sin(a)*r*.3
            ex=80+math.cos(a)*r;ey=85+math.sin(a)*r*.6-rng.randrange(4,12)
            d.line((sx,sy,ex,ey),fill=(255,185,78,max(40,255-idx*23)),width=4)
    elif skill=='equipment_lock':
        r=int(29+8*pulse)
        def action(dd,col):
            pts=[(80+math.cos(math.pi*j/3)*r,80+math.sin(math.pi*j/3)*r) for j in range(6)]
            dd.line(pts+[pts[0]],fill=col,width=3)
            dd.arc((67,55,93,86),180,360,fill=col,width=4)
            dd.rectangle((61,75,99,109),outline=col,width=3)
        glowing(im,action)
        d.ellipse((77,87,83,93),fill=(255,248,216,245))
    return im

fx_manifest={}
for sk,(w,h) in DEFS.items():
    sheet=Image.new('RGBA',(w*8,h),(0,0,0,0))
    frames=[]
    for k in range(8):
        im=draw_fx(sk,k)
        sheet.alpha_composite(im,(k*w,0))
        frames.append(im)
    sheet.save(FX_DIR/f'{sk}_8f.png',optimize=True)
    fx_manifest[sk]={'file':f'assets/effects/gatekeeper/{sk}_8f.png','frames':8,'frame_width':w,'frame_height':h,'background':'transparent','contains_actor':False}

# Sample 4 directional GIFs showing real image frames, not game screenshots.
BG=(20,28,41,255)
for sid in ('charged_slash','equipment_break','fire_rain','lightning','binding_strike','core_cycle'):
    if sid not in qa['approved']:continue
    src=Image.open(SHEET_DIR/f'{sid}_4dir_6f_rgba.png').convert('RGBA')
    frames=[]
    for f in range(6):
        canvas=Image.new('RGBA',(640,540),BG)
        d=ImageDraw.Draw(canvas)
        # All four directions visible at once, each shows the same phase frame.
        for j in range(4):
            frame=src.crop((f*320,j*320,(f+1)*320,(j+1)*320))
            frame=frame.resize((254,254),Image.Resampling.NEAREST)
            x=(j%2)*320+33; y=(j//2)*270+10
            canvas.alpha_composite(frame,(x,y))
        frames.append(canvas.convert('RGB'))
    frames[0].save(QA_DIR/f'{sid}_4dir_preview.gif',save_all=True,append_images=frames[1:]+frames[-2::-1],duration=180,loop=0,optimize=False)

# Multi-track demos: actor pose and independent effects are deliberately NOT baked together.
# Distinct locations for target marker and flame fall prove gameplay-compatible compositing.
TRACKS=[('charged_slash','lightning'),('binding_strike','lightning'),('fire_rain','lightning'),('charged_slash','equipment_break')]
for sk1,sk2 in TRACKS:
    frames=[]
    base=Image.open(SHEET_DIR/f'{sk1}_4dir_6f_rgba.png').convert('RGBA')
    for f in range(18):
        canvas=Image.new('RGBA',(640,360),(28,39,50,255))
        d=ImageDraw.Draw(canvas)
        for xx in range(0,640,32):d.line((xx,0,xx,360),fill=(48,55,61,70))
        for yy in range(0,360,32):d.line((0,yy,640,yy),fill=(48,55,61,70))
        # For timer logic, animation actor is independently chosen by body-action track.
        actor_index=min(5,int(f/3))
        actor=base.crop((actor_index*320,0,(actor_index+1)*320,320)).resize((226,226),Image.Resampling.NEAREST)
        canvas.alpha_composite(actor,(72,89))
        # Events are separate runtime tracks (place at boss/player/world coordinates).
        if sk2=='lightning':
            if 3<=f<11:
                im=draw_fx('lightning_warning',(f-3)%8)
                canvas.alpha_composite(im,(400,185))
            if 11<=f<17:
                im=draw_fx('lightning_strike',(f-11)%8)
                canvas.alpha_composite(im,(400,17))
        else:
            if 2<=f<10:
                im=draw_fx('equipment_lock',(f-2)%8)
                canvas.alpha_composite(im,(260,133))
        if sk1=='binding_strike' and 4<=f<13:
            im=draw_fx('binding_projectile',(f-4)%8)
            x=205+min(225,(f-4)*34)
            canvas.alpha_composite(im,(x,132))
            if f>=11:canvas.alpha_composite(draw_fx('binding_impact',min(7,f-11)),(400,170))
        if sk1=='fire_rain':
            # Three independent random but deterministic impact locations.
            for k,(x,y) in enumerate(((319,142),(445,230),(538,129))):
                if 2+k*3<=f<10+k*2:
                    im=draw_fx('fire_warning',(f-2-k*3)%8)
                    canvas.alpha_composite(im,(x-80,y-76))
                elif 10+k*2<=f<16+k*2:
                    im=draw_fx('fire_fall',min(7,(f-10-k*2)))
                    canvas.alpha_composite(im,(x-80,y-220))
        frames.append(canvas.convert('RGB'))
    frames[0].save(QA_DIR/f'combo_{sk1}_and_{sk2}_independent_tracks.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)

# Full playable animation routing manifest for the non-Pygame prototype and later runtime.
manifest={
 'schema':'gatekeeper_animation_assets_v1','status':'technical_preview_not_game_visual_approved',
 'actor_direction_order':DIRS,'source_actor_action_frames':6,'actor_cell_size':320,
 'actor_sheets':{k:v['output'] for k,v in qa['approved'].items()},
 'separate_effects':fx_manifest,
 'phase2':'phase2 transformed actor still requires visually consistent approved asset; no substitute from cinematic collage',
 'legacy_error_corrected':'binding_strike=remote projectile, NOT melee sword attack',
 'animation_isolated_tracks':{'body':1,'mechanical_device':1,'effect_tracks':2},
 'effect_rules':{'binding_projectile':'spawn from boss cast -> fly -> terrain blocks -> on hit only bind',
   'lightning':'capture player position -> fixed warning -> lightning at marked position',
   'fire_rain':'random large area distinct valid ground positions; separate telegraphs and impacts',
   'equipment_break':'100 percent equipment numeric buff suppression for 5 seconds, no damage'},
 'qa':'not actual GameScene.draw screenshots'
}
(OUT/'gatekeeper_assets_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'gatekeeper_asset_qa_report.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print('Normalized',len(qa['approved']),'actor skill sheets and',len(fx_manifest),'separate VFX atlases; QA flags',len(qa['flags']))

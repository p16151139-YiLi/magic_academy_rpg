"""V9.8.75: front/back horizontal slash and transverse bow-draw animation.

Reuses only the complete, independent character sprites and asset palette.
Never rotates/skews a character torso and never crops objects from maps.
Visual-only animation: does not alter any collision or gameplay mechanics.
"""
from pathlib import Path
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'
FX=ROOT/'assets/effects/skills/melee_mage'
FACE_ROWS={'down':0,'left':1,'right':2,'up':3}
AZURE=(54,158,255,155)
CYAN=(118,229,255,255)
CORE=(232,249,255,255)
SKIN=(228,173,145,255)
DARK=(65,48,84,240)
GOLD=(213,168,112,245)
STEPS=[0,.13,.28,.48,.68,.86,1.0,1.0,.85,.54,.26,0]


def clear_old_weapon(frame, face, form):
    """Erase only the bright energy silhouette; do not warp limbs/torso."""
    ar=np.array(frame.convert('RGBA'))
    yy,xx=np.mgrid[:96,:96]
    if face=='down':
        z=(xx>= (48 if form=='melee' else 49)) &(xx<=86) & (yy>=11) & (yy<=78)
    else:
        z=(xx<= (47 if form=='melee' else 48)) &(xx>=8) & (yy>=11) & (yy<=75)
    r,g,b,a=[ar[:,:,i].astype('float') for i in range(4)]
    energy=z &(a>20) &(b>106) & (b-r>22) & (b-g>8)
    mask=Image.fromarray((energy*255).astype('uint8')).filter(ImageFilter.MaxFilter(7))
    m=np.array(mask)/255.
    # Protect the natural exposed face, hands, and hem. Color is retained without
    # projecting any limb into a rotated/pasted copy of itself.
    skin=(r>g*1.19)&(r>b*1.12)&(a>135)
    protect = skin | ((yy>70)&(xx>35)&(xx<69))
    m[protect]*=.20
    ar[:,:,3]=(a*(1-m)).astype('uint8')
    return Image.fromarray(ar,'RGBA')


def glowy_line(layer,points,color=CYAN,base_width=2,glow_width=7):
    d=ImageDraw.Draw(layer,'RGBA')
    d.line(points,fill=(50,149,254,90),width=glow_width,joint='curve')
    d.line(points,fill=(72,177,255,190),width=max(base_width+1,4),joint='curve')
    d.line(points,fill=color,width=base_width,joint='curve')
    d.line(points,fill=CORE,width=1,joint='curve')


def draw_arm(draw, origin, hand):
    # Hand and short sleeve are part of the pose; boots and torso do not move.
    draw.line([origin,hand],fill=(37,31,59,255),width=7)
    draw.line([origin,hand],fill=(92,70,117,245),width=5)
    draw.line([origin,hand],fill=GOLD,width=1)
    x,y=hand
    draw.ellipse((x-3,y-3,x+3,y+3), fill=(67,47,56,255),outline=GOLD,width=1)
    draw.ellipse((x-2,y-2,x+1,y+1),fill=SKIN)


def draw_horizontal_slash(body, face, idx):
    """Cross-body horizontal blade arc, with no rotated torso or duplicated actor."""
    if idx in (0,11): return body
    z=Image.new('RGBA',body.size)
    d=ImageDraw.Draw(z,'RGBA')
    down=face=='down'
    cy=58 if down else 56
    # Sword is first raised diagonally as in the battle-ready image, then
    # swings side-to-side. It returns diagonally just before idle resumes.
    hands_down=[None,49,45,36,30,37,47,57,63,62,50,None]
    hands_up=[None,40,45,54,65,59,49,39,32,33,42,None]
    degrees_down=[None,-42,-20,0,0,0,0,0,0,-12,-42,None]
    degrees_up=[None,-138,-158,-180,-180,-180,-180,-180,-180,-165,-138,None]
    hx=(hands_down if down else hands_up)[idx]
    angle=math.radians((degrees_down if down else degrees_up)[idx])
    hy=cy-7 if idx in (1,2,10) else cy
    shoulder=(43,46) if down else (49,47)
    hand=(hx,hy)
    draw_arm(d,shoulder,hand)
    length=30
    tip=(int(round(hx+length*math.cos(angle))),
         int(round(hy+length*math.sin(angle))))
    mid=(int((hx+tip[0])/2),int((hy+tip[1])/2))
    glowy_line(z,[hand,mid,tip],base_width=2,glow_width=6)
    d=ImageDraw.Draw(z,'RGBA')
    d.line(((hx-3,hy+3),(hx+3,hy+3)),fill=GOLD,width=2)
    # Sword's bright tip is tapered instead of a uniform rectangular beam.
    d.ellipse((tip[0]-1,tip[1]-1,tip[0]+1,tip[1]+1),fill=CORE)
    if 4<=idx<=9:
       # Arc follows the same screen-space direction as the sword and extends
       # beyond the body. This is only visual; the up/down hit cone is unchanged.
       arc_center=(hx+tip[0])//2
       radius=14+int(5*(1-abs(idx-7)/4))
       box=(arc_center-radius,cy-radius+5,arc_center+radius,cy+radius+5)
       d.arc(box,205 if down else 190,330 if down else 320,
             fill=(83,205,255,170),width=2)
    body.alpha_composite(z)
    return body


def _bow_limb_points(cx,cy,half,angle):
    # Basic transverse bow is an arch: endpoints left/right, arc rises above
    # the grip. Rotate the *weapon only* into that arch across the first frames.
    base=[(-half,0),(-half*.75,-8),(-half*.3,-13),(0,-14),
          (half*.3,-13),(half*.75,-8),(half,0)]
    c,s=math.cos(angle),math.sin(angle)
    return [(int(round(cx+x*c-y*s)),int(round(cy+x*s+y*c))) for x,y in base]


def draw_horizontal_bow(body, face, idx):
    """Horizontal bow with transverse hand draw and release on index 9."""
    if idx in (0,11):return body
    down=face=='down'
    p=STEPS[idx]
    full=(3<=idx<=9)
    # The first two images turn only the bow from the battle-ready vertical
    # stance toward a low chest-level transverse shot. No body rotation.
    if idx==1:
       cx,cy=(65,50) if down else (31,49)
       ang=math.radians(63 if down else -63)
    elif idx==2:
       cx,cy=(57,56) if down else (39,54)
       ang=math.radians(25 if down else -25)
    elif idx==10:
       cx,cy=(64,49) if down else (32,49)
       ang=math.radians(55 if down else -55)
    else:
       cx,cy=(48,64) if down else (48,59)
       ang=0.
    half=23+(5 if idx in (5,6,7,8) else 0)
    points=_bow_limb_points(cx,cy,half,ang)
    z=Image.new('RGBA',body.size)
    d=ImageDraw.Draw(z,'RGBA')
    if full:
       # Visible two-handed transverse draw. Cuffs stay connected to shoulders.
       draw_arm(d,(41,51 if down else 47),(cx-half+5,cy))
       draw_arm(d,(55,51 if down else 47),(cx+half-5,cy))
    else:
       # For the brief pivot, one hand supports the bow from the original grip.
       draw_arm(d,(47,51 if down else 47),(cx,cy))
    glowy_line(z,points,base_width=2,glow_width=7)
    d=ImageDraw.Draw(z,'RGBA')
    endpoint_l,endpoint_r=points[0],points[-1]
    if full and idx<=8:
        pulled=4+int(9*p)
        center=(cx,cy+pulled if down else cy-pulled)
        d.line((endpoint_l,center,endpoint_r),fill=(188,244,255,220),width=1)
        d.ellipse((center[0]-3,center[1]-2,center[0]+2,center[1]+2),fill=SKIN)
        target_y=cy+14 if down else cy-14
        d.line((center,(cx,target_y)),fill=(80,213,255,245),width=3)
        d.line((center,(cx,target_y)),fill=CORE,width=1)
        d.polygon(((cx,target_y+(3 if down else -3)),
                   (cx-3,target_y+(-1 if down else 1)),
                   (cx+3,target_y+(-1 if down else 1))),fill=CORE)
    else:
        d.line((endpoint_l,(cx,cy),endpoint_r),fill=(187,234,255,170),width=1)
    body.alpha_composite(z)
    return body


def build_balanced():
    for form in ('melee','ranged'):
        target=ART/f'combat_action_{form}.png'
        sheet=Image.open(target).convert('RGBA')
        ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
        for face in ('down','up'):
            row=FACE_ROWS[face]
            original=ready.crop((0,row*96,96,(row+1)*96))
            clean=clear_old_weapon(original,face,form)
            for idx in range(12):
                # Original ready at both ends, no body rotation or model switch.
                body=original.copy() if idx in (0,11) else clean.copy()
                body=(draw_horizontal_slash(body,face,idx) if form=='melee'
                      else draw_horizontal_bow(body,face,idx))
                pad=Image.new('RGBA',(160,112))
                pad.alpha_composite(body,(32,16))
                sheet.paste(pad,(160*idx,112*row))
        sheet.save(target,optimize=True)


def build_melee_visual_fx():
    # Skill art only. The melee actor still renders its own 64x64 attack
    # animation. No replacement character is composited at any frame.
    fw=180;fh=180
    sheet=Image.new('RGBA',(fw*12,fh*2))
    for row,face in enumerate(('down','up')):
      for idx in range(12):
        frame=Image.new('RGBA',(fw,fh));d=ImageDraw.Draw(frame,'RGBA')
        p=STEPS[idx]
        if 1<=idx<=10:
          cx=90; cy=90 if face=='down' else 79
          start=40+int(27*(2*p-1));end=140-int(27*(1-p))
          if start>end:start,end=end,start
          d.arc((start,cy-28,end,cy+28),195 if idx<7 else 225,
                350 if idx<7 else 365,fill=(65,161,255,150),width=8)
          d.arc((start,cy-27,end,cy+27),196 if idx<7 else 226,
                349 if idx<7 else 359,fill=CORE,width=3)
          # Blade sweep clear enough to read as a broad horizontal cut.
          y=cy+6-4*int(idx>=7)
          d.line(((start,y),(end,y-5)),fill=(70,166,255,150),width=8)
          d.line(((start,y),(end,y-5)),fill=(209,250,255,240),width=2)
        sheet.alpha_composite(frame,(idx*fw,row*fh))
    dest=FX/'melee_horizontal_slash_v9875.png'
    sheet.save(dest,optimize=True)


def write_manifest():
    data={
       'version':'V9.8.75','baseline':'V9.8.74',
       'actors':['balanced_mage','melee_mage'],
       'changed':[
          'Up/down balanced blade cross-slash uses grounded stable body and transverse weapon/hand animation',
          'Up/down balanced bow uses transverse draw with animated hands/string; projectile remains facing-aligned',
          'Melee enhanced-slash renders a distinct transverse front/back effect without replacing its actor',
          'All collision/damage/release times remain in pre-existing combat code',
       ],
       'timeline_event_frames':{'balanced_slash':7,'balanced_arrow':9,'melee_empowered_slash':7},
       'limitations':[
          'These are programmatically authored 2D keyframes, not independently hand-drawn actor animation',
          'Original held weapon may retain partial aura where the hands intersect',
          'Actual Pygame gameplay animation inspection is required before calling the artwork final',
       ]
    }
    (ART/'v9875_motion_manifest.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    build_balanced();build_melee_visual_fx();write_manifest()
    print('V9.8.75 front/back transverse animations generated without torso rotations')

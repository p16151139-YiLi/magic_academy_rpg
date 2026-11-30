"""Deterministic transparent game VFX, generated from geometry not poster crops.

Only paints non-actor magical arcs. Direction vectors and effect range have
one-to-one correspondence with the melee skill cone (100px, 100 degrees).
"""
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import math,random
PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'assets/effects/skills/v9890'
FACES=('down','left','right','up')
SIDE=256;CX=CY=SIDE//2
DAMAGE_FRAME=7

def ray(face,theta,radius):
    theta=math.radians(theta)
    u,v=math.cos(theta)*radius,math.sin(theta)*radius
    if face=='right': return (CX+u,CY+v)
    if face=='left': return (CX-u,CY+v)
    if face=='down': return (CX+v,CY+u)
    return (CX+v,CY-u)

def polyline(draw,face,rad,lo,hi,color,width):
    pts=[tuple(map(round,ray(face,lo+i*(hi-lo)/max(1,int((hi-lo)/2)),rad)))
         for i in range(max(1,int((hi-lo)/2))+1)]
    if len(pts)>1:draw.line(pts,fill=color,width=width,joint='curve')

def glowframe(face,n):
    base=Image.new('RGBA',(SIDE,SIDE),(0,0,0,0))
    glow=Image.new('RGBA',base.size)
    gi=ImageDraw.Draw(glow)
    body=Image.new('RGBA',base.size)
    si=ImageDraw.Draw(body)
    # One full beat at frame 7 is the sole physical hit event.
    if n<=1: intensity=0.0
    elif n<=4: intensity=(n-1)/5.
    elif n<=7: intensity=(n-1)/6.
    else: intensity=max(0,(12-n)/6.)
    if intensity:
        lo=-50.;hi=min(50.,-50.+100*min(1.,(n-1)/6.))
        if n>7:lo=-50+(n-7)*4;hi=50-(n-7)*4
        sweep=[lo+(hi-lo)*i/42 for i in range(43)]
        # This is a filled *thick* magical crescent, not a set of concentric lines.
        # At the side tips the inner/outer boundaries meet; at its middle the
        # energy has a 40-50px blade-like body. Never beyond reach=100.
        outer=[tuple(map(round,ray(face,t,98-2*(abs(t)/50)**2))) for t in sweep]
        inner=[tuple(map(round,ray(face,t,46+49*(abs(t)/50)**1.65))) for t in reversed(sweep)]
        shell=outer+inner
        gi.polygon(shell,fill=(51,104,252,round(135*intensity)))
        si.polygon(shell,fill=(40,123,251,round(155*intensity)))
        # Thick luminous interior and cyan-white upper cutting crest.
        for rad,width,col in [
            (93,21,(78,158,255,round(175*intensity))),
            (88,14,(150,234,255,round(218*intensity))),
            (84,7,(237,254,255,round(238*intensity))),
            (69,10,(251,173,67,round(232*intensity))),
            (64,4,(255,239,174,round(255*intensity))),
        ]:
            polyline(si,face,rad,lo,hi,col,width)
        # Link the crescent to the original melee mage's *hand*.
        # The actor center is ~32px ABOVE the collision center. Without this
        # tail the center-of-damage arc reads as a detached magic projectile.
        sources={'down':(-10,-29),'left':(-21,-30),
                 'right':(20,-29),'up':(12,-31)}
        sx,sy=sources[face]
        start=(CX+sx,CY+sy)
        inner=tuple(map(round,ray(face,0,48)))
        center=(round(start[0]*.44+inner[0]*.56),
                round(start[1]*.44+inner[1]*.56))
        # The connector is curving, translucent magic, not another actor or
        # an infinitely long projectile.
        tail_alpha=round(170*intensity)
        gi.line([start,center,inner],fill=(50,149,254,tail_alpha),width=22)
        si.line([start,center,inner],fill=(46,153,255,round(160*intensity)),width=11)
        si.line([start,center,inner],fill=(173,231,255,round(205*intensity)),width=5)
        # Gold flecks follow the hand, never straying outside the hitbox.
        fx=round(.65*start[0]+.35*inner[0]);fy=round(.65*start[1]+.35*inner[1])
        si.ellipse((fx-3,fy-3,fx+3,fy+3),fill=(255,223,129,round(242*intensity)))
        # Gold-blue veins ripple inside the thick body, never overwriting the actor.
        for theta in [-30,-10,13,34]:
            if lo<=theta<=hi:
                p=tuple(map(round,ray(face,theta,54)))
                q=tuple(map(round,ray(face,theta+4,87)))
                si.line([p,q],fill=(242,226,189,round(118*intensity)),width=3)
        if n in (6,7,8):
            strength={6:.55,7:1.,8:.55}[n]
            ix,iy=ray(face,0,89)
            rad=round(15*strength)
            gi.ellipse((ix-rad*2.2,iy-rad*2.2,ix+rad*2.2,iy+rad*2.2),fill=(18,118,251,140))
            si.ellipse((ix-rad,iy-rad,ix+rad,iy+rad),fill=(239,250,255,round(190*strength)))
        rnd=random.Random(99100+int(n)*17+FACES.index(face)*87)
        for _ in range(13 if n in (6,7,8) else 8):
            theta=rnd.uniform(lo,hi)
            radius=rnd.uniform(46,99)
            x,y=ray(face,theta,radius)
            rr=rnd.choice((1,1,2,3))
            col=rnd.choice(((128,220,255),(255,206,100),(173,113,245)))
            si.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col+(int(190*intensity),))
    base=Image.alpha_composite(base,glow.filter(ImageFilter.GaussianBlur(9)))
    rendered=Image.alpha_composite(base,body)
    # Soft glow must not imply a larger damage cone than the 100px hitbox.
    # Any pixel outside the range is fully transparent.
    a=rendered.getchannel('A')
    px=a.load()
    for yy in range(SIDE):
        for xx in range(SIDE):
            r=math.hypot(xx-CX,yy-CY)
            if r>100: px[xx,yy]=0
            elif r>96: px[xx,yy]=round(px[xx,yy]*(100-r)/4.)
    rendered.putalpha(a)
    return rendered

sheet=Image.new('RGBA',(SIDE*12,SIDE*4),(0,0,0,0))
for row,face in enumerate(FACES):
    for n in range(12):
        img=glowframe(face,n)
        sheet.alpha_composite(img,(n*SIDE,row*SIDE))
p=ROOT/'melee_empowered_slash_4dir_12.png'
sheet.save(p,optimize=True)
print('wrote',p,sheet.size,p.stat().st_size)
# Preview WITHOUT an actor or text, to confirm orientation at the actual hit frame.
qa=PROJECT/'docs/v9891/melee_slash_four_facing_hitframe_EFFECT_ONLY.png'
qa.parent.mkdir(parents=True,exist_ok=True)
preview=Image.new('RGBA',(4*SIDE,SIDE))
for i in range(4):preview.alpha_composite(sheet.crop((7*SIDE,i*SIDE,8*SIDE,(i+1)*SIDE)),(i*SIDE,0))
preview.save(qa)
print('qa',qa)

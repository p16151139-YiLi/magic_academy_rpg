"""V9.8.82 independent original pixel-VFX for melee mage.

Generates COMPLETE transparent effect-only frames from mathematical paths.
No pre-existing sprite is cropped, reused, spliced, or pasted, and no actor
pixels are present.  The original melee-mage model and game collision stay
unchanged.  Four directions x twelve frames, 160 px transparent cells.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, random

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'assets/effects/skills/melee_mage'
DEST.mkdir(parents=True,exist_ok=True)
S=160
FACES=('down','left','right','up')
FRAME_COUNT=12


def qcurve(p0,p1,p2,t):
    return ((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0],
            (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1])


def layered_stroke(img, pts, strength=1.0, widths=(24,11,5,2), palette=None):
    if len(pts)<2:return
    palette=palette or ((23,81,220,65),(31,174,247,150),(104,231,255,230),(239,250,255,250))
    base=Image.new('RGBA',(S,S)); d=ImageDraw.Draw(base,'RGBA')
    pp=[(round(x),round(y)) for x,y in pts]
    for i,(w,col) in enumerate(zip(widths,palette)):
        a=round(col[3]*strength)
        if a<=0:continue
        d.line(pp, fill=(*col[:3],min(255,a)),width=w,joint='curve')
    # Soft halo blends without touching any avatar pixels.
    halo=Image.new('RGBA',(S,S)); hd=ImageDraw.Draw(halo,'RGBA')
    hd.line(pp,fill=(53,149,255,round(125*strength)),width=16,joint='curve')
    halo=halo.filter(ImageFilter.GaussianBlur(radius=7))
    img.alpha_composite(halo)
    img.alpha_composite(base)


def spark(img,x,y,r,col,alpha=1.0):
    r=max(1,int(r))
    a=max(0,min(255,int(col[3]*alpha)))
    if a==0:return
    halo=Image.new('RGBA',(S,S));draw=ImageDraw.Draw(halo,'RGBA')
    draw.ellipse((x-r*3,y-r*3,x+r*3,y+r*3), fill=(*col[:3],round(a*.24)))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(radius=2)))
    d=ImageDraw.Draw(img,'RGBA')
    d.ellipse((x-r,y-r,x+r,y+r),fill=(*col[:3],a))
    if r>=2:
        d.line((x-r*2,y,x+r*2,y),fill=(246,243,215,round(a*.65)),width=1)
        d.line((x,y-r*2,x,y+r*2),fill=(246,243,215,round(a*.55)),width=1)


def oval_points(cx,cy,rx,ry,start,end,num=45):
    return [(cx+rx*math.cos(math.radians(start+(end-start)*i/(num-1))),
             cy+ry*math.sin(math.radians(start+(end-start)*i/(num-1)))) for i in range(num)]


def slash_path(face):
    # Down/up are true left-to-right horizontal sword sweeps in the target-facing
    # half-plane. Left/right crescents live to the respective sides of the actor.
    if face=='down': return (27,90),(80,132),(133,90)
    if face=='up': return (27,54),(80,9),(133,54)
    if face=='left': return (72,22),(14,70),(72,132)
    return (88,22),(146,70),(88,132)


def make_slash(face,f):
    im=Image.new('RGBA',(S,S),(0,0,0,0))
    p0,p1,p2=slash_path(face)
    rng=random.Random(1723 + 91*FACES.index(face)+f)
    if f<=2:
        # Energy starts close to real sword; never draw a second blade/character.
        anchor={'down':(78,96),'up':(80,52),'left':(54,76),'right':(108,76)}[face]
        for i in range(3+2*f):
            ang=rng.random()*2*math.pi;r=4+rng.random()*(8+f*5)
            x=anchor[0]+math.cos(ang)*r;y=anchor[1]+math.sin(ang)*r
            spark(im,x,y,1+(i%3==0),(255,204,109,240) if i%3==0 else (72,195,255,200),.7)
        return im
    if 3<=f<=8:
        grow={3:.22,4:.47,5:.73,6:.9,7:1,8:.78}[f]
        intensity={3:.35,4:.56,5:.78,6:.92,7:1,8:.63}[f]
        # The attack travels across the whole actual sword-swing arc.
        pts=[qcurve(p0,p1,p2, j/(63-1)*grow) for j in range(63)]
        layered_stroke(im,pts,intensity)
        if f>=5:
            # Secondary subtle gold edge preserves melee-specific visual style.
            shifted=[(x+1.5,y+2) for x,y in pts]
            layer=Image.new('RGBA',(S,S));d=ImageDraw.Draw(layer,'RGBA')
            d.line(shifted,fill=(245,190,95,int(140*intensity)),width=2,joint='curve')
            im.alpha_composite(layer)
        for k in range(8):
            pt=pts[(11*k+9)%len(pts)]
            dx=rng.uniform(-7,7);dy=rng.uniform(-9,9)
            spark(im,pt[0]+dx,pt[1]+dy,1 if k%2 else 2,(99,216,255,220) if k%3 else (255,210,114,235),intensity)
    else:
        for k in range(11 if f==9 else 7 if f==10 else 4):
            t=rng.random();x,y=qcurve(p0,p1,p2,t)
            spark(im,x+rng.uniform(-10,10),y+rng.uniform(-9,9),1,(70,171,242,185) if k%3 else (255,215,133,205),.45)
    return im


def shield_segments(im,face,step,power):
    # Separate layered barrier arcs that collapse toward the sword-hand side.
    turn={'down':0,'left':-18,'right':18,'up':0}[face]
    cx=80+turn*.25;cy=79
    for k,(start,stop) in enumerate(((201,336),(17,157))):
        rx=48+step*12;ry=57+step*7
        points=oval_points(cx,cy,rx,ry,start+turn*.1,stop+turn*.1)
        layered_stroke(im,points,power*.7,widths=(14,7,3,1),palette=(
            (29,92,187,45),(43,150,235,130),(78,206,244,230),(237,252,255,245)))
    # Gold defensive geometry; later transfers inward / toward striking hand.
    d=ImageDraw.Draw(im,'RGBA')
    for j in range(5):
        a=2*math.pi*j/5+step*.2
        x=cx+math.cos(a)*(41-step*7)
        y=cy+math.sin(a)*(46-step*7)
        d.ellipse((x-1,y-1,x+1,y+1),fill=(250,212,107,round(225*power)))


def make_conversion(face,f):
    im=Image.new('RGBA',(S,S),(0,0,0,0))
    rng=random.Random(3331+133*FACES.index(face)+f)
    if f<=7:
        power=.25+.75*(f/7)
        shield_segments(im,face,step=f/7,power=power)
    else:
        shield_segments(im,face,step=1-(f-7)/5,power=max(.10,1-(f-7)/5))
    # Defensive blue band shrinks; golden motes migrate to attack-hand location.
    target={'down':(97,87),'left':(53,84),'right':(112,84),'up':(103,56)}[face]
    src=(80,78)
    t=min(1,max(0,(f-2)/5))
    for k in range(10):
        a=k*2*math.pi/10+f*.27
        r=(43*(1-t)+8*t)
        x=src[0]+r*math.cos(a)+(target[0]-src[0])*t
        y=src[1]+r*math.sin(a)+(target[1]-src[1])*t
        spark(im,x,y,1+(k%4==0),(255,211,108,235) if k%2 else (100,222,255,210),.4+ .6*min(1,f/7))
    if f==7:
        for k in range(9):
            a=k*2*math.pi/9
            spark(im,target[0]+10*math.cos(a),target[1]+10*math.sin(a),2,(255,224,134,240))
    return im


def make_last_stand(face,f):
    im=Image.new('RGBA',(S,S),(0,0,0,0))
    rng=random.Random(7021+41*FACES.index(face)+f)
    if f<=7:
        intensity=.12+.88*f/7
        radius=.36+.64*f/7
    else:
        intensity=max(.14,1-.17*(f-7));radius=1.0
    # A circular ward shell around the original actor, not a replacement actor.
    cx,cy=80,79
    for start,stop in ((185,345),(5,165)):
        pts=oval_points(cx,cy,56*radius,66*radius,start,stop)
        layered_stroke(im,pts,intensity*.72,widths=(15,7,3,1),palette=(
            (22,78,187,42),(59,155,236,115),(119,224,255,230),(252,241,206,245)))
    d=ImageDraw.Draw(im,'RGBA')
    if f>=3:
        # Faceted gold lines form shield without overwhelming the character.
        corners=[(cx+math.cos(math.pi*2*k/6)*47*radius,
                  cy+math.sin(math.pi*2*k/6)*57*radius) for k in range(6)]
        d.line(corners+[corners[0]],fill=(240,188,99,round(82*intensity)),width=2)
        for x,y in corners:
            spark(im,x,y,2,(249,201,93,210),intensity)
    # At frame F8 the ward activates with a bright compact protective pulse.
    if 5<=f<=9:
        k=(f-5)/4
        rr=12+26*k
        for a0,a1 in ((-74,60),(113,249)):
            pts=oval_points(cx,cy,rr,rr*.74,a0,a1)
            layered_stroke(im,pts,(1-abs(f-7)*.22)*.65,widths=(12,6,3,1))
    for k in range(9):
        a=rng.random()*2*math.pi
        rr=(20+rng.random()*42)*radius
        spark(im,cx+rr*math.cos(a),cy+rr*math.sin(a),1+(k%3==0),
              (254,213,108,235) if k%3==0 else (117,205,255,210),intensity)
    return im



def make_mana_fortify(face,f):
    """Steady double-defense boost; distinct from defensive energy *conversion*."""
    im=Image.new('RGBA',(S,S),(0,0,0,0))
    rng=random.Random(8101+53*FACES.index(face)+f)
    power= min(1.0,(f+1)/7) if f<=6 else max(.13,1-(f-6)*.14)
    cx,cy=80,82
    # Staggered translucent diamond ward plates, never a complete actor.
    d=ImageDraw.Draw(im,'RGBA')
    diamonds=[]
    for side in (-1,1):
        x=cx+side*(24+14*power)
        y=cy+(-9 if face=='up' else 4)
        diamonds.append([(x,y-29),(x+side*13,y),(x,y+29),(x-side*13,y),(x,y-29)])
    for pts in diamonds:
        lay=Image.new('RGBA',(S,S));ld=ImageDraw.Draw(lay,'RGBA')
        ld.polygon(pts,fill=(43,124,185,round(46*power)))
        ld.line(pts,fill=(119,234,243,round(180*power)),width=2,joint='curve')
        im.alpha_composite(lay)
        for x,y in pts[:4]:spark(im,x,y,1,(190,249,240,205),power)
    # Vertical mana current rising gently around both shoulders.
    for k in range(9):
        x=cx+rng.uniform(-38,38)
        y=cy+38-rng.random()*96-(f%4)*2
        spark(im,x,y,1+(k%4==0),(79,221,240,198) if k%3 else (248,210,116,195),power)
    if 4<=f<=9:
        for start,stop in ((185,360),(10,176)):
            pts=oval_points(cx,cy,34+f/2,48,start,stop)
            layered_stroke(im,pts,power*.45,widths=(9,5,2,1),palette=(
              (18,96,160,36),(41,184,205,100),(116,237,229,200),(228,255,250,240)))
    return im

def create_sheet(func,out):
    sheet=Image.new('RGBA',(12*S,4*S),(0,0,0,0))
    for row,face in enumerate(FACES):
        for f in range(FRAME_COUNT):
            frame=func(face,f)
            assert frame.mode=='RGBA' and frame.getbbox() is not None
            assert frame.getpixel((0,0))[3]==0
            sheet.alpha_composite(frame,(f*S,row*S))
    sheet.save(out,optimize=True)
    return sheet


def main():
    files={
      'melee_empowered_slash_v9882_fx.png':make_slash,
      'melee_defense_conversion_v9882_fx.png':make_conversion,
      'melee_last_stand_v9882_fx.png':make_last_stand,
      'melee_mana_fortify_v9882_fx.png':make_mana_fortify,
    }
    for name,func in files.items():
        sheet=create_sheet(func,DEST/name)
        print(f'{name}: {sheet.size}, {sum(1 for x in sheet.getchannel("A").tobytes() if x):,} nontransparent px')

if __name__=='__main__':main()

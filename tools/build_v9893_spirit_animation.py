"""Regenerable, TRUE RGBA effect-only 4-facing/12-frame game sprite atlases.

These are independent game particles, not posters and never contain an actor.
The in-game balanced mage is rendered exactly once by PlayerEntity.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, random, json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/effects/skills/v9893'
OUT.mkdir(parents=True,exist_ok=True)
UI=ROOT/'assets/ui/v9893'; UI.mkdir(parents=True,exist_ok=True)
FACES=('down','left','right','up')
PALETTES={
    'spirit': ((53,191,255),(251,196,86),(255,243,169)),
    'spend': ((145,95,255),(244,193,85),(250,235,166)),
    'lifesteal': ((34,193,170),(110,243,195),(245,250,202)),
    'haste': ((55,173,246),(132,213,252),(244,246,255)),
    'drive': ((39,156,242),(109,225,246),(216,241,255)),
    'decay': ((114,108,213),(178,168,185),(214,200,194))
}

def rgba(c,a): return (*c,max(0,min(255,int(a*1.18))))
def point(cx,cy,rx,ry,angle):return (round(cx+rx*math.cos(angle)),round(cy+ry*math.sin(angle)))
def star(d,c,size,col):
    x,y=c
    d.polygon([(x,y-size),(x+max(1,size//3),y-max(1,size//3)),(x+size,y),
               (x+max(1,size//3),y+max(1,size//3)),(x,y+size),
               (x-max(1,size//3),y+max(1,size//3)),(x-size,y),
               (x-max(1,size//3),y-max(1,size//3))], fill=col)
def stroke(d,points,color,width=1):
    if len(points)>1:
        d.line(points,fill=(*color[:3],round(color[3]*.22)),width=width+3,joint='curve')
        d.line(points,fill=color,width=width,joint='curve')
def arc_points(cx,cy,r,lower,upper,count=28,elliptic=.60):
    return [point(cx,cy,r,r*elliptic,lower+(upper-lower)*j/(count-1)) for j in range(count)]

def frame_for(kind,face,i):
    im=Image.new('RGBA',(64,64))
    d=ImageDraw.Draw(im)
    t=i/11; opacity=math.sin(math.pi*(.08+.88*t))
    p0,p1,p2=PALETTES[kind]
    rng=random.Random(1103+sum(ord(k) for k in kind)*10+FACES.index(face)*170+i*19)
    cx,cy=32,31
    facing={'down':math.pi/2,'left':math.pi,'right':0.,'up':-math.pi/2}[face]
    facing_v=(round(math.cos(facing)),round(math.sin(facing)))
    if kind in ('spirit','spend','decay'):
        cy=36
        if kind=='spirit':
            r=15+2*math.sin(2*math.pi*t)
            for band in range(3):
                a=2*math.pi*(t*.52+band/3)
                pts=arc_points(cx,cy,r+2*band,a,a+1.70,elliptic=.50)
                stroke(d,pts,rgba((p1,p0,p2)[band],(98+92*opacity)*(1-band*.18)),2 if band==0 else 1)
            for j in range(9):
                a=(j*2.399+t*3.5)
                r=11+(j%4)*3
                x,y=point(cx,cy,r,r*.75,a)
                y-=round(6*t)
                star(d,(x,y),1+j%2,rgba(p2,(108+125*opacity)*(1-.45*t)))
            for j in range(4):
                a=facing+(j-1.5)*.35
                x,y=point(cx,cy,7,7,a)
                stroke(d,[(x,y),(x+facing_v[0]*round(6+9*t),y+facing_v[1]*round(6+9*t))],rgba(p0,135*opacity),1)
        elif kind=='spend':
            radius=9+14*t
            for j in range(12):
                a=j*math.tau/12+.19*math.sin(j)
                x,y=point(cx,cy,radius,radius*.72,a)
                xt,yt=point(cx,cy,radius-5,radius*.72-4,a)
                d.polygon([(xt,yt),(x,y),(x+(1 if j%2 else -1),y+2)],fill=rgba(p1 if j%2 else p0,220*(.03+.97*(1-t)**.65)))
                if j%3==0: star(d,(x,y),max(1,3-int(t*3)),rgba(p2,200*(.03+.97*(1-t))))
            for j in range(2):
                pts=arc_points(cx,cy,5+t*18,-math.pi*t+j*math.pi,math.pi*(.9-t)+j*math.pi,elliptic=.62)
                stroke(d,pts,rgba(p0,128*(.03+.97*(1-t))),1)
        else:
            for j in range(9):
                a=(j*1.44 +i*.18)
                radius=11+17*t
                x,y=point(cx,cy,radius,radius*.5,a)
                star(d,(x,y),1,rgba(p1,110*(.03+.97*(1-t)**2)))
    elif kind=='lifesteal':
        # Restoration spiral rises toward the real character's torso; no duplicate actor.
        for side in (-1,1):
            points=[]
            for j in range(30):
                q=j/29
                angle=(1.1+t*2.4+q*1.7)*side
                x=cx+side*(15-9*q)*math.cos(angle)+(-4 if face=='left' else 4 if face=='right' else 0)
                y=53-34*q-5*math.sin(math.pi*q)
                points.append((round(x),round(y)))
            stroke(d,points,rgba(p0,160*opacity),2)
            stroke(d,points[11:],rgba(p1,115*opacity),1)
        for j in range(5):
            q=(j*.2+t*.7)%1
            x=cx+round((rng.randint(-8,8))*math.sin(q*math.pi))
            y=49-round(q*34)
            star(d,(x,y),1+(j%3==0),rgba(p2,195*opacity))
        # Tiny healing cross reads distinct from the slash and shield FX.
        x,y=cx,17
        d.rectangle((x-1,y-4,x+1,y+4),fill=rgba(p1,155*opacity))
        d.rectangle((x-4,y-1,x+4,y+1),fill=rgba(p1,155*opacity))
    elif kind=='haste':
        # Three distinct speed trails behind the mage's actual facing.
        opposite=(-facing_v[0],-facing_v[1]); orth=(-facing_v[1],facing_v[0])
        for j in range(5):
            lateral=(j-2)*4
            lead=5+j%2*4
            length=9+round(12*opacity)+j*2
            sx=cx+orth[0]*lateral+facing_v[0]*lead
            sy=cy+orth[1]*lateral+facing_v[1]*lead
            ex=sx+opposite[0]*length
            ey=sy+opposite[1]*length
            stroke(d,[(sx,sy),(ex,ey)],rgba(p0 if j%2 else p1,(180-j*15)*opacity),2 if j==2 else 1)
            star(d,(ex,ey),1,rgba(p2,175*opacity))
        pts=arc_points(cx,cy,13,-2.4+t*3.7,1.3+t*3.7,count=19,elliptic=.8)
        stroke(d,pts,rgba(p1,95*opacity),1)
    elif kind=='drive':
        cx,cy=32,34
        op=(-facing_v[0],-facing_v[1]); orth=(-facing_v[1],facing_v[0])
        for j in range(6):
            delay=(t+j/6)%1
            sx=cx+orth[0]*((j%3)-1)*7 + op[0]*int(4+delay*11)
            sy=cy+orth[1]*((j%3)-1)*5 + op[1]*int(4+delay*11)
            ex=sx+op[0]*(3+round(4*delay))
            ey=sy+op[1]*(3+round(4*delay))
            stroke(d,[(sx,sy),(ex,ey)],rgba(p0 if j%2 else p1,(180*(1-delay))*opacity),2 if j%2 else 1)
            if j%2==0:star(d,(ex,ey),1,rgba(p2,125*(1-delay)))
        pts=arc_points(cx,cy,10,-math.pi/1.8+t*.5,math.pi/1.8+t*.5,elliptic=.35)
        stroke(d,pts,rgba(p1,78*opacity),1)
    # Controlled luminous edge under crisp pixel art. Halo is generated per
    # frame then upscaled with NEAREST, never leaking into neighboring cells.
    bloom=im.filter(ImageFilter.GaussianBlur(radius=1.0))
    im=Image.alpha_composite(bloom,im)
    return im.resize((128,128),Image.Resampling.NEAREST)

def make_skill(kind):
    name={'spirit':'balanced_spirit_gain', 'spend':'balanced_spirit_spend',
          'decay':'balanced_spirit_decay','lifesteal':'balanced_lifesteal',
          'haste':'balanced_haste','drive':'balanced_drive'}[kind]
    atlas=Image.new('RGBA',(128*12,128*4))
    frames=[]
    for row,face in enumerate(FACES):
        for i in range(12):
            f=frame_for(kind,face,i)
            bbox=f.getbbox()
            assert bbox is not None and 2<=bbox[0]<bbox[2]<=126 and 2<=bbox[1]<bbox[3]<=126,(name,face,i,bbox)
            frames.append(f)
            atlas.paste(f,(i*128,row*128))
    path=OUT/f'{name}_4dir_12.png';atlas.save(path,optimize=True)
    # Ensure frames are truly independent, not a single repeated effect poster.
    for r in range(4):
        assert len(set(f.tobytes() for f in frames[r*12:r*12+12]))>=10,(name,r)
    return str(path.relative_to(ROOT))

def make_meter():
    width,height=320,18
    track=Image.new('RGBA',(width,height));d=ImageDraw.Draw(track)
    d.rounded_rectangle((0,0,width-1,height-1),radius=3,fill=(12,19,42,235),outline=(167,139,96,250),width=2)
    d.rectangle((3,3,width-4,height-4),fill=(28,36,67,195))
    for x in range(3,width-3,32):
        d.line((x,4,x,height-5),fill=(57,60,83,200),width=1)
    track.save(UI/'spirit_track.png')
    sheet=Image.new('RGBA',(width*12,height))
    for i in range(12):
        frame=Image.new('RGBA',(width,height)); fd=ImageDraw.Draw(frame)
        for x in range(4,width-4):
            t=(x-4)/(width-8)
            flash=max(0,math.sin((x/23+i/12*4)*math.pi))*.2
            core=(round(44+160*t+flash*35),round(160+58*t+flash*25),round(225-110*t))
            fd.line((x,4,x,height-5),fill=(*core,225),width=1)
            if x%5==i%5:fd.point((x,5),fill=(247,247,207,164))
        sheet.paste(frame,(i*width,0))
    sheet.save(UI/'spirit_fill_12.png',optimize=True)
    tips=Image.new('RGBA',(32*12,32))
    for i in range(12):
        f=Image.new('RGBA',(32,32));fd=ImageDraw.Draw(f)
        p=(i+1)/12
        star(fd,(16,16),round(3+4*math.sin(math.pi*p)),(254,228,146,round(180*math.sin(math.pi*p))))
        for j in range(4):
            a=j*math.pi/2+i*.16
            x,y=point(16,16,11,11,a)
            fd.line((16,16,x,y),fill=(79,196,252,round(115*math.sin(math.pi*p))))
        tips.paste(f,(i*32,0))
    tips.save(UI/'spirit_tip_12.png',optimize=True)

if __name__=='__main__':
    paths=[make_skill(k) for k in ('spirit','spend','decay','lifesteal','haste','drive')]
    make_meter()
    (OUT/'manifest.json').write_text(json.dumps({'version':'9.8.93', 'type':'transparent-effect-only',
       'directions':list(FACES),'frames_per_direction':12,'cell_size':[128,128],
       'skills':paths,'hud':['assets/ui/v9893/spirit_track.png',
       'assets/ui/v9893/spirit_fill_12.png','assets/ui/v9893/spirit_tip_12.png']},ensure_ascii=False,indent=2),'utf-8')
    print('\n'.join(paths))

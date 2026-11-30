"""V9.8.94: reproducible 4-facing, 12-tick, effect-only game atlases.

Original PlayerEntity character animations remain the only character sprites.
Each sprite here is transparent RGBA, evenly divided, unique by skill and frame,
and contains no reference-board, background, or composited replacement actor.
"""
from PIL import Image, ImageDraw
from pathlib import Path
import math, random, json

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'assets/effects/skills/v9894'
DEST.mkdir(parents=True,exist_ok=True)
S=96;CELL=192;FRAME_COUNT=12
FACES=('down','left','right','up')
PURPLE=(157,104,255); CYAN=(75,225,255); WHITE=(225,250,255)
GOLD=(255,202,110); AMBER=(255,150,73); BLUE=(58,145,251)
PINK=(252,131,225); RED=(246,119,131); DARK=(75,63,160)
GREEN=(104,241,190)

SPEC={
 'magic_bolt_cast':{'type':'bolt','palette':[PURPLE,CYAN,WHITE,GOLD],'anchor':'player','world_size':118},
 'melee_mana_fortify':{'type':'fortify','palette':[CYAN,BLUE,WHITE,GOLD],'anchor':'player','world_size':161},
 'melee_defense_conversion':{'type':'convert','palette':[GOLD,PURPLE,CYAN,WHITE],'anchor':'player','world_size':166},
 'melee_empowered_slash':{'type':'slash','palette':[CYAN,GOLD,AMBER,WHITE],'anchor':'player','world_size':150},
 'melee_last_stand':{'type':'laststand','palette':[GOLD,PINK,PURPLE,WHITE],'anchor':'player','world_size':199},
 'ranged_meteor':{'type':'meteor','palette':[PURPLE,BLUE,PINK,WHITE],'anchor':'world','world_size':277},
 'ranged_mana_shield':{'type':'shield','palette':[PURPLE,CYAN,WHITE,GOLD],'anchor':'player','world_size':184},
 'ranged_mana_shield_sustain':{'type':'sustain','palette':[PURPLE,CYAN,WHITE,GOLD],'anchor':'player','world_size':166},
 'balanced_form_to_melee':{'type':'formblade','palette':[CYAN,BLUE,GOLD,WHITE],'anchor':'player','world_size':130},
 'balanced_form_to_ranged':{'type':'formbow','palette':[GOLD,CYAN,PURPLE,WHITE],'anchor':'player','world_size':130},
 'balanced_arrow':{'type':'arrow','palette':[CYAN,PURPLE,WHITE,GOLD],'anchor':'player','world_size':126},
 'balanced_burst':{'type':'burst','palette':[GOLD,PURPLE,CYAN,WHITE],'anchor':'player','world_size':133},
 'balanced_slash':{'type':'bladeimpact','palette':[CYAN,BLUE,WHITE,GOLD],'anchor':'player','world_size':155},
 'mana_recovery_pulse':{'type':'regen','palette':[CYAN,GREEN,GOLD,WHITE],'anchor':'player','world_size':126},
 'ranged_staff_cast':{'type':'staff','palette':[GOLD,CYAN,WHITE,PURPLE],'anchor':'player','world_size':66},
 'ranged_focus':{'type':'focus','palette':[PURPLE,GOLD,WHITE,CYAN],'anchor':'player','world_size':102},
 'ranged_arcane_power':{'type':'arcane','palette':[CYAN,PINK,WHITE,GOLD],'anchor':'player','world_size':104},
}

def rgba(c,a=255):return (*c,int(max(0,min(255,a))))
def ipt(x):return int(round(x))
def progress(i):
    t=i/11
    growth=min(1.0, (t+.06)*2.3)
    leave=min(1.0,max(0,(1.03-t)*6.0))
    return t,growth,leave

def line(d,xy,color,width=1):d.line([(ipt(x),ipt(y)) for x,y in xy],fill=color,width=width,joint='curve')
def circ(d,xy,r,color,width=1):
    x,y=xy;r=max(1,r)
    d.ellipse((ipt(x-r),ipt(y-r),ipt(x+r),ipt(y+r)),outline=color,width=width)
def fillcirc(d,xy,r,color):
    x,y=xy;r=max(1,r)
    d.ellipse((ipt(x-r),ipt(y-r),ipt(x+r),ipt(y+r)),fill=color)
def arc(d,xy,r,a1,a2,color,width=1):
    x,y=xy;d.arc((ipt(x-r),ipt(y-r),ipt(x+r),ipt(y+r)),a1,a2,fill=color,width=width)
def poly(d,points,fill,outline=None):d.polygon([(ipt(x),ipt(y)) for x,y in points],fill=fill,outline=outline)
def star(d,x,y,r,c,weak=150):
    line(d,[(x-r,y),(x+r,y)],rgba(c,weak),1)
    line(d,[(x,y-r),(x,y+r)],rgba(c,weak),1)
    fillcirc(d,(x,y),max(1,r*.17),rgba(WHITE,min(255,weak+35)))
def diamond(d,x,y,rx,ry,c,alpha=240):poly(d,[(x,y-ry),(x+rx,y),(x,y+ry),(x-rx,y)],rgba(c,alpha))

def rune(d,cx,cy,r,p,i,alpha=180,rot=0):
    t,growth,fade=progress(i);r=r*growth
    if r<2:return
    arc(d,(cx,cy),r,10+rot+t*38,105+rot+t*38,rgba(p[0],alpha),2)
    arc(d,(cx,cy),r,145+rot+t*48,260+rot+t*48,rgba(p[1],alpha),2)
    arc(d,(cx,cy),r,293+rot+t*24,352+rot+t*24,rgba(p[0],alpha),2)
    for j in range(8):
        a=math.radians(j*45+rot+t*65)
        co=math.cos(a);si=math.sin(a)
        diamond(d,cx+co*r,cy+si*r,1.5,2.7,p[2 if j%2 else 0],alpha)
    # inset micro glyphs, 4 symmetrical diamond runes
    for j in range(4):
        a=math.pi*j/2+0.75
        diamond(d,cx+math.cos(a)*r*.69,cy+math.sin(a)*r*.69,1.3,2,p[3],alpha*.8)

def particle_field(d,p,i,seed,center=(48,48),radius=34,count=21,alpha=175):
    rng=random.Random(seed+991*i);t,growth,fade=progress(i)
    for j in range(count):
        a=rng.random()*math.tau;rr=radius*(.14+.87*rng.random())
        x=center[0]+math.cos(a)*rr;y=center[1]+math.sin(a)*rr
        size=1 if rng.random()<.71 else 2
        aalpha=int(alpha*fade*(.5+.5*rng.random()))
        c=p[j%len(p)]
        if size==1:d.point((ipt(x),ipt(y)),fill=rgba(c,aalpha))
        else:diamond(d,x,y,size,2+size*.2,c,aalpha)

def beam_glint(d,x,y,p,i,size=12):
    t,g,f=progress(i);r=size*(.35+.65*g)
    fillcirc(d,(x,y),r*.64,rgba(p[0],85*f))
    fillcirc(d,(x,y),r*.38,rgba(p[1],156*f))
    diamond(d,x,y,max(2,r*.3),max(3,r*.62),p[2],230*f)
    star(d,x,y,r,p[2],int(200*f))

def draw_frame(kind,i,p):
    t,g,fade=progress(i);im=Image.new('RGBA',(S,S))
    d=ImageDraw.Draw(im)
    act=(48,51)
    # all skill effects are transparent except intentionally drawn colored pixels
    if kind=='bolt':
        x=63+g*8;y=48
        rune(d,x,y,9+g*5,p,i,int(190*fade),rot=15)
        beam_glint(d,x,y,p,i,10)
        if i>=6:
            for j in range(5):
                bx=x+3+j*(1+i-5)*1.2
                line(d,[(bx,y-1),(bx+5,y)],rgba(p[(j+1)%3],170*fade),1)
        particle_field(d,p,i,41,center=(x,y),radius=18,count=12)
    elif kind=='fortify':
        rune(d,48,51,31,p,i,225*fade,rot=15)
        arc(d,(48,51),21,35,148,rgba(p[1],200*fade),3)
        arc(d,(48,51),21,214,335,rgba(p[0],190*fade),3)
        for y in (21,29,37,61,69):
            q=1+g*3;diamond(d,48+25*math.sin(y+t*7),y,q,5,p[2],185*fade)
        # bright shield ribbon wrapping waist not a simple flat ring
        for j in range(5):
            a=j*1.26+t*2.5
            x=48+math.cos(a)*25;y=51+math.sin(a)*16
            diamond(d,x,y,2,4,p[j%3],200*fade)
        particle_field(d,p,i,82,count=26,radius=31)
    elif kind=='convert':
        # Four shrinking shield plates funnel into a front-facing energy point
        r=33-13*g
        rune(d,46,51,r,p,i,186*fade,rot=-12)
        for j in range(8):
            a=j*math.tau/8 + (1-g)*.15
            x=47+math.cos(a)*r;y=51+math.sin(a)*r
            dx=math.cos(a)*5;dy=math.sin(a)*5
            poly(d,[(x-dy*.7,y+dx*.7),(x+dx,y+dy),(x+dy*.7,y-dx*.7)],rgba(p[j%4],200*fade))
            line(d,[(x,y),(58+g*16,50)],rgba(p[2],75*g*fade),1)
        beam_glint(d,65+g*4,49,p,i,11)
        particle_field(d,p,i,773,count=17,radius=27)
    elif kind=='slash':
        # A thick forward double-energy sweep, never a decorative thin stroke
        theta1=-114+g*18;theta2=104-g*12
        cx,cy=42,53
        r=27+g*8
        for n,(c,w) in enumerate(((p[2],8),(p[0],5),(p[1],3))):
            arc(d,(cx,cy),r+n*2,theta1,theta2,rgba(c,212*fade),w)
        # sweep crescent wedge narrows toward the two tips, impact at front
        poly(d,[(55+20*g,25),(69+16*g,37),(73+16*g,51),(69+16*g,69),(55+20*g,78),
                (63+12*g,65),(65+12*g,51),(63+12*g,38)],rgba(p[0],75*fade))
        if i>=5:
            beam_glint(d,74+g*8,51,p,i,9)
        particle_field(d,p,i,123,center=(63,51),radius=25,count=19)
    elif kind=='laststand':
        rune(d,*act,31,p,i,int(235*fade),rot=8)
        circ(d,act,21*g,rgba(p[1],180*fade),3)
        for j in range(6):
            a=j*math.tau/6+t*1.4
            px=48+math.cos(a)*30*g;py=51+math.sin(a)*30*g
            poly(d,[(px,py-5),(px+4,py),(px,py+6),(px-4,py)],rgba(p[j%4],210*fade))
        # Gold protective sigil / barrier; no explosion substitute
        poly(d,[(48,31),(65,39),(65,59),(48,70),(31,59),(31,39)],rgba(p[0],22*fade),rgba(p[0],178*fade))
        diamond(d,48,49,8*g,13*g,p[3],105*fade)
        particle_field(d,p,i,1104,center=act,radius=32,count=27)
    elif kind=='meteor':
        # Target-anchored meteor impact (not fired from the caster).
        # Ground reticle grows until the timeline hit frame (8/12).
        cx,cy=48,68
        rune(d,cx,cy,34,p,i,205*fade,rot=27)
        arc(d,(cx,cy),25*g,8,174,rgba(p[2],190*fade),2)
        for j in range(3):
            lane=(-23,3,25)[j]
            head=max(-30,-18+97*min(1,(t*(1.2+j*.07))))
            if i>=7:head=55+(i-7)*3+j*2
            x=cx+lane*.7;y=head
            line(d,[(x-6,y-23),(x-1,y-9),(x,y+1)],rgba(p[j%3],190*fade),3)
            line(d,[(x-3,y-17),(x,y)],rgba(p[3],230*fade),1)
            diamond(d,x,y,3,7,p[1],220*fade)
        if i>=7:
            q=min(1.0,(i-6)/3)
            for j in range(3):
                r=17+j*11*q
                arc(d,(48,66),r,-180,0,rgba(p[j%3],185*fade),3-j//2)
            for j in range(12):
                a=math.tau*j/12
                line(d,[(48+math.cos(a)*9,61+math.sin(a)*7),
                        (48+math.cos(a)*(15+q*24),61+math.sin(a)*(9+q*24))],rgba(p[j%3],120*fade),2)
            fillcirc(d,(48,62),7,rgba(p[3],170*fade))
        particle_field(d,p,i,552,center=(48,58),radius=33,count=22)
    elif kind in ('shield','sustain'):
        # shield thickness/perspective: front ellipse and rear arc with 8 runes
        rad=(31*g if kind=='shield' else 32)
        c1=p[0]
        circ(d,act,rad,rgba(c1,140*fade),2)
        arc(d,act,rad,197,340,rgba(p[2],175*fade),2)
        arc(d,(48,53),max(1,rad-3),18,152,rgba(p[1],195*fade),3)
        arc(d,(48,53),rad*.77,208,317,rgba(p[1],65*fade),2)
        for j in range(8):
            a=math.tau*j/8+t*.9
            x=48+math.cos(a)*rad;y=51+math.sin(a)*rad
            diamond(d,x,y,2,3,p[2 if j%2 else 3],210*fade)
        if i>=4:
            for j in range(3):
                x=48+math.sin(t*8+j*2.1)*15;y=50+math.cos(t*6+j*3.7)*14
                star(d,x,y,3,p[2],95*fade)
        particle_field(d,p,i,222,center=act,radius=34,count=12)
    elif kind in ('formblade','formbow'):
        rune(d,48,51,21,p,i,195*fade,rot=12)
        if kind=='formblade':
            # abstract magic blade fragments, separate from the real wielded blade
            for j in range(6):
                k=j/6; xx=58+k*21
                yy=50 + math.sin(t*math.tau+k*5)*6
                diamond(d,xx,yy,2+k*2,5,p[j%4],210*fade)
            line(d,[(56,50),(80,50)],rgba(p[0],155*g*fade),2)
            diamond(d,81,50,2,4,p[3],180*fade)
        else:
            # arc-shaped bow glyph forming from particles, not a duplicate weapon actor
            arc(d,(68,51),13*g,85,275,rgba(p[3],190*fade),3)
            line(d,[(67,38),(68,64)],rgba(p[1],130*fade),1)
            diamond(d,72,51,3,5,p[2],208*fade)
        particle_field(d,p,i,988,center=(62,51),radius=25,count=15)
    elif kind=='arrow':
        # arrow's real bow-draw stays on approved balanced actor sheet
        x=68;y=48
        if i<9:
            rune(d,x,y,10,p,i,150*fade,rot=10)
            beam_glint(d,x,y,p,i,8)
        else:
            x+=min(13,(i-8)*5)
            diamond(d,x,y,9,2,p[1],170*fade)
            line(d,[(x-13,y),(x-2,y)],rgba(p[0],180*fade),2)
            star(d,x,y,5,p[2],220*fade)
        particle_field(d,p,i,587,center=(69,48),radius=15,count=13)
    elif kind=='burst':
        # small muzzle pulse, separate from existing burst actor and the 650px beam
        x=71;y=50
        rune(d,x,y,13,p,i,175*fade,rot=7)
        for j in range(4):
            a=math.tau*j/4+t*1.4
            diamond(d,x+math.cos(a)*9,y+math.sin(a)*9,2,3,p[j],180*fade)
        if i>=7:beam_glint(d,x+4,y,p,i,12)
        particle_field(d,p,i,7777,center=(x,y),radius=16,count=17)
    elif kind=='bladeimpact':
        # short impact sparks; approved swinging blade and crescent remain intact
        if 4<=i<=10:
            cx,cy=77,52
            for j in range(9):
                a=(j-4)*.42;leng=5+g*13+(j%3)*2
                line(d,[(cx+math.cos(a)*4,cy+math.sin(a)*4),
                        (cx+math.cos(a)*leng,cy+math.sin(a)*leng)],rgba(p[j%4],210*fade),2 if j%2 else 1)
            fillcirc(d,(cx,cy),5,rgba(p[2],160*fade))
        particle_field(d,p,i,808,center=(75,52),radius=17,count=14)
    elif kind=='regen':
        rune(d,48,64,26,p,i,170*fade,rot=0)
        for j in range(5):
            x=34+j*7;y=60 - 37*((t+j*.22)%1)
            diamond(d,x,y,2.5,5,p[j%4],210*fade)
        fillcirc(d,(48,64),5*g,rgba(p[1],75*fade))
        particle_field(d,p,i,444,center=(48,51),radius=26,count=14)
    elif kind=='staff':
        beam_glint(d,48,48,p,i,12)
        rune(d,48,48,14,p,i,150*fade,rot=11)
        particle_field(d,p,i,1213,center=(48,48),radius=16,count=10)
    elif kind=='focus':
        rune(d,48,47,21,p,i,125*fade,rot=21)
        for j in range(4):
            a=j*math.pi/2+t*2
            star(d,48+math.cos(a)*19,47+math.sin(a)*18,4,p[j],165*fade)
        diamond(d,48,47,5,8,p[3],170*fade)
        particle_field(d,p,i,1444,center=(48,47),radius=22,count=10)
    elif kind=='arcane':
        x,y=70,50
        rune(d,x,y,17,p,i,180*fade,rot=17)
        beam_glint(d,x,y,p,i,8)
        for j in range(3):
            a=j*math.tau/3+t*5
            diamond(d,x+math.cos(a)*12,y+math.sin(a)*12,2,4,p[j],160*fade)
        particle_field(d,p,i,247,center=(x,y),radius=19,count=11)
    return im


def rotate_face(frame,face):
    # Source authored with forward energy on the right. Rotate ONLY separate
    # effect art; player actor is never rotated, warped, mirrored, or cut.
    degrees={'right':0,'down':270,'left':180,'up':90}[face]
    return frame.rotate(degrees,Image.Resampling.NEAREST,expand=False)


def main():
    output=[]
    for sid,cfg in SPEC.items():
        sheet=Image.new('RGBA',(CELL*12,CELL*4),(0,0,0,0))
        for ri,face in enumerate(FACES):
            for i in range(12):
                frame=rotate_face(draw_frame(cfg['type'],i,cfg['palette']),face)
                # Safe transparent gutters keep all sprites inside their own
                # frame cell; no bleed or edge artifacts in atlas slicing.
                erase=ImageDraw.Draw(frame)
                erase.rectangle((0,0,95,1),fill=(0,0,0,0))
                erase.rectangle((0,94,95,95),fill=(0,0,0,0))
                erase.rectangle((0,0,1,95),fill=(0,0,0,0))
                erase.rectangle((94,0,95,95),fill=(0,0,0,0))
                sheet.paste(frame.resize((CELL,CELL),Image.Resampling.NEAREST),
                            (CELL*i,CELL*ri))
        path=DEST/(sid+'_4dir_12.png')
        sheet.save(path,optimize=True,compress_level=7)
        output.append({'skill':sid,'file':str(path.relative_to(ROOT)),
                       'frame_size':[CELL,CELL],'directions':list(FACES),'frames_per_direction':12,
                       'anchor':cfg['anchor'],'world_size':cfg['world_size']})
    manifest={'version':'V9.8.94','type':'transparent-effect-only-game-runtime',
              'notes':'Original in-game actor animations are retained; no decorative presentation sheets are used',
              'sheets':output}
    (DEST/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
    print('Generated',len(output),'transparent four-direction game animation sheets:',len(output)*48,'individual frames')
    return output

if __name__=='__main__':main()

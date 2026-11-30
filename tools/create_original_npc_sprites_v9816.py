from PIL import Image,ImageDraw
from pathlib import Path
from random import Random
import math
OUT=Path('/mnt/data/library_v9816_generated_npcs'); OUT.mkdir(exist_ok=True)

def rgb(v):return tuple(int(v[i:i+2],16) for i in (0,2,4))

def mix(a,b,t):return tuple(round(a[i]*(1-t)+b[i]*t) for i in range(3))

def paint_npc(name,hair,accent):
    im=Image.new('RGBA',(128,140),(0,0,0,0)); d=ImageDraw.Draw(im)
    C={
      'ink':'2d2038','hair_dark':hair[0],'hair_base':hair[1],'hair_light':hair[2],'hair_glow':hair[3],
      'cape_dark':'34233e','cape':'4c315d','cape_light':'735286','gold_dark':'96643a','gold':'d9a258','gold_high':'ffd98a',
      'skin_edge':'9c5f65','skin_shadow':'df9d94','skin':'f8cfb8','skin_hi':'ffe0cc','white':'fcf1db',
      'iris':accent[0],'iris_bright':accent[1],'book_dark':'583246','book':'784458','page':'fff2d3','page_d':'dbba95'
    }
    p=lambda c:rgb(C[c])
    # Sprite drawn wholly from primitives; no source-image crop or paste.
    # Hair back silhouette and secondary locks.
    d.ellipse((24,15,105,105),fill=p('ink'))
    d.ellipse((27,18,101,101),fill=p('hair_dark'))
    d.polygon([(27,49),(19,74),(22,107),(30,114),(41,104),(41,59)],fill=p('hair_dark'))
    d.polygon([(101,46),(111,76),(108,107),(99,115),(88,103),(89,56)],fill=p('hair_dark'))
    d.polygon([(24,78),(20,94),(27,108),(34,103),(34,75)],fill=p('hair_base'))
    d.polygon([(99,77),(106,93),(101,108),(94,109),(93,78)],fill=p('hair_base'))
    # torso and costume (only upper body, no knees or legs)
    d.rounded_rectangle((25,85,103,136),radius=13,fill=p('ink'))
    d.polygon([(29,96),(44,82),(84,82),(99,96),(102,133),(26,133)],fill=p('cape'))
    d.polygon([(27,98),(36,89),(40,129),(30,135)],fill=p('cape_dark'))
    d.polygon([(101,97),(93,89),(90,130),(101,134)],fill=p('cape_dark'))
    d.line([(28,101),(31,118),(34,129)],fill=p('gold'),width=3)
    d.line([(99,101),(96,118),(93,129)],fill=p('gold'),width=3)
    # face and neck
    d.rounded_rectangle((55,76,75,99),radius=4,fill=p('skin_shadow'),outline=p('ink'),width=2)
    d.ellipse((37,35,91,94),fill=p('skin_edge'))
    d.ellipse((40,38,89,91),fill=p('skin'))
    d.polygon([(48,46),(78,43),(83,53),(77,84),(66,88),(47,83),(43,67)],fill=p('skin_hi'))
    d.arc((42,54,86,96),5,174,fill=p('skin_shadow'),width=1)
    # bangs and face frame
    d.pieslice((29,13,101,77),180,365,fill=p('hair_dark'))
    d.polygon([(34,52),(36,33),(46,28),(51,49),(45,61)],fill=p('hair_base'))
    d.polygon([(46,27),(65,19),(62,43),(55,54),(50,49)],fill=p('hair_base'))
    d.polygon([(62,21),(80,23),(78,45),(67,55),(65,43)],fill=p('hair_base'))
    d.polygon([(83,24),(94,34),(95,58),(82,50),(78,43)],fill=p('hair_base'))
    d.line([(37,38),(47,28),(55,25)],fill=p('hair_light'),width=3)
    d.line([(56,23),(63,23),(59,31)],fill=p('hair_glow'),width=2)
    d.line([(72,24),(78,27)],fill=p('hair_light'),width=3)
    d.line([(93,36),(96,47)],fill=p('hair_light'),width=2)
    # layered highlights and strands, painted on the dedicated character canvas
    d.line([(31,67),(33,47),(39,33),(48,26)],fill=p('hair_light'),width=2)
    d.line([(54,25),(49,39),(45,52)],fill=p('hair_light'),width=2)
    d.line([(69,26),(67,37),(64,43)],fill=p('hair_light'),width=2)
    d.line([(78,27),(84,34),(87,48)],fill=p('hair_light'),width=2)
    d.line([(97,58),(100,76),(98,89)],fill=p('hair_light'),width=2)
    d.line([(29,67),(28,87),(32,96)],fill=p('hair_light'),width=2)
    d.line([(31,97),(32,105)],fill=p('hair_glow'),width=1)
    d.line([(99,98),(96,106)],fill=p('hair_glow'),width=1)
    d.line([(38,39),(43,32)],fill=p('hair_glow'),width=1)
    d.line([(81,29),(89,36)],fill=p('hair_glow'),width=1)

    # outer side hair locks over face near cheeks
    d.polygon([(34,49),(40,47),(43,80),(37,90),(30,94)],fill=p('hair_base'))
    d.polygon([(93,51),(97,49),(102,92),(92,96),(86,83)],fill=p('hair_base'))
    d.line([(36,60),(36,80),(32,89)],fill=p('hair_light'),width=2)
    d.line([(95,58),(95,77),(100,91)],fill=p('hair_light'),width=2)
    # eyes: dark lash and colorful pupils
    d.rounded_rectangle((47,63,58,75),radius=3,fill=p('ink'))
    d.rounded_rectangle((71,63,82,75),radius=3,fill=p('ink'))
    d.ellipse((48,64,57,74),fill=p('white'));d.ellipse((72,64,81,74),fill=p('white'))
    d.ellipse((51,65,56,74),fill=p('iris'));d.ellipse((74,65,79,74),fill=p('iris'))
    d.line((53,66,54,70),fill=p('iris_bright'),width=2);d.line((76,66,77,70),fill=p('iris_bright'),width=2)
    d.rectangle((52,65,53,67),fill=p('white'));d.rectangle((75,65,76,67),fill=p('white'))
    d.line([(46,61),(55,59),(60,62)],fill=p('ink'),width=2)
    d.line([(69,62),(75,59),(84,61)],fill=p('ink'),width=2)
    d.rectangle((57,78,60,79),fill=p('skin_shadow'));d.rectangle((68,78,71,79),fill=p('skin_shadow'))
    d.point((64,78),fill=p('skin_edge'))
    d.line([(61,85),(64,86),(67,85)],fill=p('skin_edge'),width=1)
    # white shirt collar, robe gold design
    d.polygon([(45,93),(55,90),(65,102),(59,116)],fill=p('white'))
    d.polygon([(83,93),(74,90),(64,102),(69,116)],fill=p('white'))
    d.line([(41,91),(62,120)],fill=p('gold'),width=3);d.line([(88,90),(66,121)],fill=p('gold'),width=3)
    d.polygon([(64,103),(71,113),(65,121),(59,113)],fill=p('gold_dark'))
    d.polygon([(64,105),(68,113),(64,118),(61,113)],fill=p('gold_high'))
    # decorative golden flower/star hair clip
    hx,hy=(93,45) if name=='nina' else (99,55)
    if name=='selena':
        d.ellipse((hx-6,hy-6,hx+6,hy+6),fill=p('white'),outline=p('gold_dark'),width=1)
        for ax,ay in [(-7,0),(7,0),(0,-7),(0,7)]: d.ellipse((hx+ax-3,hy+ay-3,hx+ax+3,hy+ay+3),fill=p('white'))
        d.ellipse((hx-3,hy-3,hx+3,hy+3),fill=p('gold_high'))
    else:
        d.polygon([(hx,hy-8),(hx+3,hy-2),(hx+9,hy),(hx+3,hy+3),(hx,hy+9),(hx-3,hy+3),(hx-9,hy),(hx-3,hy-3)],fill=p('gold_high'),outline=p('gold_dark'))
    # hanging trim on front
    d.line([(38,109),(39,125)],fill=p('gold_high'),width=2)
    d.line([(90,109),(89,125)],fill=p('gold_high'),width=2)
    # Hands and open book: both are integrated into newly drawn character, never cropped from source
    d.ellipse((34,113,47,129),fill=p('skin_edge')); d.ellipse((36,114,46,125),fill=p('skin'))
    d.ellipse((81,113,94,129),fill=p('skin_edge')); d.ellipse((83,114,92,125),fill=p('skin'))
    d.polygon([(40,109),(50,106),(63,113),(64,132),(48,128),(38,128)],fill=p('book_dark'))
    d.polygon([(64,113),(77,106),(88,109),(90,128),(78,129),(64,132)],fill=p('book_dark'))
    d.polygon([(42,110),(49,110),(62,116),(63,128),(50,124),(42,125)],fill=p('page'))
    d.polygon([(65,116),(78,110),(86,110),(86,125),(78,124),(65,128)],fill=p('page'))
    d.line([(64,115),(64,130)],fill=p('gold_dark'),width=2)
    for yy in (117,120,123):
        d.line([(46,yy-4),(58,yy+1)],fill=p('page_d'))
        d.line([(70,yy+1),(82,yy-4)],fill=p('page_d'))
    d.line([(40,128),(63,133),(88,128)],fill=p('gold_dark'),width=2)
    # ensure no large empty padding and no background image
    # Save the ENTIRE independently drawn canvas, no cropping at all.
    im.save(OUT/f'npc_{name}_sitting_front_new_original.png')
    print(name,im.size,im.getchannel('A').getextrema())

paint_npc('selena',['20372c','426b50','63936b','96bf91'],['426c70','6eb7c2'])
paint_npc('nina',['49365b','77558e','9b7bb2','c2a2d4'],['593d86','9a69bc'])

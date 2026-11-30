"""Overlay *real project art* and map-JSON collision geometry, never AI scene mockups."""
from pathlib import Path
import json,zipfile
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1]
O=R/'docs/classroom_v9830';O.mkdir(parents=True,exist_ok=True)
m=json.loads((R/'data/maps/academy_classroom.json').read_text('utf8'))
oldZip=Path('/mnt/data/Magic_Academy_RPG_V9_8_29_Classroom_Baked_Bookshelves_Complete_Project.zip')
with zipfile.ZipFile(oldZip) as z:
    old=json.loads(z.read('data/maps/academy_classroom.json'))
original=Image.open(R/'docs/classroom_v9829/classroom_full_world_actual_assets_1672x941.png').convert('RGBA')
assert original.size==(1672,941)

def mark_old(image):
    lay=Image.new('RGBA',image.size);d=ImageDraw.Draw(lay)
    for x,y,w,h in old['bookshelf_baked_colliders']:
        d.rectangle((x,y,x+w-1,y+h-1),fill=(236,43,56,80),outline=(241,37,47,240),width=2)
    for f in old['furniture']:
        for x,y,w,h in f['collision_rects']:
            X,Y=f['x']+x,f['y']+y
            d.rectangle((X,Y,X+w-1,Y+h-1),fill=(236,43,56,62),outline=(241,37,47,215),width=2)
    return Image.alpha_composite(image,lay)

def mark_new(image,extras=True):
    lay=Image.new('RGBA',image.size);d=ImageDraw.Draw(lay)
    for x,y,w,h in m['bookshelf_baked_colliders']:
        d.rectangle((x,y,x+w-1,y+h-1),fill=(250,169,40,80),outline=(255,170,34,240),width=2)
    for f in m['furniture']:
        for x,y,w,h in f['collision_rects']:
            X,Y=f['x']+x,f['y']+y
            d.rectangle((X,Y,X+w-1,Y+h-1),fill=(49,185,249,65),outline=(50,201,255,215),width=2)
    if extras:
        for c in m['chairs']:
            for x,y,w,h in c['collision_rects']:
                d.rectangle((x,y,x+w-1,y+h-1),fill=(128,105,250,95),outline=(164,138,255,225),width=1)
            for x,y,w,h in c.get('occupied_side_foot_blocks',[]):
                d.rectangle((x,y,x+w-1,y+h-1),fill=(246,218,44,95),outline=(246,218,44,225),width=1)
    return Image.alpha_composite(image,lay)

new=mark_new(original)
oldov=mark_old(original)
original.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(O/'classroom_project_render_without_collision_1280x720.png',optimize=True)
new.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(O/'classroom_precise_collision_overlay_1280x720.png',optimize=True)
new.crop((196,221,1476,941)).convert('RGB').save(O/'classroom_player_camera_collision_1280x720.png',optimize=True)
new.crop((0,215,325,835)).resize((650,1240),Image.Resampling.NEAREST).convert('RGB').save(O/'left_baked_bookshelves_exact_contact_2x.png',optimize=True)
new.crop((1347,215,1672,835)).resize((650,1240),Image.Resampling.NEAREST).convert('RGB').save(O/'right_baked_bookshelves_exact_contact_2x.png',optimize=True)
new.crop((310,340,760,830)).resize((900,980),Image.Resampling.NEAREST).convert('RGB').save(O/'desks_actual_art_exact_contact_2x.png',optimize=True)

# Comparative images use the same pixels/coordinates; left side before/after.
left=(0,265,325,822)
before=oldov.crop(left).resize((520,891),Image.Resampling.NEAREST)
after=new.crop(left).resize((520,891),Image.Resampling.NEAREST)
compare=Image.new('RGB',(1040,925),(25,23,39))
compare.paste(before.convert('RGB'),(0,34));compare.paste(after.convert('RGB'),(520,34))
d=ImageDraw.Draw(compare)
d.text((14,10),'V9.8.29 OLD / rectangular overlap',fill='white')
d.text((534,10),'V9.8.30 NEW / stepped footprint',fill='white')
compare.save(O/'left_bookshelf_before_after_real_project.png',optimize=True)

# Explicitly draw the repaired former top-wall boundary in another project view.
top=Image.new('RGBA',original.size);d=ImageDraw.Draw(top)
d.line([(70,220),(1602,220)],fill=(60,222,138,210),width=2)
d.line([(70,275),(1602,275)],fill=(244,69,64,210),width=2)
Image.alpha_composite(original,top).crop((160,160,1510,370)).resize((1350,210)).convert('RGB').save(O/'back_wall_collision_boundary_before_after.png',optimize=True)
print('Rendered from real source PNG and loaded JSON, in',O)

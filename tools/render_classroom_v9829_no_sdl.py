"""Real map JSON + independent PNG compositor, arranged to match GameScene depth.
No invented scene assets, no scene cut-outs. NOT a Pygame runtime screenshot.
"""
from PIL import Image, ImageDraw
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'data/maps/academy_classroom.json').read_text('utf8'))
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
root=Image.open(R/m['background']).convert('RGBA')
nearest=Image.Resampling.NEAREST
entities=[]
for f in m['furniture']:
    im=Image.open(R/f['image']).convert('RGBA').resize((f['width'],f['height']),nearest)
    entities.append((f.get('depth_y',f['y']+f['height']),-2,f['id'],im,int(f['x']),int(f['y'])))
by_id={c['id']:c for c in m['chairs']}
for c in m['chairs']:
    if c.get('occupied_by'): continue # one full rear-facing chair, scheduled after the NPC
    im=Image.open(R/c['image']).convert('RGBA').resize((c['width'],c['height']),nearest)
    entities.append((c['y']+c['height']-7,-1,c['id'],im,int(c['x']),int(c['y'])))
for npc in m['npcs']:
    name=npc['sprite']
    if npc.get('pose')=='sit':
        path=manifest[name]['seated_assets']['up']; im=Image.open(R/path).convert('RGBA')
        bound=im.getbbox()
        if bound:im=im.crop(bound) # only removes alpha borders from an independently generated NPC
        h=round(94*float(npc['sprite_scale'])); w=max(1,round(im.width*h/im.height))
        im=im.resize((w,h),nearest)
        y=round(npc['position'][1]-im.height+by_id[npc['seat_id']].get('seated_foot_offset_y',0))
    else:
        path=manifest[name]['atlas'];im=Image.open(R/path).convert('RGBA')
        tw,th=im.width//4,im.height//4
        im=im.crop((0,0,tw,th)) # already-existing game atlas frame, not a scene
        b=im.getbbox()
        if b:im=im.crop(b)
        h=round(94*float(npc.get('sprite_scale',1.0)))
        w=max(1,round(im.width*h/im.height))
        im=im.resize((w,h),nearest)
        y=round(npc['position'][1]-im.height)
    x=round(npc['position'][0]-im.width/2)
    depth=npc.get('draw_depth',npc['position'][1]+5)
    entities.append((depth,0,'npc_'+npc['id'],im,x,y))
    if npc.get('pose')=='sit':
        c=by_id[npc['seat_id']]
        chair=Image.open(R/c['image']).convert('RGBA').resize((c['width'],c['height']),nearest)
        entities.append((depth,0.1,'rear_chair_once_'+npc['id'],chair,int(c['x']),int(c['y'])))
entities.sort(key=lambda t:(t[0],t[1]))
for depth,order,key,im,x,y in entities:
    root.alpha_composite(im,(x,y))
out=R/'docs/classroom_v9829';out.mkdir(parents=True,exist_ok=True)
root.convert('RGB').save(out/'classroom_full_world_actual_assets_1672x941.png',optimize=True)
root.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(out/'classroom_project_visual_review_1280x720.png',optimize=True)
root.crop((196,221,1476,941)).convert('RGB').save(out/'classroom_game_camera_1280x720.png',optimize=True)
# Collision on exact same world project render
ov=root.copy();layer=Image.new('RGBA',ov.size);d=ImageDraw.Draw(layer)
for x,y,w,h in m.get('bookshelf_baked_colliders',[]):
  d.rectangle((x,y,x+w-1,y+h-1),fill=(255,178,41,38),outline=(255,177,20,205),width=2)
for f in m['furniture']:
  for a,b,w,h in f['collision_rects']:
    x=f['x']+a;y=f['y']+b
    d.rectangle((x,y,x+w-1,y+h-1),fill=(246,163,36,62),outline=(247,167,28,225),width=2)
for c in m['chairs']:
  for x,y,w,h in c['collision_rects']:
    d.rectangle((x,y,x+w-1,y+h-1),fill=(45,200,250,65),outline=(45,200,250,225),width=2)
  for x,y,w,h in c.get('occupied_side_foot_blocks',[]):
    d.rectangle((x,y,x+w-1,y+h-1),fill=(245,212,20,70),outline=(249,217,31,210),width=2)
  x,y,w,h=c['seat_block_rect'];d.rectangle((x,y,x+w-1,y+h-1),fill=(137,111,245,50),outline=(137,111,245,200),width=1)
Image.alpha_composite(ov,layer).resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(out/'classroom_collision_crosscheck_1280x720.png',optimize=True)
# seat closeup crops *rendered game world* only for QA, not creating assets
root.crop((330,345,735,695)).resize((810,700),nearest).convert('RGB').save(out/'seats_detail_project_render_2x.png',optimize=True)
print('OUTPUT',out)

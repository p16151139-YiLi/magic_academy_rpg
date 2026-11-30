from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'data/maps/academy_classroom.json').read_text())
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text())['sprites']
scale=Image.Resampling.NEAREST
root=Image.open(R/m['background']).convert('RGBA')
objs=[]
for f in m['furniture']:
    asset=Image.open(R/f['image']).convert('RGBA').resize((f['width'],f['height']),scale)
    objs.append((f.get('depth_y',f['y']+f['height']),-2,f['image'],asset,int(f['x']),int(f['y']),None))
for ch in m['chairs']:
    img=Image.open(R/ch['image']).convert('RGBA').resize((ch['width'],ch['height']),scale)
    depth=ch['seat_anchor'][1]-1 if ch.get('occupied_by') else ch['y']+ch['height']-7
    objs.append((depth,-1,ch['id'],img,int(ch['x']),int(ch['y']),None))
for npc in m['npcs']:
    name=npc['sprite']
    if npc.get('pose')=='sit':
        path=manifest[name]['seated_assets']['up']
        img=Image.open(R/path).convert('RGBA')
        bbox=img.getbbox()
        if bbox:img=img.crop(bbox) # crop only blank alpha around an already independent NPC, never from map
        h=round(94*float(npc['sprite_scale']))
        w=max(1,round(img.width*h/img.height))
        img=img.resize((w,h),scale)
    else:
        path=manifest[name]['atlas'];atlas=Image.open(R/path).convert('RGBA');tw,th=atlas.size[0]//4,atlas.size[1]//4
        img=atlas.crop((0,0,tw,th)) # original animation atlas frame
        b=img.getbbox()
        if b:img=img.crop(b)
        h=round(94*float(npc.get('sprite_scale',1.0)));w=round(img.width*h/img.height);img=img.resize((w,h),scale)
    x=round(npc['position'][0]-img.width/2); y=round(npc['position'][1]-img.height)
    objs.append((npc.get('draw_depth',npc['position'][1]+5),0,'npc_'+npc['id'],img,x,y,npc))
    if npc.get('pose')=='sit':
        ch=next(c for c in m['chairs'] if c['id']==npc['seat_id'])
        chair_img=Image.open(R/ch['image']).convert('RGBA').resize((ch['width'],ch['height']),scale)
        occ=Image.new('RGBA',chair_img.size)
        sx=chair_img.width/82.0;sy=chair_img.height/88.0
        for xx,yy,ww,hh in ((13,48,57,10),(13,58,14,30),(55,58,15,30)):
            l=round(xx*sx);t=round(yy*sy);r=min(chair_img.width,l+max(1,round(ww*sx)));b=min(chair_img.height,t+max(1,round(hh*sy)))
            part=chair_img.crop((l,t,r,b)); occ.alpha_composite(part,(l,t))
        # sub-pass is within the seated npc draw action (not extra duplicate actor)
        objs.append((npc.get('draw_depth',npc['position'][1]+5),0.1,'chair_front_'+npc['id'],occ,ch['x'],ch['y'],None))
objs.sort(key=lambda item:(item[0],item[1]))
for depth,order,name,img,x,y,npc in objs:
    root.alpha_composite(img,(x,y))
qa=R/'docs/classroom_v9826';qa.mkdir(parents=True,exist_ok=True)
root.convert('RGB').save(qa/'classroom_fullworld_project_render_1672x941.png',optimize=True)
full=root.resize((1280,720),Image.Resampling.LANCZOS)
full.convert('RGB').save(qa/'classroom_project_visual_review_1280x720.png',optimize=True)
cam=root.crop((196,221,1476,941));cam.convert('RGB').save(qa/'classroom_camera_project_render_1280x720.png',optimize=True)
# collision rectangles overlay on same project full world render
ov=root.copy();f=Image.new('RGBA',ov.size);dr=ImageDraw.Draw(f)
for d in m['furniture']:
    for x,y,w,h in d['collision_rects']:
        box=(d['x']+x,d['y']+y,d['x']+x+w,d['y']+y+h)
        dr.rectangle(box,fill=(245,135,44,56),outline=(255,174,61,230),width=2)
for ch in m['chairs']:
    for bx,by,bw,bh in ch['collision_rects']:
        dr.rectangle((bx,by,bx+bw,by+bh),fill=(50,186,255,80),outline=(35,190,255,235),width=2)
    if ch.get('occupied_by'):
        for bx,by,bw,bh in ch['occupied_side_foot_blocks']:
            dr.rectangle((bx,by,bx+bw,by+bh),fill=(255,202,24,80),outline=(255,213,37,235),width=2)
    else: continue
for n in m['npcs']:
    if n['id']=='oscar':
        x,y=n['position'];dr.ellipse((x-8,y-8,x+8,y+8),fill=(40,255,95,165),outline=(40,255,95,255),width=2)
ov=Image.alpha_composite(ov,f)
ov.resize((1280,720),Image.Resampling.LANCZOS).convert('RGB').save(qa/'classroom_collision_visual_crosscheck_1280x720.png',optimize=True)
print('OUTPUT',qa)

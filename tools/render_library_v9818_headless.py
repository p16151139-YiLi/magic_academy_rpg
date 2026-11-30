"""STATIC DIAGNOSTIC RENDER from ACTUAL game JSON and exact game PNGs.
NOT a Pygame SDL capture. Depth layering follows npc_shop_system.py.
"""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'data/maps/academy_library.json').read_text(encoding='utf-8'))
FONT=str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')
SCREEN=(1280,720)

_cache={}
def sprite(path,w=None,h=None):
    key=(path,w,h)
    if key not in _cache:
        im=Image.open(ROOT/path).convert('RGBA')
        if w is not None:im=im.resize((w,h),Image.Resampling.LANCZOS)
        _cache[key]=im
    return _cache[key]
def npc_art(npc,direction):
    manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites'][npc['sprite']]
    if npc.get('pose')=='sit':
        im=sprite(manifest['seated_assets'][direction])
        bb=im.getbbox();im=im.crop(bb)
        return im.resize((round(im.width*94/im.height),94),Image.Resampling.LANCZOS)
    im=sprite(manifest['atlas']);fw,fh=im.width//4,im.height//4
    row={'down':0,'left':1,'right':2,'up':3}[direction]
    crop=im.crop((0,fh*row,fw,fh*(row+1)))
    bb=crop.getbbox();crop=crop.crop(bb)
    return crop.resize((round(crop.width*94/crop.height),94),Image.Resampling.LANCZOS)

def player_art(direction='up'):
    im=sprite('assets/characters/sprites/balanced_mage/idle.png')
    row={'down':0,'left':1,'right':2,'up':3}[direction]
    return im.crop((0,64*row,64,64*(row+1))).resize((96,96),Image.Resampling.LANCZOS)

def image_with_camera(player=(837,520),draw_hud=True):
    px,py=player
    camx=min(max(0,round(px-SCREEN[0]/2)),DATA['width']-SCREEN[0]);camy=min(max(0,round(py-SCREEN[1]/2)),DATA['height']-SCREEN[1])
    base=sprite(DATA['layers']['ground']).crop((camx,camy,camx+SCREEN[0],camy+SCREEN[1]))
    board=base.copy()
    def paste(im,x,y):board.alpha_composite(im,(round(x-camx),round(y-camy))) if im.getbbox() and (x-camx> -im.width and y-camy> -im.height and x-camx<SCREEN[0] and y-camy<SCREEN[1]) else None
    # Decals always before sorted solid objects.
    for decal in DATA['decals']:paste(sprite(decal['image']),decal['x'],decal['y'])
    drawlist=[]
    for item in DATA['furniture']:
        drawlist.append((float(item['depth_y']),-2,'furniture',item))
    for item in DATA['chairs']:
        if item.get('occupied_embedded_art') or item.get('virtual_seat'):
            continue
        d=item['seat_anchor'][1]-1 if item.get('occupied_by') else item['y']+item['height']-7
        drawlist.append((float(d),-1,'chair',item))
    state_file=ROOT/'data/player/world_state.json'
    quest_flags=json.loads(state_file.read_text(encoding='utf-8')) if state_file.exists() else {'ancient_record':False}
    for npc in DATA['npcs']:
        if npc.get('requires_quest') and not quest_flags.get(npc['requires_quest']):
            continue
        p=next((c['seat_anchor'] for c in DATA['chairs'] if c.get('occupied_by')==npc['id']),npc['position'])
        drawlist.append((float(npc.get('draw_depth',p[1]+5)),0,'npc',npc))
    drawlist.append((float(py+7+9),0,'player',(px,py)))
    drawlist.sort(key=lambda row:(row[0],row[1]))
    for _,_,kind,item in drawlist:
        if kind=='furniture':paste(sprite(item['image'],item['width'],item['height']),item['x'],item['y'])
        if kind=='chair':paste(sprite(item['image'],item['width'],item['height']),item['x'],item['y'])
        if kind=='npc':
            npc=item
            c=next((x for x in DATA['chairs'] if x.get('occupied_by')==npc['id']),None)
            p=c['seat_anchor'] if c else npc['position']
            direction=c['facing'] if c else npc.get('facing','down')
            im=npc_art(npc,direction)
            visual_y=p[1]+(c.get('seated_foot_offset_y',0) if c else 0)
            paste(im,p[0]-im.width/2,visual_y-im.height)
        if kind=='player':
            # PlayerEntity's collision rect size is 24x18, anchored at player center.
            im=player_art('up')
            paste(im,px-48,py+9+7-96)
    if draw_hud:
        d=ImageDraw.Draw(board,'RGBA')
        d.rounded_rectangle((18,18,208,66),radius=8,fill=(30,28,55,237),outline=(235,190,95,255),width=2)
        font=ImageFont.truetype(FONT,22);medium=ImageFont.truetype(FONT,19);small=ImageFont.truetype(FONT,14)
        d.text((113,30),'返回主選單',font=medium,anchor='mt',fill=(245,240,255,255))
        d.rounded_rectangle((18,80,298,164),radius=8,fill=(28,30,48,239),outline=(150,135,90,255),width=2)
        d.text((158,108),DATA['name'],font=medium,anchor='mm',fill=(245,225,170,255))
        d.text((158,140),'第一章：魔法學院',font=medium,anchor='mm',fill=(210,215,235,255))
        d.rounded_rectangle((1120,12,1266,46),radius=7,fill=(30,29,54,240),outline=(210,180,112,255),width=2)
        d.text((1193,29),'操作提示  +',font=medium,anchor='mm',fill=(255,234,191,255))
        d.text((640,8),'V9.8.18 LIBRARY',font=small,anchor='mt',fill=(243,210,123,255))
        # deliberately no fabricated quickbar: the game draws the actual bar.
        # Distinguish static software render from an SDL game capture.
        d.rounded_rectangle((360,683,920,711),radius=5,fill=(21,19,35,235),outline=(225,194,119,230),width=1)
        d.text((640,697),'專案素材／JSON 靜態渲染檢查　≠　Pygame 實際執行截圖',font=small,anchor='mm',fill=(245,231,199,255))
    return board

if __name__=='__main__':
    out=ROOT/'docs/visual_qa_v9818';out.mkdir(parents=True,exist_ok=True)
    image_with_camera((837,520),True).save(out/'library_software_render.png',optimize=True)
    SCREEN=(1672,941)
    image_with_camera((837,520),False).save(out/'library_full_world_layout.png',optimize=True)
    SCREEN=(1280,720)
    image_with_camera((837,810),True).save(out/'library_at_actual_spawn_render.png',optimize=True)
    # Full image for layout audit (world background + decals, furniture, chairs and NPCs).
    print('Saved V9.8.18 project-data diagnostic renders; these are NOT SDL/Pygame captures.')

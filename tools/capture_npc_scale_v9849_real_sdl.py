"""V9.8.49 | Real GameScene SDL screenshots for EVERY ACTIVE NPC vs the player.

Run in Colab after installing pygame. No Photoshop/Pillow fake world rendering.
The PNGs come from the actual GameScene.draw() renderer with player teleported
onto a LEGAL tile close to each NPC, maintaining original collision data.
Never push the project based on this tool alone: review the images.
"""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import sys,json,math,hashlib
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from ui.font_support import load_cjk_font
from scenes.game_scene import GameScene

OUTPUT=Path(os.environ.get('RPG_NPC_SDL_OUTPUT',str(ROOT/'V9849_REAL_NPC_SDL')))
OUTPUT.mkdir(parents=True,exist_ok=True)
MAPS=('academy_classroom','academy_entrance','academy_hall','academy_library','item_shop','weapon_shop')
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    img=font.render(str(value),True,color)
    box=img.get_rect()
    if center: box.center=(x,y)
    else: box.topleft=(x,y)
    screen.blit(img,box)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),font_medium=load_cjk_font(28),font_large=load_cjk_font(42),draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
results=[]

def load_real_scene(map_id):
    data=scene.map_manager.load_map(map_id)
    scene.map_id=map_id
    scene.map_data=data
    scene.spawn=scene.map_manager.get_spawn()
    scene.map_loaded=False
    scene._loading_map_ref=None
    scene._loading_npc_queue=[]
    scene._loading_npc_total=0
    scene._loading_npc_done=0
    scene._load_error=''
    scene._draw_error=''
    scene.npc_shop.dialogue=None
    scene.npc_shop.shop=None
    scene.npc_shop._fade_cache.clear()
    scene.npc_shop._occluder_masks.clear()
    scene.npc_shop._player_occlusion_alpha=255.0
    scene.npc_shop._player_overlay_pending=False
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*scene.spawn))
    scene.player_world.message=''
    scene.player_world.message_timer=0.0
    scene.player_world.update_camera()
    for step in range(300):
        scene.update(1/60)
        if scene._load_error:
            raise RuntimeError(f'{map_id} assets failed: {scene._load_error}')
        if scene.map_loaded:
            break
    else:
        raise AssertionError(f'{map_id} took >300 frames to load')
    scene.draw()
    assert not scene._draw_error,(map_id,scene._draw_error)
    assert scene.map_renderer.map_data['id']==map_id
    assert scene.map_renderer.ground is not None

def nearest_legal_point(npc):
    point=scene.npc_shop.pos(npc)
    obstacles=scene.player_world.get_obstacles()+scene.npc_shop.npc_obstacles()
    bounds=pygame.Rect(0,0,scene.map_data['width'],scene.map_data['height'])
    trials=[]
    # No collision changes or phase-through. Find a free floor point at
    # a plausible interaction distance around the NPC.
    for radius in (85,110,135,165,195,225,270):
        for angle in (90,60,120,30,150,0,180,240,300,270):
            x=round(point.x+radius*math.cos(math.radians(angle)))
            y=round(point.y+radius*math.sin(math.radians(angle)))
            candidate=scene.player.rect.copy();candidate.center=(x,y)
            if not bounds.contains(candidate):continue
            if any(candidate.colliderect(o) for o in obstacles):continue
            # Avoid overlapping the NPC sprite, even if a legacy NPC collider
            # happens to be absent from the map data.
            if math.hypot(x-point.x,y-point.y)<68:continue
            trials.append((radius,abs(angle-90),x,y))
        if trials:break
    if not trials:
        raise AssertionError(f'no legal player test position near {scene.map_id}/{npc["id"]}')
    return min(trials)[2:]

try:
    for map_id in MAPS:
        load_real_scene(map_id)
        for npc in scene.map_data['npcs']:
            # Capture quest-dependent NPCs in a legitimate completed-quest
            # game state, without changing the saved world JSON on disk.
            # This makes the full 25-character visual review possible.
            required_quest=npc.get('requires_quest')
            if required_quest:
                scene.npc_shop.quests[required_quest]=True
            px,py=nearest_legal_point(npc)
            scene.player.controller.teleport(px,py)
            scene.player.controller.direction='down'
            scene.player.animator.set_animation('idle','down')
            scene.player_world.message=''
            scene.player_world.message_timer=0.0
            scene.player_world.update_camera()
            # Single ACTUAL renderer call with the player and all map objects.
            scene.draw()
            if scene._draw_error:
                raise AssertionError((map_id,npc['id'],scene._draw_error))
            npcpoint=scene.npc_shop.pos(npc)
            sx,sy=scene.camera.world_to_screen(npcpoint.x,npcpoint.y)
            assert -90<=sx<=1370 and -125<=sy<=850,(map_id,npc['id'],'NPC out of camera frame',sx,sy)
            name=f'{map_id}__{npc["id"]}_REAL_SDL_1280x720.png'
            filepath=OUTPUT/name
            pygame.image.save(screen,str(filepath))
            results.append({'map':map_id,'npc':npc['id'],'status':'captured_real_sdl',
                            'player_world_point':[px,py],'npc_world_point':[round(npcpoint.x),round(npcpoint.y)],
                            'npc_screen_point':[sx,sy],'target_height_px':npc.get('scale_check_v9849',npc['scale_check_v9848'])['target_art_visible_height_px'],
                            'artwork_form':npc.get('scale_check_v9849',npc['scale_check_v9848'])['artwork_form'],
                            'quest_condition_enabled_for_visual_review':bool(required_quest),
                            'file':name,'sha256':hashlib.sha256(filepath.read_bytes()).hexdigest()})
            print('PASS REAL GAME FRAME:',map_id,npc['id'],'player',px,py)
    assert len(results)==25,(len(results),results)
    resultfile=OUTPUT/'V9849_REAL_GAME_SDL_NPC_AUDIT_RESULTS.json'
    resultfile.write_text(json.dumps({'version':'V9.8.49','captures':results,'limitations':'Image capture is real SDL; visual correctness still requires manual review'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Full-sized PNG screenshots are authoritative. This compact contact sheet
    # is only an index into those authentic SDL screenshots.
    from PIL import Image,ImageDraw
    columns=3;cw=436;ch=270
    rows=math.ceil(len(results)/columns)
    contact=Image.new('RGB',(columns*cw,rows*ch),(28,27,40))
    for i,result in enumerate(results):
        x=(i%columns)*cw;y=(i//columns)*ch
        if result['status']=='captured_real_sdl':
            with Image.open(OUTPUT/result['file']) as src:
                preview=src.convert('RGB').resize((420,236),Image.Resampling.LANCZOS)
                contact.paste(preview,(x+8,y+8))
        label=f"{result['map']} / {result['npc']} ({result['status']})"
        ImageDraw.Draw(contact).text((x+10,y+248),label,fill=(240,235,224))
    contact.save(OUTPUT/'V9849_REAL_SDL_25_NPC_CONTACT.jpg',quality=86)
    print('WROTE',len(results),'NPC results to',OUTPUT)
finally:
    pygame.quit()

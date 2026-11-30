"""Colab Pygame SDL end-to-end scene transitions.
Runs the *real* GameScene.handle_event(E) -> PlayerWorldBridge -> MapManager
-> MapRenderer streamed images -> GameScene.draw(), never mocks a replacement map.
Captures one authentic screen for each of six active maps, including a return trip.
"""
import os,sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from ui.font_support import load_cjk_font
from scenes.game_scene import GameScene

MAPS=('academy_entrance','academy_hall','academy_library','academy_classroom','item_shop','weapon_shop')
OUT=Path(os.environ.get('RPG_MAP_VISUAL_OUTPUT',str(ROOT/'V9844_REAL_MAP_SDL')))
OUT.mkdir(parents=True,exist_ok=True)
PIN=json.loads((ROOT/'data/map_art_release_v9844.json').read_text('utf8'))['maps']
# The live shop ground uses the independent service counter.
PIN['item_shop']['background']='assets/maps/backgrounds/item_shop_independent_counter.png'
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
seen={}

def finish_loading(target):
    for _ in range(250):
        scene.update(1/60)
        scene.draw()
        assert not scene._load_error,(target,'load',scene._load_error)
        assert not scene._draw_error,(target,'draw',scene._draw_error,getattr(scene,'_last_draw_traceback',''))
        if scene.map_loaded:break
    assert scene.map_loaded,('load timeout',target)
    assert scene.map_id==target,(scene.map_id,target)
    assert scene.map_renderer.map_data['id']==target
    ground=scene.map_renderer.ground
    assert ground is not None,('ground absent',target)
    ref=pygame.image.load(str(ROOT/PIN[target]['background'])).convert_alpha()
    assert ground.get_size()==ref.get_size(),target
    assert pygame.image.tobytes(ground,'RGBA')==pygame.image.tobytes(ref,'RGBA'),('wrong ground',target)
    scene.draw()
    assert not scene._draw_error,(target,scene._draw_error)
    if target not in seen:
        path=OUT/f'V9844_MAP_{target}_REAL_SDL_1280x720.png'
        pygame.image.save(screen,str(path))
        seen[target]=hashlib.sha256(path.read_bytes()).hexdigest()
    print('PASS real SDL map image and draw:',target)

def legal_entrance_point(wanted):
    ex=next(x for x in scene.map_manager.get_exits() if x['id']==wanted)
    area=ex.get('approach_rect') or ex['rect']
    area=pygame.Rect(*area)
    obstacles=scene.player_world.get_obstacles()+scene.npc_shop.npc_obstacles()
    bounds=pygame.Rect(0,0,scene.map_data['width'],scene.map_data['height'])
    # Search close to the door for footbox-legal points, rather than teleport
    # into the physical wall and falsely claiming E should work.
    options=[]
    for dy in range(-112,113,8):
        for dx in range(-112,113,8):
            center=(area.centerx+dx,area.centery+dy)
            test=scene.player.rect.copy()
            test.center=center
            if not bounds.contains(test) or any(test.colliderect(ob) for ob in obstacles):
                continue
            scene.player.controller.teleport(*center)
            near=scene.player_world.find_nearby_exit()
            if near and near['id']==wanted:
                distance=(center[0]-area.centerx)**2+(center[1]-area.centery)**2
                options.append((distance,center))
    assert options,('no legal E-key point',scene.map_id,wanted)
    return min(options)[1]

def use_exit(exit_id, target):
    assert scene.map_loaded and scene.map_manager.current_map_id==scene.map_id
    src=scene.map_id
    center=legal_entrance_point(exit_id)
    scene.player.controller.teleport(*center)
    scene.player_world.update_camera()
    scene.player_world.transition_cooldown=0
    scene.player_world.nearby_exit=scene.player_world.find_nearby_exit()
    assert scene.player_world.nearby_exit['id']==exit_id
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN,{'key':pygame.K_e,'unicode':'e','repeat':0}))
    assert scene.map_id==target,('E did not change map',src,exit_id,target,scene.map_id,scene.player_world.message)
    assert not scene.map_loaded,('stream reload missing',src,target)
    finish_loading(target)
    print('PASS E portal -> real draw:',src,'->',target)

try:
    finish_loading('academy_entrance')
    use_exit('to_hall','academy_hall')
    for exit_id, target in (
        ('library_portal','academy_library'),
        ('classroom_portal','academy_classroom'),
        ('item_shop_portal','item_shop'),
        ('weapon_shop_portal','weapon_shop'),
    ):
        use_exit(exit_id,target)
        use_exit('to_hall','academy_hall')
    use_exit('to_entrance','academy_entrance')
    assert set(seen)==set(MAPS),(seen,MAPS)
    assert len(set(seen.values()))==6,('all six screenshots not distinct',seen)
    print('PASS V9.8.44: six real SDL map screenshots, 10 E portal transitions and 10 streamed reloads')
finally:
    pygame.quit()

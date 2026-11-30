"""Render *actual game runtime frames*, with Pygame SDL headless and GameScene.draw.

No PIL image composition, no AI mockups; this script requires pygame-ce.
If pygame is unavailable it fails clearly and MUST NOT substitute a preview.
"""
import os,sys,json
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
from types import SimpleNamespace
from PIL import Image,ImageChops
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
import pygame
from scenes.game_scene import GameScene
from ui.font_support import load_cjk_font
from systems.collision_grid import load_grid,reachable_cells,path_to_radius
O=Path(os.environ.get('RPG_SHOP_SDL_OUTPUT',str(R/'V9857_SHOP_REAL_SDL')))
O.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    pic=font.render(str(value),True,color)
    rect=pic.get_rect()
    if center:rect.center=(round(x),round(y))
    else:rect.topleft=(round(x),round(y))
    screen.blit(pic,rect)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),font_medium=load_cjk_font(28),font_large=load_cjk_font(42),draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    m=scene.map_manager.load_map('item_shop')
    scene.map_id='item_shop';scene.map_data=m
    scene.map_loaded=False;scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene._loading_npc_total=0;scene._loading_npc_done=0
    scene._load_error='';scene._draw_error=''
    scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*m['spawn_points']['default']))
    scene.player_world.update_camera()
    for i in range(550):
        scene.update(1/60)
        if scene._load_error: raise RuntimeError('GAME LOADING ERROR: '+str(scene._load_error))
        if scene.map_loaded: break
    else: raise RuntimeError('MAP LOAD DID NOT COMPLETE IN REAL GAME')
    npc=next(n for n in m['npcs'] if n['id']=='erin')
    assert round(94*npc['sprite_scale'])==90
    assert npc['position']==[824,275] and npc['counter_clip_world_y']==321
    assert npc['position'][1]+npc['sprite_visual_offset_y_px']-90==269
    def teleport(x,y,facing='up'):
        scene.player.controller.teleport(x,y)
        scene.player.controller.direction=facing
        scene.player.animator.set_animation('idle',facing)
        scene.player_world.update_camera()
    def capture(name):
        screen.fill((0,0,0));scene.draw()
        if scene._draw_error:raise RuntimeError('GAME DRAW ERROR: '+str(scene._draw_error))
        path=O/name
        pygame.image.save(screen,str(path))
        return path
    teleport(824,515)
    near=scene.npc_shop.nearby()
    assert near is not None and near['id']=='erin','player cannot interact from front'
    with_npc=capture('01_REAL_PYGAME_COUNTER_WITH_INDEPENDENT_ERIN.png')
    original=m['npcs']
    m['npcs']=[n for n in original if n['id']!='erin']
    try:
        without_npc=capture('02_REAL_PYGAME_SAME_BACKGROUND_WITHOUT_ERIN.png')
    finally:
        m['npcs']=original
    with_a=Image.open(with_npc).convert('RGB')
    without_a=Image.open(without_npc).convert('RGB')
    ox=round(scene.camera.x);oy=round(scene.camera.y)
    def cut(im,l,t,r,b):return im.crop((l-ox,t-oy,r-ox,b-oy))
    assert ImageChops.difference(cut(with_a,795,269,853,321),cut(without_a,795,269,853,321)).getbbox() is not None,'Independent witch is invisible'
    assert ImageChops.difference(cut(with_a,795,321,853,435),cut(without_a,795,321,853,435)).getbbox() is None,'Witch overdraws countertop/banner under the clip'
    # Real shop view from entrance, keeping original engine rendering and camera.
    teleport(824,795)
    capture('03_REAL_PYGAME_SHOP_ENTRANCE.png')
    # Real dialogue and real shop UI via unmodified interaction handlers.
    teleport(824,515)
    assert scene.npc_shop.interact()
    assert scene.npc_shop.dialogue and scene.npc_shop.dialogue['npc']['id']=='erin'
    capture('04_REAL_PYGAME_ERIN_DIALOGUE.png')
    while scene.npc_shop.dialogue['mode']=='lines':
        scene.npc_shop.interact()
    d=scene.npc_shop.dialogue
    choices=scene.npc_shop._conversation_choices(d['npc'])
    d['selected']=next(i for i,(_,action) in enumerate(choices) if action=='shop')
    assert scene.npc_shop.interact() and scene.npc_shop.shop=='item_shop'
    capture('05_REAL_PYGAME_SHOP_INTERFACE.png')
    grid=load_grid(m,R/'data/collision_grids/item_shop.json')
    reachable=reachable_cells(grid,*m['spawn_points']['default'])
    assert path_to_radius(reachable,npc['interaction_anchor'],60)
    results={'version':'V9.8.57','rendering':'real pygame GameScene.draw (SDL dummy)','sdl_verified':True,
             'background':m['background'],'independent_npc':npc['sprite'],'interaction':'passed','shop':'passed',
             'occlusion_above_counter':'NPC visible','occlusion_below_counter':'no counter pixels changed',
             'review_status':'human visual review still needed',
             'files':[p.name for p in O.glob('*.png')]}
    (O/'REAL_PYGAME_RESULTS.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(results,ensure_ascii=False,indent=2))
finally:
    pygame.quit()

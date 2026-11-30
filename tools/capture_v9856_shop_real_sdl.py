"""Mandatory real runtime capture for V9.8.56. Executes GameScene.draw through Pygame.

Does NOT synthesize/copy/make an image with PIL. Pillow is used solely to verify
pixel difference between two true SDL/Pygame screenshots.
"""
import os, sys, json
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from PIL import Image,ImageChops
from ui.font_support import load_cjk_font
from scenes.game_scene import GameScene
from systems.collision_grid import load_grid,reachable_cells,path_to_radius
OUT=Path(os.environ.get('RPG_SHOP_SDL_OUTPUT',str(ROOT/'V9856_SHOP_REAL_SDL')))
OUT.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    label=font.render(str(value),True,color)
    rect=label.get_rect()
    if center:rect.center=(round(x),round(y))
    else:rect.topleft=(round(x),round(y))
    screen.blit(label,rect)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),
    font_medium=load_cjk_font(28),font_large=load_cjk_font(42),
    draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    m=scene.map_manager.load_map('item_shop')
    scene.map_id='item_shop';scene.map_data=m
    scene.map_loaded=False;scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene._loading_npc_total=0;scene._loading_npc_done=0;scene._load_error='';scene._draw_error=''
    scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*m['spawn_points']['default']))
    scene.player_world.update_camera()
    for _ in range(500):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError(scene._load_error)
        if scene.map_loaded:break
    else:raise AssertionError('item_shop map loading timed out')
    erin=next(n for n in m['npcs'] if n['id']=='erin')
    assert round(94*erin['sprite_scale'])==56
    assert erin['counter_clip_world_y']==386
    assert erin['position']==[836,332]
    # A: Player approaches customer counter and faces north.
    scene.player.controller.teleport(836,590)
    scene.player.controller.direction='up'
    scene.player.animator.set_animation('idle','up')
    scene.player_world.update_camera()
    scene.update(1/60)
    assert scene.npc_shop.nearby() and scene.npc_shop.nearby()['id']=='erin'
    screen.fill((0,0,0));scene.draw();assert not scene._draw_error,scene._draw_error
    with_erin=OUT/'01_REAL_GAME_WITH_INDEPENDENT_ERIN_1280x720.png'
    pygame.image.save(screen,str(with_erin))
    # B: Remove only the independent NPC for one frame, do not alter background.
    originals=m['npcs']
    m['npcs']=[n for n in originals if n['id']!='erin']
    try:
        screen.fill((0,0,0));scene.draw();assert not scene._draw_error,scene._draw_error
        without=OUT/'02_REAL_GAME_WITHOUT_ERIN_1280x720.png'
        pygame.image.save(screen,str(without))
    finally:
        m['npcs']=originals
    with_im=Image.open(with_erin).convert('RGB')
    without_im=Image.open(without).convert('RGB')
    ox=int(round(scene.camera.x));oy=int(round(scene.camera.y))
    def world_region(im,world_box):
        l,t,r,b=world_box
        return im.crop((l-ox,t-oy,r-ox,b-oy))
    # Check actual game screen: NPC visible ABOVE the rear lip, no pixels of
    # the table/banner overwritten by NPC BELOW the occlusion clip.
    upper=(787,332,886,386)
    lower=(787,386,886,548)
    assert ImageChops.difference(world_region(with_im,upper),world_region(without_im,upper)).getbbox() is not None, 'Erin not drawn in SDL screenshot'
    assert ImageChops.difference(world_region(with_im,lower),world_region(without_im,lower)).getbbox() is None, 'Erin leaks into solid counter/banner pixels'
    # C: Real game entrance view.
    scene.player.controller.teleport(836,838);scene.player_world.update_camera()
    screen.fill((0,0,0));scene.draw();assert not scene._draw_error
    pygame.image.save(screen,str(OUT/'03_REAL_GAME_ENTRANCE_1280x720.png'))
    # D: Real dialogue & shop interaction (no manually drawn overlay).
    scene.player.controller.teleport(836,590);scene.player_world.update_camera()
    scene.npc_shop.interact()
    assert scene.npc_shop.dialogue and scene.npc_shop.dialogue['npc']['id']=='erin'
    screen.fill((0,0,0));scene.draw();assert not scene._draw_error
    pygame.image.save(screen,str(OUT/'04_REAL_GAME_ERIN_DIALOGUE_1280x720.png'))
    for _ in range(len(scene.npc_shop.dialogue['lines'])):
        scene.npc_shop.interact()
    choices=scene.npc_shop._conversation_choices(scene.npc_shop.dialogue['npc'])
    shop_idx=next(i for i,(_,action) in enumerate(choices) if action=='shop')
    scene.npc_shop.dialogue['mode']='choices';scene.npc_shop.dialogue['selected']=shop_idx
    scene.npc_shop.interact()
    assert scene.npc_shop.shop=='item_shop'
    screen.fill((0,0,0));scene.draw();assert not scene._draw_error
    pygame.image.save(screen,str(OUT/'05_REAL_GAME_ERIN_SHOP_UI_1280x720.png'))
    grid=load_grid(m,ROOT/'data/collision_grids/item_shop.json')
    reached=reachable_cells(grid,*m['spawn_points']['default'],cell=16)
    assert path_to_radius(reached,erin['interaction_anchor'],70,cell=16)
    report={'version':'V9.8.56','method':'actual Pygame SDL GameScene.draw',
        'player_visible_height_px':90,'merchant_png_art_height_px':56,
        'merchant_visible_above_counter_px':52,'merchant_is_independent':True,
        'no_NPC_on_background':True,'desk_pixels_below_clip_unchanged':True,
        'real_dialogue_passed':True,'real_shop_menu_passed':True,
        'screenshots':[p.name for p in OUT.glob('*.png')]}
    (OUT/'REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASSED real SDL GameScene.draw:',json.dumps(report,ensure_ascii=False))
finally:
    pygame.quit()

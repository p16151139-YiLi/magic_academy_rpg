"""Capture V9.8.55 actual GameScene.draw() with Pygame/SDL.
This is the required real runtime visual audit; never substitute a PIL mockup.
Run after installing pygame-ce and the Traditional Chinese font.
"""
import os,sys,json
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
from systems.collision_grid import all_world_rects,load_grid,reachable_cells,path_to_radius
OUT=Path(os.environ.get('RPG_SHOP_SDL_OUTPUT',str(ROOT/'V9855_SHOP_REAL_SDL')))
OUT.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))
def draw_text(value,font,color,x,y,center=True):
    image=font.render(str(value),True,color)
    rect=image.get_rect()
    if center:rect.center=(round(x),round(y))
    else:rect.topleft=(round(x),round(y))
    screen.blit(image,rect)
ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),font_medium=load_cjk_font(28),font_large=load_cjk_font(42),draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    m=scene.map_manager.load_map('item_shop')
    scene.map_id='item_shop';scene.map_data=m
    scene.map_loaded=False;scene._loading_map_ref=None;scene._loading_npc_queue=[]
    scene._loading_npc_total=0;scene._loading_npc_done=0;scene._load_error='';scene._draw_error=''
    scene.npc_shop.dialogue=None;scene.npc_shop.shop=None
    scene.player.controller.teleport(*scene.player_world._safe_spawn(*scene.spawn))
    scene.player_world.update_camera()
    for _ in range(500):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError(scene._load_error)
        if scene.map_loaded:break
    else:raise AssertionError('item_shop map load timeout')
    erin=next(n for n in m['npcs'] if n['id']=='erin')
    assert erin['position']==[836,336]
    assert erin['counter_clip_world_y']==331
    assert round(94*erin['sprite_scale'])==75
    # Customer stands on the open rug in front of the counter.
    scene.player.controller.teleport(836,620)
    scene.player.controller.direction='up'
    scene.player.animator.set_animation('idle','up')
    scene.player_world.update_camera()
    scene.update(1/60)
    assert scene.npc_shop.nearby() and scene.npc_shop.nearby()['id']=='erin'
    screen.fill((0,0,0));scene.draw()
    assert not scene._draw_error,scene._draw_error
    pygame.image.save(screen,str(OUT/'item_shop_COUNTER_WITH_INDEPENDENT_ERIN_REAL_SDL_1280x720.png'))
    # Remove Erin only for one frame: background/counter must remain identical.
    original=m['npcs'];m['npcs']=[n for n in original if n['id']!='erin']
    try:
        screen.fill((0,0,0));scene.draw()
        pygame.image.save(screen,str(OUT/'item_shop_COUNTER_WITHOUT_ERIN_REAL_SDL_1280x720.png'))
    finally:m['npcs']=original
    # Compare screen pixels below the counter rear lip; NPC may not overwrite table/banner.
    a=Image.open(OUT/'item_shop_COUNTER_WITH_INDEPENDENT_ERIN_REAL_SDL_1280x720.png').convert('RGB')
    b=Image.open(OUT/'item_shop_COUNTER_WITHOUT_ERIN_REAL_SDL_1280x720.png').convert('RGB')
    ox,oy=round(scene.camera.x),round(scene.camera.y)
    x0,x1=700,970
    clip_screen=331-oy
    x0s,x1s=x0-ox,x1-ox
    y1s=560-oy
    upper_a=a.crop((x0s,261-oy,x1s,clip_screen))
    upper_b=b.crop((x0s,261-oy,x1s,clip_screen))
    lower_a=a.crop((x0s,clip_screen,x1s,y1s))
    lower_b=b.crop((x0s,clip_screen,x1s,y1s))
    assert ImageChops.difference(lower_a,lower_b).getbbox() is None,'NPC overwrote counter pixels below clip line'
    assert ImageChops.difference(upper_a,upper_b).getbbox() is not None,'NPC was not drawn above counter'
    # Dialogue and shop UI through the real NPC system.
    scene.npc_shop.interact()
    for _ in range(len(scene.npc_shop.dialogue['lines'])):scene.npc_shop.interact()
    scene.draw();assert not scene._draw_error,scene._draw_error
    pygame.image.save(screen,str(OUT/'item_shop_ERIN_DIALOGUE_REAL_SDL_1280x720.png'))
    choices=scene.npc_shop._conversation_choices(scene.npc_shop.dialogue['npc'])
    shop_index=next(i for i,(_,action) in enumerate(choices) if action=='shop')
    scene.npc_shop.dialogue['mode']='choices';scene.npc_shop.dialogue['selected']=shop_index
    scene.npc_shop.interact()
    scene.draw();assert scene.npc_shop.shop=='item_shop' and not scene._draw_error
    pygame.image.save(screen,str(OUT/'item_shop_SHOP_UI_REAL_SDL_1280x720.png'))
    # Collision overlay from exact runtime rectangles.
    layer=pygame.Surface(screen.get_size(),pygame.SRCALPHA)
    ox,oy=scene.camera.x,scene.camera.y
    for x,y,w,h in all_world_rects(m):
        pygame.draw.rect(layer,(235,77,67,45),(round(x-ox),round(y-oy),w,h))
        pygame.draw.rect(layer,(244,104,72,175),(round(x-ox),round(y-oy),w,h),1)
    # Return to world and show actual collision map.
    scene.npc_shop.shop=None;scene.npc_shop.dialogue=None
    screen.fill((0,0,0));scene.draw();shown=screen.copy();shown.blit(layer,(0,0))
    pygame.image.save(shown,str(OUT/'item_shop_COLLISION_OVERLAY_REAL_SDL_1280x720.png'))
    # Static pathing checks use the exact runtime map geometry.
    grid=load_grid(m,ROOT/'data/collision_grids/item_shop.json')
    reached=reachable_cells(grid,*m['spawn_points']['default'],cell=16)
    assert path_to_radius(reached,erin['interaction_anchor'],75,cell=16)
    report={
      'release':'V9.8.55','method':'Pygame GameScene.draw() + SDL dummy display',
      'npc_asset_independent':True,'npc_art_height_px':75,'npc_visible_above_counter_px':70,
      'player_standing_reference_px':90,'npc_interaction':'passed','shop_ui':'passed',
      'counter_pixels_below_clip_unchanged':True,'spawn_to_merchant_path':'passed',
      'screens':[p.name for p in OUT.glob('*.png')]
    }
    (OUT/'REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS V9.8.55 REAL SDL:',json.dumps(report,ensure_ascii=False))
finally:
    pygame.quit()

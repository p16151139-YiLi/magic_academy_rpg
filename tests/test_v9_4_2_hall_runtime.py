"""REAL Pygame dummy-display integration test. Run in Colab after pygame-ce install.
Tests E -> hall -> successful full draw, not just map_id.
"""
import os, sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init()
screen = pygame.display.set_mode((1280,720))
font_path = ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
font_small = pygame.font.Font(str(font_path),20)
font_medium = pygame.font.Font(str(font_path),28)
font_large = pygame.font.Font(str(font_path),42)

def draw_text(text,font,color,x,y,center=True):
    surf=font.render(str(text),True,color)
    rect=surf.get_rect()
    rect.center=(x,y) if center else (0,0)
    if not center:rect.topleft=(x,y)
    screen.blit(surf,rect)
ctx=SimpleNamespace(screen=screen,font_small=font_small,font_medium=font_medium,
                    font_large=font_large,draw_text=draw_text,selected_class_id='balanced_mage')
from scenes.game_scene import GameScene
scene=GameScene(ctx)

def finish_loading(target):
    for n in range(100):
        scene.update(1/60)
        scene.draw()
        if scene._load_error or scene._draw_error:
            raise AssertionError(f'Failed drawing {target}: {scene._load_error} / {scene._draw_error}')
        if scene.map_loaded:
            break
    assert scene.map_loaded, f'Loading timed out for {target}'
    assert scene.map_renderer.map_data['id']==target
    scene.draw()
    assert not scene._draw_error

finish_loading('academy_entrance')
scene.player.controller.teleport(835,305)
scene.player_world.transition_cooldown=0
scene.handle_event(pygame.event.Event(pygame.KEYDOWN, {'key':pygame.K_e, 'unicode':'e'}))
assert scene.map_id=='academy_hall', f'E failed to enter hall: {scene.map_id}'
assert not scene.map_loaded, 'Hall assets must load incrementally'
finish_loading('academy_hall')
assert len(scene.npc_shop.npcs())==6, 'Hall NPCs were lost'
assert len(scene.map_renderer.occluders)>=9, 'Hall foreground disappeared'
# Ensure return route is not broken by the fix.
scene.player.controller.teleport(835,828)
scene.player_world.transition_cooldown=0
scene.handle_event(pygame.event.Event(pygame.KEYUP, {'key':pygame.K_e}))
scene.handle_event(pygame.event.Event(pygame.KEYDOWN, {'key':pygame.K_e, 'unicode':'e'}))
assert scene.map_id=='academy_entrance', f'E failed to return: {scene.map_id}'
finish_loading('academy_entrance')
pygame.quit()
print('PASS V9.4.2: REAL Pygame E -> hall full NPC/map render -> entrance')

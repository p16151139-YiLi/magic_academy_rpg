"""ACTUAL PYGAME SDL screenshot for the new classroom, uses real GameScene renderer.

Usage (on a computer/Colab that has pygame-ce):
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  python tools/capture_classroom_v9827_live.py --output classroom_v9827_real_pygame_capture.png

Important: this runner captures GameScene.draw() and NPCShopSystem.draw_npcs().
It does NOT use PIL, generative imagery, or the static diagnostic renderer.
"""
import argparse
import os
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='classroom_v9827_real_pygame_capture.png')
    parser.add_argument('--player-x',type=int,default=836)
    parser.add_argument('--player-y',type=int,default=675)
    args=parser.parse_args()
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    font_path=str(ROOT/'assets/fonts/NotoSansTC-Regular.ttf')
    small=pygame.font.Font(font_path,20)
    medium=pygame.font.Font(font_path,28)
    large=pygame.font.Font(font_path,42)
    def draw_text(text,font,color,x,y,center=True):
        rendered=font.render(str(text),True,color)
        rect=rendered.get_rect()
        if center:rect.center=(int(x),int(y))
        else:rect.topleft=(int(x),int(y))
        screen.blit(rendered,rect)
    ctx=SimpleNamespace(screen=screen,font_small=small,font_medium=medium,
                        font_large=large,selected_class_id='balanced_mage',draw_text=draw_text)
    from scenes.game_scene import GameScene
    scene=GameScene(ctx)
    scene.map_id='academy_classroom'
    scene.map_data=scene.map_manager.load_map(scene.map_id)
    scene.spawn=scene.map_manager.get_spawn()
    scene.player.controller.teleport(args.player_x,args.player_y)
    scene.player_world.update_camera()
    # Warm the real streamed image/NPC loader; fail if any asset cannot be loaded.
    for i in range(320):
        scene.update(1/60)
        if scene._load_error:
            raise RuntimeError('Pygame stream failed: '+scene._load_error)
        if scene.map_loaded: break
    if not scene.map_loaded:raise RuntimeError('Map failed to finish loading in 320 frames')
    # One actual game render, with HUD, NPC, player, chairs, furniture and overlays.
    scene.draw()
    if scene._draw_error:raise RuntimeError('GameScene.draw failed: '+scene._draw_error)
    pygame.display.flip()
    output=Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    pygame.image.save(screen,str(output))
    print('REAL_PYGAME_GAME_SCENE_CAPTURE:',output,'screen:',screen.get_size(),
          'map:',scene.map_id,'chairs:',len(scene.map_data['chairs']),
          'furniture:',len(scene.map_data['furniture']))
    pygame.quit()
    return 0
if __name__=='__main__':raise SystemExit(main())

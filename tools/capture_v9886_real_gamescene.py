"""REQUIRES PYGAME. Capture *actual* GameScene.draw arrow poses for QA.

Run from project root, on desktop or Google Colab:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/capture_v9886_real_gamescene.py

Creates 4 directions x 4 pose screenshots (F01/F06/F10/F12) at 1280x720.
These are genuine GameScene.draw, not Pillow simulation or mock gameplay.
"""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace
import pygame
from scenes.game_scene import GameScene
from settings import SCREEN_SIZE, COLORS


def main():
    pygame.init()
    screen=pygame.display.set_mode(SCREEN_SIZE)
    font=pygame.font.SysFont('sans',20)
    medium=pygame.font.SysFont('sans',26)
    def draw_text(message,font,color,x,y,center=True):
        label=font.render(str(message),True,color)
        rect=label.get_rect(center=(x,y)) if center else label.get_rect(topleft=(x,y))
        screen.blit(label,rect)
    ctx=SimpleNamespace(screen=screen, font_small=font, font_medium=medium,
                        font_large=pygame.font.SysFont('sans',40),
                        colors=COLORS,draw_text=draw_text,selected_class_id='balanced_mage')
    game=GameScene(ctx)
    for i in range(1500):
        if game.ensure_map_loaded():break
        if game._load_error:raise RuntimeError(game._load_error)
    if not game.map_loaded:raise RuntimeError('Map did not finish loading')
    out=Path(__file__).resolve().parents[1]/'docs/arrow_v9886/actual_gamescene_screenshots'
    out.mkdir(parents=True,exist_ok=True)
    player=game.player
    player.form=game.combat_skills.form='ranged'
    player.combat_visual_active=True
    player._balanced_combat_visual_remaining=4.
    for direction in ('down','left','right','up'):
        for idx in (0,5,9,11):
            player.controller.direction=direction
            player.animator.direction=direction
            player.animator.state='cast'
            player.animator.action_total=.40
            player.animator.action_remaining=.40*(1-(idx+.2)/12)
            player._balanced_active_skill='balanced_arrow'
            game._draw_error=''
            game.draw()
            if game._draw_error:
                raise RuntimeError(f'GameScene rendering failed: {game._draw_error}')
            path=out/f'{direction}_F{idx+1:02}_GameScene.png'
            pygame.image.save(screen,str(path))
            print('SAVED ACTUAL GAMESCENE',path)
    pygame.quit()


if __name__=='__main__':main()

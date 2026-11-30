"""Opt-in verification of the packaged executable using its real event loop."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pygame

from systems.world_checkpoint import read_checkpoint


class LaunchVerification:
    def __init__(self, screenshot_dir):
        self.frame = 0
        self.output = Path(screenshot_dir) if screenshot_dir else None
        if self.output:
            self.output.mkdir(parents=True, exist_ok=True)
        self.old_data_home = os.environ.get('XDG_DATA_HOME')
        self.sandbox = TemporaryDirectory(prefix='magic-academy-verify-')
        os.environ['XDG_DATA_HOME'] = self.sandbox.name

    def after_frame(self, manager, screen):
        self.frame += 1
        entries = {
            1: ('title', '01_title'),
            3: ('save_slots', '02_slots'),
            5: ('class_selection', '03_classes'),
            150: ('game', '04_academy'),
            153: ('title', None),
            156: ('save_slots', None),
            300: ('game', '05_reloaded'),
        }
        if self.frame not in entries:
            return
        scene, name = entries[self.frame]
        if manager.current_scene_name != scene:
            raise RuntimeError(f'Expected {scene}, got {manager.current_scene_name}')
        if scene == 'game':
            game = manager.current_scene
            if not game.map_loaded or game._load_error or game._draw_error:
                raise RuntimeError(game._load_error or game._draw_error or 'Academy did not load')
            if self.frame == 300:
                checkpoint = read_checkpoint()
                if not checkpoint or tuple(checkpoint['position']) != game.player.rect.center:
                    raise RuntimeError('Continue did not restore the saved position')
                event = pygame.event.Event(pygame.QUIT)
            else:
                event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                           pos=game.back_button.center)
        elif self.frame == 3:
            if any(manager.current_scene.occupied) or manager.current_scene.selected != 0:
                raise RuntimeError('Clean install did not start with three empty save slots')
            event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode='', repeat=0)
        elif self.frame in (153,156):
            active = manager.current_scene
            point = active.buttons['continue'].center if self.frame == 153 else active.rows[0].center
            event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point)
        else:
            event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode='', repeat=0)
        if self.output and name:
            pygame.image.save(screen, self.output/f'{name}.png')
        pygame.event.post(event)

    def finish(self):
        try:
            checkpoint = read_checkpoint()
            if self.frame != 300 or not checkpoint or checkpoint['map_id'] != 'academy_entrance':
                raise RuntimeError('Packaged launch could not save the academy checkpoint')
            print('PASS frozen executable: title, new slot, class, academy render, save and continue')
        finally:
            if self.old_data_home is None:
                os.environ.pop('XDG_DATA_HOME', None)
            else:
                os.environ['XDG_DATA_HOME'] = self.old_data_home
            self.sandbox.cleanup()

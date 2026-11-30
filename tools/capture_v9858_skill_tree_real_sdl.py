"""Real SDL/Pygame GameScene.draw frames for V9.8.58.

Needs pygame-ce; will fail loudly if unavailable. Never substitutes a composite
or an AI generated picture as proof of in-engine rendering.
"""
import os,sys,json
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from PIL import Image, ImageChops
from scenes.game_scene import GameScene
from ui.font_support import load_cjk_font
from systems.character_progression import CharacterProgression

OUT=Path(os.environ.get('RPG_SKILL_SDL_OUTPUT',str(ROOT/'V9858_REAL_SDL_SKILL_TREE')))
OUT.mkdir(parents=True,exist_ok=True)
pygame.init()
screen=pygame.display.set_mode((1280,720))

def draw_text(value,font,color,x,y,center=True):
    img=font.render(str(value),True,color)
    rect=img.get_rect()
    if center:rect.center=(round(x),round(y))
    else:rect.topleft=(round(x),round(y))
    screen.blit(img,rect)

ctx=SimpleNamespace(screen=screen,font_small=load_cjk_font(20),
                    font_medium=load_cjk_font(28),font_large=load_cjk_font(42),
                    draw_text=draw_text,selected_class_id='balanced_mage')
scene=GameScene(ctx)
try:
    # Full game scene is the renderer, not Pillow compositing.
    for _ in range(600):
        scene.update(1/60)
        if scene._load_error:raise RuntimeError('GAME LOAD ERROR: '+str(scene._load_error))
        if scene.map_loaded:break
    else:raise RuntimeError('GameScene map did not finish loading')
    def capture(filename):
        screen.fill((0,0,0))
        scene.draw()
        if scene._draw_error:raise RuntimeError('GAME DRAW ERROR: '+str(scene._draw_error))
        target=OUT/filename
        pygame.image.save(screen,str(target))
        return target

    base=capture('01_REAL_PYGAME_GAME_WORLD.png')
    scene.player_menu.open(-1)
    home=capture('02_REAL_PYGAME_PLAYER_MENU_HOME.png')
    scene.player_menu.open(2)
    unlearned=capture('03_REAL_PYGAME_SKILL_TREE_BEFORE.png')
    snap=scene.player_menu.skill_tree_panel.snapshot()['player']
    initial_points=int(snap['skill_points'])
    if initial_points>0 and 'mana_stream' not in snap.get('unlocked_skills',[]):
        # Drive the real mouse event route, not direct persistence or fake UI.
        panel=scene.player_menu
        panel.set_layout()
        dest=panel.rect(75,260,850,226)
        card=panel.skill_tree_panel.node_rect(0)
        px=dest.x+round((card.centerx/850)*dest.width)
        py=dest.y+round((card.centery/226)*dest.height)
        click=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{'button':1,'pos':(px,py)})
        panel.handle_event(click)
        learned=scene.player_menu.skill_tree_panel.snapshot()['player']
        assert 'mana_stream' in learned['unlocked_skills'],'click did not teach skill'
        assert learned['skill_points']==initial_points-1,'skill point not deducted'
    else:
        learned=scene.player_menu.skill_tree_panel.snapshot()['player']
    after=capture('04_REAL_PYGAME_SKILL_TREE_AFTER.png')
    scene.player_menu.open(0)
    stats=capture('05_REAL_PYGAME_CHARACTER_STATS_AFTER.png')
    # At least some pixels must differ from both the world and home screen.
    assert ImageChops.difference(Image.open(unlearned).convert('RGB'),
                                Image.open(base).convert('RGB')).getbbox() is not None
    assert ImageChops.difference(Image.open(unlearned).convert('RGB'),
                                Image.open(home).convert('RGB')).getbbox() is not None
    result={'version':'V9.8.58','renderer':'real Pygame/GameScene.draw',
            'status':'SDL captured; visual inspection still needed',
            'learned_skills':learned['unlocked_skills'],
            'skill_points':learned['skill_points'],
            'frames':[p.name for p in sorted(OUT.glob('*.png'))]}
    (OUT/'REAL_SDL_RESULTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
finally:
    pygame.quit()

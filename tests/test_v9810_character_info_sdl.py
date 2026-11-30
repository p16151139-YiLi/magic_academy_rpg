"""Real Pygame SDL screenshot and UI input smoke (mandatory in Colab)."""
import os,sys,json,copy
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from ui.player_menu import PlayerMenu
from systems.character_progression import calculate

player_path=ROOT/'data/player/player_data.json'
original_bytes=player_path.read_bytes()
shot_dir=Path(os.environ.get('RPG_VISUAL_OUTPUT',str(ROOT/'V9810_Actual_SDL_Screens')))
shot_dir.mkdir(parents=True,exist_ok=True)
pygame.init()
try:
    for width,height in ((1280,720),(960,540)):
        screen=pygame.display.set_mode((width,height))
        menu=PlayerMenu(screen)
        for class_id,class_name in (('balanced_mage','均衡型法師'),
                                    ('melee_mage','近戰型法師'),
                                    ('ranged_mage','遠程型法師')):
            snap=menu.stat_allocation_panel.progress.snapshot()
            player=copy.deepcopy(snap['player'])
            player['class_id']=class_id
            player['class_name']=class_name
            player['name']='見習冒險者'
            menu.open(0)
            menu.stat_allocation_panel._snapshot_cache={'player':player,'stats':calculate(player)}
            screen.fill((18,19,32))
            menu.draw()
            # Same rectangle used for logical 880x226 panel and scaled clicks.
            dest=menu.rect(58,260,880,226)
            assert dest.x>=0 and dest.y>=0 and dest.right<=width and dest.bottom<=height
            buttons=menu.stat_allocation_panel.buttons
            assert len(buttons)==6,buttons
            for rect in buttons.values():
                assert 0<=rect.x and rect.right<=880 and 0<=rect.y and rect.bottom<=226
            pygame.image.save(screen,str(shot_dir/f'V9810_CharacterInfo_{class_id}_{width}x{height}.png'))
        # Test the actual scaled mouse transform without changing the save.
        clicked=[]
        menu.stat_allocation_panel.progress.allocate=lambda stat: clicked.append(stat) or True
        menu.stat_allocation_panel._snapshot_cache={'player':player,'stats':calculate(player)}
        menu.draw()
        btn=menu.stat_allocation_panel.buttons['str']
        center_x=round(dest.x+(btn.centerx/880)*dest.width)
        center_y=round(dest.y+(btn.centery/226)*dest.height)
        menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,{'pos':(center_x,center_y),'button':1}))
        assert clicked==['str'],(width,height,clicked)
    print('PASS V9810 REAL SDL: three classes at 1280x720 and 960x540, uncut panel, clickable stat buttons')
finally:
    pygame.quit()
    player_path.write_bytes(original_bytes)

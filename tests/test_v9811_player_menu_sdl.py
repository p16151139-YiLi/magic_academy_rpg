"""Real Pygame SDL player menu smoke, 2 resolutions; screenshot required in Colab."""
import os,sys
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from ui.player_menu import PlayerMenu
pygame.init()
out=Path(os.environ.get('RPG_VISUAL_OUTPUT',str(ROOT/'V9811_Actual_SDL')))
out.mkdir(parents=True,exist_ok=True)
try:
 for size in ((1280,720),(960,540)):
  screen=pygame.display.set_mode(size)
  m=PlayerMenu(screen)
  m.open()
  assert m.tab==-1
  for tab,label in [(-1,'Home'),(0,'Character'),(1,'Inventory'),(2,'Skills'),(3,'Quests'),(4,'World'),(5,'Controls')]:
   m.open(tab)
   screen.fill((17,18,31));m.draw()
   pygame.image.save(screen,str(out/f'V9811_Menu_{label}_{size[0]}x{size[1]}.png'))
  m.return_home();m.draw()
  # Home card uses the SAME logical hitbox for draw and interaction.
  card=m._home_card_rect(0)
  m.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,{'button':1,'pos':card.center}))
  assert m.tab==0,('home card not clickable',size)
  m.draw()
  assert len(m.stat_allocation_panel.buttons)==6
  m.handle_key(pygame.K_ESCAPE)
  assert m.tab==-1 and m.opened
  m.handle_key(pygame.K_TAB)
  assert not m.opened
 print('PASS V9.8.11 SDL: all tabs, home-card click, character stat controls, 1280x720 & 960x540')
finally:
 pygame.quit()

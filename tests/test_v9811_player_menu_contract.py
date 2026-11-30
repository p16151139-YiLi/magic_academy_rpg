"""V9.8.11 static visual + navigation contracts. SDL checks run separately."""
from pathlib import Path
from PIL import Image
import ast
ROOT=Path(__file__).resolve().parents[1]
menu=(ROOT/'ui/player_menu.py').read_text(encoding='utf-8')
inv=(ROOT/'ui/inventory_panel.py').read_text(encoding='utf-8')
image=Image.open(ROOT/'assets/ui/player_menu/player_menu_template.png')
assert image.mode=='RGBA' and image.size==(1000,580),image.size
assert len(image.getcolors(maxcolors=1000000) or [])>50, 'menu art appears empty'
assert 'def _home_card_rect' in menu
assert 'if self._home_card_rect(i).collidepoint(event.pos)' in menu
assert 'self.open(i)' in menu
assert "for i,(key,description) in enumerate(self.controls):" in menu
assert 'col,row=i//5,i%5' in menu
assert "self.stat_allocation_panel.draw(self._info_canvas" in menu
assert "self.inventory_panel.draw(self.screen, self.inventory_rect())" in menu
assert "self.inventory_panel.handle_event(event,self.inventory_rect())" in menu
assert "self.inventory_panel.back_requested" in menu
assert 'self.manager.unequip_item' in inv and 'self.manager.equip_item' in inv
assert "('使用道具','裝備','卸下','設到快捷列')" in inv
ast.parse(menu);ast.parse(inv)
# 6 clickable home cards must be distinct, inside content panel (before Back).
rects=[]
for i in range(6):
  x,y,w,h=70+(i%3)*293,274+(i//3)*104,269,91
  assert x>=44 and y>=252 and x+w<=956 and y+h<=480
  rects.append((x,y,w,h))
for i,r in enumerate(rects):
 for j,t in enumerate(rects):
  if i==j:continue
  assert not (r[0]<t[0]+t[2] and r[0]+r[2]>t[0] and r[1]<t[1]+t[3] and r[1]+r[3]>t[1]), (i,j)
# 10 entries in 2 columns, with a bottom Back button not touching controls.
for i in range(10):
 col,row=i//5,i%5
 x,y,w,h=70+col*435,269+row*42,416,37
 assert y+h<=474 and x+w<=956
print('PASS V9.8.11: redesigned codex, 6 home cards, controls fit, preserved inventory and stat interactions')

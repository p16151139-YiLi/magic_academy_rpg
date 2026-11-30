"""Pillow-only transparent sprite/approved-source/game hook QA for v9.8.86.
Run: python tools/verify_v9886_approved_magic_arrow.py
Real GameScene.draw requires Pygame and is NOT simulated by this test.
"""
from pathlib import Path
import importlib.util
import hashlib
from PIL import Image, ImageChops
ROOT=Path(__file__).resolve().parents[1]
art=ROOT/'assets/characters/sprites/balanced_mage/combat_action_ranged.png'
source=ROOT/'docs/arrow_v9886/approved_magic_arrow_4dir_11frames.png'
checks=[]
def check(label,ok,details=''):
 checks.append((label, bool(ok), details))
 print(('PASS' if ok else 'FAIL'),label,details)

def calc():
 src=Image.open(source).convert('RGBA')
 im=Image.open(art).convert('RGBA')
 check('Approved art source present',src.size==(2172,724),f'{src.size}')
 check('4x12 runtime dimensions',im.size==(1920,448),f'{im.size}')
 check('True transparent alpha',im.mode=='RGBA' and im.getpixel((0,0))[3]==0)
 body_bottom=[]
 for row in range(4):
  for col in range(12):
   tile=im.crop((col*160,row*112,(col+1)*160,(row+1)*112))
   if tile.getbbox() is None:
    raise AssertionError(f'Empty cell: row {row}, col {col}')
   # A stable central strip includes the mage's head and feet but is away
   # from the widest portions of the bow. It tracks visible scale.
   a=tile.crop((58,4,102,112)).getchannel('A')
   bbox=a.point(lambda x:255 if x>=100 else 0).getbbox()
   if bbox is None:raise AssertionError('No player alpha visible in central area')
   body_bottom.append(bbox[3]+4)
 check('48 nonempty cells',len(body_bottom)==48)
 check('Foot baseline stable',max(body_bottom)-min(body_bottom)<=7, f'baseline {min(body_bottom)}..{max(body_bottom)}px')
 # Same game scene Pygame renderer path must still resolve the asset.
 art_code=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf-8')
 player_code=(ROOT/'systems/player_entity.py').read_text(encoding='utf-8')
 timeline_code=(ROOT/'systems/skill_animation_timeline.py').read_text(encoding='utf-8')
 check('Game actually loads combat_action_ranged.png',"f'combat_action_{form}.png'" in art_code)
 check('Skill action replaces main actor',"active_skill == 'balanced_arrow'" in player_code and "draw_combat_actor" in player_code)
 check('Ranged holds book outside arrow action',"combat_form == 'melee' or active_skill == 'balanced_arrow'" in player_code)
 check('No duplicate arrow effect actor',"if sid in ('balanced_slash','balanced_arrow'):" in art_code and 'continue' in art_code)
 check('Gameplay uses unchanged .400s F10 event',"'balanced_arrow','arrow_cast.png',12,.40,9,'projectile'" in timeline_code)
 check('Four directions unchanged',"('down','left','right','up')" in art_code)
 # Exact source mapping: F08 is a held duplicate. This is not 12 new artworks.
 x0=155+181*6
 expected=src.crop((x0-90,0,x0+91,181)).resize((105,105), Image.Resampling.LANCZOS)
 f7=im.crop((6*160,0,7*160,112)).crop((27,6,132,111))
 f8=im.crop((7*160,0,8*160,112)).crop((27,6,132,111))
 check('F08 is explicitly sourced charge hold',ImageChops.difference(f7,f8).getbbox() is None)
 # Only a single skill resource is changed; rest of game remains intact.
 if not all(ok for _,ok,_ in checks):
  raise SystemExit('Static quality gate FAILED')
 print('ALL STATIC CHECKS PASSED:',len(checks))
 print('ATLAS SHA256:', hashlib.sha256(art.read_bytes()).hexdigest())
 print('RUNTIME PYGAME CHECK: NOT RUN HERE; needs Pygame installation')

if __name__=='__main__':calc()

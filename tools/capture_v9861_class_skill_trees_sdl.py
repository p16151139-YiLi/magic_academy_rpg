"""Capture *actual* GameScene.draw() skill-tree frames for each class.

Requires pygame-ce / working SDL and a Traditional Chinese font. Never edits
normal player_data.json: all profession/quest changes use temporary saves.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pygame
from systems import character_progression as progression
from systems.character_progression import CharacterProgression
from scenes.game_scene import GameScene
from ui.font_support import load_cjk_font
from systems.skill_tree import skill_categories

OUT=Path(os.environ.get('RPG_SKILL_SDL_OUTPUT',
    str(ROOT/'V9861_REAL_SDL_PROFESSION_TREES')))
OUT.mkdir(parents=True,exist_ok=True)
NAMES = {'melee_mage': 'MELEE', 'ranged_mage':'RANGED', 'balanced_mage':'BALANCED'}


def run():
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    try:
        frames=[]
        for class_id, English in NAMES.items():
            with tempfile.TemporaryDirectory(prefix='magic_v9861_class_') as tmp:
                target=Path(tmp)/'player_data.json'
                data=json.loads((ROOT/'data/player/player_data.json').read_text(encoding='utf8'))
                data['class_id']=class_id
                data['class_name']=progression.CLASS_NAMES[class_id]
                data['base_stats']=progression.defaults(class_id)
                data['skill_schema_version']=2
                data['skill_levels']={}
                data['skill_points']=25
                data['skill_quest_flags']={'beginner_complete':False,'breakthrough':{}}
                target.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
                progression.PLAYER=target
                # These unlocks are TEST ONLY, not fabricated completed storylines.
                char=CharacterProgression()
                assert char.complete_beginner_quest()
                assert char.complete_breakthrough_quest()
                def draw_text(value,font,color,x,y):
                    glyph=font.render(str(value),True,color)
                    screen.blit(glyph,glyph.get_rect(center=(int(x),int(y))))
                ctx=SimpleNamespace(screen=screen,selected_class_id=class_id,
                    font_small=load_cjk_font(20),font_medium=load_cjk_font(28),
                    font_large=load_cjk_font(42),draw_text=draw_text)
                scene=GameScene(ctx)
                for _ in range(900):
                    scene.update(1/60)
                    if scene._load_error:raise RuntimeError(scene._load_error)
                    if scene.map_loaded:break
                else:raise RuntimeError('Scene map did not finish loading')
                scene.player_menu.open(2)
                panel=scene.player_menu.skill_tree_panel
                categories=skill_categories(class_id)
                for index,category in enumerate(categories):
                    assert panel.select_category(index)
                    screen.fill((0,0,0))
                    scene.draw()  # The actual SDL Pygame game renderer.
                    if scene._draw_error:raise RuntimeError(scene._draw_error)
                    name=f'{English}_{index+1:02d}_{category["id"]}.png'
                    pygame.image.save(screen,str(OUT/name))
                    frames.append({'class_id':class_id,'category':category['title'],'file':name})
        result={'renderer':'GameScene.draw() / pygame SDL','frames':frames,
                'test_only_quest_unlocks':True,
                'original_player_save_modified':False}
        (OUT/'RESULT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        pygame.quit()

if __name__=='__main__':run()

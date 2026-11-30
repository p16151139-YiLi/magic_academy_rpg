"""Real 1280x720 Pygame GameScene.draw screenshots for V9.8.82 melee FX.

Not a Pillow composite. Requires pygame-ce + game dependencies; screenshots
cannot be called verified until this script has actually run successfully.
Skill dispatch here is visual-only to avoid altering the player's save.
"""
import os, json, sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pygame
from scenes.game_scene import GameScene
from ui.font_support import load_cjk_font

OUT=Path(os.environ.get('V9882_SDL_OUT',ROOT/'V9882_REAL_GAME_MELEE_FX_SDL'))
OUT.mkdir(parents=True,exist_ok=True)

SKILLS=('melee_empowered_slash','melee_mana_fortify',
        'melee_defense_conversion','melee_last_stand')
DIRECTIONS=('down','left','right','up')
TIMES=(0,.16,.42,.62,.76,.90)

def render():
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    results=[]
    try:
        def draw_text(value,font,color,x,y,*a,**kw):
            obj=font.render(str(value),True,color)
            screen.blit(obj,obj.get_rect(center=(round(x),round(y))))
        ctx=SimpleNamespace(screen=screen,selected_class_id='melee_mage',
            font_small=load_cjk_font(20),font_medium=load_cjk_font(28),
            font_large=load_cjk_font(42),draw_text=draw_text)
        scene=GameScene(ctx)
        for _ in range(900):
            scene.update(1/60)
            if scene._load_error:raise RuntimeError('Map loading failed: '+str(scene._load_error))
            if scene.map_loaded:break
        else:raise RuntimeError('Map loading timed out')
        player=scene.player
        if player.class_id!='melee_mage':
            raise AssertionError(('unexpected class',player.class_id))
        player.load_sprites()
        for skill in SKILLS:
            for direction in DIRECTIONS:
                for pct in TIMES:
                    player.controller.direction=direction
                    player.animator.cancel_action()
                    player.animator.set_animation('idle',direction)
                    if pct>0:
                        if not player.play_skill_animation(skill):
                            raise RuntimeError('Cannot play '+skill)
                        player.animator.action_remaining=max(.001,player.animator.action_total*(1-pct))
                    else:
                        player._active_skill_art=None
                    screen.fill((0,0,0))
                    scene.draw()  # actual game scene renderer
                    if scene._draw_error:
                        raise RuntimeError('Scene draw failed: '+str(scene._draw_error))
                    fn=f'{skill}_{direction}_{int(pct*100):03d}.png'
                    pygame.image.save(screen,str(OUT/fn))
                    results.append(fn)
        report={'version':'V9.8.82','render':'real Pygame GameScene.draw',
            'size':[1280,720],'frames_saved':len(results),'files':results,
            'human_visual_acceptance':False}
        (OUT/'RESULT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
        print(json.dumps({'output':str(OUT),'frames_saved':len(results)},ensure_ascii=False))
    finally:pygame.quit()
if __name__=='__main__':render()

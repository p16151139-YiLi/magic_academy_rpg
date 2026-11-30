"""Real Pygame GameScene.draw capture for V9.8.76. Requires pygame-ce.

Run in Colab after extracting Full_Project.zip; not a synthetic PIL mockup.
This capture renders 1280x720 actual frames of all four facings, 3 skills,
including prior to action, attack/cast, and release/return to idle.
No gameplay save, skill damage or player progression files are changed.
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

OUT=Path(os.environ.get('V9876_SDL_OUT',str(ROOT/'V9876_REAL_GAME_SKILL_SDL')))
OUT.mkdir(parents=True,exist_ok=True)

def render():
    pygame.init()
    screen=pygame.display.set_mode((1280,720))
    results=[]
    try:
        for cls,skill,form in (
            ('balanced_mage','balanced_slash','melee'),
            ('balanced_mage','balanced_arrow','ranged'),
            ('melee_mage','melee_empowered_slash',None)):
            def draw_text(value,font,color,x,y,*args,**kwargs):
                obj=font.render(str(value),True,color)
                screen.blit(obj,obj.get_rect(center=(round(x),round(y))))
            ctx=SimpleNamespace(
                screen=screen,selected_class_id=cls,
                font_small=load_cjk_font(20),font_medium=load_cjk_font(28),
                font_large=load_cjk_font(42),draw_text=draw_text)
            scene=GameScene(ctx)
            for tick in range(900):
                scene.update(1/60)
                if scene._load_error: raise RuntimeError('Map load failed: '+str(scene._load_error))
                if scene.map_loaded:break
            else:raise RuntimeError('Map did not finish loading')
            player=scene.player
            if player.class_id!=cls: raise AssertionError((player.class_id,cls))
            player.load_sprites()
            for direction in ('down','left','right','up'):
                for pct in (0,.17,.36,.58,.75,.90,1.0):
                    if form is not None:
                        player.form=form
                        player.combat_visual_active=True
                        player._balanced_combat_visual_remaining=8.0
                    player.controller.direction=direction
                    player.animator.cancel_action()
                    player.animator.set_animation('idle',direction)
                    if 0<pct<1:
                        if not player.play_skill_animation(skill):
                            raise RuntimeError('Cannot play skill '+skill)
                        player.animator.action_remaining=max(0.001,player.animator.action_total*(1.-pct))
                    else:
                        player._active_skill_art=None
                        player._balanced_active_skill=None
                    screen.fill((0,0,0))
                    scene.draw() # TRUE SDL/Pygame game frame, not PIL sprite composition
                    if scene._draw_error:
                        raise RuntimeError('Scene drawing failed: '+str(scene._draw_error))
                    tag=f'{cls}_{skill}_{direction}_{int(pct*100):03d}.png'
                    pygame.image.save(screen,str(OUT/tag))
                    results.append(tag)
        payload={'version':'V9.8.76','renderer':'real Pygame GameScene.draw',
            'size':[1280,720],'frames_saved':len(results),'files':results,
            'visual_art_approved':False,
            'note':'Human examination of actual capture still required'}
        (OUT/'RESULT.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),'utf-8')
        print(json.dumps({'frames_saved':len(results),'renderer':payload['renderer'],
                        'out':str(OUT),'visual_art_approved':False},ensure_ascii=False))
    finally:pygame.quit()
if __name__=='__main__':render()

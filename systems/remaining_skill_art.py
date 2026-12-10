"""V9.8.98 | generated and preserved skill-specific transparent animation atlases.

Skill effects use independent four-direction PNGs with 6 or 12 frames per direction.
The original PlayerEntity draws ONCE. No player body, game background, or
composite presentation panel is used as a skill sprite.

The existing balanced-arrow/balanced-slash action actor and burst beam keep
ownership of their confirmed weapon/projectile/beam appearance. This renderer
adds only small independent skill accents; no duplicate weapon or actor.
"""
from pathlib import Path
import json
import math
import pygame
from systems.ranged_cast_geometry import staff_jewel_world
from systems.skill_animation_timeline import (
    MELEE_TIMELINES, RANGED_TIMELINES, BALANCED_TIMELINES)

FACES = ('down', 'left', 'right', 'up')
BASE = Path(__file__).resolve().parents[1]
ROOT = BASE/'assets/effects/skills/v9898'
SPIRIT_ROOT = ROOT

# This manifest is the sole source of truth for refreshed active skill assets.
# The older v9890 and ranged_mage visual sheets are no longer runtime loaded.
_RUNTIME_MANIFEST = json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))
_NEW = {x['skill']: (Path(x['file']).name, *x['frame_size'], x['frames_per_direction'])
        for x in _RUNTIME_MANIFEST['sheets']}
_DRAW = {x['skill']: x['world_size'] for x in _RUNTIME_MANIFEST['sheets']}
# Event animations are loaded from the same explicit runtime manifest as active skills.
_SPIRIT = {x['skill']: (Path(x['file']).name, *x['frame_size'], x['frames_per_direction'])
           for x in _RUNTIME_MANIFEST['spirit_sheets']}
_SPIRIT_DRAW = {x['skill']: x['world_size'] for x in _RUNTIME_MANIFEST['spirit_sheets']}
# These balanced abilities have their own approved player actor or independent
# projectile/beam in BalancedSkillArtwork. Never overlay an old duplicate aura.
_ACTOR_OWNED = frozenset(('balanced_arrow','balanced_slash','balanced_burst'))
# Full-body barriers, shields, buffs and spirit pulses must sit BEHIND the original actor.
# Their transparent edges remain visible while the original eyes, hands, and weapon stay sharp.
_UNDERLAY = frozenset(('melee_mana_fortify','melee_defense_conversion',
    'melee_last_stand','ranged_mana_shield','ranged_mana_shield_sustain',
    'balanced_spirit_gain','balanced_spirit_decay','balanced_spirit_spend',
    'balanced_drive','balanced_haste','ranged_focus','ranged_arcane_power',
    'balanced_form_to_melee','balanced_form_to_ranged'))
# The actor uses a 96 px displayed sprite while the collision footprint is 24x18.
# Attack VFX sit just ahead of its hands. These are WORLD offsets, never baked into the actor.
_HAND_REACH = {'down':(0,20),'left':(-22,0),'right':(22,0),'up':(0,-22)}
_BALANCED_EVENT_EFFECTS = frozenset(_SPIRIT) | frozenset((
    'balanced_form_to_melee', 'balanced_form_to_ranged'))

class RemainingSkillArtwork:
    EFFECTS = {**_NEW, **_SPIRIT}
    DRAW_SIZE = {**_DRAW, **_SPIRIT_DRAW}
    SPIRIT_SIDS = frozenset(_SPIRIT)

    def __init__(self):
        self.frames={}
        self.projectiles=[]

    @staticmethod
    def cardinal(direction):
        if isinstance(direction,str):
            return direction if direction in FACES else 'down'
        if direction is None:return 'down'
        x,y=direction
        return ('right' if x>=0 else 'left') if abs(x)>=abs(y) else ('down' if y>=0 else 'up')

    def _load_action(self,sid):
        if sid in self.frames:return
        if sid not in self.EFFECTS:return
        if pygame.display.get_surface() is None:return
        filename,w,h,*extras=self.EFFECTS[sid]
        count=extras[0] if extras else 12
        root=SPIRIT_ROOT if sid in self.SPIRIT_SIDS else ROOT
        path=root/filename
        sheet=pygame.image.load(str(path)).convert_alpha()
        if sheet.get_size()!=(w*count,h*4):
            raise ValueError(f'Invalid effect-only sprite grid: {path}')
        self.frames[sid]=[
            sheet.subsurface(pygame.Rect(i*w,j*h,w,h)).copy()
            for j in range(4) for i in range(count)]

    def _load_projectile(self):
        if self.projectiles or pygame.display.get_surface() is None:return
        path=ROOT/'magic_bolt_projectile_12.png'
        src=pygame.image.load(str(path)).convert_alpha()
        if src.get_size()!=(80*12,80):raise ValueError(f'Invalid bolt strip {path}')
        self.projectiles=[src.subsurface(pygame.Rect(i*80,0,80,80)).copy()
                          for i in range(12)]

    @staticmethod
    def _frame_index(a,sid,count=12):
        if sid=='ranged_mana_shield_sustain':
            # Hold shield's 3 stable AI frames while gameplay buff is present.
            return (2,3,4,3)[int(max(0.,a.get('elapsed',0))*8)%4]
        timeline=MELEE_TIMELINES.get(sid) or RANGED_TIMELINES.get(sid) or BALANCED_TIMELINES.get(sid)
        duration=max(.001,float(a.get('duration',timeline.seconds if timeline else .60)))
        return min(count-1,int(max(0.,float(a.get('elapsed',0)))/duration*count))

    @staticmethod
    def _position(sid,center,size,camera):
        x=center[0]-camera.x
        if sid=='ranged_staff_cast':
            y=center[1]-camera.y
        elif sid=='ranged_meteor':
            # Local target rune = (48,68) in 96px art, match precise AoE center.
            y=center[1]-camera.y - size*(20./96.)
        elif sid=='melee_empowered_slash':
            y=center[1]-camera.y
        elif sid=='balanced_drive':
            y=center[1]-camera.y-16
        elif sid=='balanced_haste':
            y=center[1]-camera.y-6
        else:
            # Original 96px character image middle = 32px above small hitbox.
            y=center[1]-camera.y-32
        return round(x),round(y)

    def draw_actions(self,screen,camera,actions,player_position=None,layer='front',actor_visual=None):
        for action in actions:
            sid=action.get('sid','')
            if sid in _ACTOR_OWNED:
                continue
            if (sid in _UNDERLAY)!=(layer=='under'):
                continue
            if sid=='ranged_meteor_impact':
                # Legacy event may still be emitted for old tests/game rules,
                # but the refreshed meteor animation already has its own
                # impact on exactly the gameplay keyframe. Never overlay twice.
                continue
            self._load_action(sid)
            frames=self.frames.get(sid)
            if frames is None:continue
            center=(player_position if action.get('anchor')=='player' and
                     player_position is not None else action.get('pos'))
            if center is None:continue
            face=self.cardinal(action.get('direction'))
            # Primary cast/attack: the original character pose and the effect have
            # exactly the same direction and percentage clock, including haste.
            is_actor_action = bool(actor_visual and actor_visual.get('is_casting') and
                                   actor_visual.get('skill')==sid and
                                   action.get('anchor')=='player')
            if is_actor_action:
                face=self.cardinal(actor_visual['face'])
            elif (actor_visual and action.get('anchor')=='player' and
                  actor_visual.get('class_id')=='balanced_mage' and
                  sid in _BALANCED_EVENT_EFFECTS):
                # Spirit/haste/lifesteal/drive and form-change VFX must face
                # the ACTUAL on-screen balanced mage, not the last attack
                # vector cached by CombatSkills.  Keep their event timestamps
                # and positioning intact, and do not spawn another actor.
                face=self.cardinal(actor_visual['face'])
            elif sid in ('ranged_mana_shield_sustain', 'mana_recovery_pulse',
                         'ranged_focus', 'ranged_arcane_power') and actor_visual:
                # A sustained protection field follows the CURRENT actor
                # direction even after the cast animation finishes.
                face=self.cardinal(actor_visual['face'])
            if sid=='ranged_staff_cast':
                center=staff_jewel_world(center,face)
            count=self.EFFECTS[sid][3] if len(self.EFFECTS[sid])>3 else 12
            frame=(min(count-1,int(actor_visual['progress']*count))
                   if is_actor_action else self._frame_index(action,sid,count))
            source=frames[FACES.index(face)*count+frame]
            size=72 if sid=='balanced_haste' else self.DRAW_SIZE[sid]
            img=(pygame.transform.scale(source,(size,size))
                 if source.get_width()!=size else source)
            if sid=='melee_empowered_slash' and not isinstance(action.get('direction'),str):
                # Only the transparent effect is aimed, never the actor sprite.
                dx,dy=action.get('direction',(0,1))
                aim=math.degrees(math.atan2(dy,dx))
                basis={'right':0.,'down':90.,'left':180.,'up':-90.}[face]
                delta=(aim-basis+180.)%360.-180.
                if abs(delta)>1e-4:img=pygame.transform.rotate(img,-delta)
            x,y=self._position(sid,center,size,camera)
            if sid=='melee_empowered_slash':
                dx,dy=_HAND_REACH[face]
                x+=dx;y+=dy
            screen.blit(img,img.get_rect(center=(x,y)))

    def draw_buffs(self,screen,camera,buffs,player_position,player_direction='down',actions=()):
        """Subtle sustained melee aura, exactly one effect layer at any time."""
        if player_position is None:return
        if any(a.get('sid') in MELEE_TIMELINES for a in actions):return
        sid=next((s for s in ('melee_last_stand','melee_defense_conversion',
                              'melee_mana_fortify')
                  if s in buffs and buffs[s].get('remaining',0)>0),None)
        if sid is None:return
        self._load_action(sid)
        frames=self.frames.get(sid)
        if frames is None:return
        # Count may vary by AI-authored sheet (e.g. native 6 frames),
        # never assume a 12-frame grid in the sustained aura path.
        count = self.EFFECTS[sid][3] if len(self.EFFECTS[sid]) > 3 else 12
        # Keep a visible, stable body aura instead of looping the fading frame.
        # AI-authored six-keyframe buff sequences peak near frames 2-4.
        if count == 6:
            frame = (2, 3, 4, 3)[(pygame.time.get_ticks() // 160) % 4]
        else:
            stable_start = max(0, count // 2)
            stable_end = min(count-1, stable_start + max(2, count // 4))
            frame = stable_start + ((pygame.time.get_ticks() // 160) % (stable_end-stable_start+1))
        source=frames[FACES.index(self.cardinal(player_direction))*count+frame]
        side=min(142,self.DRAW_SIZE[sid])
        img=pygame.transform.scale(source,(side,side))
        img.set_alpha(96)
        screen.blit(img,img.get_rect(center=(round(player_position[0]-camera.x),
                         round(player_position[1]-camera.y-32))))

    def draw_magic_bolt(self,screen,camera,fx):
        self._load_projectile()
        if not self.projectiles:return False
        sprite=self.projectiles[int(max(0.,fx.get('elapsed',0))*20)%12]
        sprite=pygame.transform.scale(sprite,(38,38))
        dx,dy=fx.get('direction',(1,0))
        rotated=pygame.transform.rotate(sprite,-math.degrees(math.atan2(dy,dx)))
        x,y=fx['position']
        screen.blit(rotated,rotated.get_rect(center=(round(x-camera.x),round(y-camera.y))))
        return True

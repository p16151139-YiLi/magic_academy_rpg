import pygame

from systems.player_animator import PlayerAnimator
from systems.player_controller import PlayerController
from systems.player_sprite_loader import PlayerSpriteLoader
from systems.skill_animation_timeline import MELEE_TIMELINES, RANGED_TIMELINES
from systems.balanced_skill_art import BalancedSkillArtwork


class PlayerEntity:
    def __init__(self, x=640, y=360, class_id="balanced_mage"):
        self.controller = PlayerController(x, y)
        self.animator = PlayerAnimator(class_id)
        self.class_id = class_id
        # Balanced character keeps one identity while visibly changing forms.
        self.form = 'ranged'
        self.sprite_load_result = {"loaded": [], "missing": []}
        self._display_frame_cache = {}
        self._active_skill_art = None
        self._active_skill_name = None  # All professions: original actor + independent FX share one action clock.
        # V9.8.90: never swap original melee actor for legacy composite skill sprite.
        self._balanced_art = BalancedSkillArtwork() if class_id == 'balanced_mage' else None
        self._balanced_transform_remaining=0.0
        self._balanced_transform_switch=.23
        self._balanced_weapon_elapsed=0.0
        self._balanced_arrow_remaining=0.0
        self._balanced_slash_remaining=0.0
        self._balanced_slash_total=0.70
        self.combat_visual_active=False
        self._balanced_combat_visual_remaining=0.0
        self._balanced_previous_form='ranged'
        self._balanced_active_skill=None

        if pygame.display.get_surface() is not None:
            self.load_sprites()

    @property
    def rect(self):
        return self.controller.rect

    def load_sprites(self):
        self._display_frame_cache.clear()
        self.sprite_load_result = PlayerSpriteLoader().load_into(self.animator)
        if self._balanced_art is not None:
            self._balanced_art.load()
        return self.sprite_load_result

    def play_skill_animation(self, skill_id, aim=None, form=None, duration_override=None, speed_multiplier=1.0):
        """Choose attack vs. cast by skill and form; never change skill damage."""
        melee_attacks = {'melee_empowered_slash', 'balanced_slash', 'guardian_slash'}
        state = 'attack' if skill_id in melee_attacks else 'cast'
        if skill_id == 'balanced_form':
            # Form transformation is a brief casting pose, not a new class.
            duration = 0.24
        elif state == 'attack':
            duration = 0.52 if self.class_id == 'melee_mage' else 0.5
        else:
            duration = 0.52 if self.class_id == 'ranged_mage' else 0.46
        timeline = MELEE_TIMELINES.get(skill_id) if self.class_id == 'melee_mage' else None
        if timeline is None and self.class_id=='ranged_mage':
            timeline=RANGED_TIMELINES.get(skill_id)
        if self.class_id=='balanced_mage':
            from systems.skill_animation_timeline import BALANCED_TIMELINES
            timeline=BALANCED_TIMELINES.get(skill_id)
        if timeline is not None:
            duration = timeline.seconds
        if self.class_id=='balanced_mage' and skill_id.startswith('balanced_'):
            self.combat_visual_active=True
            self._balanced_combat_visual_remaining=4.0
        if skill_id=='balanced_form':
            self._balanced_previous_form=('melee' if self.form=='ranged' else 'ranged')
            duration=.42
            self._balanced_transform_remaining=duration / speed_multiplier
            self._balanced_transform_switch=.23 / speed_multiplier
            self._balanced_weapon_elapsed=0.0
        if skill_id=='balanced_arrow':
            # Hold the old idle weapon off while the animated bow is drawing.
            # The release frame matches the 0.300s gameplay spawn cue.
            self._balanced_arrow_remaining=.40 / speed_multiplier
        duration = (duration / speed_multiplier if duration_override is None
                    else float(duration_override))
        if skill_id=='balanced_slash':
            # Animate the energy blade with the hand rather than drawing a
            # stationary idle sword on top of the swinging actor.
            self._balanced_slash_remaining=duration
            self._balanced_slash_total=duration
        direction = self.controller.direction
        if aim is not None:
            dx = float(aim[0]) - self.rect.centerx
            dy = float(aim[1]) - self.rect.centery
            if abs(dx)+abs(dy)>2.:
                direction=('right' if dx>0 else 'left') if abs(dx)>abs(dy) else ('down' if dy>0 else 'up')
                self.controller.direction=direction
        played=self.animator.play_once(state,direction=direction,duration=duration)
        if played:
            self._active_skill_name=skill_id
        if self.class_id=='balanced_mage' and played:
            self._balanced_active_skill=skill_id
        self._active_skill_art=None  # All melee VFX draw independently over original actor
        return played

    def actor_visual_state(self):
        """Single authoritative action pose for skill overlays, no duplicate actor."""
        active = self.animator.action_remaining > 0
        if not active:
            self._active_skill_name = None
        progress = (1.0-self.animator.action_remaining/max(.001,self.animator.action_total)
                    if active else 0.)
        return {'skill': self._active_skill_name if active else None,
                'face': self.animator.direction if active else self.controller.direction,
                'progress': max(0.,min(.99999,progress)),
                'is_casting': active,
                'class_id': self.class_id}

    def play_hurt_animation(self):
        """A hurt pose has priority even during a balanced skill."""
        played=self.animator.play_once('hurt',direction=self.controller.direction)
        if played:
            self._active_skill_name=None
        if played and self._balanced_art is not None:
            self._balanced_active_skill=None
        return played

    def update(self, dt, obstacles=None, keys=None, bounds=None):
        self.controller.update(dt, obstacles, keys, bounds=bounds)
        self.animator.set_animation(
            self.controller.state,
            self.controller.direction
        )
        # AGI affects walking playback cadence, not attack/casting times.
        speed_ratio=max(0.6,min(1.6,self.controller.speed/260.0))
        base_walk=self.animator.PROFESSION_TIMINGS.get(
            self.class_id,self.animator.PROFESSION_TIMINGS['balanced_mage'])['walk']
        self.animator.frame_duration['walk']=base_walk/speed_ratio
        self.animator.update(dt)
        self._balanced_transform_remaining=max(0.,self._balanced_transform_remaining-dt)
        self._balanced_arrow_remaining=max(0.,self._balanced_arrow_remaining-dt)
        self._balanced_slash_remaining=max(0.,self._balanced_slash_remaining-dt)
        self._balanced_weapon_elapsed+=max(0.,float(dt))
        self._balanced_combat_visual_remaining=max(0.,self._balanced_combat_visual_remaining-dt)

    def draw(self, surface, camera_offset=(0, 0)):
        ox, oy = camera_offset
        destination = self.rect.move(-ox, -oy)
        # V9.8.90: no old combined full-body melee sprites. The original
        # animator remains the only player renderer; skill FX are drawn from
        # CombatSkillRenderer using that exact same player position.
        # V9.8.71: while in combat render the no-book, weapon-in-hand actor
        # REPLACING the normal avatar; the stand-alone idle weapon is skipped.
        if (self._balanced_art is not None and
                (self.combat_visual_active or self._balanced_combat_visual_remaining>0)):
            combat_form=self.form
            # The old weapon persists only during the first part of dispersion.
            if self._balanced_transform_remaining > self._balanced_transform_switch:
                combat_form=self._balanced_previous_form
            # V9.8.72: a skill must use its own moving actor sequence, walking
            # must move the character's boots/cape, idle only when truly still.
            in_action=self.animator.action_remaining>0
            if not in_action:self._balanced_active_skill=None
            action_progress=(1.0-self.animator.action_remaining/max(.001,self.animator.action_total)) if in_action else 0.0
            active_skill=self._balanced_active_skill if in_action else None
            # The approved 4-direction no-book combat sprites already carry
            # both the blade and the bow action.  During a form change or any
            # balanced cast, always keep that same model on screen.  Outside
            # combat the original book-holding idle sprite is unchanged;
            # importantly the ranged bow is NOT made permanent in idle.
            allow_combat_actor = (
                combat_form == 'melee'
                or active_skill in ('balanced_arrow','balanced_burst')
                or self._balanced_transform_remaining > 0
                or (in_action and bool(active_skill) and active_skill.startswith('balanced_'))
            )
            if allow_combat_actor and self._balanced_art.draw_combat_actor(
                    surface,destination,combat_form,
                    self.animator.direction,
                    self._balanced_weapon_elapsed,
                    state=('walk' if self.controller.state=='walk' and not in_action else 'idle'),
                    action_skill=active_skill,
                    action_progress=action_progress,
                    walk_frame=self.animator.frame_index,
                    action_state=(self.animator.state if in_action else 'idle')):
                return
        frame = self.animator.get_frame()

        if frame is None:
            pygame.draw.rect(
                surface, (100, 165, 235), destination,
                border_radius=5
            )
            return

        # 圖像與腳部碰撞盒分離；縮放不改變碰撞判定。
        if id(frame) not in self._display_frame_cache:
            self._display_frame_cache[id(frame)] = pygame.transform.scale(frame, (96, 96))
        frame = self._display_frame_cache[id(frame)]
        image_rect = frame.get_rect(midbottom=(destination.centerx, destination.bottom + 7))
        surface.blit(frame, image_rect)
        if (self._balanced_art is not None and self._balanced_slash_remaining>0):
            t=1-self._balanced_slash_remaining/max(.001,self._balanced_slash_total)
            self._balanced_art.draw_swing_weapon(surface,image_rect,self.animator.direction,t)
        elif (self._balanced_art is not None and self.form=='melee'
                and self._balanced_transform_remaining<=0
                and self._balanced_arrow_remaining<=0):
            # V9.8.81: blade form keeps the blue magic blade visible.
            # Bow form should not show a permanent bow during idle/walk; the
            # bow only appears inside the approved balanced_arrow action.
            self._balanced_art.draw_weapon(surface,image_rect,self.form,
                                           self.animator.direction,self._balanced_weapon_elapsed)


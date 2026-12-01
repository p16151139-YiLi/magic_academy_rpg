"""V9.8.64 frame-accurate gameplay cues for approved melee V3 art.

Frame indices are 0-based.  The first instant of a frame is the moment its
hit/buff event is eligible; real-time updates fire at the first tick crossing
that boundary (no extra timer, no duplicate hit).  Art and gameplay share this
file, so changing a cue cannot silently desynchronize them.

Character attack/cast frames come from the original profession actor sheets.
V9.8.94 effect-only sheets are separate RGBA assets, so actor and VFX can be
aligned to one gameplay timeline without replacing the actor or doubling it.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SkillTimeline:
    skill_id: str
    filename: str
    frames: int
    seconds: float
    event_frame: int
    trigger: str  # damage | buff

    @property
    def event_time(self):
        return self.seconds * self.event_frame / self.frames

    def frame_at(self, elapsed):
        elapsed = max(0.0, float(elapsed))
        return min(self.frames - 1, int(elapsed / self.seconds * self.frames + 1e-9))


MELEE_TIMELINES = {
    'melee_mana_fortify': SkillTimeline(
        'melee_mana_fortify', 'melee_mana_fortify_4dir_12.png', 12, .60, 5, 'buff'),
    'melee_empowered_slash': SkillTimeline(
        'melee_empowered_slash', 'melee_empowered_slash_4dir_12.png', 12, .70, 7, 'damage'),
    'melee_defense_conversion': SkillTimeline(
        'melee_defense_conversion', 'melee_defense_conversion_4dir_12.png', 12, 1.32, 7, 'buff'),
    'melee_last_stand': SkillTimeline(
        'melee_last_stand', 'melee_last_stand_4dir_12.png', 12, 1.68, 7, 'buff'),
}


# V9.8.65: Separate effect-only ranged animations; unlike the combined melee
# V3 art, the original in-game ranged_mage model remains the actor.
# Meteor: 0.975s/12 * 8 = 0.650s (matches original spell action_time).
# Shield: protection begins on the visually complete shell at 0.260s.
RANGED_TIMELINES = {
    'ranged_meteor': SkillTimeline(
        'ranged_meteor', 'ranged_meteor_shower_4dir_12.png', 12, .975, 8, 'damage'),
    'ranged_mana_shield': SkillTimeline(
        'ranged_mana_shield', 'ranged_mana_shield_4dir_12.png', 12, .780, 4, 'buff'),
}


# V9.8.67: distinguish artist-visible release from action recovery time.
# Arrow: 0.40 * (9/12) = 0.30s bowstring release.
# Burst: 0.525 * (8/12) = 0.35s beam fires after charge.
# Slash: 0.70 * (7/12) = 0.408s blade actually crosses target.
BALANCED_TIMELINES = {
    'balanced_arrow': SkillTimeline('balanced_arrow','arrow_cast.png',12,.40,9,'projectile'),
    'balanced_burst': SkillTimeline('balanced_burst','burst_cast_actor_4dir_12.png',12,.525,8,'pierce'),
    'balanced_slash': SkillTimeline('balanced_slash','slash_cast.png',12,.70,7,'damage'),
}

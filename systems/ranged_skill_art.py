"""Compatibility facade for retired V9.8.65 ranged-only render overlays.

The original ranged_mage character is still rendered by PlayerEntity.
All current ranged spell and staff effects are now sourced from the transparent
V9.8.94 4-facing runtime atlases by RemainingSkillArtwork. This facade draws
nothing, preventing stale shield/meteor effects from stacking over new art.
"""

class RangedSkillArtwork:
    def draw(self, screen, camera, actions, player_position=None):
        return

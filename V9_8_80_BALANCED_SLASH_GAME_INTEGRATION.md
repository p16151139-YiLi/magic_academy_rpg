# V9.8.80 Balanced Slash Game Integration

- Integrated the cleaned balanced mage slash animation into `assets/characters/sprites/balanced_mage/combat_action_melee.png`.
- Preserved the existing 12-column x 4-row runtime layout (160x112 per cell, 1920x448 total).
- The approved slash crescent is now baked into the actor action sheet, so `balanced_slash` overlay rendering is skipped in `systems/balanced_skill_art.py` to avoid duplicate effects.
- Gameplay timing / hit events are unchanged.

Modified files:
- `assets/characters/sprites/balanced_mage/combat_action_melee.png`
- `systems/balanced_skill_art.py`

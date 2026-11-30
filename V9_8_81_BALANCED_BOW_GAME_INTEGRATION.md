# V9.8.81 Balanced Bow Game Integration

This update integrates the approved balanced mage bow-form action into the game runtime behavior.

## What changed
- Kept the approved `combat_action_ranged.png` as the bow-form skill actor animation used during `balanced_arrow`.
- Disabled duplicate `balanced_arrow` overlay rendering in `systems/balanced_skill_art.py` because the magical bow draw is already baked into the actor action sheet.
- Updated `systems/player_entity.py` so the balanced mage only swaps to the ranged bow combat actor while the `balanced_arrow` skill is actively playing.
- Updated `systems/player_entity.py` so bow form no longer shows a permanent bow during idle / walk.
- Blade form still keeps the blue magic blade visible during idle / walk as before.

## Unchanged
- Gameplay damage, hit timing, projectile release timing, and skill rules are unchanged.
- Melee slash integration from V9.8.80 remains intact.

## Modified files
- `systems/balanced_skill_art.py`
- `systems/player_entity.py`

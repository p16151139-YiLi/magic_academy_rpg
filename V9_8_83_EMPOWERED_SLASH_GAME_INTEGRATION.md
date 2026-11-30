# V9.8.83 Empowered Slash Game Integration

Integrated the approved melee mage empowered slash animation into the game project.

## What changed
- Replaced the melee mage empowered slash runtime VFX sheet with the approved four-direction animation derived from `Melee_Mage_Empowered_Slash_Transparent_4x8_Atlas.png`.
- Preserved the existing runtime layout expected by the game: 12 columns × 4 rows, 160×160 per cell, 1920×640 total.
- Kept gameplay timing, damage, hit timing, skill rules, and other melee mage skills unchanged.

## Modified files
- `assets/effects/skills/melee_mage/melee_empowered_slash_v9882_fx.png`
- `assets/effects/skills/melee_mage/melee_empowered_slash_v9883_fx.png`

## Notes
- This update integrates the approved empowered slash only. Other melee mage skills remain at the previous integrated version.
- The 8 approved animation frames were expanded into the game's 12-frame timeline by repeating selected anticipation / impact / recovery poses while keeping the original timing logic unchanged.

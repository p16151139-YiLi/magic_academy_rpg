# V9.8.79 — Damage-control checkpoint (NOT finished animation)

## Status: original character appearance restored; newly animated skill art NOT complete

V9.8.78 contained incorrect head/body compositing with a dark rectangular artifact. The nine entire runtime PNG sprite atlases listed in `V9_8_79_RECOVERY_MANIFEST.json` were restored, byte-for-byte, from V9.8.75. **No old image was cropped, no head or part was transferred, and no sprite frames were stitched together.**

The attempted newly generated sprite-sheet during this repair attempt was rejected because it failed original-face similarity and clean-alpha checks. It has NOT been copied into the project. Existing V9.8.75 poses have their earlier visual limitations; this recovery does not magically solve the full motion-design task.

Melee mage's independent four-facing slash VFX remains from V9.8.78; melee's full original attack sheet is restored from V9.8.75. Skill hitboxes, projectile directions, release/hit frames, damage, and timings were not changed.

## Required before calling the animation complete
- Reauthor complete independent transparent character frames based on the original complete character model; exact facial features, outfit, size and feet alignment.
- Balanced mage: down/up genuine left-to-right visual slashes and horizontal bow draw, down/up projectile direction unchanged.
- Melee mage: original full model preserved, four-direction effects stylistically consistent, character not swapped for an oversized effects sheet.
- Sprite body/weapon/depth ordering correct, especially behind-back occlusion.
- Confirm real GameScene.draw() 1280x720 outputs and gameplay timing; no Pillow mockups or isolated GIF may replace that check.
- All unrelated regression failures remain unresolved until separately verified; do not interpret this asset gate as a full game test pass.

## Validation available
`python tools/qa_v9879_asset_gate.py` — byte-exact whole-image rollback, dimensions, RGBA/alpha and presence of gameplay timelines. This reports only baseline integrity, **not** whether slash/bow animations are visually natural.

## Actual check results on this checkpoint
- New whole-image recovery integrity gate: 12 PASS, 0 FAIL (only a rollback check).
- Targeted pre-existing face tests: **6 PASS, 2 FAIL**. Both failures demand the V9.8.78 head-pixel transfer result, which is exactly the compositing workflow the user has prohibited. They remain visibly failing, not deleted or marked passed.
- Python syntax compilation: passed.
- Actual Pygame GameScene 1280×720 capture: **NOT RUN**, pygame-ce unavailable in this runtime.
- Re-generated art was rejected; therefore true new sword/bow animation acceptance is **NOT COMPLETE**.

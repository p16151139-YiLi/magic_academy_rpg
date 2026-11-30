# V9.8.96 staged only — not a release

The stage uses actual AI-generated transparent sheets for melee empowered slash, melee mana fortify and defense conversion; it retains existing approved balanced actor animations, and it blocks publication while any other sheet is still legacy or actual SDL GameScene QA has not run. The 4x6 AI sheets are imported into the real engine renderer with independent duration-aware frame counts.

All 11 active skills and Battle Will events remain in scope. The developer must not call this a final version or present AI-made game-like posters as runtime screenshots. `python tools/final_release_gate.py` is fail-closed. `python tools/capture_v9896_full_skill_gamescene.py` requires real Pygame/SDL and genuinely calls GameScene.draw().

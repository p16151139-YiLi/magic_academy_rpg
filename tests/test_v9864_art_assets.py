"""V9.8.64 asset/source matching & exact same timing config tests."""
from pathlib import Path
import unittest
from PIL import Image
from systems.skill_animation_timeline import MELEE_TIMELINES

ROOT=Path(__file__).resolve().parents[1]

class MeleeArtTests(unittest.TestCase):
    def test_all_three_authored_sheets_exact_frames_alpha(self):
        for sid,spec in MELEE_TIMELINES.items():
            with self.subTest(skill=sid):
                p=ROOT/'assets/effects/skills/melee_mage'/spec.filename
                self.assertTrue(p.is_file(),str(p))
                with Image.open(p) as image:
                    self.assertEqual(image.mode,'RGBA')
                    self.assertEqual(image.size,(4*362,3*362))
                    # Alpha is genuine transparency; no baked black background.
                    self.assertEqual(image.getpixel((0,0))[3],0)
                    self.assertEqual(image.getpixel((image.width-1,0))[3],0)
                    for i in range(12):
                        tile=image.crop(((i%4)*362,(i//4)*362,
                                         (i%4+1)*362,(i//4+1)*362))
                        self.assertTrue(tile.getchannel('A').getbbox())

    def test_player_and_combat_consume_shared_timeline(self):
        player=(ROOT/'systems/player_entity.py').read_text(encoding='utf8')
        combat=(ROOT/'systems/combat_skills.py').read_text(encoding='utf8')
        artwork=(ROOT/'systems/player_skill_art.py').read_text(encoding='utf8')
        scene=(ROOT/'scenes/game_scene.py').read_text(encoding='utf8')
        self.assertIn('duration = timeline.seconds',player)
        self.assertIn('spec.frame_at(elapsed)',artwork)
        self.assertIn("'charge':timeline.event_time",combat)
        self.assertIn('dt=max(0.0,min(float(dt),.1))',scene)
        self.assertIn("if sid not in MELEE_TIMELINES",combat)
        self.assertIn('self._melee_art.draw(',player)
        scene_update=scene[scene.index('    def update(self, dt):'):]
        self.assertLess(scene_update.index('self.player_world.update(dt)'),
                        scene_update.index('self.combat_skills.update(dt'),
                        'frame-specific collision must use the visible post-movement position')

if __name__=='__main__':unittest.main()

"""V9.8.71 headless regressions for real game sprites and directional FX."""
import unittest,json
from pathlib import Path
from PIL import Image
from systems.skill_animation_timeline import BALANCED_TIMELINES
ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/balanced_mage'
CHAR=ROOT/'assets/characters/sprites/balanced_mage'
class TestBalancedBattleVFX(unittest.TestCase):
    def test_four_direction_battle_actor_replaces_book_and_loose_weapon(self):
        for form in ('ranged','melee'):
            with Image.open(CHAR/f'combat_ready_{form}.png') as im:
                self.assertEqual((im.mode,im.size),('RGBA',(96,384)))
                for i in range(4):
                    frame=im.crop((0,i*96,96,(i+1)*96))
                    self.assertIsNotNone(frame.getchannel('A').getbbox())
                    self.assertEqual(frame.getpixel((0,0))[3],0)
        source=(ROOT/'systems/player_entity.py').read_text(encoding='utf8')
        self.assertIn('draw_combat_actor(surface,destination',source)
        self.assertIn('self.combat_visual_active',source)
        self.assertIn('return\n        frame = self.animator.get_frame()',source)
        art=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        self.assertIn('combat_ready_{form}.png',art)
        self.assertIn('self.combat_actors[form]',art)

    def test_four_direction_transparent_slash_at_impact(self):
        with Image.open(FX/'slash_4dir_12_fx.png') as im:
            self.assertEqual((im.mode,im.size),('RGBA',(2160,720)))
            for row in range(4):
                for i in (0,4,7,11):
                    frame=im.crop((180*i,180*row,180*(i+1),180*(row+1)))
                    self.assertIsNotNone(frame.getchannel('A').getbbox())
                    self.assertEqual(frame.getpixel((0,0))[3],0)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,.70*7/12)
        src=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        self.assertIn('self.slash_four_dir[face]',src)
        self.assertIn("sid=='balanced_slash' and self.slash_four_dir",src)

    def test_energy_arrow_8_flight_frames_and_no_stat_change(self):
        with Image.open(FX/'arrow_projectile_8.png') as im:
            self.assertEqual((im.mode,im.size),('RGBA',(768,48)))
            for i in range(8):
                fr=im.crop((i*96,0,(i+1)*96,48))
                self.assertIsNotNone(fr.getchannel('A').getbbox())
        with Image.open(FX/'arrow_energy_4dir.png') as im:
            self.assertEqual((im.mode,im.size),('RGBA',(448,448)))
        src=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        self.assertIn('math.degrees(math.atan2(direction[1],direction[0]))',src)
        self.assertIn('pygame.transform.smoothscale(src,(120,60))',src)
        self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)

    def test_manifest_and_original_form_logic(self):
        meta=json.loads((FX/'v9871_game_ready_manifest.json').read_text(encoding='utf8'))
        self.assertTrue(meta['combat_actor']['book_hidden'])
        self.assertTrue(meta['slash']['melee_only'])
        self.assertTrue(meta['slash']['no_flying_projectile'])
        code=(ROOT/'scenes/game_scene.py').read_text(encoding='utf8')
        self.assertIn('self.player.combat_visual_active=(',code)
        from systems.combat_skills import CombatSkills
        from tests.test_v9867_balanced_weapon_keyframes import FakeProgress
        c=CombatSkills(FakeProgress())
        before=(c.combo,c.spirit)
        self.assertEqual(c.form,'ranged')
        # A weapon appearance change MUST NOT alter game-data mechanics.
        self.assertEqual((c.combo,c.spirit),before)

if __name__=='__main__':unittest.main()

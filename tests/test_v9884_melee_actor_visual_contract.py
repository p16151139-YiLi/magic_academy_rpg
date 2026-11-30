"""V9.8.84 static asset and combat-cue gate (not an SDL runtime test)."""
from pathlib import Path
import unittest
from PIL import Image
from systems.skill_animation_timeline import MELEE_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
ROOTFX=ROOT/'assets/effects/skills/melee_mage'

class MeleeActorVisualV9884(unittest.TestCase):
    def test_new_two_actor_animation_sheets_are_rgba_4_by_12(self):
        for skill in ('melee_defense_conversion','melee_last_stand'):
            p=ROOTFX/f'{skill}_v9884_actor.png'
            with self.subTest(skill=skill),Image.open(p) as sheet:
                self.assertEqual(sheet.mode,'RGBA')
                self.assertEqual(sheet.size,(1920,640))
                self.assertEqual(sheet.getchannel('A').getextrema(),(0,255))
                for r in range(4):
                    for c in range(12):
                        frame=sheet.crop((c*160,r*160,(c+1)*160,(r+1)*160))
                        self.assertIsNotNone(frame.getchannel('A').getbbox(),(skill,r,c))
                        self.assertEqual(frame.getpixel((0,0))[3],0,(skill,r,c))
                        self.assertEqual(frame.getpixel((159,159))[3],0,(skill,r,c))

    def test_actor_art_is_drawn_once_without_original_overdraw(self):
        art=(ROOT/'systems/player_skill_art.py').read_text('utf-8')
        ent=(ROOT/'systems/player_entity.py').read_text('utf-8')
        for key in ('melee_empowered_slash','melee_defense_conversion','melee_last_stand'):
            self.assertIn(key,art)
        self.assertIn('COMBINED_ACTOR_SKILLS',art)
        self.assertIn('def draw_actor(',art)
        self.assertIn('if skill_id in self.COMBINED_ACTOR_SKILLS:',art)
        self.assertIn('if self._melee_art.draw_actor(',ent)
        self.assertIn('                    return\n',ent)

    def test_gameplay_cues_unchanged(self):
        expected={'melee_empowered_slash':(.70,7),
                  'melee_defense_conversion':(1.32,7),
                  'melee_last_stand':(1.68,7)}
        for skill,(seconds,event) in expected.items():
            spec=MELEE_TIMELINES[skill]
            self.assertEqual((spec.frames,spec.seconds,spec.event_frame),(12,seconds,event))

if __name__=='__main__':unittest.main()

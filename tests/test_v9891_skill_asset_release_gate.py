"""Strict PNG + skill-trigger + source-identity gate; no claim of SDL runtime QA."""
import json,hashlib,math
from pathlib import Path
import unittest
from PIL import Image
from systems.skill_animation_timeline import MELEE_TIMELINES,BALANCED_TIMELINES,RANGED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
FINGERPRINTS=json.loads((ROOT/'data/v9891_approved_source_fingerprints.json').read_text(encoding='utf8'))
FACES=('down','left','right','up')

class V9891ReleaseChecks(unittest.TestCase):
    def test_registered_19_skills_have_correct_active_passive_partition(self):
        skills=json.loads((ROOT/'data/skills/skill_tree.json').read_text())['skills']
        self.assertEqual(len(skills),19)
        self.assertEqual(sum(s['kind']=='passive' for s in skills),8)
        self.assertEqual(sum(s['kind']!='passive' for s in skills),11)
        self.assertEqual(len(set(s['id'] for s in skills)),19)

    def test_original_approved_game_actor_sources_are_identical(self):
        for path,expected in FINGERPRINTS.items():
            with self.subTest(path=path):
                self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),expected)

    def test_legacy_composite_art_cannot_be_accidentally_loaded(self):
        self.assertFalse((ROOT/'assets/effects/skills/melee_mage').exists())
        self.assertFalse((ROOT/'systems/player_skill_art.py').exists())
        old=['arrow_cast.png','slash_cast.png','arrow_draw_12_fx.png',
             'slash_4dir_12_fx.png','slash_swing_12_fx.png',
             'form_bow_to_blade_fx.png','form_blade_to_bow_fx.png',
             'burst_beam.png','burst_cast.png','burst_charge_4dir_12.png']
        for f in old:
            self.assertFalse((ROOT/'assets/effects/skills/balanced_mage'/f).exists(),f)
        for file in (ROOT/'systems').glob('*.py'):
            data=file.read_text()
            self.assertNotIn('from systems.player_skill_art import',data)
            self.assertNotIn('self._melee_art.draw_actor(',data)

    def test_all_10_current_rgba_vfx_are_exact_grids_and_nonempty(self):
        assetroot=ROOT/'assets/effects/skills/v9890'
        manifest=json.loads((assetroot/'v9890_asset_manifest.json').read_text())
        self.assertEqual(len(manifest),10)
        for filename,info in manifest.items():
            with self.subTest(file=filename),Image.open(assetroot/filename) as im:
                cols,rows=info['grid'];w,h=info['cell']
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,(cols*w,rows*h))
                self.assertEqual(im.getchannel('A').getextrema()[0],0)
                self.assertGreater(im.getchannel('A').getbbox()[2],0)
                if rows==4:
                    self.assertEqual(info['directions'],list(FACES))
                    for row in range(4):
                        b=im.crop((0,row*h,12*w,(row+1)*h)).getchannel('A').getbbox()
                        self.assertIsNotNone(b)

    def test_sweep_cone_respects_actual_100px_range_and_all_four_faces(self):
        p=ROOT/'assets/effects/skills/v9890/melee_empowered_slash_4dir_12.png'
        with Image.open(p) as atlas:
            self.assertEqual(atlas.size,(256*12,256*4))
            for row,face in enumerate(FACES):
                frame=atlas.crop((256*7,256*row,256*8,256*(row+1)))
                alpha=frame.getchannel('A')
                weighted=[];nonempty=[]
                pixels=alpha.load()
                for y in range(256):
                    for x in range(256):
                        a=pixels[x,y]
                        if a>0:
                            d=math.hypot(x-128,y-128)
                            self.assertLessEqual(d,100.0001,(face,x,y,d))
                            nonempty.append((x,y))
                        if a>=70:weighted.append((x,y,a))
                self.assertGreater(len(nonempty),2500,face)
                den=sum(a for _,_,a in weighted)
                dx=sum((x-128)*a for x,y,a in weighted)/den
                dy=sum((y-128)*a for x,y,a in weighted)/den
                if face=='down':self.assertGreater(dy,55)
                if face=='up':self.assertLess(dy,-55)
                if face=='right':self.assertGreater(dx,55)
                if face=='left':self.assertLess(dx,-55)
                self.assertAlmostEqual(MELEE_TIMELINES['melee_empowered_slash'].event_time,.7*7/12)

    def test_game_routes_new_effect_only_frames_once(self):
        art=(ROOT/'systems/remaining_skill_art.py').read_text()
        self.assertIn("'melee_empowered_slash': ('melee_empowered_slash_4dir_12.png',256,256)",art)
        self.assertIn("sid=='melee_empowered_slash' else 32",art)
        self.assertIn('if any(a.get(\'sid\') in MELEE_TIMELINES for a in actions):return',art)
        scene=(ROOT/'scenes/game_scene.py').read_text()
        self.assertIn('self.player.controller.direction)',scene)
        ranged=(ROOT/'systems/ranged_skill_art.py').read_text()
        self.assertIn('sustain_visible',ranged)
        self.assertIn("if sid=='ranged_mana_shield' and sustain_visible:",ranged)
        self.assertIn('V9.8.91 SKILL FX QA',scene)

    def test_persistent_vfx_are_not_another_generic_pygame_ring(self):
        art=(ROOT/'systems/remaining_skill_art.py').read_text()
        section=art.split('    def draw_buffs(')[1].split('    def draw_magic_bolt(')[0]
        self.assertNotIn('pygame.draw.ellipse(',section)
        self.assertIn('frames[FACES.index(self.cardinal(player_direction))*12+index]',section)

if __name__=='__main__':unittest.main()

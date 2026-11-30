"""Technical QA for V9.9.03 3 elite animated monsters, not SDL screenshots."""
import json
import hashlib
from pathlib import Path
from types import SimpleNamespace
import unittest
from PIL import Image
from systems.enemy_animation import choose_enemy_frame
from systems.enemy_system import EnemySystem

BASE=Path(__file__).resolve().parents[1]
ELITE=BASE/'assets/enemies/v9903'
NORMAL=BASE/'assets/enemies/v9902'

class EliteSpriteQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads((ELITE/'manifest.json').read_text(encoding='utf8'))
        cls.normal=json.loads((NORMAL/'manifest.json').read_text(encoding='utf8'))

    def test_only_expected_three_elites_with_independent_files(self):
        self.assertEqual(set(self.meta),{'elite_training_doll','elite_rune_guard','elite_forbidden_arcanist'})
        for kind,m in self.meta.items():
            self.assertIn(m['base_kind'],self.normal)
            self.assertEqual(m['directions'],['down','left','right','up'])
            self.assertEqual(m['frames'],6)
            self.assertEqual(m['attack_frames'],12)
            self.assertEqual(m['attack_phase_counts'],[3,7,2])
            self.assertEqual(m['cell'],[96,96])
            self.assertEqual(m['foot_anchor'],self.normal[m['base_kind']]['foot_anchor'])
            self.assertTrue((ELITE/m['move']).exists())
            self.assertTrue((ELITE/m['attack']).exists())
            self.assertNotEqual(m['move'],self.normal[m['base_kind']]['move'])

    def test_elite_animation_frames_visible_and_contained(self):
        expected=0
        for name,m in self.meta.items():
            atlases={'move':m['move'],'attack':m['attack']}
            atlases.update(m.get('attack_variants',{}))
            unique_files=set()
            for action,path in atlases.items():
                if path in unique_files: continue
                unique_files.add(path)
                im=Image.open(ELITE/path).convert('RGBA')
                count=6 if action=='move' else 12
                self.assertEqual(im.size,(count*96,384))
                for direction in range(4):
                    for f in range(count):
                        frame=im.crop((f*96,direction*96,(f+1)*96,(direction+1)*96))
                        bbox=frame.getchannel('A').point(lambda a:255 if a>=96 else 0).getbbox()
                        with self.subTest(name=name,action=action,face=direction,frame=f):
                            self.assertIsNotNone(bbox)
                            self.assertGreater(bbox[0],2)
                            self.assertGreater(bbox[1],2)
                            self.assertLess(bbox[2],94)
                            self.assertLess(bbox[3],94)
                        expected+=1
        self.assertEqual(expected,264) # 4* (3*6 moves + 4*12 attack atlases)

    def test_special_attack_visuals_differ_from_base_and_between_casts(self):
        base=self.normal['shadow_arcanist']
        elite=self.meta['elite_forbidden_arcanist']
        fan=(ELITE/elite['attack_variants']['elite_fan_bolts']).read_bytes()
        seal=(ELITE/elite['attack_variants']['elite_forbidden_seal']).read_bytes()
        self.assertNotEqual(hashlib.sha256(fan).hexdigest(),hashlib.sha256(seal).hexdigest())
        for name,m in self.meta.items():
            elite_img=(ELITE/m['move']).read_bytes()
            base_img=(NORMAL/self.normal[m['base_kind']]['move']).read_bytes()
            self.assertNotEqual(hashlib.sha256(elite_img).hexdigest(),hashlib.sha256(base_img).hexdigest())

    def test_elite_three_attack_segments_cover_real_phase_times(self):
        m=self.meta['elite_training_doll'];move={'windup':.7,'active':.65,'recovery':1.0}
        for phase,dur,low,high in [('telegraph',.7,0,2),('active',.65,3,9),('recover',1.,10,11)]:
            for pct in [0.,.09,.21,.46,.64,.82,.99]:
                foe=SimpleNamespace(phase=phase,phase_elapsed=dur*pct,current_move=move,walk_distance=4)
                action,i=choose_enemy_frame(foe,m)
                self.assertEqual(action,'attack')
                self.assertGreaterEqual(i,low)
                self.assertLessEqual(i,high)
            foe=SimpleNamespace(phase=phase,phase_elapsed=0.,current_move=move,walk_distance=4)
            self.assertEqual(choose_enemy_frame(foe,m)[1],low)

    def test_three_hits_and_double_dash_keep_original_physics(self):
        for kind in self.meta:
            world=EnemySystem()
            world.load_map({'id':'test','width':800,'height':500,'enemies':[]})
            e=world.spawn(kind,(150,250))
            self.assertEqual(e.config['tier'],'elite')
            self.assertGreater(e.hp,0)
        w=EnemySystem();hits=[];w.on_player_hit=lambda *x:hits.append(x)
        w.load_map({'id':'combo','width':800,'height':500,'enemies':[]})
        e=w.spawn('elite_training_doll',(200,250))
        m=e.config['moves'][0]
        w._start_move(e,m,(215,250))
        for _ in range(30):w.update(.05,(215,250))
        self.assertEqual(len(hits),3)

    def test_renderer_points_to_3_elite_assets_and_skill_variants(self):
        txt=(BASE/'systems/enemy_renderer.py').read_text(encoding='utf8')
        self.assertIn("'assets/enemies/v9904'",txt)  # New active sprite runtime, legacy V9903 atlases retained
        self.assertIn('choose_enemy_frame(e,meta)',txt)
        self.assertIn("meta.get('attack_variants',{})",txt)
        self.assertNotIn('BLEND_RGB_ADD',txt)
        self.assertIn('self.enemy_renderer.draw(screen,self.camera,self.enemy_system)',
                      (BASE/'scenes/game_scene.py').read_text(encoding='utf8'))

    def test_renderer_skill_specific_sheet_selection_without_sdl(self):
        # Minimal fake surface tests the PRODUCTION EnemyRenderer routing and
        # src coordinates. This is not a replacement for real pygame rendering.
        import importlib.util, sys
        class Surface:
            def __init__(self,path): self.path=Path(path)
            def convert_alpha(self): return self
        class ImageLoader:
            @staticmethod
            def load(path):
                if not Path(path).is_file():raise FileNotFoundError(path)
                return Surface(path)
        class Screen:
            def __init__(self):self.blits=[]
            def blit(self,surface,pos,src):self.blits.append((surface.path,pos,src))
        class Rect:
            def __init__(self,x,y,w,h):self.x=x;self.y=y;self.w=w;self.h=h
        fake=SimpleNamespace(image=ImageLoader,Rect=Rect,draw=SimpleNamespace(
            rect=lambda *a,**k:None,circle=lambda *a,**k:None))
        original=sys.modules.get('pygame')
        sys.modules['pygame']=fake
        try:
            path=BASE/'systems/enemy_renderer.py'
            sp=importlib.util.spec_from_file_location('v9903_renderer_qa',path)
            mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
            renderer=mod.EnemyRenderer()
            for skill in ('elite_fan_bolts','elite_forbidden_seal'):
                world=EnemySystem()
                world.load_map({'id':'test','width':800,'height':500,'enemies':[]})
                foe=world.spawn('elite_forbidden_arcanist',(240,240))
                move=next(m for m in foe.config['moves'] if m['id']==skill)
                world._start_move(foe,move,(300,260))
                foe.phase='active';foe.phase_elapsed=.04;foe.facing='right'
                screen=Screen();renderer.draw(screen,SimpleNamespace(x=0,y=0),world)
                self.assertEqual(len(screen.blits),1)
                srcpath,pos,source=screen.blits[0]
                self.assertEqual(srcpath.name,renderer.manifest[foe.kind]['attack_variants'][skill])
                new_cell=renderer.manifest[foe.kind]['cell'][0]
                self.assertEqual(source.y,new_cell*2)
                self.assertGreaterEqual(source.x,new_cell*3)
                self.assertLess(source.x,new_cell*10)
        finally:
            if original is None:sys.modules.pop('pygame',None)
            else:sys.modules['pygame']=original

    def test_original_academy_maps_do_not_spawn_elites_or_bosses(self):
        academy = json.loads((BASE/'data/map_art_release_v9844.json').read_text())['maps']
        for map_id in academy:
            path = BASE/'data/maps'/f'{map_id}.json'
            doc = json.loads(path.read_text(encoding='utf8'))
            self.assertFalse(doc.get('enemies'), str(path))
            self.assertFalse(doc.get('trial_waves'), str(path))
            self.assertFalse(doc.get('gatekeeper_position'), str(path))

    def test_project_contains_no_elite_boss_definitions(self):
        w=EnemySystem()
        self.assertEqual(len(w.definitions),11)
        self.assertTrue(all('boss' not in k for k in w.definitions))

if __name__=='__main__':unittest.main()

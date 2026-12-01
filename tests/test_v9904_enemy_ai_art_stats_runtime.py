"""V9.9.04 actual asset, config, combat and renderer routing tests.

Pillow inspects the real PNGs. A minimal import-time pygame stub inspects
renderer source rectangles without pretending SDL/GameScene has run.
"""
from __future__ import annotations
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageChops
from systems.enemy_system import EnemySystem, DIRECTIONS, ATTACK_KINDS
from systems.enemy_animation import choose_enemy_frame

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'assets/enemies/v9904'
STATS=BASE/'data/enemies/enemy_stats_v1.json'


class ArtAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))

    def test_eleven_enemy_types_and_source_provenance(self):
        self.assertEqual(len(self.meta),11)
        self.assertEqual(sum(not k.startswith('elite_') for k in self.meta),8)
        for kind,m in self.meta.items():
            with self.subTest(kind=kind):
                self.assertEqual(m['directions'],list(DIRECTIONS))
                self.assertTrue((ROOT/m['original_source']).is_file())
                with Image.open(ROOT/m['original_source']) as im:
                    self.assertEqual(im.size,(1536,1024) if kind.startswith('elite_') else (1086,1448))

    def test_all_four_direction_frames_have_pixels_and_safe_padding(self):
        count=0
        for kind,m in self.meta.items():
            w,h=m['cell']
            for action in ('move','attack'):
                frame_count=m['frames'] if action=='move' else m['attack_frames']
                with Image.open(ROOT/m[action]) as atlas:
                    self.assertEqual(atlas.mode,'RGBA')
                    self.assertEqual(atlas.size,(frame_count*w,4*h))
                    for row in range(4):
                        for i in range(frame_count):
                            cell=atlas.crop((i*w,row*h,(i+1)*w,(row+1)*h))
                            mask=cell.getchannel('A').point(lambda p:255 if p>=85 else 0)
                            bound=mask.getbbox()
                            with self.subTest(kind=kind,action=action,row=row,frame=i):
                                self.assertIsNotNone(bound)
                                self.assertGreaterEqual(bound[0],4)
                                self.assertGreaterEqual(bound[1],4)
                                self.assertLessEqual(bound[2],w-4)
                                self.assertLessEqual(bound[3],h-4)
                            count+=1
        self.assertEqual(count,8*48+3*(24+48))

    def test_move_and_attack_are_different_actual_drawn_poses(self):
        for kind,m in self.meta.items():
            with Image.open(ROOT/m['move']) as move,Image.open(ROOT/m['attack']) as attack:
                w,h=m['cell']
                a=move.crop((0,0,w,h)).convert('RGBA')
                b=attack.crop((min(3,m['attack_frames']-1)*w,0,(min(3,m['attack_frames']-1)+1)*w,h)).convert('RGBA')
                self.assertIsNotNone(ImageChops.difference(a,b).getbbox(),kind)

    def test_approved_player_and_map_sources_not_replaced(self):
        scene=(BASE/'scenes/game_scene.py').read_text(encoding='utf8')
        self.assertIn('self.enemy_renderer.draw(screen,self.camera,self.enemy_system)',scene)
        renderer=(BASE/'systems/enemy_renderer.py').read_text(encoding='utf8')
        self.assertIn("assets/enemies/v9904",renderer)
        self.assertNotIn("ELITE_ROOT",renderer)

    def test_rebuild_has_all_sources_inside_project(self):
        from tools.build_v9904_ai_enemy_sheets import NAMES,ELITES
        for n in list(NAMES.values())+list(ELITES.values()):
            self.assertTrue((ROOT/'original_source'/n).is_file())


class StatAudit(unittest.TestCase):
    def test_stats_cover_all_types_and_level_bounds(self):
        world=EnemySystem()
        specs=json.loads(STATS.read_text(encoding='utf8'))['enemies']
        self.assertEqual(set(specs),set(world.definitions))
        self.assertEqual(len(specs),11)
        self.assertEqual(set(world.definitions['mana_slime']['stats']),set(specs['mana_slime']))
        for kind,d in world.definitions.items():
            for lv in range(d['level'][0],d['level'][1]+1):
                # No world map is required to calculate deterministic stats.
                from systems.enemy_system import Enemy
                e=Enemy(kind,d,150,200,lv,1)
                self.assertGreater(e.hp,0)
                self.assertGreater(e.exp_reward,0)
                self.assertGreaterEqual(e.physical_defense,0)
                self.assertGreaterEqual(e.magic_defense,0)

    def test_stats_scale_by_family_and_level(self):
        from systems.enemy_system import Enemy
        world=EnemySystem()
        for kind,d in world.definitions.items():
            lv1,lv2=d['level']
            before=Enemy(kind,d,100,100,lv1,1)
            after=Enemy(kind,d,100,100,lv2,2)
            self.assertGreater(after.max_hp,before.max_hp)
            self.assertGreater(after.exp_reward,before.exp_reward)
            self.assertGreaterEqual(after.physical_attack,before.physical_attack)
            self.assertGreaterEqual(after.magic_attack,before.magic_attack)
        self.assertLess(Enemy('mana_slime',world.definitions['mana_slime'],0,0,1,1).max_hp,
                        Enemy('stone_sentinel',world.definitions['stone_sentinel'],0,0,10,1).max_hp)
        self.assertGreater(Enemy('elite_training_doll',world.definitions['elite_training_doll'],0,0,5,1).max_hp,
                           Enemy('training_doll',world.definitions['training_doll'],0,0,5,1).max_hp)

    def test_player_damage_channels_use_physical_and_magic_stats(self):
        world=EnemySystem(on_player_hit=lambda *args: hits.append(args))
        world.load_map({'id':'fake_battle','width':900,'height':700,'enemies':[]})
        hits=[]
        dummy=world.spawn('training_doll',(250,250))
        m=dummy.config['moves'][0]
        dummy.aim=(1.,0.)
        world._melee_hit(dummy,(290,250),m,'one')
        self.assertEqual(hits[-1][0],dummy.physical_attack)
        spell=world.spawn('runaway_grimoire',(350,350))
        spell.aim=(1.,0.)
        self.assertNotEqual(spell.physical_attack,spell.magic_attack)
        magic_move=spell.config['moves'][0]
        world._shoot(spell,magic_move)
        self.assertEqual(world.projectiles[0].damage,spell.magic_attack*.85)

    def test_exp_death_callback_is_once_and_no_loot_event(self):
        deaths=[]
        world=EnemySystem(on_death=lambda e:deaths.append((e.uid,e.exp_reward)))
        world.load_map({'id':'future_arena','width':900,'height':700,'enemies':[]})
        foe=world.spawn('mana_slime',(250,250))
        foe.hp=0
        ev=world.update(.02,(600,600))
        self.assertEqual(deaths,[(foe.uid,foe.exp_reward)])
        self.assertEqual(ev[0]['event'],'enemy_death')
        self.assertEqual(ev[0]['exp'],foe.exp_reward)
        world.update(.02,(600,600))
        self.assertEqual(len(deaths),1)
        self.assertFalse(any('loot' in str(e) for e in ev))
        scene=(BASE/'scenes/game_scene.py').read_text(encoding='utf8')
        self.assertIn('on_death=self._enemy_defeated',scene)
        self.assertIn('gain_exp(reward, gold=gold)',scene)

    def test_new_animation_events_use_same_combat_phase(self):
        world=EnemySystem()
        world.load_map({'id':'future_arena','width':900,'height':700,'enemies':[]})
        actor=world.spawn('elite_training_doll',(240,240))
        move=actor.config['moves'][0]
        world._start_move(actor,move,(280,240))
        meta=json.loads((ROOT/'manifest.json').read_text())['elite_training_doll']
        self.assertEqual(choose_enemy_frame(actor,meta),('attack',0))
        actor.phase='active';actor.phase_elapsed=move['active']*.48
        state,index=choose_enemy_frame(actor,meta)
        self.assertEqual(state,'attack')
        self.assertTrue(3<=index<10)
        actor.phase='recover';actor.phase_elapsed=move['recovery']*.9
        self.assertEqual(choose_enemy_frame(actor,meta)[1],11)

    def test_academy_stays_safe_no_boss_or_drop_spawns(self):
        maps = BASE/'data/maps'
        academy = json.loads((BASE/'data/map_art_release_v9844.json').read_text())['maps']
        for map_id in academy:
            f = maps/f'{map_id}.json'
            data=json.loads(f.read_text(encoding='utf8'))
            self.assertFalse(data.get('enemies'),f.name)
        self.assertFalse(any('boss' in n for n in EnemySystem().definitions))


class RendererWithoutSDL(unittest.TestCase):
    def test_actual_renderer_loads_new_art_and_correct_direction_frame(self):
        path=BASE/'systems/enemy_renderer.py'
        loaded=[]
        class Sprite:
            def __init__(self,path):self.path=path
            def convert_alpha(self):return self
        class Rect:
            def __init__(self,*values):self.values=values
        class Screen:
            def __init__(self):self.draws=[]
            def blit(self,art,pos,src):self.draws.append((art.path,pos,src.values))
        stub=types.ModuleType('pygame')
        stub.Rect=Rect
        stub.image=SimpleNamespace(load=lambda filename:(loaded.append(str(filename)) or Sprite(str(filename))))
        stub.draw=SimpleNamespace(rect=lambda *args:None,circle=lambda *args:None,line=lambda *args:None)
        spec=importlib.util.spec_from_file_location('enemy_render_v9904_no_sdl',path)
        module=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,pygame=stub):
            spec.loader.exec_module(module)
            renderer=module.EnemyRenderer()
            enemy_system=EnemySystem()
            enemy_system.load_map({'id':'render_only','width':900,'height':700,'enemies':[]})
            e=enemy_system.spawn('runaway_grimoire',(250,250))
            e.facing='up';e.phase='approach';e.walk_distance=21
            canvas=Screen();camera=SimpleNamespace(x=0,y=0)
            renderer.draw(canvas,camera,enemy_system)
            self.assertEqual(len(canvas.draws),1)
            p,pos,rect=canvas.draws[-1]
            self.assertTrue(p.endswith('runaway_grimoire_move_4dir_6.png'))
            self.assertEqual(rect[:2],(2*128,3*128))
            e.facing='left';enemy_system._start_move(e,e.config['moves'][0],(290,250))
            e.facing='left';e.phase='active';e.phase_elapsed=.05
            renderer.draw(canvas,camera,enemy_system)
            p,pos,rect=canvas.draws[-1]
            self.assertTrue(p.endswith('runaway_grimoire_attack_4dir_6.png'))
            self.assertEqual(rect[1],1*128)
            elite=enemy_system.spawn('elite_forbidden_arcanist',(450,250))
            enemy_system._start_move(elite,elite.config['moves'][0],(500,250))
            renderer.draw(canvas,camera,enemy_system)
            self.assertTrue(any('elite_forbidden_arcanist_attack_4dir_12.png' in n for n in loaded))

if __name__=='__main__':unittest.main()

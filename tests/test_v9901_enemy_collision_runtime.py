"""Executable headless QA for V9.9.01 enemy runtime; no pygame required."""
import json
from pathlib import Path
import unittest
from PIL import Image

from systems.enemy_collision import (RectF, Terrain, aoe_reaches, first_block,
    first_rect_fraction, in_cone, line_clear, point_clear, swept_move, terrain_list)
from systems.enemy_system import (EnemySystem, EnemyProjectile, ATTACK_KINDS,
                                   DIRECTIONS)

ROOT=Path(__file__).resolve().parents[1]


def arena(obstacles=(), kind=None, enemy_at=(180,250)):
    damage=[]
    kills=[]
    world=EnemySystem(on_player_hit=lambda *a:damage.append(a),
                     on_death=lambda e:kills.append(e.uid))
    world.load_map({'id':'qa_battle','width':800,'height':500,'enemies':[]}, obstacles)
    foe=world.spawn(kind,enemy_at) if kind else None
    return world,foe,damage,kills


class GeometryTests(unittest.TestCase):
    def test_solid_cover_blocks_all_combat_and_motion_channels(self):
        objs=terrain_list([(195,190,5,120)])
        for channel in ('move','los','projectile','melee','beam','aoe','dash'):
            with self.subTest(channel=channel):
                self.assertIsNotNone(first_block((160,250),(240,250),objs,channel))

    def test_fence_policy_is_explicit_not_global(self):
        f=terrain_list([], [{'rect':[195,190,5,120], 'type':'fence'}])
        self.assertIsNotNone(first_block((160,250),(240,250),f,'move'))
        self.assertIsNone(first_block((160,250),(240,250),f,'projectile'))
        self.assertIsNone(first_block((160,250),(240,250),f,'los'))
        self.assertIsNotNone(first_block((160,250),(240,250),f,'melee'))

    def test_cover_blocks_projectiles_but_not_vision(self):
        f=terrain_list([], [{'rect':[195,190,5,120], 'type':'cover'}])
        self.assertTrue(line_clear((160,250),(240,250),f,'los'))
        self.assertFalse(line_clear((160,250),(240,250),f,'projectile'))

    def test_floor_is_only_decoration(self):
        f=terrain_list([], [{'rect':[195,190,5,120], 'type':'floor'}])
        for c in ('move','projectile','melee','aoe','beam','los','dash'):
            self.assertIsNone(first_block((160,250),(240,250),f,c))

    def test_swept_motion_stops_at_thin_wall_at_large_delta(self):
        obstacles=terrain_list([(200,0,2,500)])
        moved=swept_move((130,250),(250,0),(22,16),obstacles,(0,0,800,500))
        self.assertLessEqual(moved[0],189.001)
        self.assertGreater(moved[0],185)
        self.assertEqual(moved[1],250)

    def test_slide_along_blocker(self):
        obstacles=terrain_list([(200,130,2,240)])
        moved=swept_move((185,250),(70,55),(22,16),obstacles,(0,0,800,500))
        self.assertLessEqual(moved[0],189.001)
        self.assertGreater(moved[1],280)

    def test_world_boundary_clamps(self):
        pos=swept_move((20,20),(-200,-200),(24,18),[],(0,0,800,500))
        self.assertEqual(pos,(12,9))

    def test_round_aoe_behind_wall_does_not_damage(self):
        wall=terrain_list([(195,190,5,120)])
        self.assertFalse(aoe_reaches((150,250),(220,250),110,12,wall))
        self.assertTrue(aoe_reaches((150,250),(185,250),110,12,wall))

    def test_in_cone_requires_correct_facing(self):
        self.assertTrue(in_cone((100,100),(1,0),(150,100),55,60,10))
        self.assertFalse(in_cone((100,100),(-1,0),(150,100),55,60,10))

    def test_existing_player_spells_share_same_terrain_channels(self):
        from systems.combat_skills import world_collision_end
        objects=terrain_list([], [{'rect':[195,190,5,120],'type':'fence'}])
        clear=world_collision_end((160,250),(240,250),objects,channel='projectile')
        blocked=world_collision_end((160,250),(240,250),objects,channel='melee')
        self.assertGreater(clear[0],239)
        self.assertLess(blocked[0],195)

    def test_player_projectile_respects_custom_cover(self):
        from systems.combat_skills import world_collision_end
        cover=terrain_list([], [{'rect':[195,190,5,120],'type':'cover'}])
        self.assertGreater(world_collision_end((160,250),(240,250),cover,
                          channel='los')[0],239)
        self.assertLess(world_collision_end((160,250),(240,250),cover,
                          channel='projectile')[0],195)


class ConfigAndSpawnTests(unittest.TestCase):
    def test_registry_and_attack_binding(self):
        world,*_=arena()
        self.assertEqual(len(world.definitions),11)
        self.assertEqual(sum(t['tier']=='normal' for t in world.definitions.values()),8)
        self.assertEqual(sum(t['tier']=='elite' for t in world.definitions.values()),3)
        self.assertEqual(len(ATTACK_KINDS),18)
        ids={m['id'] for c in world.definitions.values() for m in c['moves']}
        self.assertSetEqual(ids,set(ATTACK_KINDS))
        self.assertEqual(DIRECTIONS,('down','left','right','up'))

    def test_future_custom_fence_blocks_monster_movement_but_not_magic(self):
        world,_,_,_=arena()
        world.load_map({'id':'battle','width':800,'height':500,'enemies':[],
                        'terrain_policies':[{'rect':[195,150,6,200],'type':'fence'}]})
        mob=world.spawn('runaway_grimoire',(160,250))
        moved=swept_move(mob.position,(90,0),mob.config['hitbox'],
                         world.terrain,world.bounds)
        self.assertLessEqual(moved[0],185.01)
        self.assertIsNone(first_block((160,250),(250,250),world.terrain,'projectile'))

    def test_existing_academy_remains_safe(self):
        world,*_=arena()
        academy = json.loads((ROOT/'data/map_art_release_v9844.json').read_text())['maps']
        for map_id in academy:
            f = ROOT/'data/maps'/f'{map_id}.json'
            data=json.loads(f.read_text())
            self.assertEqual(data['enemies'],[],f.stem)
            world.load_map(data, data['collision_rects'])
            self.assertEqual(len(world.enemies),0)

    def test_spawn_rejects_wall_bounds_and_overlaps(self):
        world,_,_,_=arena([(200,0,15,500)])
        with self.assertRaises(ValueError):world.spawn('mana_slime',(205,250))
        with self.assertRaises(ValueError):world.spawn('mana_slime',(0,250))
        first=world.spawn('mana_slime',(150,250))
        with self.assertRaises(ValueError):world.spawn('mana_slime',(150,250))
        self.assertTrue(first.alive)
        with self.assertRaises(KeyError):world.spawn('my_boss',(100,100))

    def test_explicit_map_spawns_and_transition_cleanup(self):
        world,*_=arena()
        map1={'id':'battle_a','width':800,'height':500,'enemies':
              [{'type':'training_doll','position':[120,220], 'level':3}]}
        world.load_map(map1)
        self.assertEqual(len(world.enemies),1)
        world.projectiles.append(EnemyProjectile(1,130,220,1,0,100,100,8))
        world.load_map({'id':'battle_b','width':800,'height':500,'enemies':[]})
        self.assertEqual(len(world.enemies),0)
        self.assertEqual(len(world.projectiles),0)

    def test_all_eleven_spawn_and_hitboxes_usable(self):
        world,*_=arena()
        for kind,cfg in world.definitions.items():
            world.load_map({'id':'test','width':800,'height':500,'enemies':[]})
            e=world.spawn(kind,(200,250))
            self.assertEqual((e.rect.width,e.rect.height),tuple(cfg['hitbox']))
            self.assertGreater(e.hp,0)
            self.assertGreater(e.attack_power,0)


class AttackTests(unittest.TestCase):
    def _activate(self, world, foe, target, move_id=None):
        move=next(m for m in foe.config['moves'] if m['id']==(move_id or foe.config['moves'][0]['id']))
        world._start_move(foe, move, target)
        return move

    def test_melee_hit_once_at_impact_not_every_frame(self):
        world,foe,damage,_=arena(kind='training_doll')
        target=(210,250)
        self._activate(world,foe,target)
        for _ in range(15):world.update(.05,target)
        self.assertEqual(len(damage),1,damage)
        for _ in range(12):world.update(.05,target)
        self.assertEqual(len(damage),1)

    def test_melee_cannot_hit_behind_wall(self):
        world,foe,damage,_=arena([(195,190,5,120)],kind='training_doll')
        target=(220,250)
        move=foe.config['moves'][0]
        world._start_move(foe,move,target)
        world._impact(foe,move,target,RectF(208,241,24,18))
        self.assertEqual(damage,[])

    def test_wrong_facing_misses(self):
        world,foe,damage,_=arena(kind='training_doll')
        foe.aim=(-1.,0.)
        world._melee_hit(foe,(215,250),foe.config['moves'][0],'test')
        self.assertEqual(damage,[])

    def test_projectile_hits_only_without_wall(self):
        world,foe,damage,_=arena(kind='runaway_grimoire',enemy_at=(130,250))
        target=(250,250)
        move=self._activate(world,foe,target)
        world._impact(foe,move,target,RectF(238,241,24,18))
        for _ in range(20):
            world.update(.05,target)
            if damage:break
        self.assertEqual(len(damage),1,damage)
        world,foe,damage,_=arena([(190,190,5,120)],'runaway_grimoire',(130,250))
        move=self._activate(world,foe,target)
        world._impact(foe,move,target,RectF(238,241,24,18))
        for _ in range(20):world.update(.05,target)
        self.assertEqual(damage,[])
        self.assertEqual(len(world.projectiles),0)

    def test_projectile_large_step_wall_wins_before_player(self):
        wall=terrain_list([(180,100,1,160)])
        shots=[]
        bullet=EnemyProjectile(7,100,180,1,0,900,500,30)
        bullet.update(.1,(250,180),RectF(238,171,24,18),wall,lambda *a:shots.append(a))
        self.assertTrue(bullet.finished)
        self.assertEqual(shots,[])

    def test_dash_wall_never_hits_and_stops_at_wall(self):
        world,foe,damage,_=arena([(194,0,5,500)],'rune_wisp',(140,250))
        target=(245,250)
        m=self._activate(world,foe,target)
        foe.phase='active';foe.phase_elapsed=0
        world._dash_step(foe,m,.1,target,RectF(233,241,24,18))
        self.assertFalse(damage)
        self.assertLess(foe.x,194)
        self.assertEqual(foe.phase,'recover')

    def test_dash_open_hits_once_cannot_overlap_player(self):
        world,foe,damage,_=arena(kind='rune_wisp',enemy_at=(140,250))
        target=(195,250);m=self._activate(world,foe,target)
        foe.phase='active'
        for _ in range(5):world._dash_step(foe,m,.1,target,RectF(183,241,24,18))
        self.assertEqual(len(damage),1,damage)
        self.assertLessEqual(foe.rect.right,183.01)

    def test_aoe_pulse_blocked_by_wall(self):
        world,foe,damage,_=arena([(194,0,5,500)],kind='stone_sentinel',enemy_at=(170,250))
        target=(245,250)
        m=next(m for m in foe.config['moves'] if m['id']=='sentinel_pulse')
        world._pulse_hit(foe,target,m,'pulse')
        self.assertEqual(damage,[])

    def test_ground_target_locks_and_can_be_dodged(self):
        world,foe,damage,_=arena(kind='shadow_arcanist',enemy_at=(150,250))
        pos=(290,250);m=self._activate(world,foe,pos,'shadow_mark')
        world._impact(foe,m,(400,360),RectF(388,351,24,18))
        self.assertEqual(damage,[])
        world,foe,damage,_=arena(kind='shadow_arcanist',enemy_at=(150,250))
        self._activate(world,foe,pos,'shadow_mark')
        world._impact(foe,m,(300,250),RectF(288,241,24,18))
        self.assertEqual(len(damage),1)

    def test_beam_wall_occludes_target(self):
        world,foe,damage,_=arena([(190,0,6,500)],'ancient_construct',(140,250))
        target=(310,250)
        m=self._activate(world,foe,target,'construct_beam')
        world._impact(foe,m,target,RectF(298,241,24,18))
        self.assertFalse(damage)
        world,foe,damage,_=arena(kind='ancient_construct',enemy_at=(140,250))
        m=self._activate(world,foe,target,'construct_beam')
        world._impact(foe,m,target,RectF(298,241,24,18))
        self.assertEqual(len(damage),1)

    def test_blink_cannot_cross_wall(self):
        world,foe,damage,_=arena([(195,0,6,500)],'shadow_arcanist',(160,250))
        target=(220,250)
        self._activate(world,foe,target,'shadow_blink')
        world._blink(foe,target,RectF(208,241,24,18))
        self.assertLess(foe.x,195)

    def test_barrier_defense_has_real_effect(self):
        world,foe,damage,_=arena(kind='ancient_construct')
        m=foe.config['moves'][2]
        without=(foe.physical_defense,foe.magic_defense)
        world._impact(foe,m,(240,250),RectF(228,241,24,18))
        self.assertGreater(foe.physical_defense,without[0])
        self.assertGreater(foe.magic_defense,without[1])
        for _ in range(20):world.update(.1,(700,400))
        self.assertEqual((foe.physical_defense,foe.magic_defense),without)

    def test_combo_three_separate_hits_not_unlimited(self):
        world,foe,damage,_=arena(kind='elite_training_doll')
        target=(215,250)
        self._activate(world,foe,target)
        for _ in range(27):world.update(.05,target)
        self.assertLessEqual(len(damage),3)
        self.assertEqual(len(damage),3,damage)

    def test_elite_fan_three_bullets_and_elite_dash_two_sequences(self):
        world,foe,damage,_=arena(kind='elite_forbidden_arcanist',enemy_at=(140,250))
        target=(350,250);m=self._activate(world,foe,target,'elite_fan_bolts')
        world._impact(foe,m,target,RectF(338,241,24,18))
        self.assertEqual(len(world.projectiles),3)
        world,foe,damage,_=arena(kind='elite_rune_guard',enemy_at=(150,250))
        target=(270,250);m=self._activate(world,foe,target)
        foe.phase='active';foe.phase_elapsed=0
        for _ in range(6):world._tick_attack(foe,.08,target,RectF(258,241,24,18))
        self.assertIn('dash_1',foe.impact_ticks)
        self.assertIn('dash_2',foe.impact_ticks)

    def test_enemy_ai_never_walks_through_a_full_wall(self):
        world,foe,damage,_=arena([(200,0,6,500)],'training_doll',(150,250))
        for _ in range(100): world.update(.1,(250,250))
        self.assertLessEqual(foe.rect.right,200.01)
        self.assertEqual(damage,[])

    def test_enemy_kill_once_and_render_target_compatible(self):
        world,foe,_,kills=arena(kind='mana_slime')
        from systems.combat_skills import valid_target,deal_hp,target_position
        self.assertTrue(valid_target(foe))
        self.assertEqual(target_position(foe),foe.position)
        dealt=deal_hp(foe,foe.max_hp+100)
        self.assertEqual(dealt,foe.max_hp)
        self.assertFalse(valid_target(foe))
        for _ in range(10):world.update(.02,(500,250))
        self.assertEqual(kills,[foe.uid])

    def test_all_18_moves_are_executable_without_exceptions(self):
        for kind in EnemySystem().definitions:
            for m in EnemySystem().definitions[kind]['moves']:
                with self.subTest(kind=kind,move=m['id']):
                    world,foe,damage,_=arena(kind=kind,enemy_at=(140,250))
                    target=(200,250)
                    world._start_move(foe,m,target)
                    if ATTACK_KINDS[m['id']] in ('dash','double_dash','combo'):
                        foe.phase='active'
                        for _ in range(4):world._tick_attack(foe,.05,target,RectF(188,241,24,18))
                    else:
                        world._impact(foe,m,target,RectF(188,241,24,18))
                    self.assertGreaterEqual(foe.hp,0)


class AssetTests(unittest.TestCase):
    def test_normal_enemy_art_dimension_and_rows(self):
        data=json.loads((ROOT/'assets/enemies/v9901/manifest.json').read_text())
        self.assertEqual(len(data),8)
        for key,meta in data.items():
            for state in ('move','attack'):
                with Image.open(ROOT/'assets/enemies/v9901'/meta[state]) as im:
                    self.assertEqual(im.mode,'RGBA')
                    self.assertEqual(im.size,(meta['cell'][0]*6,meta['cell'][1]*4))
            self.assertEqual(meta['directions'],list(DIRECTIONS))

    def test_active_game_scene_is_wired_to_enemy_runtime(self):
        script=(ROOT/'scenes/game_scene.py').read_text()
        bridge=(ROOT/'systems/player_world_bridge.py').read_text()
        self.assertIn('EnemySystem(',script)
        self.assertIn('self.enemy_system.update(',script)
        self.assertIn('self.enemy_renderer.draw(',script)
        self.assertIn('targets=self.combat_targets()',script)
        self.assertIn('enemy_system.load_map(scene.map_data',bridge)
        self.assertIn('for enemy in enemy_system.enemies',bridge)


if __name__ == '__main__': unittest.main(verbosity=2)

# PLAYER_MENU_INTEGRATION_V1
from ui.player_menu import PlayerMenu
from ui.menu_art import draw_etched_panel

from pathlib import Path

import pygame

from scenes.scene_base import BaseScene
from systems.map_manager import MapManager
from systems.map_renderer import MapRenderer
from systems.camera import Camera
from systems.world_checkpoint import write_checkpoint
from systems.quest_journal import RUINS_WARDS, ruins_ward_status
from systems.weapon_loot import roll_equipment
from systems.mirror_step import MirrorDecoy


FACING_VECTORS = {'down': (0, 1), 'left': (-1, 0), 'right': (1, 0), 'up': (0, -1)}


class GameScene(BaseScene):

    def __init__(self, ctx, checkpoint=None):
        super().__init__(ctx)

        self.root = Path(__file__).resolve().parents[1]

        # 地圖管理器
        self.map_manager = MapManager(self.root)

        # 地圖渲染器
        self.map_renderer = MapRenderer(self.root)

        # 攝影機
        self.camera = Camera(
            ctx.screen.get_width(),
            ctx.screen.get_height()
        )

        self.map_id = "academy_entrance"

        # 讀取地圖 JSON
        if checkpoint:
            try:
                self.map_data = self.map_manager.load_map(checkpoint['map_id'])
                self.map_id = self.map_data['id']
            except (OSError, ValueError, TypeError):
                checkpoint = None
        if not checkpoint:
            self.map_data = self.map_manager.load_map(self.map_id)

        # 取得角色預定出生位置
        self.spawn = self.map_manager.get_spawn()

        # 依出生位置設定攝影機
        self.camera.follow(
            self.spawn[0],
            self.spawn[1],
            self.map_data["width"],
            self.map_data["height"]
        )

        # 延後圖片載入，確保顯示畫面已初始化
        self.map_loaded = False
        self._loading_map_ref = None
        self._loading_npc_queue = []
        self._loading_npc_total = 0
        self._loading_npc_done = 0
        self._load_error = ""
        self._draw_error = ""
        self._draw_stage = "initialization"

        # 返回按鈕
        self.back_button = pygame.Rect(
            18, 18, 190, 48
        )

        # 地圖資訊面板
        self.info_panel = pygame.Rect(
            18, 80, 280, 84
        )
        # 初始化玩家介面
        self.player_menu = PlayerMenu(self.ctx.screen, world=self)
        from systems.quickbar import Quickbar
        self.quickbar = Quickbar(self._use_field_item)
        self.field_effects = {}
        self.mirror_decoy = None
        self.field_images = {}
        self.player_menu.inventory_panel.quickbar = self.quickbar
        # The browser may lose KEYDOWN when focus changes. Poll only rising
        # edges, never repeat an action already delivered by KEYDOWN.
        self._e_keydown_seen = False
        self._previous_game_keys = set()
        self._handled_key_events = set()
        self.shortcut_hint_open = False

        # STAGE4_PLAYER_WORLD_INTEGRATION
        from systems.player_world_bridge import PlayerWorldBridge
        self.player_world = PlayerWorldBridge(self)
        self.player = self.player_world.player
        from systems.npc_shop_system import NPCShopSystem
        self.npc_shop = NPCShopSystem(self)
        if checkpoint:
            x, y = checkpoint['position']
            if 0 <= x < self.map_data['width'] and 0 <= y < self.map_data['height']:
                point = self.player_world._safe_spawn(x, y)
                footbox = self.player.rect.copy()
                footbox.center = point
                obstacles = (self.player_world.get_obstacles()
                             + self.player_world.get_extra_movement_obstacles())
                bounds = pygame.Rect(0, 0, self.map_data['width'], self.map_data['height'])
                if bounds.contains(footbox) and footbox.collidelist(obstacles) < 0:
                    self.player.controller.teleport(*point)
                    self.player_world.update_camera()
        from systems.combat_skills import CombatSkills
        self.combat_skills = CombatSkills()
        from systems.combat_skill_renderer import CombatSkillRenderer
        self.combat_render = CombatSkillRenderer()
        # V9.9.01: game-world enemy engine; academy maps have no enemy spawns.
        from systems.enemy_system import EnemySystem
        from systems.enemy_renderer import EnemyRenderer
        self.enemy_system = EnemySystem(on_player_hit=self._enemy_hit_player,
                                       on_death=self._enemy_defeated)
        self.enemies = self.enemy_system.enemies  # Existing CombatSkills target API.
        self.enemy_renderer = EnemyRenderer()
        self.enemy_system.load_map(self.map_data, self.player_world.get_obstacles())
        self.load_gatekeeper()
        self.load_trial_tower()
        self.load_lantern_wolf()

    def load_lantern_wolf(self):
        from systems.lantern_wolf import LanternWolf

        self.lantern_wolf = LanternWolf.roll(self)
        self.wolf_fear = 0.0
        inventory = self.get_item_service().inventory
        inventory.reload()
        if inventory.data.get('lantern_wolf_story_read') and inventory.finish_lantern_wolf_story():
            self.player_menu.inventory_panel.manager.reload()
            self.player_world.show_message('獲得尋燈人勳章', 4.0)
        self.wolf_story_page = (0 if inventory.data.get('lantern_wolf_defeated')
                               and not inventory.data.get('lantern_wolf_story_read') else None)

    def _resolve_lantern_wolf(self):
        wolf = self.lantern_wolf
        if wolf and wolf.hp <= 0:
            inventory = self.get_item_service().inventory
            if inventory.grant_lantern_wolf_victory(not wolf.hit_player):
                self.wolf_story_page = 0
                self.player_menu.inventory_panel.manager.reload()
                self.combat_skills.refresh()
            self.lantern_wolf = None
            self.wolf_fear = 0.0

    def _draw_lantern_story(self, screen):
        from systems.lantern_wolf import ART, STORY

        page = self.wolf_story_page
        box = pygame.Rect(0, 0, min(850, screen.get_width() - 32), 184)
        box.center = screen.get_rect().center
        draw_etched_panel(screen, box)
        ctx = self.ctx
        if not hasattr(self, '_lantern_story_icon'):
            source = pygame.image.load(str(ART / 'lantern.png')).convert_alpha()
            scale = 38 / max(source.get_size())
            self._lantern_story_icon = pygame.transform.smoothscale(
                source, tuple(round(side * scale) for side in source.get_size()))
        icon = self._lantern_story_icon
        screen.blit(icon, icon.get_rect(center=(box.centerx - 112, box.y + 29)))
        ctx.draw_text('最後一盞燈', ctx.font_medium, (255, 218, 146), box.centerx, box.y + 29)
        font = ctx.font_small
        line = ''
        rows = []
        for char in STORY[page]:
            if font.size(line + char)[0] > box.width - 56:
                rows.append(line)
                line = ''
            line += char
        rows.append(line)
        for index, row in enumerate(rows):
            ctx.draw_text(row, font, (243, 230, 211), box.centerx, box.y + 66 + index * 24)
        curse = self.combat_skills.snapshot.get('lantern_wolf_curse')
        note = '獲得守燈旅靴・永久詛咒：造成及受到的傷害各 +20%' if curse else '獲得守燈旅靴'
        ctx.draw_text(note, font, (255, 205, 146), box.centerx, box.bottom - 45)
        action = 'E 繼續' if page < len(STORY) - 1 else 'E 回到探索'
        ctx.draw_text(f'{page + 1}/{len(STORY)}　{action}', font, (209, 224, 232), box.centerx, box.bottom - 20)

    def load_gatekeeper(self):
        from systems.gatekeeper_encounter import GatekeeperEncounter

        self.gatekeeper = None
        self.combat_skills.equipment_suppressed = False
        self.player.controller.enabled = True
        position = self.map_data.get('gatekeeper_position')
        if position and not self.npc_shop.quests.get('gatekeeper_defeated'):
            arena = (0, 0, self.map_data['width'], self.map_data['height'])
            self.gatekeeper = GatekeeperEncounter(
                position, arena, self.player_world.get_obstacles(), self.map_data.get('gatekeeper_balance'))
            from systems.gatekeeper_art import GatekeeperArt

            self.gatekeeper_art = GatekeeperArt()

    def load_trial_tower(self):
        from systems.trial_tower import TrialTower

        waves = self.map_data.get('trial_waves')
        self.trial_tower = (TrialTower(waves, self.map_id, **self.map_data.get('trial_reward', {}))
                            if waves else None)

    def combat_targets(self):
        encounters = (getattr(self, 'gatekeeper', None), getattr(self, 'lantern_wolf', None))
        return [*self.enemies, *(target for target in encounters if target is not None)]


    def save_location(self):
        if self.map_loaded and not self._load_error:
            try:
                write_checkpoint(self.map_id, self.player.rect.center, self.player.class_id)
            except OSError as error:
                self.player_world.show_message('無法儲存目前位置')
                print('位置存檔失敗:', error)

    def _play_game_sound(self, name):
        audio = getattr(self.ctx, 'audio', None)
        if audio is not None:
            audio.play_sfx(self.root / 'assets/audio/sfx' / name)

    def _enemy_hit_player(self, raw_damage, damage_type, enemy_uid):
        """Apply incoming damage through the same defense and shield path as a boss."""
        combat = self.combat_skills
        if combat.progress.reload().get('hp', 0) <= 0:
            return
        if damage_type == 'physical':
            hit = combat.receive_hit(raw_physical=raw_damage, whole_damage=True)
        else:
            hit = combat.receive_hit(raw_magic=raw_damage, whole_damage=True)
        if hit['hp_damage'] > 0:
            self.player.play_hurt_animation()
            self._play_game_sound("player_hit.wav")
        if combat.progress.data['hp'] == 0:
            self.player_world.show_message('HP 歸零：角色失去戰鬥能力')


    def _enemy_defeated(self, enemy):
        """Award experience and roll loot once per enemy defeat."""
        reward=int(enemy.exp_reward)
        if reward <= 0:
            return
        self._play_game_sound("enemy_defeat.wav")
        player_level = self.combat_skills.progress.reload()["level"]
        gold = enemy.level * (8 if enemy.config.get('tier') == 'elite' else 4) + 4
        levels=self.combat_skills.progress.gain_exp(reward, gold=gold)
        self.combat_skills.refresh()
        message = (f'擊敗 {enemy.config["name"]}，獲得 {reward} 經驗值和 {gold} 金幣'
                   + (f'！提升 {levels} 級' if levels else ''))
        combat = self.combat_skills
        inventory = self.get_item_service().inventory
        if inventory.record_hunter_kill():
            self.player_menu.inventory_panel.manager.reload()
            message += '，獲得獵人勳章'
        if enemy.config.get('tier') == 'elite':
            count = inventory.record_elite_challenge(player_level, enemy.level)
            if count == 3:
                self.player_menu.inventory_panel.manager.reload()
                message += '，獲得挑戰者勳章'
            elif count:
                message += f'，挑戰者勳章進度 {count}/3'
        roll = roll_equipment(combat.snapshot['player']['class_id'],
                           combat.stats()['loot_bonus'], combat.rng,
                           elite=enemy.config.get('tier') == 'elite', enemy_level=enemy.level)
        if roll:
            item_id = inventory.add_rolled_equipment(roll)
            if item_id:
                self.player_menu.inventory_panel.manager.reload()
                message += f'，獲得 {inventory.get_item_info(item_id)["name"]}'
            else:
                message += '，背包已滿，未拾取裝備'
        quests = self.npc_shop.quests
        if self.map_id == 'ancient_ruins' and not quests.get('ancient_ruins_cleared'):
            ward = enemy.ruins_ward
            flag = f'ruins_ward_{ward}'
            if ward in RUINS_WARDS and not quests.get(flag):
                count, _ = ruins_ward_status({**quests, flag: True})
                if count == len(RUINS_WARDS):
                    self.npc_shop.save_quest_flag(flag, 'ancient_ruins_cleared')
                    message += '。三道封印已解除，北門開啟。'
                else:
                    self.npc_shop.save_quest_flag(flag)
                    message += f'。{RUINS_WARDS[ward]}封印已解除（{count}/{len(RUINS_WARDS)}）'
        self.player_world.show_message(message, 4.0)

    def _build_npc_preload_queue(self):
        """Build unique pose-aware preload tasks for the current map.

        Standing NPCs need a four-direction atlas. Seated NPCs need their
        dedicated seated PNG, with the chair as the authoritative direction
        source. This deliberately avoids asking a seated-only NPC for a
        standing atlas.
        """
        tasks = []
        seen = set()
        for npc in self.map_data.get('npcs', []):
            pose = npc.get('pose', 'stand')
            if pose == 'sit':
                seat = self.npc_shop.seat_for_npc(npc)
                direction = seat['facing']
            elif pose in ('stand', 'roam'):
                # 'roam' is a behavior/pose label for a standing NPC; it still
                # uses the same four-direction standing atlas as 'stand'.
                pose = 'stand'
                direction = 'down'  # Direction is stored in the atlas, not in the cache key.
            else:
                raise ValueError(f"NPC {npc.get('id', '<unknown>')} 的姿勢不受支援：{pose}")
            task = (npc['sprite'], pose, direction)
            if task not in seen:
                seen.add(task)
                tasks.append(task)
        return tasks

    def ensure_map_loaded(self):
        """Load a map and its NPC sprites over multiple browser frames."""
        if self.map_loaded:
            return True
        # Do not repeatedly decode a broken asset every frame. The error
        # screen remains responsive; R performs an explicit retry.
        if self._load_error:
            return False
        try:
            if self._loading_map_ref is not self.map_data:
                self.map_renderer.begin_load(self.map_data)
                self._loading_map_ref = self.map_data
                # Warm the correct asset for each active pose. A seated-only
                # character must never be sent through the standing atlas API.
                self._loading_npc_queue = self._build_npc_preload_queue()
                self._loading_npc_total = len(self._loading_npc_queue)
                self._loading_npc_done = 0
            if self.map_renderer.loading:
                self.map_renderer.step_load()
                return False
            if self._loading_npc_queue:
                task = self._loading_npc_queue.pop(0)
                self.npc_shop.sprites.preload(*task)
                self._loading_npc_done += 1
                return False
            self.map_loaded = True
            audio = getattr(self.ctx, 'audio', None)
            if audio is not None:
                region = {'runestone_meadow': 'meadow', 'ancient_ruins': 'ruins',
                          'gatekeeper_vault': 'ruins', 'trial_tower': 'observatory',
                          'trial_observatory': 'observatory'}.get(self.map_id, 'academy')
                audio.play_music(self.root / 'assets/audio/bgm' / f'{region}_loop.wav')
            self._loading_map_ref = None
            self._load_error = ""
            return True
        except Exception as exc:
            import traceback
            traceback.print_exc()
            self._load_error = f"載入失敗：{type(exc).__name__}: {exc}"
            return False

    def draw_loading(self, screen):
        """Always show a live loading/error state instead of a frozen last frame."""
        screen.fill((24, 27, 46))
        font = self.ctx.font_medium
        small = self.ctx.font_small
        label = self.map_data.get('name', '新場景')
        if self._load_error:
            lines = ['場景載入異常', self._load_error[:65], '按 R 重試，Esc 返回主選單']
        else:
            map_progress = self.map_renderer.load_progress
            total_assets = self._loading_npc_total
            done_assets = self._loading_npc_done
            percent = int(100 * (map_progress * 0.8 + (done_assets / max(1,total_assets)) * 0.2))
            lines = ['正在載入：' + label, f'地圖與 NPC 素材 {min(percent,100)}%',
                     '按 Esc 可以返回主選單']
        for idx, line in enumerate(lines):
            rendered = (font if idx == 0 else small).render(line, True, (244, 227, 197))
            screen.blit(rendered, rendered.get_rect(center=(screen.get_width()//2,
                                                            screen.get_height()//2 - 55 + idx*48)))

    def draw(self):
        if self._draw_error:
            self.draw_recovery_screen()
            return
        try:
            self._draw_game_world()
        except Exception as exc:
            # In a browser a draw exception otherwise kills the async loop and
            # leaves the last frame on screen, which looks like a hard freeze.
            import traceback
            traceback.print_exc()
            # pygame.error can have an empty string; include the exact stage
            # and exception repr so we never lose the actionable cause.
            detail=str(exc).strip() or repr(exc)
            self._draw_error = f"{self._draw_stage}: {type(exc).__name__}: {detail}"
            self._last_draw_traceback = traceback.format_exc()
            print("[DRAW FAILED]", self.map_id, self._draw_error, flush=True)
            self.draw_recovery_screen()

    def draw_recovery_screen(self):
        """A render error must not trap the user on an unusable frozen frame."""
        screen=self.ctx.screen
        screen.fill((30, 27, 50))
        lines=('畫面繪製發生錯誤', self._draw_error[:90],
               '按 R 重新繪製；Esc 返回主選單')
        for idx,line in enumerate(lines):
            rendered=self.ctx.font_small.render(line,True,(248,218,187))
            screen.blit(rendered,rendered.get_rect(
                center=(screen.get_width()//2, 260+idx*55)))

    def _draw_game_world(self):
        ctx = self.ctx
        screen = ctx.screen
        if not self.map_loaded:
            self.draw_loading(screen)
            return

        screen.fill((20, 25, 30))

        # 依序繪製地圖圖層
        self._draw_stage = "ground"
        self.map_renderer.draw_ground(
            screen, self.camera
        )

        self._draw_stage = "map objects"
        self.map_renderer.draw_objects(
            screen, self.camera
        )
        self._draw_stage = "map decals"
        self.map_renderer.draw_decals(screen, self.camera)

        # 前景遮擋層
        # 玩家繪製於物件與前景之間
        # 角色依腳部座標排序：走到 NPC 前方時會自然遮住對方。
        # V9.8.99: the caster is rendered ONCE, between shield/aura back-layer
        # and the forward-facing slash/projectile layer. Both passes consume the
        # exact same original actor action state, camera and combat events.
        actor_visual=self.player.actor_visual_state()
        self._draw_stage = "enemy ground warnings"
        self.enemy_renderer.draw_telegraphs(screen,self.camera,self.enemy_system)
        self._draw_stage = "character skill back-layer"
        self.combat_render.draw_underlay(screen,self.camera,
            self.combat_skills.visual_actions,self.player.rect.center,
            self.combat_skills.buffs,self.player.controller.direction,actor_visual)
        self._draw_stage = "NPC/chair/actor occlusion"
        self.npc_shop.draw_npcs(screen, include_player=True)
        # Entity sprites and telegraphs use world coordinates + the same camera.
        self._draw_stage = 'enemy entities and warning cues'
        if self.gatekeeper:
            self.gatekeeper_art.draw(screen, self.camera, self.gatekeeper)
            self.gatekeeper.draw_status(screen, self.ctx.font_small)
        self.enemy_renderer.draw(screen,self.camera,self.enemy_system)
        if self.map_id == 'ancient_ruins' and not self.npc_shop.quests.get('ancient_ruins_cleared'):
            for enemy in self.enemies:
                ward = enemy.ruins_ward
                if enemy.alive and ward in RUINS_WARDS and not self.npc_shop.quests.get(f'ruins_ward_{ward}'):
                    x, y = self.camera.world_to_screen(enemy.x, enemy.y)
                    label = ctx.font_small.render(f'◆ {RUINS_WARDS[ward]}封印 · Lv.{enemy.level}',
                                                  True, (255, 225, 133))
                    box = label.get_rect(midbottom=(x, y - 112)).inflate(18, 8)
                    draw_etched_panel(screen, box, edge=8)
                    screen.blit(label, label.get_rect(center=box.center))
        if self.lantern_wolf:
            self.lantern_wolf.draw(screen, self.camera, ctx.draw_text, ctx.font_small, self.enemy_system)
        self._draw_stage = "character skill front-layer"
        self.combat_render.draw_effects(screen, self.camera, self.combat_skills.effects,
            self.combat_skills.visual_actions, self.player.rect.center,
            self.combat_skills.buffs, self.player.controller.direction,actor_visual)
        self._draw_stage = "map foreground"
        self.map_renderer.draw_foreground(
            screen, self.camera
        )
        self._draw_stage = "player transparency overlay"
        self.npc_shop.draw_player_transparency_overlay(screen)
        # Keep interaction markers / collision debug on top of world actors.
        for point in self.map_data.get('story_points', ()):
            x, y = self.camera.world_to_screen(*point['position'])
            read = self.npc_shop.quests.get(point['flag'])
            label = f"{point['label']}・已查閱" if read else f"E　{point['label']}"
            ctx.draw_text(label, ctx.font_small, (251, 226, 166), round(x), round(y)-16)
        if self.mirror_decoy and self.mirror_decoy.active:
            decoy = self.mirror_decoy
            if decoy.appearance is None:
                self.combat_render.draw_generated_effect(screen, self.camera, 'mirror_step',
                                                         decoy.position, 96, feet=True)
            else:
                position = self.camera.world_to_screen(*decoy.position)
                screen.blit(decoy.appearance, decoy.appearance.get_rect(center=position))
        from systems.combat_skills import target_position
        for mark in self.combat_skills.weapon_marks.values():
            position = target_position(mark['target'])
            if position is not None:
                self.combat_render.draw_generated_effect(
                    screen, self.camera, mark['type'], (position[0], position[1]-40), 23)
        self._draw_field_effects(screen)
        self._draw_stage = "player interaction overlay"
        self.player_world.draw(screen, include_player=False)

        # ----------------------------------
        # 返回主選單按鈕
        # ----------------------------------

        mouse = pygame.mouse.get_pos()
        hovered = self.back_button.collidepoint(mouse)

        draw_etched_panel(screen, self.back_button, selected=hovered, edge=12)

        ctx.draw_text(
            "返回主選單",
            ctx.font_small,
            (245, 240, 255),
            self.back_button.centerx,
            self.back_button.centery
        )

        # ----------------------------------
        # 地圖資訊
        # ----------------------------------

        draw_etched_panel(screen, self.info_panel, edge=14)

        ctx.draw_text(
            self.map_data["name"],
            ctx.font_small,
            (245, 225, 170),
            self.info_panel.centerx,
            108
        )

        ctx.draw_text(
            self._chapter_label(),
            ctx.font_small,
            (210, 215, 235),
            self.info_panel.centerx,
            140
        )
        self.draw_shortcut_hint(screen)
        self.combat_render.draw_hud(screen, self.combat_skills, self.ctx.font_small,
                                    self.npc_shop.quests)
        if not self.player_menu.opened and not self.npc_shop.shop and not self.npc_shop.dialogue:
            self.quickbar.draw(screen)
        # 地圖與場景繪製完成後，顯示玩家介面
        self._draw_stage = f"player menu tab {self.player_menu.tab}"
        self.player_menu.draw()
        self._draw_stage = "NPC dialogue/shop panel"
        self.npc_shop.draw_overlay(screen)
        if self.wolf_story_page is not None:
            self._draw_lantern_story(screen)

    def _chapter_label(self):
        if self.map_id == 'ancient_ruins' and not self.npc_shop.quests.get('ancient_ruins_cleared'):
            count, _ = ruins_ward_status(self.npc_shop.quests)
            return f'解除封印 {count}/{len(RUINS_WARDS)}'
        if self.trial_tower:
            trial = self.trial_tower
            if trial.complete:
                return '試煉完成'
            if trial.wave:
                return f'第 {trial.wave} / {len(trial.waves)} 波'
        return self.map_data.get("chapter", "第一章：魔法學院")

    def shortcut_button_rect(self):
        return pygame.Rect(self.ctx.screen.get_width() - 160, 12, 146, 34)

    def draw_shortcut_hint(self, screen):
        """右上角可收合的操作說明，避免遮住入口標記。"""
        if self.player_menu.opened:
            return
        font = self.ctx.font_small
        btn = self.shortcut_button_rect()
        draw_etched_panel(screen, btn, selected=self.shortcut_hint_open, edge=10)
        label = font.render("操作提示  -" if self.shortcut_hint_open else "操作提示  +", True, (255, 234, 191))
        screen.blit(label, label.get_rect(center=btn.center))
        if not self.shortcut_hint_open:
            return
        rows = ["WASD / 方向鍵  移動", "E  互動    I  背包", "C  角色    K  技能", "Q 朝面向發射魔法彈   Z/X/V/B 職業技能", "M 地圖    Tab 選單", "1～6 使用右下快捷道具", "Esc 返回"]
        rendered = [font.render(row, True, (238, 235, 223)) for row in rows]
        width = max(item.get_width() for item in rendered) + 26
        panel = pygame.Rect(screen.get_width() - width - 14, 52, width, 12 + len(rows) * 28)
        draw_etched_panel(screen, panel, edge=10)
        for i, item in enumerate(rendered):
            screen.blit(item, (panel.x + 13, panel.y + 7 + i * 28))

    def _game_key(self, key):
        """One keyboard route for physical KEYDOWN and browser state polling."""
        if self.wolf_story_page is not None:
            if key in (pygame.K_e, pygame.K_RETURN):
                from systems.lantern_wolf import STORY

                self.wolf_story_page += 1
                if self.wolf_story_page >= len(STORY):
                    if self.get_item_service().inventory.finish_lantern_wolf_story():
                        self.player_menu.inventory_panel.manager.reload()
                        self.player_world.show_message('完成《最後一盞燈》，獲得尋燈人勳章', 4.0)
                    self.wolf_story_page = None
            return True
        if self.npc_shop.shop or self.npc_shop.dialogue:
            self.npc_shop.handle_key(key)
            return True
        if self.player_menu.opened:
            return bool(self.player_menu.handle_key(key))
        if self.gatekeeper and self.gatekeeper.boss.ultimate_started:
            return True  # The forced-bind sequence must finish before world actions resume.
        if self.wolf_fear > 0 and key in (pygame.K_q, pygame.K_z, pygame.K_x, pygame.K_v,
                                         pygame.K_b, pygame.K_g, pygame.K_t):
            self.player_world.show_message('恐懼中，無法施放技能', 1)
            return True
        if key == pygame.K_t:
            self._cast_mirror_step()
            return True
        # Active skills are dispatched only in normal world mode.
        if key in (pygame.K_q, pygame.K_z, pygame.K_x, pygame.K_v, pygame.K_b, pygame.K_g):
            sid = self.combat_skills.shortcuts().get(pygame.key.name(key))
            if sid:
                p=self.player.rect.center
                facing=self.player.controller.direction
                dx,dy=FACING_VECTORS.get(facing,(0,1))
                aim=(p[0]+dx,p[1]+dy)
                success=self.combat_skills.cast(sid,aim=aim,position=p,
                    obstacles=self.enemy_system.terrain,targets=self.combat_targets())
                if success:
                    if self.lantern_wolf:
                        self.lantern_wolf.observe_cast()
                    sound = {'melee_empowered_slash':'spell_blade.wav',
                             'balanced_slash':'spell_blade.wav',
                             'balanced_arrow':'spell_arrow.wav',
                             'ranged_explosive_bolt':'spell_staff.wav',
                             'ranged_meteor':'spell_staff.wav'}.get(sid, 'magic_chime.wav')
                    self._play_game_sound(sound)
                    if self.gatekeeper:
                        self.gatekeeper.observe_cast(sid, self.combat_skills.skills[sid]['kind'])
                    self.player.form=self.combat_skills.form
                    # Shared combat clock: haste affects melee action and
                    # impact cue together; no separate guessed actor duration.
                    visual_seconds=None
                    if sid=='balanced_slash':
                        visual_seconds=self.combat_skills.action_lock
                    dx, dy = self.combat_skills.direction
                    pose_aim = (p[0] + dx * 250, p[1] + dy * 250)
                    self.player.play_skill_animation(sid, aim=pose_aim,
                        form=self.combat_skills.form, duration_override=visual_seconds,
                        speed_multiplier=self.combat_skills.cast_speed_multiplier())
                else:
                    self.player_world.show_message(self.combat_skills.notice)
                return True
            return False
        if key in self.quickbar.KEYS:
            self.quickbar.use(key-pygame.K_1)
            return True
        if key == pygame.K_TAB:
            self.player_menu.open()
            return True
        shortcuts = {pygame.K_c: 0, pygame.K_i: 1,
                     pygame.K_k: 2, pygame.K_m: 4, pygame.K_h: 5}
        if key in shortcuts:
            self.player_menu.open(shortcuts[key])
            return True
        if key == pygame.K_ESCAPE:
            # 在世界畫面按 Esc 顯示選單，不返回標題畫面。
            self.player_menu.open(-1)
            return True
        if key == pygame.K_e:
            # World interaction first when next to a door. Give feedback even
            # when the key was received OUTSIDE the actual approach zone.
            if self.player_world.find_nearby_exit() is not None:
                result = self.player_world.interact()
                if result is False:
                    self.player_world.show_message("入口互動失敗，請再按 E", 2.5)
            elif not self._read_story_point() and not self.npc_shop.interact():
                if self.map_id == "academy_entrance":
                    self.player_world.show_message(
                        "E 鍵已收到：請走到大廳木門前的紫色地毯", 2.8)
                else:
                    self.player_world.show_message(
                        "E 鍵已收到：請靠近人物或入口", 2.2)
            return True
        return False

    def _cast_mirror_step(self):
        from systems.enemy_collision import first_block

        combat = self.combat_skills
        player = combat.progress.reload()
        if 'star_resonance' not in player['hidden_skills']:
            self.player_world.show_message('尚未學會幻步分身')
            return
        if (player['hp'] <= 0 or player['mp'] < 12 or not self.player.controller.enabled
                or combat.action_lock > 0 or combat.cooldowns.get('mirror_step', 0) > 0):
            self.player_world.show_message('目前無法施放幻步分身')
            return
        rect = self.player.rect
        start = pygame.Vector2(rect.center)
        facing = self.player.controller.direction
        offset = pygame.Vector2(FACING_VECTORS.get(facing, (0, 1))) * 180
        obstacles = (self.player_world.get_obstacles() + self.player_world.get_extra_movement_obstacles()
                     + self.npc_shop.npc_obstacles() + [enemy.rect for enemy in self.enemies if enemy.alive])
        if self.gatekeeper:
            obstacles.append(self.gatekeeper.rect)
        fraction = first_block(start, start+offset, obstacles, 'move', rect.width/2, rect.height/2)
        if fraction is not None:
            offset *= max(0, fraction - .02)
        bounds = pygame.Rect(0, 0, self.map_data['width'], self.map_data['height'])
        landing = rect.copy()
        landing.center = tuple(map(round, start + offset))
        if offset.length() < 8 or not bounds.contains(landing) or landing.collidelist(obstacles) >= 0:
            self.player_world.show_message('幻步落點受阻')
            return
        player['mp'] -= 12
        combat.progress.save()
        combat.refresh()
        combat.cooldowns['mirror_step'] = 8
        appearance = pygame.Surface((192, 192), pygame.SRCALPHA)
        self.player.draw(appearance, (rect.centerx - 96, rect.centery - 96))
        appearance.fill((145, 215, 255, 175), special_flags=pygame.BLEND_RGBA_MULT)
        self.mirror_decoy = MirrorDecoy(rect.center, appearance=appearance)
        self.player.controller.teleport(*landing.center)
        self.player.play_skill_animation('mirror_step', duration_override=.32)
        combat.add_directional_burst('mirror_departure', start, facing, .43, 126)
        combat.add_directional_burst('mirror_landing', landing.center, facing, .43, 126)
        self.player_world.show_message('幻步分身', 1.5)

    def _use_field_item(self, item_id, inventory):
        from systems.enemy_collision import line_clear

        combat = self.combat_skills
        player = combat.progress.reload()
        if player['hp'] <= 0 or (self.gatekeeper and self.gatekeeper.boss.ultimate_started):
            return inventory._fail('目前無法使用道具')
        if item_id in self.field_effects:
            return inventory._fail('道具效果仍在持續')
        origin = pygame.Vector2(self.player.rect.center)
        target = origin
        affected = []
        if item_id == 'frost_vial':
            aim = pygame.Vector2(self.camera.screen_to_world(*pygame.mouse.get_pos()))
            offset = aim - origin
            target = origin + offset.clamp_magnitude(300)
            bounds = pygame.Rect(0, 0, self.map_data['width'], self.map_data['height'])
            if (not bounds.collidepoint(target)
                    or not line_clear(origin, target, self.enemy_system.terrain, 'projectile')):
                return inventory._fail('投擲路線受阻')
            affected = [enemy for enemy in self.enemies if enemy.alive
                        and target.distance_to(enemy.position) <= 100
                        and line_clear(target, enemy.position, self.enemy_system.terrain, 'aoe')]
        elif item_id == 'mana_sand' and player['mp'] >= player['max_mp']:
            return inventory._fail('魔力已滿')
        elif item_id == 'glimmer_powder' and not any(
                origin.distance_to(point['position']) <= 380
                for point in self.map_data.get('story_points', ())):
            return inventory._fail('附近沒有可調查的線索')
        if not inventory.remove_item(item_id, 1):
            return False
        self._play_game_sound("field_item.wav")
        durations = {'dusk_charm': 4, 'frost_vial': 3, 'mana_sand': 3, 'glimmer_powder': 20}
        self.field_effects[item_id] = {'remaining': durations[item_id], 'position': tuple(target), 'ticks': 0}
        if item_id == 'dusk_charm':
            combat.buffs[item_id] = {'remaining': 4, 'shield': player['max_hp'] * .12}
        for enemy in affected:
            enemy.slow_until = enemy.animation_clock + 3
        inventory.last_message = f"已使用{inventory.get_item_info(item_id)['name']}"
        return True

    def _update_field_effects(self, dt):
        for item_id, effect in tuple(self.field_effects.items()):
            effect['remaining'] -= dt
            if item_id == 'mana_sand':
                ticks = min(3, int(3 - effect['remaining'] + 1e-8))
                if ticks > effect['ticks']:
                    progress = self.combat_skills.progress
                    player = progress.reload()
                    player['mp'] = min(player['max_mp'], player['mp'] + 5 * (ticks - effect['ticks']))
                    progress.save()
                    self.combat_skills.refresh()
                    effect['ticks'] = ticks
            if effect['remaining'] <= 1e-8:
                del self.field_effects[item_id]

    def _draw_field_effects(self, screen):
        for item_id, effect in self.field_effects.items():
            if item_id not in self.field_images:
                path = self.root / 'assets/items/effects' / f'{item_id}.png'
                image = pygame.image.load(str(path)).convert_alpha()
                size = {'frost_vial': 200, 'glimmer_powder': 50}.get(item_id, 96)
                self.field_images[item_id] = pygame.transform.smoothscale(image, (size, size))
            image = self.field_images[item_id]
            if item_id == 'glimmer_powder':
                positions = [point['position'] for point in self.map_data.get('story_points', ())
                             if pygame.Vector2(effect['position']).distance_to(point['position']) <= 380]
            elif item_id == 'frost_vial':
                positions = [effect['position']]
            else:
                if item_id == 'dusk_charm' and not self.combat_skills.buffs.get(item_id, {}).get('shield'):
                    continue
                positions = [self.player.rect.midtop]
            for position in positions:
                screen.blit(image, image.get_rect(center=self.camera.world_to_screen(*position)))

    def _read_story_point(self):
        position = self.player.rect.center
        for point in self.map_data.get('story_points', ()):
            if pygame.Vector2(position).distance_to(point['position']) > 84:
                continue
            if not self.npc_shop.quests.get(point['flag']):
                self.npc_shop.save_quest_flag(point['flag'])
            self.player_world.show_message(point['text'], 7.0)
            return True
        return False

    def _poll_keyboard(self):
        """Restore V9.2 browser fallback without double-dispatching keys.

        Rising edges only; a KEYDOWN already routed in the current frame
        suppresses the matching edge. KEYUP of E must not interact twice.
        """
        watched = (pygame.K_TAB, pygame.K_ESCAPE, pygame.K_c, pygame.K_i,
                   pygame.K_k, pygame.K_m, pygame.K_h, pygame.K_e,
                   pygame.K_RETURN, pygame.K_SPACE, pygame.K_UP, pygame.K_DOWN,
                   pygame.K_w, pygame.K_s, pygame.K_u, pygame.K_BACKSPACE,
                   pygame.K_1, pygame.K_2, pygame.K_3,
                   pygame.K_4, pygame.K_5, pygame.K_6,
                   pygame.K_LEFT, pygame.K_RIGHT,
                   pygame.K_q, pygame.K_z, pygame.K_x, pygame.K_v, pygame.K_b,
                   pygame.K_g, pygame.K_t, pygame.K_r)
        state = pygame.key.get_pressed()
        current = {key for key in watched if state[key]}
        for key in current - self._previous_game_keys - self._handled_key_events:
            self._game_key(key)
            if key == pygame.K_e:
                self._e_keydown_seen = True
        self._previous_game_keys = current
        self._handled_key_events.clear()

    def update(self, dt):
        # V9.8.64: use the exact same clamped game-clock increment for combat
        # cue crossing and visual frame advancement. A browser tab stall must
        # not advance the character artwork twice as far as the damage timer.
        dt=max(0.0,min(float(dt),.1))
        # Important: do not start gameplay or NPC AI against a half-loaded map.
        if not self.map_loaded:
            self.ensure_map_loaded()
            return
        self._poll_keyboard()
        if not self.map_loaded or self.wolf_story_page is not None:
            return
        # Synchronize the keyframe's actual hit origin with the character
        # position SHOWN by this same rendered frame, after movement/collision.
        # Otherwise a moving attacker would hit from their previous location.
        # AGI speed bonuses and balanced combat movement are not attack speed.
        self.player.controller.speed=260*self.combat_skills.speed_multiplier()
        if self.gatekeeper:
            self.player.controller.enabled = not self.gatekeeper.bound
        self.player_world.update(dt)
        # Enemy AI, projectiles and melee collisions share one world-time step.
        # The player is the only target until party mechanics are introduced.
        if not self.player_menu.opened and not self.npc_shop.shop and not self.npc_shop.dialogue:
            self.wolf_fear = max(0, self.wolf_fear - dt)
            if self.lantern_wolf and self.lantern_wolf.hp > 0:
                self.lantern_wolf.update(dt, self)
            decoy = self.mirror_decoy
            self.enemy_system.decoy = decoy
            if self.gatekeeper:
                self.gatekeeper.boss.decoy = decoy
            self.enemy_system.update(dt, self.player.rect.center, self.player.rect,
                player_alive=(self.combat_skills.progress.reload().get('hp',0)>0)
                             if (self.enemies or self.enemy_system.projectiles) else True)
            if (any(enemy.alive and enemy.phase in ('approach', 'telegraph', 'active', 'recover')
                    for enemy in self.enemies)
                    or (self.lantern_wolf and self.lantern_wolf.engaged)):
                self.combat_skills.enter_combat(4.0)
            if self.trial_tower:
                self.trial_tower.update(dt, self)
            if self.gatekeeper:
                self.gatekeeper.update(dt, self.player.rect.center, self.combat_skills)
                self.gatekeeper_art.update(self.gatekeeper)
                if any(event.tag in ('warning', 'ultimate_start') for event in self.gatekeeper.events):
                    self.combat_skills.enter_combat(4.0)
                    self._play_game_sound('boss_warning.wav')
            if decoy and decoy.active:
                decoy.remaining = max(0, decoy.remaining - dt)
            defeat_exit = self.map_data.get('defeat_exit')
            if defeat_exit:
                progress = self.combat_skills.progress
                player = progress.reload()
                if player.get('hp', 0) <= 0:
                    if (self.gatekeeper and self.gatekeeper.retreat_at is not None
                            and self.gatekeeper.boss.elapsed < self.gatekeeper.retreat_at):
                        return
                    self.player_world.transition(defeat_exit)
                    player['hp'] = player['max_hp']
                    player['mp'] = player['max_mp']
                    progress.save()
                    self.combat_skills.refresh()
                    self.player_world.show_message(
                        f'你已撤退至{self.map_data["name"]}，生命與魔力已恢復。', 4.0)
                    return
        self.combat_skills.update(dt,position=self.player.rect.center,
            obstacles=self.enemy_system.terrain,targets=self.combat_targets())
        self._resolve_lantern_wolf()
        if self.gatekeeper and self.gatekeeper.boss.dead:
            self.get_item_service().inventory.grant_gatekeeper_rewards()
            self.combat_skills.progress.gain_exp(1200, gold=350)
            self.combat_skills.refresh()
            self.npc_shop.save_quest_flag('gatekeeper_defeated')
            self.gatekeeper = None
            self.combat_skills.equipment_suppressed = False
            self.player.controller.enabled = True
            self.player_world.show_message('擊敗守門人，獲得鎧甲、技能書、1200 經驗值和 350 金幣。請回大廳向院長回報。', 4.0)
        # The form is a presentation state, never a different player class.
        self.player.form=self.combat_skills.form
        # Battle poses carry the energy weapon IN the hands, replacing the
        # book actor. Returning to exploration restores the original sprite.
        self.player.combat_visual_active=(
            self.combat_skills.in_combat>0 or
            self.player._balanced_combat_visual_remaining>0)
        self.npc_shop.update(dt)
        self._update_field_effects(dt)
        self.quickbar.update(dt)

    def handle_event(self, event):
        if not getattr(self, 'map_loaded', True):
            # Keep the loading error screen usable even when an asset is bad.
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return "title"
                if event.key == pygame.K_r and self._load_error:
                    self._load_error = ""
                    self._loading_map_ref = None
                    self._loading_npc_queue = []
                    self._loading_npc_total = 0
                    self._loading_npc_done = 0
            return None
        if getattr(self, '_draw_error', ''):
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    self._draw_error = ""
                elif event.key in (pygame.K_ESCAPE,pygame.K_BACKSPACE):
                    # If the error originated in a panel, allow the panel to
                    # close and the normal world to recover first.
                    if self.player_menu.opened:
                        self.player_menu.close()
                        self._draw_error = ""
                    else:
                        return "title"
            return None
        if event.type == pygame.KEYDOWN:
            # Some browser/IME layouts expose printable E via unicode while
            # the key identifier varies; normalize it before dispatching.
            key = event.key
            if (key == pygame.K_e or
                    str(getattr(event, "unicode", "")).lower() == "e"):
                key = pygame.K_e
                self._e_keydown_seen = True
            if not getattr(event, "repeat", 0):
                self._handled_key_events.add(key)
                self._game_key(key)
            return None
        if self.wolf_story_page is not None and event.type == pygame.MOUSEBUTTONDOWN:
            return None
        if self.gatekeeper and self.gatekeeper.boss.ultimate_started:
            return None
        if event.type == pygame.KEYUP and event.key == pygame.K_e:
            # If browser focus lost KEYDOWN, use KEYUP as a single fallback.
            if (not self._e_keydown_seen and not getattr(getattr(self, "player_menu", None), "opened", False)
                    and not getattr(getattr(self, "npc_shop", None), "shop", None)
                    and not getattr(getattr(self, "npc_shop", None), "dialogue", None)):
                self._game_key(pygame.K_e)
            self._e_keydown_seen = False
            return None
        # Overlay has priority: dialogue/shop > player menu > game world.
        # 選單開啟時，滑鼠事件交由選單處理。
        if self.npc_shop.shop or self.npc_shop.dialogue:
            self.npc_shop.handle_event(event)
            return None
        if self.player_menu.opened:
            self.player_menu.handle_event(event)
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.quickbar.click(event.pos):
                return None
            if self.shortcut_button_rect().collidepoint(event.pos):
                self.shortcut_hint_open = not self.shortcut_hint_open
                return None
            if self.back_button.collidepoint(event.pos):
                return "title"
            if self.player_world.click_interaction_prompt(event.pos):
                return None
            if self.player_world.click_location_marker(event.pos):
                return None
            if self.player_world.click_exit_artwork(event.pos):
                return None

        return None

    # INVENTORY_SERVICE_INTEGRATION_V1

    def get_item_service(self):
        from systems.item_service import ItemService

        if not hasattr(self, "_item_service"):
            self._item_service = ItemService()

        return self._item_service

    def inventory_snapshot(self):
        return self.get_item_service().refresh()

    def give_player_item(self, item_id, amount=1):
        return self.get_item_service().give_item(
            item_id, amount
        )

    def remove_player_item(self, item_id, amount=1):
        return self.get_item_service().take_item(
            item_id, amount
        )

    def use_player_item(self, item_id):
        return self.get_item_service().use_item(item_id)

    def equip_player_item(self, item_id):
        return self.get_item_service().equip_item(item_id)

    def unequip_player_item(self, slot):
        return self.get_item_service().unequip_item(slot)

    def get_player_resources(self):
        data = self.get_item_service().get_player()
        return {
            "hp": data.get("hp", 0),
            "max_hp": data.get("max_hp", 0),
            "mp": data.get("mp", 0),
            "max_mp": data.get("max_mp", 0)
        }

    def get_player_equipment_bonuses(self):
        return (
            self.get_item_service()
            .get_equipment_bonuses()
        )

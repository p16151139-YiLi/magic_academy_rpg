"""Wave progression for the academy's optional trial."""
import pygame

REWARD_GOLD = 120
REWARD_SKILL_POINTS = 2


class TrialTower:
    def __init__(self, waves, quest_id, *, gold=REWARD_GOLD, skill_points=REWARD_SKILL_POINTS):
        self.waves = waves
        self.quest_id = quest_id
        self.gold = gold
        self.skill_points = skill_points
        self.wave = 0
        self.wait = .8
        self.complete = False

    def update(self, dt, scene):
        if self.complete:
            return
        player = scene.combat_skills.progress.reload()
        if player['hp'] <= 0 or any(enemy.alive for enemy in scene.enemies):
            return
        if self.wave == len(self.waves):
            if player['side_quests'].get(self.quest_id) == 'complete':
                self.complete = True
                scene.player_world.show_message('已完成本次試煉，可從南側返回。', 4.0)
                return
            player['side_quests'][self.quest_id] = 'complete'
            player['gold'] += self.gold
            player['skill_points'] += self.skill_points
            scene.combat_skills.progress.save()
            self.complete = True
            scene.combat_skills.refresh()
            scene.player_world.show_message(
                f'試煉完成！獲得 {self.gold} 金幣及 {self.skill_points} 技能點。', 5.0)
            return

        self.wait -= dt
        if self.wait > 0:
            return
        wave = self.waves[self.wave]
        for entry in wave:
            rect = pygame.Rect(0, 0, *scene.enemy_system.definitions[entry['type']]['hitbox'])
            rect.center = entry['position']
            if rect.colliderect(scene.player.rect):
                return
        scene.enemies.clear()
        scene.enemy_system.projectiles.clear()
        for entry in wave:
            scene.enemy_system.spawn(entry['type'], entry['position'], entry['level'])
        self.wave += 1
        self.wait = 1.5
        scene.player_world.show_message(f'試煉第 {self.wave} 波，共 {len(self.waves)} 波', 3.0)

"""V9.8.61: current profession's skill tree, grouped by shared and role skills.

A player can only see and upgrade skills for their actual saved class; this UI
never offers a profession chooser that could bypass the breakthrough quest.
The independent combat rules and quest unlocks remain in systems/skill_tree.py.
"""
import pygame
from ui.menu_art import draw_etched_panel
from systems.character_progression import CharacterProgression, CLASS_NAMES
from systems.skill_tree import skill_categories, upgrade_status, level_cost
from ui.font_support import load_cjk_font

CANVAS_SIZE = (850, 226)
STATUS = {
    'available': '升級', 'maxed': '已滿級', 'quest_locked': '任務鎖定',
    'no_points': '點數不足', 'wrong_class': '職業不符',
}


class SkillTreePanel:
    def __init__(self):
        self.progress = CharacterProgression()
        self.fonts = {}
        self._snapshot = None
        self.class_id = None
        self.group_index = 0
        self.selected = 0  # Local index inside the current category.
        self.message = ''

    def invalidate(self):
        """Read fresh saved class/levels after selecting a profession or upgrading."""
        self._snapshot = None

    def snapshot(self):
        if self._snapshot is None:
            self._snapshot = self.progress.snapshot()
        return self._snapshot

    def categories(self):
        class_id = self.snapshot()['player']['class_id']
        if class_id != self.class_id:
            self.class_id = class_id
            self.group_index = 0
            self.selected = 0
            self.message = ''
        return skill_categories(class_id)

    def nodes(self):
        """Visible skills in the active class-specific category only."""
        categories = self.categories()
        if not categories:
            return []
        self.group_index = min(max(0, self.group_index), len(categories)-1)
        return categories[self.group_index]['skills']

    @staticmethod
    def node_rect(index):
        return pygame.Rect(8+(index % 3)*281, 65+(index//3)*79, 273, 75)

    @staticmethod
    def tab_rects(count):
        if count <= 0:
            return []
        total_width, gap = 834, 6
        width = (total_width - gap*(count-1)) // count
        return [pygame.Rect(8+i*(width+gap), 32, width if i<count-1 else
                (8+total_width)-(8+i*(width+gap)), 27) for i in range(count)]

    def select_category(self, index):
        categories = self.categories()
        if not 0 <= index < len(categories):
            return False
        if index != self.group_index:
            self.group_index = index
            self.selected = 0
            self.message = ''
        return True

    def _font(self, size):
        if size not in self.fonts:
            self.fonts[size] = load_cjk_font(size)
        return self.fonts[size]

    def _write(self, dst, value, x, y, size, color, max_width=None):
        value = str(value)
        font = self._font(size)
        if max_width is not None:
            while value and font.size(value)[0] > max_width:
                value = value[:-1]
        if value:
            dst.blit(font.render(value, True, color), (int(x), int(y)))

    def learn(self, index):
        nodes = self.nodes()
        if not 0 <= index < len(nodes):
            return False
        skill = nodes[index]
        result = self.progress.upgrade_skill(skill['id'])
        self.invalidate()
        self.selected = index
        label = {
            'upgraded': '升級成功：' + skill['name'],
            'maxed': '此技能已滿級',
            'quest_locked': '先完成新手劇情或職業突破任務',
            'no_points': '技能點不足',
            'wrong_class': '不能學習其他職業技能',
        }
        self.message = label.get(result, '無法升級')
        return result == 'upgraded'

    def handle_click(self, x, y):
        for i, rect in enumerate(self.tab_rects(len(self.categories()))):
            if rect.collidepoint(int(x), int(y)):
                return self.select_category(i)
        for index, skill in enumerate(self.nodes()):
            if self.node_rect(index).collidepoint(int(x), int(y)):
                self.learn(index)
                return True  # A locked skill still displays its explanation.
        return False

    def handle_key(self, key):
        if key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            count = len(self.categories())
            if not count:
                return False
            move = -1 if key == pygame.K_PAGEUP else 1
            return self.select_category((self.group_index+move) % count)
        nodes = self.nodes()
        if not nodes:
            return False
        if key == pygame.K_LEFT:
            self.selected = (self.selected-1) % len(nodes)
        elif key == pygame.K_RIGHT:
            self.selected = (self.selected+1) % len(nodes)
        elif key == pygame.K_UP:
            self.selected = (self.selected-3) % len(nodes)
        elif key == pygame.K_DOWN:
            self.selected = (self.selected+3) % len(nodes)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.learn(self.selected)
        else:
            return False
        return True

    def draw(self, target):
        if target.get_size() != CANVAS_SIZE:
            raise ValueError('技能畫布尺寸錯誤')
        target.fill((0, 0, 0, 0))
        data = self.snapshot()['player']
        categories = self.categories()
        nodes = self.nodes()
        name = CLASS_NAMES.get(data.get('class_id'), data.get('class_name', '未知職業'))
        visible_total = sum(len(g['skills']) for g in categories)
        learned_total = sum(1 for g in categories for s in g['skills']
                            if data.get('skill_levels', {}).get(s['id'], 0) > 0)
        self._write(target, f'{name}｜技能樹', 8, 6, 15, (254, 225, 169), 245)
        self._write(target, f'SP {data.get("skill_points",0)} · 已解鎖 {learned_total}/{visible_total}',
                    252, 7, 13, (193, 231, 199), 240)
        self._write(target, self.message or 'PgUp/PgDn 換類別 · 方向鍵選擇 · Enter 升級',
                    485, 7, 11, (221, 201, 218), 357)

        for i, (category, rect) in enumerate(zip(categories, self.tab_rects(len(categories)))):
            chosen = i == self.group_index
            draw_etched_panel(target, rect, selected=chosen)
            text = f'{category["title"]} ({len(category["skills"])})'
            font = self._font(13)
            label = font.render(text, True, (255, 232, 184) if chosen else (214, 204, 222))
            target.blit(label, label.get_rect(center=rect.center))

        if not nodes:
            self._write(target, '目前職業沒有可顯示的技能', 24, 105, 17, (245, 219, 177))
        for i, skill in enumerate(nodes):
            r = self.node_rect(i)
            state = upgrade_status(data, skill['id'])
            level = data.get('skill_levels', {}).get(skill['id'], 0)
            unlocked, ready = level > 0, state == 'available'
            draw_etched_panel(target, r, selected=i == self.selected or unlocked)
            self._write(target, skill['name'], r.x+10, r.y+7, 15,
                        (250, 225, 177), 175)
            self._write(target, f'Lv.{level}/{skill["max_level"]}',
                        r.x+190, r.y+9, 12, (190, 225, 196), 78)
            self._write(target, skill['description'], r.x+10, r.y+30,
                        12, (218, 210, 226), 252)
            cost = level_cost(data, skill['id'])
            note = ('已學會' if skill['max_level'] == 1 and unlocked else
                    '滿級' if state == 'maxed' else
                    f'下一級 {cost} SP' if cost is not None else
                    '30 級使用守門人技能書' if skill.get('skill_book') else '完成任務後解鎖')
            self._write(target, note, r.x+10, r.y+55, 11,
                        (182, 225, 193) if unlocked else (206, 188, 183), 171)
            button = pygame.Rect(r.x+189, r.y+49, 76, 22)
            draw_etched_panel(target, button, selected=ready)
            label = ('已解鎖' if skill['max_level'] == 1 and unlocked
                     else STATUS.get(state, '不可升級'))
            glyph = self._font(11).render(label, True, (245, 230, 207))
            target.blit(glyph, glyph.get_rect(center=button.center))

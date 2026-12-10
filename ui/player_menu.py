from systems.academy_objective import investigation_step
from ui.menu_art import draw_arcane_star, draw_etched_panel, draw_meter

import pygame
import json
from pathlib import Path

from ui.character_panel import CharacterPanel
from ui.inventory_panel import InventoryPanel
from ui.stat_allocation_panel import StatAllocationPanel
from ui.skill_tree_panel import SkillTreePanel
from ui.font_support import load_cjk_font

ROOT = Path(__file__).resolve().parents[1]


class PlayerMenu:

    TABS = [
        "角色資訊",
        "背包",
        "技能樹",
        "任務日誌",
        "世界地圖",
        "操作說明"
    ]

    def __init__(self, screen, draw_text=None, *, world=None):

        self.screen = screen
        self.draw_text = draw_text
        self.world = world
        self._map_directory = None

        self.opened = False
        self.tab = -1  # -1 is the real six-button parent menu.
        self.hover = -1
        self.home_hover = -1

        self.template = pygame.image.load(
            str(
                ROOT /
                "assets/ui/player_menu/player_menu_template.png"
            )
        ).convert_alpha()

        with open(
            ROOT / "data/ui/controls.json",
            encoding="utf-8"
        ) as f:
            self.controls = json.load(f)

        # The unified stat overview now draws character information directly.
        # Do not allocate an unused second panel/font set on every game entry.
        self.character_info_panel = None
        self.character_panel = CharacterPanel()

        self.inventory_panel = InventoryPanel()
        self.stat_allocation_panel = StatAllocationPanel()
        self.skill_tree_panel = SkillTreePanel()

        self.font_path = str(
            ROOT / "assets/fonts/NotoSansTC-Regular.ttf"
        )

        self.fonts = {}

        self.origin = (0, 0)
        self.scale = 1.0
        self._shade_surface = None
        self._shade_size = None
        self._template_scaled = None
        self._template_scaled_size = None
        self._text_cache = {}
        self._tab_overlay_cache = {}
        self._skill_canvas = None
        self._info_canvas = None
        self._info_target = None

    def font(self, size):

        size = max(10, int(size))

        if size not in self.fonts:
            self.fonts[size] = load_cjk_font(size)

        return self.fonts[size]

    def _cached_text(self, value, size, color):
        key = (str(value), max(10,int(size)), tuple(color))
        image = self._text_cache.get(key)
        if image is None:
            image = self.font(key[1]).render(key[0], True, key[2])
            if len(self._text_cache) >= 384:
                self._text_cache.clear()
            self._text_cache[key] = image
        return image

    def text(
        self,
        value,
        x,
        y,
        size=22,
        color=(240, 230, 205)
    ):

        surf = self._cached_text(value, size, color)

        self.screen.blit(
            surf,
            (int(x), int(y))
        )

    def rect(self, x, y, w, h):

        ox, oy = self.origin
        s = self.scale

        return pygame.Rect(
            round(ox + x * s),
            round(oy + y * s),
            round(w * s),
            round(h * s)
        )

    def set_layout(self):

        sw, sh = self.screen.get_size()

        self.scale = min(
            sw / 1040,
            sh / 620,
            1.0
        )

        self.origin = (
            (sw - 1000 * self.scale) / 2,
            (sh - 580 * self.scale) / 2
        )

    def inventory_rect(self):
        sw, sh = self.screen.get_size()
        scale = min((sw-20)/1100,(sh-14)/620,1.25)
        w,h=round(1100*scale),round(620*scale)
        return pygame.Rect((sw-w)//2,(sh-h)//2,w,h)

    def inventory_back_rect(self):
        r=self.inventory_rect()
        scale=r.width/1100
        return pygame.Rect(r.x+round(28*scale),r.y+round(24*scale),
                           round(142*scale),round(47*scale))

    def open(self, tab=None):
        if tab is not None:
            self.tab = tab
        elif not self.opened:
            self.tab = -1
        self.opened = True
        if self.tab in (-1, 0) and hasattr(self, "stat_allocation_panel"):
            self.stat_allocation_panel.invalidate()
        if self.tab == 2:
            self.skill_tree_panel.invalidate()
        if self.tab == 1:
            self.inventory_panel.closed = False
            self.inventory_panel.back_requested = False
            self.inventory_panel.manager.reload()

    def close(self):
        self.opened = False
        self.tab = -1
        self.inventory_panel.closed = False

    def return_from_inventory(self):
        """Keep the original V9.2 two-action design:

        Back returns to the character/player menu; Close exits to the world.
        Both keyboard and mouse use this single transition.
        """
        self.inventory_panel.back_requested = False
        self.inventory_panel.closed = False
        self.tab = -1
        self.opened = True

    def return_home(self):
        """Back means the six-item parent menu; never jump into character info."""
        self.inventory_panel.back_requested = False
        self.inventory_panel.closed = False
        self.tab = -1
        self.opened = True
        if hasattr(self, "stat_allocation_panel"):
            self.stat_allocation_panel.invalidate()

    def handle_key(self, key):
        if not self.opened:
            return False
        if key == pygame.K_TAB:
            self.close()
            return True
        if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            if self.tab == -1:
                self.close()
            else:
                self.return_home()
            return True
        shortcuts = {pygame.K_c: 0, pygame.K_i: 1,
                     pygame.K_k: 2, pygame.K_m: 4, pygame.K_h: 5}
        if key in shortcuts:
            requested = shortcuts[key]
            if requested == self.tab:
                self.return_home()
            else:
                self.open(requested)
            return True
        if self.tab == 2 and self.skill_tree_panel.handle_key(key):
            self.stat_allocation_panel.invalidate()
            return True
        if self.tab == 1 and self.inventory_panel.handle_key(key):
            if self.inventory_panel.back_requested:
                self.return_home()
            elif self.inventory_panel.closed:
                self.close()
            return True
        return False

    def handle_event(self, event):
        """滑鼠事件僅在玩家介面開啟時處理；鍵盤由 GameScene 發送。"""
        if not self.opened:
            return False

        self.set_layout()

        if self.tab != 1 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect(875, 28, 85, 62).collidepoint(event.pos):
                self.close()
                return True
            if self.tab >= 0 and self.rect(744, 492, 208, 57).collidepoint(event.pos):
                self.return_home()
                return True

        if self.tab == 0 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            destination=self.rect(58,260,880,226)
            if destination.collidepoint(event.pos):
                logical_x=(event.pos[0]-destination.x)*880/max(1,destination.width)
                logical_y=(event.pos[1]-destination.y)*226/max(1,destination.height)
                logical=pygame.event.Event(pygame.MOUSEBUTTONDOWN,{'button':1,
                    'pos':(round(logical_x),round(logical_y))})
                if self.stat_allocation_panel.handle_event(logical):
                    return True

        if self.tab == 2 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            destination=self.rect(75,260,850,226)
            if destination.collidepoint(event.pos):
                logical_x=(event.pos[0]-destination.x)*850/max(1,destination.width)
                logical_y=(event.pos[1]-destination.y)*226/max(1,destination.height)
                self.skill_tree_panel.handle_click(logical_x,logical_y)
                self.stat_allocation_panel.invalidate()
                return True

        if self.tab == 1:
            self.inventory_panel.handle_event(event,self.inventory_rect())
            if self.inventory_panel.back_requested:
                self.return_from_inventory()
            elif self.inventory_panel.closed:
                self.close()
            return True

        if event.type == pygame.MOUSEMOTION:
            self.hover = -1
            self.home_hover = -1
            for i in range(len(self.TABS)):
                rect = self.rect(35 + i * 155, 102, 145, 62)
                if rect.collidepoint(event.pos):
                    self.hover = i
                    break
            if self.tab == -1:
                for i in range(len(self.TABS)):
                    if self._home_card_rect(i).collidepoint(event.pos):
                        self.home_hover = i
                        break
            return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(len(self.TABS)):
                rect = self.rect(35 + i * 155, 102, 145, 62)
                if rect.collidepoint(event.pos):
                    self.open(i)  # Use the same initialization path as keyboard switching.
                    return True
            if self.tab == -1:
                for i in range(len(self.TABS)):
                    if self._home_card_rect(i).collidepoint(event.pos):
                        self.open(i)
                        return True
            return True

        return True

    # The same logical card coordinates are used for drawing, hover and clicks.
    def _home_card_rect(self, index):
        return self.rect(70 + (index % 3) * 293,
                         274 + (index // 3) * 104, 269, 91)

    def draw(self):
        """V9.8.42 player codex: ornamental home, real status, legacy controls.

        Coordinates stay in the 1000x580 logical panel; mouse rectangles
        are unchanged, so keyboard, equipment, inventory, and stat clicks
        retain their existing contracts.
        """
        if not self.opened:
            return
        self.set_layout()
        sw, sh = self.screen.get_size()
        s = self.scale
        ox, oy = self.origin

        if self._shade_size != (sw, sh):
            self._shade_surface = pygame.Surface((sw, sh), pygame.SRCALPHA)
            self._shade_surface.fill((3, 5, 18, 190))
            self._shade_size = (sw, sh)
        self.screen.blit(self._shade_surface, (0, 0))

        # The inventory retains its independent, fully interactive panel.
        if self.tab == 1:
            self.inventory_panel.draw(self.screen, self.inventory_rect())
            return

        template_size = (round(1000 * s), round(580 * s))
        if template_size != self._template_scaled_size:
            self._template_scaled = pygame.transform.scale(self.template, template_size)
            self._template_scaled_size = template_size
        self.screen.blit(self._template_scaled, (round(ox), round(oy)))

        GOLD=(242,204,132)
        LIGHT=(246,234,212)
        DIM=(172,166,194)
        BORDER=(153,115,77)
        def txt(value,x,y,size=20,color=LIGHT):
            glyph=self._cached_text(str(value),max(10,round(size*s)),color)
            self.screen.blit(glyph,(round(ox+x*s),round(oy+y*s)))
        def centered(value,rectangle,size=18,color=LIGHT):
            g=self._cached_text(str(value),max(10,round(size*s)),color)
            self.screen.blit(g,g.get_rect(center=rectangle.center))
        def panel(coords, *, selected=False):
            draw_etched_panel(self.screen, self.rect(*coords), selected=selected,
                              edge=max(5, round(10*s)))
        def line(x1,y1,x2,y2,color=BORDER,width=1):
            rect = self.rect(x1, y1, x2-x1, max(width, y2-y1))
            draw_meter(self.screen, rect, 1.0, color)
        def star(cx, cy, radius=7):
            center = round(ox + cx*s), round(oy + cy*s)
            draw_arcane_star(self.screen, center, max(4, round(2*radius*s)))
        def tiny_bar(x,y,w,value,maximum,color):
            draw_meter(self.screen, self.rect(x,y,w,8), float(value)/max(1.0,float(maximum)), color)

        star(77,55,radius=12)
        txt('冒 險 者 手 冊',106,29,28,(255,219,152))
        txt('MAGIC ACADEMY  /  THE LOST ANCIENT MAGIC',109,65,11,(169,160,186))
        line(526,58,853,58,(93,77,103))
        close=self.rect(875,28,85,62)
        draw_etched_panel(self.screen, close, edge=max(5, round(12*s)))
        centered('關閉 ×',close,17,(255,231,196))

        # Top navigation remains keyboard+mouse addressable at legacy geometry.
        for i,name in enumerate(self.TABS):
            r=self.rect(35+i*155,102,145,62)
            active=i==self.tab
            hover=i==self.hover or (self.tab==-1 and i==self.home_hover)
            draw_etched_panel(self.screen, r, selected=active or hover,
                              edge=max(5, round(12*s)))
            if active:
                draw_meter(self.screen, self.rect(53+i*155,158,108,3), 1.0)
            centered(name,r,17,(255,223,169) if active else (221,213,219))

        heading=self.TABS[self.tab] if self.tab>=0 else '旅程總覽'
        txt(heading,74,198,26,(251,218,154))
        descriptions={-1:'冒險者的成長、裝備與學院紀錄',0:'確認能力、分配點數',
                      2:'魔法技能與成長規劃',3:'追蹤主線與支線',
                      4:'探索學院的各個區域',5:'移動、快捷鍵與互動'}
        txt(descriptions.get(self.tab,''),318,211,14,(192,185,204))
        line(71,238,928,238,(126,100,99))
        star(944,238,5)

        if self.tab==-1:
            # A live profile strip from the existing CharacterProgression data.
            # Do not show fictional abilities, locations or statistics.
            try:
                data=self.stat_allocation_panel.snapshot()
                player=data['player'];stats=data['stats']
                name=str(player.get('name','冒險者'))
                level=int(player.get('level',1))
                gold=int(player.get('gold',0))
                hp=player.get('hp',0);max_hp=stats.get('max_hp',1)
                mp=player.get('mp',0);max_mp=stats.get('max_mp',1)
                exp=player.get('exp',0);max_exp=player.get('exp_to_next_level',1)
            except (OSError, KeyError, ValueError, TypeError):
                name='冒險者';level=1;gold=0
                hp=max_hp=mp=max_mp=exp=max_exp=0
            panel((71,245,857,24))
            label=f'{name[:9]}    Lv.{level}    金幣 {gold}'
            txt(label,83,248,13,(245,224,184))
            txt('HP',425,249,12,(244,171,161))
            tiny_bar(455,252,100,hp,max_hp,(201,86,105))
            txt('MP',567,249,12,(162,187,251))
            tiny_bar(595,252,100,mp,max_mp,(87,148,232))
            txt('EXP',706,249,12,(171,220,173))
            tiny_bar(747,252,164,exp,max_exp,(135,191,120))

            # Six genuine clickable entries (the same rects are used in input).
            names=('角色資訊','背包','技能樹','任務日誌','世界地圖','操作說明')
            subtitles=('狀態  •  屬性配點','道具  •  裝備  •  快捷列',
                       '已開放  •  技能學習','主線進度  •  探索紀錄',
                       '目前位置  •  區域出口','遊戲按鍵  •  操作指引')
            tags=('C','I','K','誌','M','H')
            for i,name in enumerate(names):
                r=self._home_card_rect(i)
                active=i==self.home_hover
                draw_etched_panel(self.screen, r, selected=active,
                                  edge=max(5, round(14*s)))
                cx=83+(i%3)*293
                cy=289+(i//3)*104
                panel((cx,cy,51,55), selected=active)
                star(cx+25,cy+13,7)
                centered(tags[i],self.rect(cx,cy+17,51,33),15,(255,225,160))
                xx=149+(i%3)*293
                yy=287+(i//3)*104
                txt(name,xx,yy,19,(254,229,184))
                txt(subtitles[i],xx,yy+35,13,(188,187,205))

        elif self.tab==0:
            # Existing attribute widget owns *all* upgrade hit geometry.
            if self._info_canvas is None:
                self._info_canvas=pygame.Surface((880, 226), pygame.SRCALPHA)
            self._info_canvas.fill((0,0,0,0))
            self.stat_allocation_panel.draw(self._info_canvas,
                                            pygame.Rect(0,0,880,226))
            dest=self.rect(58,260,880,226)
            scaled=(self._info_canvas if dest.size==(880,226) else
                    pygame.transform.scale(self._info_canvas,dest.size))
            self.screen.blit(scaled,dest.topleft)

        elif self.tab==2:
            if self._skill_canvas is None:
                self._skill_canvas=pygame.Surface((850,226),pygame.SRCALPHA)
            self.skill_tree_panel.draw(self._skill_canvas)
            destination=self.rect(75,260,850,226)
            scaled=(self._skill_canvas if destination.size==(850,226) else
                    pygame.transform.scale(self._skill_canvas,destination.size))
            self.screen.blit(scaled,destination.topleft)

        elif self.tab==5:
            for i,(key,description) in enumerate(self.controls):
                col,row=i//5,i%5
                xx=70+col*435;yy=269+row*42
                panel((xx,yy,416,37))
                txt(key,xx+12,yy+8,15,(248,211,144))
                txt(description,xx+180,yy+8,13,(228,223,235))
        elif self.tab == 3:
            data = self.stat_allocation_panel.snapshot()['player']
            flags = data.get('skill_quest_flags', {})
            world = self.world.npc_shop.quests if self.world else {}
            challenge = self.inventory_panel.manager
            challenge.reload()
            elite_kills = challenge.data.get('elite_challenge_kills', 0)
            milestones = (
                ('新手訓練', flags.get('beginner_complete')),
                ('職業突破', flags.get('breakthrough', {}).get(data.get('class_id'))),
                ('清理遺跡外庭', world.get('ancient_ruins_cleared')),
                ('擊敗守門人', world.get('gatekeeper_defeated')),
                ('遺跡篇・回報艾德溫院長', self.world and self.world.npc_shop.ruins_chapter_complete),
                ('星圖調查回報', world.get('star_chart_returned')),
                (f'挑戰者勳章・越級擊敗菁英 {elite_kills}/3', elite_kills >= 3),
            )
            for i, (name, done) in enumerate(milestones):
                x, y = 72 + (i // 4) * 433, 253 + (i % 4) * 49
                panel((x, y, 416, 42), selected=bool(done))
                txt(name, x + 14, y + 10, 16)
                txt('已完成' if done else '未完成', x + 320, y + 10, 15,
                    (174, 223, 185) if done else DIM)

            status, objective = investigation_step(world)
            panel((505, 400, 416, 42), selected=status == '已完成')
            txt(f'古代魔法調查　{status}', 519, 402, 15, GOLD)
            txt(objective, 519, 421, 14)

            hunter_kills = challenge.data.get('hunter_kills', 0)
            panel((72, 450, 849, 36), selected=hunter_kills >= 99)
            txt(f'獵人勳章　擊敗怪物 {hunter_kills}/99', 86, 459, 16)
            if challenge.data.get('lantern_wolf_story_read'):
                txt('最後一盞燈・霧棲村', 515, 459, 16, GOLD)

        elif self.tab == 4:
            if self._map_directory is None:
                maps = (json.loads(path.read_text(encoding='utf-8'))
                        for path in sorted((ROOT / 'data/maps').glob('*.json')))
                self._map_directory = {entry['id']: entry['name'] for entry in maps}
            current = self.world.map_id if self.world else None
            neighbors = {entry['target'] for entry in self.world.map_manager.get_exits()} if self.world else set()
            for i, (map_id, name) in enumerate(self._map_directory.items()):
                x, y = 72 + (i // 6) * 433, 251 + (i % 6) * 38
                panel((x, y, 416, 34), selected=map_id == current)
                txt(name, x + 14, y + 6, 15)
                if map_id == current or map_id in neighbors:
                    label = '目前位置' if map_id == current else '相鄰出口'
                    txt(label, x + 320, y + 6, 14, GOLD)

        if self.tab>=0:
            back=self.rect(744,492,208,57)
            draw_etched_panel(self.screen, back, edge=max(5, round(12*s)))
            centered('返回選單',back,18,(255,235,199))
            txt('ESC 返回   ·   TAB 關閉',74,513,14,(184,179,201))
        else:
            txt('TAB 關閉   /   ESC 返回遊戲',75,507,14,(195,187,211))
            txt('ADVENTURER  •  MAGICAL CODEX',617,535,11,(171,159,183))

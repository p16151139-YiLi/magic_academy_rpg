"""Headless SDL font coverage and actual text bounds for the player menu.
Must run after Colab font installation. Fails deployment if Chinese is missing.
"""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import pygame
from ui.font_support import FONT_PATH, load_cjk_font
from ui.player_menu import PlayerMenu

assert FONT_PATH.is_file() and FONT_PATH.stat().st_size > 100_000, '發布前必須取得繁中文字型'
pygame.init()
try:
    font=load_cjk_font(19)
    characters='繁體中文學院冒險背包世界地圖操作說明關閉'
    assert all(glyph is not None for glyph in font.metrics(characters)), '繁中文字型仍有缺字'
    for sz in ((1280,720),(960,540)):
        screen=pygame.display.set_mode(sz)
        menu=PlayerMenu(screen)
        menu.open()
        menu.draw()
        assert menu.opened
        scale=menu.scale
        assert menu.rect(0,0,1000,580).colliderect(screen.get_rect())
        assert menu.rect(0,0,1000,580).right<=sz[0] and menu.rect(0,0,1000,580).bottom<=sz[1]
        for name in menu.TABS:
            # Buttons must have actual rendered text narrower than their clickable frame.
            assert load_cjk_font(max(10,round(17*scale))).size(name)[0] < round(137*scale),(name,sz)
        subtitles=('狀態  •  屬性配點','道具  •  裝備  •  快捷列',
                   '魔法研究  •  規劃中','任務紀錄  •  規劃中',
                   '區域資訊  •  規劃中','遊戲按鍵  •  操作指引')
        for label,subtitle in zip(menu.TABS,subtitles):
            f1=load_cjk_font(max(10,round(19*scale)))
            f2=load_cjk_font(max(10,round(13*scale)))
            assert f1.size(label)[0] <= round(189*scale),(label,sz)
            assert f2.size(subtitle)[0] <= round(190*scale),(subtitle,sz)
        for tab in range(6):
            menu.open(tab); screen.fill((16,17,30)); menu.draw()
    print('PASS V9.8.43: CJK glyph metrics, card/button text widths, 7 menu pages at both resolutions')
finally:
    pygame.quit()

# 작업 표시줄: 시작 단추, 검색 상자, 작업 보기, 고정·실행 중인 프로그램, 알림 영역, 시계
import time
import gfx
import settings
import sound
from config import *

SEARCH_W = {'box': 344, 'icon': 48, 'hidden': 0}
BTN_W = 48
PINNED = ['explorer', 'browser']
ICON_OF = {'explorer': 'explorer', 'browser': 'browser', 'notepad': 'notepad', 'paint': 'paint', 'vscode': 'vscode',
           'kakao': 'kakao', 'terminal': 'terminal', 'settings': 'settings'}


class Taskbar:
    def __init__(self):
        self.hover = None
        self.pressed = None
        self.usb_locked = True
        self.online = False
        self.eaten = set()             # 블랙홀이 뜯어 간 단추 (빈 홈만 남는다)

    def contains(self, mx, my):
        return my < TASKBAR_H

    def apps(self, wm):
        groups = list(PINNED)
        for win in wm.windows:
            if win.app.taskbar and win.app.group not in groups:
                groups.append(win.app.group)
        return groups

    def zones(self, wm):
        z, x = [], 0
        for name, w in (('start', BTN_W), ('search', SEARCH_W[settings.get('search_mode')]),
                        ('taskview', BTN_W if settings.get('taskview_button') else 0)):
            if w:
                z.append((name, x, w))
                x += w
        for key in self.apps(wm):
            z.append((('app', key), x, BTN_W))
            x += BTN_W
        r = W
        for name, w in (('desktop', 6), ('action', 40), ('clock', 96 if settings.get('clock_seconds') else 78), ('ime', 28), ('volume', 28),
                        ('network', 28), ('usb', 28), ('chevron', 24)):
            r -= w
            z.append((name, r, w))
        return z

    def hit(self, mx, my, wm):
        if not self.contains(mx, my):
            return None
        for name, x, w in self.zones(wm):
            if x <= mx < x + w:
                return None if name in self.eaten else name
        return None

    def draw(self, wm, start_open, panel=None):
        from flyouts import clock_text
        bg, fg, dim = settings.shell_colors()
        gfx.fill(0, 0, W, TASKBAR_H, TASKBAR_BG if settings.get('transparency') and settings.get('dark_shell')
                 and not settings.get('accent_shell') else bg)
        cy = TASKBAR_H / 2
        for name, x, w in self.zones(wm):
            hot = name == self.hover or name == panel
            if name in self.eaten:
                for i in range(int(x) + 4, int(x + w) - 4, 6):   # 뜯겨 나간 자리: 점선 홈
                    gfx.fill(i, 6, 3, 1, fg + (90,))
                    gfx.fill(i, TASKBAR_H - 7, 3, 1, fg + (90,))
                continue
            if name == 'start':
                if start_open or hot:
                    gfx.fill(x, 0, w, TASKBAR_H, fg + (40 if start_open else 25,))
                gfx.icon('windows_logo', 16, x + 16, cy - 8, 1.0 if hot or start_open else 0.95)
            elif name == 'search' and w == BTN_W:
                if hot:
                    gfx.fill(x, 0, w, TASKBAR_H, fg + (25,))
                gfx.symbol(chr(0xE721), x + w / 2, cy, 15, fg)
            elif name == 'search':
                gfx.fill(x, 0, w, TASKBAR_H, (243, 243, 243) if not hot else WHITE)
                gfx.symbol('\uE721', x + 22, cy, 14, (30, 30, 30))
                gfx.text('검색하려면 여기에 입력하십시오.', x + 46, cy, 13, (90, 90, 90))
            elif name == 'taskview':
                if hot:
                    gfx.fill(x, 0, w, TASKBAR_H, fg + (25,))
                gfx.symbol('\uE7C4', x + w / 2, cy, 16, fg)
            elif isinstance(name, tuple):
                self.draw_app(name[1], x, w, wm, hot)
            elif name == 'clock':
                if hot:
                    gfx.fill(x, 0, w, TASKBAR_H, fg + (25,))
                t = time.localtime()
                gfx.text(clock_text(t), x + w / 2, cy + 9, 12, fg, align='center')
                gfx.text('%d-%02d-%02d' % (t.tm_year, t.tm_mon, t.tm_mday), x + w / 2, cy - 9, 12, fg,
                         align='center')
            elif name == 'desktop':
                gfx.line(x, 0, x, TASKBAR_H, (90, 90, 90))
            else:
                if hot:
                    gfx.fill(x, 0, w, TASKBAR_H, fg + (25,))
                glyph = {'action': '\uE91C', 'ime': None, 'volume': sound.glyph(), 'network': '\uE839',
                         'usb': '\uE88E', 'chevron': '\uE70E'}[name]
                if name == 'ime':
                    gfx.text('가', x + w / 2, cy, 13, fg, align='center')
                else:
                    gfx.symbol(glyph, x + w / 2, cy, 15 if name != 'chevron' else 10, fg)
                if name == 'network' and not self.online:
                    gfx.fill(x + w / 2 + 2, cy - 11, 9, 9, (255, 185, 0))
                    gfx.text('!', x + w / 2 + 6, cy - 7, 9, BLACK, align='center')
                if name == 'usb' and self.usb_locked:
                    gfx.icon('lock', 16, x + w / 2 + 1, cy - 14)

    def draw_app(self, group, x, w, wm, hot):
        fg = settings.shell_colors()[1]
        wins = group_windows(wm, group)
        win = wins[-1] if wins else None
        active = wm.active in wins
        if active:
            gfx.fill(x, 0, w, TASKBAR_H, fg + (50 if hot else 38,))
        elif hot:
            gfx.fill(x, 0, w, TASKBAR_H, fg + (25,))
        gfx.icon(ICON_OF.get(group, win.app.icon if win else 'folder'), 24, x + (w - 24) / 2, TASKBAR_H / 2 - 12)
        if win:
            inset = 0 if active or hot else 4
            gfx.fill(x + inset, 0, w - 2 * inset, 2, settings.accent_light())


    def icon_of(self, name):
        """그 단추를 날아가는 아이콘으로 그릴 때"""
        if isinstance(name, tuple):
            return ICON_OF.get(name[1], 'folder')
        return {'usb': 'usb', 'search': 'explorer', 'taskview': 'windows_logo'}.get(name, 'windows_logo')


def group_windows(wm, group):
    """작업 표시줄 단추 하나에 묶인 창들 (뒤 → 앞)"""
    return [w for w in wm.windows if w.app.group == group]

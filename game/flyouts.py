# 작업 표시줄에서 열리는 팝업: 소리 · 네트워크 · 시계(달력) · 알림 센터 · 숨겨진 아이콘 · 입력기 · 검색 · 작업 보기
# 한 번에 하나만 열린다 (play_mode.panel). 값을 바꾸면 settings로 바로 들어간다.
import calendar
import time

import display
import fs
import gfx
import settings
import shell
import sound
import textbox
import toast
from start_menu import LIST
from ui import Hot, g
from config import *

DAYS = '일월화수목금토'
DAYS_LONG = '월화수목금토일'            # time.localtime().tm_wday 순서


class Panel:
    key = ''
    w, h = 360, 200
    right = 0                           # 화면 오른쪽에서 띄운 거리

    def __init__(self, game):
        self.game = game
        self.hot = Hot()

    def rect(self):
        return W - self.w - self.right, TASKBAR_H, self.w, self.h

    def contains(self, mx, my):
        l, b, w, h = self.rect()
        return l <= mx < l + w and b <= my < b + h

    def close(self):
        self.game.close_panel()

    def settings(self, page):
        self.close()
        shell.open_settings(page)

    def mouse_down(self, mx, my):
        self.hot.press(mx, my)

    def wheel(self, dy):
        pass

    def key_down(self, key):
        return False

    def closed(self):
        pass

    def draw(self):
        self.bg, self.fg, self.dim = settings.shell_colors()
        l, b, w, h = self.rect()
        self.hot.begin()
        gfx.shadow(l, b, w, h, 8, 60)
        gfx.fill(l, b, w, h, self.bg)
        gfx.frame(l, b, w, h, self.fg + (40,))
        self.body(l, b, w, h)

    def link(self, label, x, cy, page, size=13):
        tw = gfx.text_width(label, size)
        hot = self.hot.zone((x - 4, cy - 12, tw + 8, 24), lambda: self.settings(page))
        c = settings.accent_light() if sum(self.fg) > 380 else settings.accent()
        gfx.text(label, x, cy, size, self.dim if hot else c)


# ==================================================================== 소리
class Volume(Panel):
    key, w, h, right = 'volume', 360, 148, 0

    def wheel(self, dy):
        sound.set_volume(settings.get('volume') + 2 * dy)

    def body(self, l, b, w, h):
        gfx.text('스피커(PoP_uP Audio)', l + 14, b + h - 24, 14, self.fg)
        cy = b + 74
        hot = self.hot.zone((l + 8, cy - 20, 40, 40), lambda: settings.toggle('mute'))
        if hot:
            gfx.fill(l + 8, cy - 20, 40, 40, self.fg + (30,))
        gfx.symbol(sound.glyph(), l + 28, cy, 20, self.fg)
        self.hot.slider(l + 64, cy, w - 64 - 70, settings.get('volume'), 0, 100, sound.set_volume, self.fg, self.dim)
        gfx.text(str(settings.get('volume')), l + w - 36, cy, 22, self.fg, FONT_SEMILIGHT, align='center')
        self.link('소리 설정', l + 14, b + 22, 'sound')
        self.link('볼륨 믹서 열기', l + 110, b + 22, 'sound')

    def mouse_up(self):
        if self.hot.drag:
            sound.play('beep')          # 슬라이더를 놓으면 지금 크기로 한 번 들려준다 (윈도우 기본 경고음)
        self.hot.release()


# ==================================================================== 네트워크
class Network(Panel):
    key, w, h, right = 'network', 360, 260, 0

    def body(self, l, b, w, h):
        online = self.game.taskbar.online
        top = b + h
        gfx.fill(l, top - 76, w, 76, self.fg + (22,))
        gfx.symbol(g(0xE839), l + 32, top - 38, 22, self.fg)
        gfx.text('네트워크', l + 64, top - 28, 15, self.fg)
        gfx.text('연결됨' if online else '인터넷 없음 - 차단기에 막혀 있습니다.', l + 64, top - 50, 12, self.dim)
        self.link('네트워크 및 인터넷 설정', l + 14, b + 124, 'net')
        gfx.text('데이터 통신 연결 사용 등의 설정을 변경합니다.', l + 14, b + 104, 12, self.dim)
        bw = (w - 24 - 8) // 3
        for i, (code, label, on) in enumerate(((0xE839, '이더넷', online), (0xE709, '비행기 모드', False),
                                               (0xEC27, '핫스팟', False))):
            x = l + 12 + i * (bw + 4)
            gfx.fill(x, b + 12, bw, 72, settings.accent() if on else self.fg + (35,))
            gfx.symbol(g(code), x + 18, b + 64, 16, WHITE if on else self.fg)
            gfx.text(label, x + 8, b + 26, 12, WHITE if on else self.fg)


# ==================================================================== 시계 · 달력
def clock_text(t=None):
    t = t or time.localtime()
    sec = ':%02d' % t.tm_sec if settings.get('clock_seconds') else ''
    if settings.get('clock24'):
        return '%d:%02d%s' % (t.tm_hour, t.tm_min, sec)
    return '%s %d:%02d%s' % ('오전' if t.tm_hour < 12 else '오후', t.tm_hour % 12 or 12, t.tm_min, sec)


class Clock(Panel):
    key, w, h, right = 'clock', 360, 520, 0

    def __init__(self, game):
        super().__init__(game)
        t = time.localtime()
        self.year, self.month = t.tm_year, t.tm_mon

    def turn(self, d):
        m = self.year * 12 + self.month - 1 + d
        self.year, self.month = m // 12, m % 12 + 1

    def wheel(self, dy):
        self.turn(-1 if dy > 0 else 1)

    def body(self, l, b, w, h):
        now, top = time.localtime(), b + h
        gfx.text('%s:%02d' % (clock_text(now), now.tm_sec) if not settings.get('clock_seconds') else clock_text(now),
                 l + 24, top - 48, 40, self.fg, FONT_SEMILIGHT)
        today = '%d년 %d월 %d일 %s요일' % (now.tm_year, now.tm_mon, now.tm_mday, DAYS_LONG[now.tm_wday])
        c = settings.accent_light() if sum(self.fg) > 380 else settings.accent()
        if self.hot.zone((l + 20, top - 102, gfx.text_width(today, 15) + 8, 26), lambda: self.home()):
            c = self.dim
        gfx.text(today, l + 24, top - 90, 15, c)
        gfx.line(l, top - 116, l + w, top - 116, self.fg + (50,))
        gfx.text('%d년 %d월' % (self.year, self.month), l + 24, top - 146, 15, self.fg)
        for code, x, d in ((0xE70E, l + w - 80, -1), (0xE70D, l + w - 36, 1)):
            if self.hot.zone((x - 18, top - 162, 36, 32), lambda d=d: self.turn(d)):
                gfx.fill(x - 18, top - 162, 36, 32, self.fg + (30,))
            gfx.symbol(g(code), x, top - 146, 14, self.fg)
        cw, ch = 46, 44
        x0, y0 = l + 18, top - 190
        for i, d in enumerate(DAYS):
            gfx.text(d, x0 + i * cw + cw / 2, y0, 13, self.fg, align='center')
        weeks = calendar.Calendar(6).monthdatescalendar(self.year, self.month)
        for r, week in enumerate(weeks):
            for i, day in enumerate(week):
                x, y = x0 + i * cw, y0 - 22 - (r + 1) * ch
                here = (day.year, day.month, day.day) == (now.tm_year, now.tm_mon, now.tm_mday)
                if here:
                    gfx.fill(x + 1, y + 1, cw - 2, ch - 2, settings.accent())
                elif self.hot.over((x, y, cw, ch)):
                    gfx.frame(x + 1, y + 1, cw - 2, ch - 2, self.dim, 2)
                color = WHITE if here else self.fg if day.month == self.month else self.dim
                gfx.text(str(day.day), x + cw / 2, y + ch / 2, 14, color, align='center')
        self.link('날짜 및 시간 설정', l + 24, b + 20, 'time')

    def home(self):
        t = time.localtime()
        self.year, self.month = t.tm_year, t.tm_mon


# ==================================================================== 알림 센터
class Action(Panel):
    key, w, right = 'action', 396, 0
    TILES = [('net', 0xE839, '네트워크'), ('settings', 0xE713, '모든 설정'), ('mute', 0xE74F, '음 소거'),
             ('focus_assist', 0xE708, '집중 지원'), ('night_light', 0xF08C, '야간 모드'),
             ('fullscreen', 0xE740, '전체 화면'), ('lock', 0xE72E, '잠금'), ('sleep', 0xE7E8, '절전')]

    def rect(self):
        return W - self.w, TASKBAR_H, self.w, H - TASKBAR_H

    def tile(self, name):
        if name in ('mute', 'focus_assist', 'night_light'):
            settings.toggle(name)
        elif name == 'fullscreen':
            shell.change_display('fullscreen', not settings.get('fullscreen'))
        elif name == 'net':
            self.settings('net')
        elif name == 'settings':
            self.settings(None)
        else:
            import power_mode
            self.close()
            power_mode.lock() if name == 'lock' else power_mode.start('sleep')

    def body(self, l, b, w, h):
        top = b + h
        gfx.text('알림 센터', l + 20, top - 34, 18, self.fg, FONT_SEMILIGHT)
        if toast.history:
            tw = gfx.text_width('모두 지우기', 13)
            hot = self.hot.zone((l + w - tw - 28, top - 46, tw + 16, 24), toast.history.clear)
            gfx.text('모두 지우기', l + w - 20, top - 34, 13, self.fg if hot else self.dim, align='right')
        tw, th = (w - 32 - 12) / 4, 84
        tiles_top = b + 60 + 2 * (th + 4)
        if not toast.history:
            gfx.text('새 알림 없음', l + w / 2, (top + tiles_top) / 2, 14, self.dim, align='center')
        y = top - 64
        for i in range(len(toast.history) - 1, -1, -1):
            n = toast.history[i]
            lines = [ln for s in n.lines for ln in gfx.wrap(s, w - 70, 12, max_lines=2)]
            nh = 44 + 18 * len(lines)
            if y - nh < tiles_top + 20:
                break
            gfx.fill(l + 12, y - nh, w - 24, nh, self.fg + (22,))
            gfx.icon(n.icon, 16, l + 24, y - 28)
            gfx.text(n.title, l + 48, y - 20, 13, self.fg, FONT_BOLD)
            for j, ln in enumerate(lines):
                gfx.text(ln, l + 48, y - 42 - j * 18, 12, self.dim)
            x = l + w - 30
            hot = self.hot.zone((x - 12, y - 32, 24, 24), lambda n=n: toast.history.remove(n))
            gfx.symbol(g(0xE8BB), x, y - 20, 9, self.fg if hot else self.dim)
            y -= nh + 6
        for i, (name, code, label) in enumerate(self.TILES):
            x, ty = l + 16 + (i % 4) * (tw + 4), b + 60 + (1 - i // 4) * (th + 4)
            on = self.game.taskbar.online if name == 'net' else settings.values.get(name) is True
            hot = self.hot.zone((x, ty, tw, th), lambda name=name: self.tile(name))
            gfx.fill(x, ty, tw, th, settings.accent() if on else self.fg + (32,))
            if hot:
                gfx.frame(x, ty, tw, th, self.fg + (120,), 2)
            fg = WHITE if on else self.fg
            gfx.symbol(g(code), x + 18, ty + th - 20, 16, fg)
            gfx.text(label, x + 8, ty + 16, 12, fg)
        gfx.symbol(g(0xE706), l + 28, b + 30, 16, self.fg)
        self.hot.slider(l + 54, b + 30, w - 84, settings.get('brightness'), 20, 100,
                        lambda v: settings.set('brightness', v), self.fg, self.dim)


# ==================================================================== 숨겨진 아이콘 · 입력기
class Hidden(Panel):
    key, w, h, right = 'chevron', 136, 92, 206

    def body(self, l, b, w, h):
        for i, (code, page) in enumerate(((0xEA18, 'security'), (0xE702, 'devices'), (0xE777, 'update'),
                                          (0xE7FC, 'game'), (0xE76F, 'mouse'))):
            x, y = l + 24 + (i % 3) * 44, b + h - 26 - (i // 3) * 40
            if self.hot.zone((x - 18, y - 18, 36, 36), lambda p=page: self.settings(p)):
                gfx.fill(x - 18, y - 18, 36, 36, self.fg + (30,))
            gfx.symbol(g(code), x, y, 16, self.fg)


class Ime(Panel):
    key, w, h, right = 'ime', 320, 140, 0

    def body(self, l, b, w, h):
        gfx.fill(l, b + 64, w, 76, settings.accent() + (150,))
        gfx.text('한', l + 34, b + 102, 22, self.fg, align='center')
        gfx.text('한국어', l + 68, b + 112, 14, self.fg)
        gfx.text('Microsoft 입력기', l + 68, b + 90, 12, self.fg)
        gfx.text('한/영 키로 전환합니다 (입력란에서만).', l + 14, b + 44, 12, self.dim)
        self.link('언어 기본 설정', l + 14, b + 20, 'language')


# ==================================================================== 검색
class Search(Panel):
    key = 'search'
    w, h = 660, 560

    def __init__(self, game):
        super().__init__(game)
        self.box = textbox.TextBox(self, [''], on_enter=lambda s: self.open_first())
        self.results = []
        textbox.set_focus(self.box)

    def closed(self):
        if textbox.focus is self.box:
            textbox.set_focus(None)

    def rect(self):
        l = next((x for n, x, w in self.game.taskbar.zones(self.game.wm) if n == 'search'), BTN_LEFT)
        return l, TASKBAR_H, self.w, self.h

    def find(self):
        """[(이름, 종류, 아이콘 또는 기호 번호, 할 일)]"""
        import settings_app
        word = (self.box.text + self.box.comp).strip().lower()
        out = []
        for key, name, icon in LIST:
            if name and word in name.lower():
                out.append((name, '앱', icon, lambda key=key: shell.open_key(key)))
        if not word:
            return out
        for page, (cat, title, code) in settings_app.PAGES.items():
            if word in title.lower():
                out.append((title, '시스템 설정', code, lambda p=page: shell.open_settings(p)))
        todo = [fs.ROOT]
        while todo:
            node = todo.pop()
            for n in node.children:
                if n.locked or n.name == '숨겨진 폴더' or getattr(n, 'ghost', False):      # 잠긴 곳과 숨긴 폴더는 검색에 나오지 않는다
                    continue
                if word in n.name.lower() and n.kind != fs.APP and n.kind != fs.LINK:
                    out.append((n.name, '폴더' if n.is_container() else '파일', n.icon, lambda n=n: shell.open_node(n)))
                todo.append(n)
        return out

    def run(self, action):
        self.close()
        action()

    def open_first(self):
        if self.results:
            self.run(self.results[0][3])

    def mouse_down(self, mx, my):
        textbox.set_focus(self.box)     # 화면을 누르면 풀린 입력을 다시 잡는다
        self.hot.press(mx, my)

    def body(self, l, b, w, h):
        self.results = self.find()[:9]
        top = b + h
        gfx.fill(l, b, w, 46, WHITE)
        gfx.frame(l, b, w, 46, settings.accent(), 2)
        gfx.symbol(g(0xE721), l + 24, b + 23, 15, (60, 60, 60))
        if not self.box.text and not self.box.comp:
            gfx.text('앱, 설정, 파일을 검색하십시오', l + 48, b + 23, 14, (130, 130, 130))
        self.box.draw(l + 48, b + 35, 24, 14, BLACK, textbox.focus is self.box)
        word = self.box.text + self.box.comp
        gfx.text('가장 정확' if word else '추천 앱', l + 16, top - 24, 13, self.fg, FONT_BOLD)
        if not self.results:
            gfx.text("'%s'에 대한 결과가 없습니다." % word[:24], l + 16, top - 60, 14, self.dim)
        for i, (name, kind, icon, action) in enumerate(self.results):
            y = top - 44 - (i + 1) * 50
            if self.hot.zone((l, y, w, 50), lambda a=action: self.run(a)) or (word and i == 0):
                gfx.fill(l, y, w, 50, self.fg + (28,))
            if isinstance(icon, str):
                gfx.icon(icon, 32, l + 16, y + 9)
            else:
                gfx.symbol(g(icon), l + 32, y + 25, 20, self.fg)
            gfx.text(name, l + 62, y + 33, 14, self.fg)
            gfx.text(kind, l + 62, y + 14, 12, self.dim)


BTN_LEFT = 48


# ==================================================================== 작업 보기
class TaskView(Panel):
    key = 'taskview'

    def rect(self):
        return 0, TASKBAR_H, W, H - TASKBAR_H

    def pick(self, win):
        self.close()
        self.game.wm.focus(win)

    def mouse_down(self, mx, my):
        if not self.hot.press(mx, my):
            self.close()

    def draw(self):
        self.bg, self.fg, self.dim = settings.shell_colors()
        l, b, w, h = self.rect()
        self.hot.begin()
        gfx.fill(l, b, w, h, (0, 0, 0, 170))
        wins = [win for win in reversed(self.game.wm.windows)]
        if not wins:
            gfx.text('열려 있는 창이 없습니다.', W / 2, H / 2, 20, WHITE, FONT_SEMILIGHT, align='center')
        cw, ch = 360, 250
        cols = 4
        rows = (len(wins) + cols - 1) // cols
        for i, win in enumerate(wins[:12]):
            n = min(cols, len(wins) - i // cols * cols)
            x = W / 2 - n * (cw + 24) / 2 + 12 + (i % cols) * (cw + 24)
            y = H / 2 + min(3, rows) * (ch + 24) / 2 - (i // cols + 1) * (ch + 24) + 24
            hot = self.hot.zone((x, y, cw, ch), lambda win=win: self.pick(win))
            if hot:
                gfx.frame(x - 3, y - 3, cw + 6, ch + 6, WHITE, 3)
            gfx.fill(x, y, cw, ch, (245, 245, 245))
            gfx.fill(x, y + ch - 34, cw, 34, (31, 31, 31))
            gfx.icon(win.app.icon, 16, x + 10, y + ch - 25)
            gfx.text(gfx.wrap(win.title, cw - 80, 12, max_lines=1)[0] if win.title else '', x + 34, y + ch - 17, 12, WHITE)
            gfx.icon(win.app.icon, 48, x + cw / 2 - 24, y + (ch - 34) / 2 - 10)
            if win.state == 'min':
                gfx.text('최소화됨', x + cw / 2, y + 40, 12, (110, 110, 110), align='center')
            if hot and 'close' in win.app.caption:
                r = (x + cw - 40, y + ch - 34, 40, 34)
                over = self.hot.zone(r, lambda win=win: self.game.wm.close(win))
                gfx.fill(*r, CLOSE_RED if over else (60, 60, 60))
                gfx.symbol(g(0xE8BB), r[0] + 20, r[1] + 17, 10, WHITE)


# ==================================================================== Alt+Tab
class AltTab(Panel):
    """Alt를 누른 채 Tab을 누를 때마다 다음 창. Alt를 떼면 그 창으로 간다.
    마지막 칸은 게임 창을 내리고 진짜 윈도우로 나간다"""
    key = 'alttab'
    CW, CH, COLS = 220, 150, 7

    def __init__(self, game):
        super().__init__(game)
        self.wins = list(reversed(game.wm.windows))      # 맨 앞 창부터
        self.index = 0

    def count(self):
        return len(self.wins) + 1

    def step(self, d):
        self.index = (self.index + d) % self.count()

    def first(self):
        """처음 열 때: 지금 창의 다음 창 (바탕 화면을 보고 있었으면 맨 앞 창)"""
        self.index = 1 if self.wins and self.game.wm.active is self.wins[0] and len(self.wins) > 1 else 0

    def choose(self, i=None):
        i = self.index if i is None else i
        self.close()
        if i >= len(self.wins):
            display.minimize()
        elif self.wins[i] in self.game.wm.windows:
            self.game.wm.focus(self.wins[i])

    def rect(self):
        n = self.count()
        cols = min(self.COLS, n)
        w, h = cols * (self.CW + 12) + 36, ((n - 1) // self.COLS + 1) * (self.CH + 12) + 36
        return (W - w) // 2, (H - h) // 2, w, h

    def draw(self):
        l, b, w, h = self.rect()
        self.hot.begin()
        gfx.fill(l, b, w, h, (20, 20, 20, 225))
        gfx.frame(l, b, w, h, (80, 80, 80))
        for i in range(self.count()):
            x = l + 24 + (i % self.COLS) * (self.CW + 12)
            y = b + h - 18 - (i // self.COLS + 1) * (self.CH + 12) + 12
            self.hot.zone((x, y, self.CW, self.CH), lambda i=i: self.choose(i))
            if i == self.index:
                gfx.frame(x - 5, y - 5, self.CW + 10, self.CH + 10, WHITE, 3)
            win = self.wins[i] if i < len(self.wins) else None
            icon = win.app.icon if win else 'windows_logo'
            title = win.title if win else '게임 밖으로 (진짜 윈도우)'
            gfx.icon(icon, 16, x + 4, y + self.CH - 24)
            gfx.text(gfx.wrap(title, self.CW - 34, 12, max_lines=1)[0], x + 26, y + self.CH - 16, 12, WHITE)
            gfx.fill(x, y, self.CW, self.CH - 34, (245, 245, 245) if win else settings.accent())
            gfx.icon(icon, 48, x + self.CW / 2 - 24, y + (self.CH - 34) / 2 - 24)
            if win and win.state == 'min':
                gfx.text('최소화됨', x + self.CW / 2, y + 14, 11, (110, 110, 110), align='center')


PANELS = {c.key: c for c in (Volume, Network, Clock, Action, Hidden, Ime, Search, TaskView, AltTab)}

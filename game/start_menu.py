# 시작 메뉴: 왼쪽 단추 줄(사용자 · 문서 · 사진 · 설정 · 전원) + 앱 목록 + 타일
import gfx
import settings
from ui import g
from config import *

MENU_H = 640
RAIL_W, LIST_W, TILES_W = 48, 280, 332
RAIL_OPEN_W = 220                # 마우스를 올리면 이름까지 펼쳐진다
MENU_W = RAIL_W + LIST_W + TILES_W

LIST = [
    ('C', None, None), ('browser', 'Chrome', 'browser'),
    ('V', None, None), ('vscode', 'Visual Studio Code', 'vscode'),
    ('ㄱ', None, None), ('paint', '그림판', 'paint'),
    ('ㅁ', None, None), ('terminal', '명령 프롬프트', 'terminal'), ('notepad', '메모장', 'notepad'),
    ('ㅅ', None, None), ('settings', '설정', 'settings'),
    ('ㅋ', None, None), ('kakao', '카카오톡', 'kakao'),
    ('ㅍ', None, None), ('explorer', '파일 탐색기', 'explorer'),
]
TILES = [('this_pc', '내 PC', 'this_pc'), ('documents', '문서', 'folder'), ('browser', 'Chrome', 'browser'),
         ('notepad', '메모장', 'notepad'), ('paint', '그림판', 'paint'), ('recycle_bin', '휴지통', 'recycle_bin'),
         ('settings', '설정', 'settings')]
TILE, GAP = 100, 4
# 아래에서 위로
RAIL = [('power', '전원', 0xE7E8), ('settings', '설정', 0xE713), ('pictures', '사진', 0xE91B),
        ('documents', '문서', 0xE8A5), ('user', 'PoP_uP', 0xE77B)]
POPUPS = {'power': [('sleep', '절전', 0xE708), ('shutdown', '시스템 종료', 0xE7E8), ('restart', '다시 시작', 0xE777)],
          'user': [('account', '계정 설정 변경', 0xE77B), ('lock', '잠금', 0xE72E), ('signout', '로그아웃', 0xF3B1)]}


class StartMenu:
    def __init__(self):
        self.open = False
        self.hover = None
        self.popup = None              # 펼친 작은 메뉴: 'power' | 'user' | None

    def toggle(self):
        self.open = not self.open
        self.popup = self.hover = None

    def close(self):
        self.open = False
        self.popup = self.hover = None

    def rect(self):
        w = RAIL_W + (LIST_W if settings.get('start_apps') else 0) + (TILES_W if settings.get('start_tiles') else 0)
        return 0, TASKBAR_H, max(w, RAIL_W + 60), MENU_H

    def popup_rect(self):
        n = len(POPUPS[self.popup])
        i = [k for k, name, code in RAIL].index(self.popup)
        return 0 if self.popup == 'power' else 4, TASKBAR_H + (i + 1) * 48, 240, n * 44 + 8

    def contains(self, mx, my):
        if not self.open:
            return False
        rects = [self.rect()]
        if self.expanded():
            rects.append((0, TASKBAR_H, RAIL_OPEN_W, MENU_H))
        if self.popup:
            rects.append(self.popup_rect())
        return any(l <= mx < l + w and b <= my < b + h for l, b, w, h in rects)

    def expanded(self):
        return isinstance(self.hover, tuple) and self.hover[0] == 'rail'

    def items(self):
        """(키, 사각형) 목록. 뒤에 있는 것이 위에 그려진다"""
        l, b, w, h = self.rect()
        top = b + h
        out = []
        x = l + RAIL_W
        if settings.get('start_apps'):
            y = top - 12
            for key, name, icon in LIST:
                if name:
                    out.append((key, (x, y - 36, LIST_W, 36)))
                y -= 36
            x += LIST_W
        if settings.get('start_tiles'):
            tx, ty = x + 8, top - 44
            for i, (key, name, icon) in enumerate(TILES):
                out.append((('tile', key), (tx + (i % 3) * (TILE + GAP), ty - (i // 3 + 1) * (TILE + GAP), TILE, TILE)))
        rail_w = RAIL_OPEN_W if self.expanded() else RAIL_W
        for i, (key, name, code) in enumerate(RAIL):
            out.append((('rail', key), (l, b + i * 48, rail_w, 48)))
        if self.popup:
            pl, pb, pw, ph = self.popup_rect()
            for i, (key, name, code) in enumerate(POPUPS[self.popup]):
                out.append((('power', key), (pl, pb + ph - 4 - (i + 1) * 44, pw, 44)))
        return out

    def hit(self, mx, my):
        for key, (l, b, w, h) in reversed(self.items()):
            if l <= mx < l + w and b <= my < b + h:
                return key
        return None

    def click(self, mx, my):
        """열 프로그램 키, ('power', 이름), 또는 None"""
        key = self.hit(mx, my)
        if isinstance(key, tuple):
            kind, name = key
            if kind == 'power':
                return key
            if kind == 'rail' and name in POPUPS:
                self.popup = None if self.popup == name else name
                return None
            return name
        if self.popup:
            self.popup = None
        return key

    def draw(self):
        if not self.open:
            return
        bg, fg, dim = settings.shell_colors()
        accent = settings.accent()
        l, b, w, h = self.rect()
        top = b + h
        gfx.fill(l, b, w, h, bg)
        rects = dict(self.items())
        for key, name, icon in LIST:
            if key not in rects:
                continue
            rl, rb, rw, rh = rects[key]
            if self.hover == key:
                gfx.fill(rl, rb, rw, rh, fg + (25,))
            gfx.fill(rl + 10, rb + 2, 32, 32, accent)
            gfx.icon(icon, 24, rl + 14, rb + 6)
            gfx.text(name, rl + 54, rb + rh / 2, 14, fg)
        if settings.get('start_apps'):
            y = top - 12
            for key, name, icon in LIST:
                if name is None:
                    gfx.text(key, l + RAIL_W + 14, y - 18, 14, fg)
                y -= 36
        if settings.get('start_tiles'):
            tx = l + w - TILES_W + 8
            gfx.text('생산성', tx, top - 26, 12, fg)
            for key, name, icon in TILES:
                bl, bb, bw, bh = rects[('tile', key)]
                hot = self.hover == ('tile', key)
                gfx.fill(bl, bb, bw, bh, settings.accent_light() if hot else accent)
                if hot:
                    gfx.frame(bl, bb, bw, bh, fg + (120,), 2)
                gfx.icon(icon, 32, bl + (bw - 32) / 2, bb + bh / 2 - 6)
                gfx.text(name, bl + 8, bb + 14, 12, WHITE)
        self.draw_rail(l, b, h, bg, fg)
        if self.popup:
            self.draw_popup(bg, fg)

    def draw_rail(self, l, b, h, bg, fg):
        wide = self.expanded()
        if wide:
            gfx.fill(l, b, RAIL_OPEN_W, h, bg[:3])
            gfx.text('시작', l + 48, b + h - 24, 14, fg, FONT_BOLD)
        gfx.symbol(g(0xE700), l + RAIL_W / 2, b + h - 24, 16, fg)
        for i, (key, name, code) in enumerate(RAIL):
            y = b + i * 48
            if self.hover == ('rail', key) or self.popup == key:
                gfx.fill(l, y, RAIL_OPEN_W if wide else RAIL_W, 48, fg + (28,))
            gfx.symbol(g(code), l + RAIL_W / 2, y + 24, 16, fg)
            if wide:
                gfx.text(name, l + 48, y + 24, 14, fg)

    def draw_popup(self, bg, fg):
        l, b, w, h = self.popup_rect()
        gfx.shadow(l, b, w, h, 8, 60)
        gfx.fill(l, b, w, h, tuple(min(255, c + 12) for c in bg[:3]))
        gfx.frame(l, b, w, h, fg + (60,))
        rects = dict(self.items())
        for key, name, code in POPUPS[self.popup]:
            rl, rb, rw, rh = rects[('power', key)]
            if self.hover == ('power', key):
                gfx.fill(rl, rb, rw, rh, fg + (30,))
            gfx.symbol(g(code), rl + 24, rb + rh / 2, 16, fg)
            gfx.text(name, rl + 48, rb + rh / 2, 14, fg)

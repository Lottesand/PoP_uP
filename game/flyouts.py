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
            sound.play('ding')          # 슬라이더를 놓으면 지금 크기로 한 번 들려준다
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

# 윈도우 10 알림(토스트): 작업 표시줄 위 오른쪽에 미끄러져 들어와 몇 초 뒤 사라진다. 튜토리얼 힌트에 쓴다.
import gfx
import settings
import sound
from config import *

TOAST_W = 364
SHOW = 6.0
SLIDE = 0.25
MAX_SHOWN = 3

HISTORY = 20

toasts = []
history = []                     # 알림 센터에 남는 알림 (오래된 것 → 새것)


class Toast:
    def __init__(self, title, lines, icon='windows_logo'):
        self.title, self.lines, self.icon = title, list(lines), icon
        self.t = 0.0
        self.h = 64 + 20 * len(self.lines)

    @property
    def dead(self):
        return self.t >= SHOW


def show(title, *lines, icon='explorer'):
    t = Toast(title, lines, icon)
    history.append(t)
    del history[:-HISTORY]
    if not settings.get('notify') or settings.get('focus_assist'):
        return                            # 알림을 껐거나 집중 지원이면 알림 센터에만 쌓인다
    toasts.append(t)
    if settings.get('notify_sound'):
        sound.play('notify')
    del toasts[:-MAX_SHOWN]               # 너무 많이 쌓이면 오래된 것부터 지운다


def clear():
    toasts.clear()
    history.clear()


def update(dt):
    for t in toasts:
        t.t += dt
    toasts[:] = [t for t in toasts if not t.dead]


def draw():
    b = TASKBAR_H + 52                   # HP 막대 위
    for t in reversed(toasts):
        k = min(1.0, t.t / SLIDE, (SHOW - t.t) / SLIDE)
        l = W - 16 - TOAST_W * (0.4 + 0.6 * k) if k < 1 else W - 16 - TOAST_W
        a = int(245 * k)
        gfx.fill(l, b, TOAST_W, t.h, (31, 31, 31, a))
        gfx.frame(l, b, TOAST_W, t.h, (70, 70, 70, a))
        top = b + t.h
        gfx.icon(t.icon, 16, l + 14, top - 26, k)
        gfx.text('PoP_uP', l + 38, top - 18, 11, (180, 180, 180, a))
        gfx.text(t.title, l + 14, top - 44, 14, (255, 255, 255, a), FONT_BOLD)
        for i, ln in enumerate(t.lines):
            gfx.text(ln, l + 14, top - 66 - i * 20, 13, (220, 220, 220, a))
        b += t.h + 10

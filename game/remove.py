# 구간 6 탈출: 폭주 CMD 점프맵 → 안전하게 제거 (docs/구간5-6_결정_Q1-Q4.md Q5~Q10)
#   USB 아이콘 → 안전하게 제거를 누르면 CMD가 저절로 열려 이상한 명령을 천천히 하나씩 실행한다:
#     color(화면 색 뒤집기) · start(경고창 여러 개 → 계단, 흔들림) · shutdown(3분 재부팅) · move(아이콘 섞기 · 숨기기) · start 차단기
#   이 동안 마우스로 버튼을 누르거나 창 크기를 바꿀 수 없다 (창 끌기만 된다). 포인터가 직접 밟아야 한다
#   인터넷 차단기의 [끄기]를 밟으면 명령이 끊기고, 명령 줄들이 CMD 안의 버그가 된다 → 디버그 건(중단점)으로 고친다
#   다 고치면 마우스가 풀린다 → 압축(Z)한 채로 USB 아이콘 → 안전하게 제거 → 엔딩
import math
import random

import apps
import fs
import gfx
import sound
import uiblocks
from apps import App
from monsters import Monster, Popup
from config import *

GAP = 8.0                               # 명령 사이 간격 (천천히)
SHUTDOWN = 180.0                        # 재부팅까지 초
CMD_NODE = fs.Node('명령 프롬프트 화면', fs.FILE)
COMMANDS = [('color', 'color 4f'), ('start', 'start "" warning.exe /stairs'),
            ('shutdown', 'shutdown /r /t 180 /c "포인터 제거"'),
            ('move', 'move C:\\Users\\Pointer\\Desktop\\*.* nul'), ('breaker', 'start "" "인터넷 차단기.exe"')]
STAIRS = [(90, 150), (420, 280), (750, 410), (1080, 540)]     # 경고창 계단 (왼쪽 아래 → 오른쪽 위)
CMD_RECT = (1240, 640, 640, 380)                             # CMD 창 (오른쪽 위)
BREAKER_RECT = (20, 640, 560, 300)                           # 차단기 창 (왼쪽 위)

quest = None


def locked():
    """마우스 버튼 · 창 크기 조절이 막혀 있는가"""
    return quest is not None and quest.phase in ('chaos', 'fix')


# ==================================================================== 폭주한 명령 프롬프트
class RogueCmd(App):
    group = 'terminal'
    key, icon = 'cmd_rogue', 'terminal'
    title = '관리자: 명령 프롬프트'
    caption = ('min', 'max', 'close')
    resizable = False
    taskbar = True
    size = CMD_RECT[2:]
    LINE_H = 26

    def __init__(self):
        self.pos = CMD_RECT[:2]
        self.node = CMD_NODE
        self.content = (0, 0, 0, 0)
        self.top = 0

    def line_y(self, i):
        return self.top - 40 - i * self.LINE_H

    def platforms(self):
        l, b, w, h = self.content
        if not w:
            return []
        return [(l + 10, l + 360, self.line_y(i) - 13) for i in (2, 4, 6)]

    def draw(self, l, b, w, h, active):
        top = b + h
        self.top = top
        gfx.fill(l, b, w, h, (12, 12, 12))
        self.content = (l, b, w, h)
        q = quest
        if q is None:
            return
        gfx.text('Microsoft Windows [Version 10.0.19045.5247]', l + 8, top - 14, 13, (204, 204, 204))
        for i, (key, text) in enumerate(q.shown):
            y = self.line_y(i)
            fixed = key in q.fixed
            bad = key in q.bugged and not fixed
            if fixed:
                gfx.fill(l, y - 12, w, 24, (16, 60, 24))
            elif bad:
                gfx.fill(l, y - 12, w, 24, (70, 16, 16))
            color = (120, 220, 140) if fixed else (255, 120, 120) if bad else (204, 204, 204)
            gfx.text(('REM ' if fixed else 'C:\\> ') + text, l + 8, y, 13, color)
            uiblocks.add('cmd:%d' % i, l + 4, y - 12, min(w - 8, gfx.text_width(text, 13) + 60), 24)
        y = self.line_y(len(q.shown))
        if q.phase == 'ready':
            gfx.text('장치를 안전하게 제거할 수 있습니다. 압축(Z)한 뒤 USB 아이콘을 누르세요.', l + 8, y, 13, (120, 220, 140))
        elif q.online():
            gfx.text('C:\\> _ (원격 명령 수신 중...)', l + 8, y, 13, (204, 204, 204))
        elif q.phase == 'fix':
            gfx.text('연결 끊김. 버그 줄 %d개 - 디버그 건으로 고치세요.' % q.left(), l + 8, y, 13, (255, 200, 120))


# ==================================================================== 버그 줄
class BugLine(Monster):
    """CMD 명령 줄을 기어 다니는 버그. 중단점에만 잡힌다. 잡으면 그 명령의 이상이 원래대로"""
    w, h = 44, 22
    max_hp = 14
    contact_damage = 8

    def __init__(self, key, line):
        super().__init__(CMD_NODE, 60, 0)
        self.key, self.line = key, line
        self.dir = random.choice((-1, 1))
        self.speed = random.uniform(70, 120)
        self.immune_t = 0.0

    def hit(self, damage, kind, from_x):
        if kind != 'breakpoint':
            self.immune_t = 0.6
            sound.play('click')
            return
        super().hit(damage, kind, from_x)
        if self.dead and quest is not None:
            quest.fix(self.key)

    def update(self, dt, game):
        self.flash = max(0.0, self.flash - dt)
        self.immune_t = max(0.0, self.immune_t - dt)
        self.anim_t += dt
        if self.stun > 0:
            self.stun -= dt
            return
        l, b, w, h = self.area()
        self.ry = self.win.app.line_y(self.line) - b - self.h / 2
        self.rx += self.dir * self.speed * dt
        if not 40 <= self.rx <= w - self.w - 20:
            self.dir = -self.dir
            self.rx = min(max(self.rx, 40), w - self.w - 20)

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        c = WHITE if self.flash > 0 else (120, 220, 140) if self.stun > 0 else (240, 70, 70)
        legs = 2 if int(self.anim_t * 10) % 2 else 0
        for i in range(3):
            gfx.fill(x + 6 + i * 13, y - 2 + legs, 4, 4, (200, 200, 200))
            gfx.fill(x + 6 + i * 13, y + h - 2 - legs, 4, 4, (200, 200, 200))
        gfx.fill(x + 4, y + 2, w - 8, h - 4, c)
        gfx.text('>_', x + w / 2, y + h / 2, 11, BLACK, FONT_BOLD, align='center')
        if self.immune_t > 0:
            gfx.text('중단점으로만!', x + w / 2, y + h + 14, 12, (255, 200, 200), FONT_BOLD, align='center')
        gfx.pop_clip()

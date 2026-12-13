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


# ==================================================================== 진행
class Quest:
    """phase: idle(USB 아이콘 기다림) → chaos(명령 폭주, 마우스 잠김) → fix(인터넷 끊김, 버그 줄 고치기) → ready(안전하게 제거)"""

    def __init__(self):
        self.phase = 'idle'
        self.reset_state()

    def reset_state(self):
        self.shown = []                 # CMD에 찍힌 (명령 키, 줄)
        self.next_t = 1.5
        self.bugged, self.fixed = set(), set()
        self.color = self.wobble = False
        self.countdown = None
        self.popups = []
        self.hidden = []                # move로 숨긴 바탕 화면 아이콘
        self.saved_pos = {}             # move로 섞기 전 자리
        self.cmd = self.breaker = None
        self.wobble_t = 0.0

    @staticmethod
    def online():
        return apps.Browser.online

    def left(self):
        return len(self.bugged - self.fixed)

    # ---------------------------------------------------------------- 시작 · 재부팅
    def start(self, game):
        import toast
        self.phase = 'chaos'
        self.reset_state()
        apps.Browser.online = game.taskbar.online = True
        self.cmd = game.wm.open(RogueCmd())
        sound.play('error')
        toast.show('USB 대용량 저장 장치', '장치를 제거할 수 없습니다: cmd.exe가 사용 중입니다.',
                   '마우스로 버튼을 누를 수 없습니다. 포인터로 직접 밟으세요.', icon='usb')

    def reboot(self, game):
        """카운트다운이 끝났다: 재부팅 화면 → 구간 6 처음부터"""
        import game_framework
        import boot_mode
        self.undo_all(game)
        for win in list(game.wm.windows):
            game.wm.close(win)
        for m in game.monsters:
            if isinstance(m, BugLine):
                m.dead = True
        game.player.dead = False
        game.player.hp = max(game.player.hp, 50)
        self.phase = 'idle'
        boot_mode.reboot = True
        game_framework.push_mode(boot_mode)
        self.after_reboot = True

    # ---------------------------------------------------------------- 매 프레임
    def update(self, dt, game):
        if getattr(self, 'after_reboot', False):
            self.after_reboot = False
            self.start(game)
            return False
        if self.phase in ('idle', 'ready', 'done'):
            return self.phase == 'done'
        if self.cmd not in game.wm.windows:              # 닫혀도 다시 뜬다
            self.cmd = game.wm.open(RogueCmd())
        if self.countdown is not None:
            self.countdown -= dt
            if self.countdown <= 0:
                self.reboot(game)
                return False
        if self.wobble:
            self.wobble_t += dt
            for i, win in enumerate(self.popups):
                if win in game.wm.windows:              # 경고창이 천천히 흔들린다 (위에 선 포인터도 같이)
                    win.x = STAIRS[i][0] + int(math.sin(self.wobble_t * 0.9 + i) * 40)
        if self.phase == 'chaos':
            if self.online():
                self.next_t -= dt
                if self.next_t <= 0:
                    self.next_t = GAP
                    self.run_next(game)
            else:
                self.cut(game)
        elif self.phase == 'fix' and not self.left():
            self.finish(game)
        return False

    def run_next(self, game):
        done = {k for k, t in self.shown}
        todo = [c for c in COMMANDS if c[0] not in done]
        if not todo:                                     # 다 실행했으면 같은 짓을 다시 (섞기 · 흔들기)
            self.shuffle(game, hide=0)
            game.impact(0.0, 0.3, 6)
            return
        key, text = todo[0]
        self.shown.append((key, text))
        sound.play('click')
        getattr(self, 'do_' + key)(game)

    # ---------------------------------------------------------------- 명령들
    def do_color(self, game):
        self.color = True
        game.impact(0.0, 0.4, 8)

    def do_start(self, game):
        self.popups = []
        for i, (x, y) in enumerate(STAIRS):
            box = apps.MessageBox('경고 %d' % (i + 1), ['포인터가 감지되었습니다.', '이 PC에서 나갈 수 없습니다.'], 'warning',
                                  pos=(x, y))
            self.popups.append(game.wm.open(box))
        self.wobble = True
        game.wm.focus(self.cmd)

    def do_shutdown(self, game):
        import toast
        self.countdown = SHUTDOWN
        toast.show('로그오프하려고 합니다', 'Windows가 3분 후에 다시 시작됩니다.', '"포인터 제거"', icon='windows_logo')

    def do_move(self, game):
        self.shuffle(game, hide=3)

    def do_breaker(self, game):
        import toast
        game.wm.open(apps.APPS['breaker']())
        self.breaker = game.wm.find('breaker')
        x, y, w, h = BREAKER_RECT
        self.breaker.x, self.breaker.y, self.breaker.w, self.breaker.h = x, y, w, h
        game.wm.focus(self.cmd)
        toast.show('인터넷 차단기가 열렸습니다', 'CMD는 인터넷으로 명령을 받고 있습니다.', '차단기 창에 들어가 [끄기]를 밟으세요.', icon='exe')

    def shuffle(self, game, hide):
        icons = [n for n in fs.DESKTOP_FOLDER.children if n.pos is not None]
        for n in icons:
            self.saved_pos.setdefault(n, n.pos)
        spots = [n.pos for n in icons]
        random.shuffle(spots)
        for n, p in zip(icons, spots):
            n.pos = p
        for n in random.sample(icons, min(hide, len(icons))):
            fs.DESKTOP_FOLDER.remove(n)
            self.hidden.append(n)
        sound.play('throw')

    # ---------------------------------------------------------------- 끊기 · 고치기
    def cut(self, game):
        """인터넷을 끊었다: 명령이 멈추고, 실행된 명령 줄들이 버그가 된다"""
        import toast
        self.phase = 'fix'
        for i, (key, text) in enumerate(self.shown):
            if key == 'breaker':
                continue
            self.bugged.add(key)
            bug = BugLine(key, i)
            bug.rx = 60 + i * 83 % 400
            game.monsters.append(bug)
        sound.play('error')
        toast.show('연결이 끊겼습니다', 'CMD의 명령 줄들이 버그로 변했습니다.', '디버그 건(중단점)으로 하나씩 고치세요.', icon='terminal')
        if not self.bugged:
            self.finish(game)

    def fix(self, key):
        self.fixed.add(key)
        sound.play('ding')
        self.undo(key)

    def undo(self, key, game=None):
        if key == 'color':
            self.color = False
        elif key == 'start':
            self.wobble = False
        elif key == 'shutdown':
            self.countdown = None
        elif key == 'move':
            for n in self.hidden:
                if n.parent is None:
                    fs.DESKTOP_FOLDER.add(n)
            self.hidden = []
            for n, p in self.saved_pos.items():
                if n.parent is fs.DESKTOP_FOLDER:
                    n.pos = p
            self.saved_pos = {}

    def undo_all(self, game):
        for key in ('color', 'start', 'shutdown', 'move'):
            self.undo(key)

    def finish(self, game):
        import toast
        self.phase = 'ready'
        self.undo_all(game)
        sound.play('usb')
        toast.show('CMD를 고쳤습니다', '마우스 버튼이 다시 풀렸습니다.', '압축(Z)한 뒤 작업 표시줄 USB 아이콘 → 안전하게 제거', icon='usb')

    # ---------------------------------------------------------------- USB 아이콘
    def tray(self, game):
        """작업 표시줄 USB 아이콘을 눌렀다"""
        import toast
        import power_mode
        if self.phase == 'idle':
            self.start(game)
        elif self.phase in ('ready', 'done'):
            if not game.player.zipped:
                sound.play('error')
                toast.show('USB 대용량 저장 장치', '포인터가 너무 커서 USB로 옮길 수 없습니다.', 'Z 키로 압축하세요.', icon='usb')
                return
            self.phase = 'done'
            sound.play('usb_out')
            game.taskbar.usb_locked = False
            power_mode.start('ending')

    # ---------------------------------------------------------------- 화면 위 이상
    def draw_overlay(self):
        if self.color:                                   # color 4f: 화면이 붉게 뒤집힌다
            gfx.tint(0, 0, W, H, (255, 150, 150))
            for y in range(0, H, 8):
                gfx.fill(0, y, W, 2, (80, 0, 0, 40))
        if self.countdown is not None:
            m, s = divmod(int(self.countdown + 0.999), 60)
            w = 520
            gfx.fill((W - w) // 2, H - 56, w, 44, (0, 0, 0, 200))
            gfx.frame((W - w) // 2, H - 56, w, 44, (255, 80, 80), 2)
            gfx.text('Windows가 %d:%02d 후에 다시 시작됩니다' % (m, s), W / 2, H - 34, 18, WHITE, FONT_BOLD, align='center')
        if locked() and int(self.next_t * 2) % 2 == 0 and self.phase == 'chaos' and self.online():
            gfx.symbol(chr(0xE72E), 30, H - 30, 18, (255, 90, 90))


CREDITS = ['PoP_uP', '', '2D 게임 프로그래밍 기말 과제', '', '기획 · 프로그래밍 · 그림', '김헌수', '',
           '사용한 것', 'Python 3 · pico2d · SDL2', 'Segoe UI · 맑은 고딕 (Windows 글꼴)', '',
           '바탕화면을 탈출해 준 포인터에게', '고마워요!']

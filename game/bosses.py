# 중간 보스 둘과 그 부하 · 탄.
#   구간 2 크롬 공룡 (Chrome 창): 점프 짓밟기 + 충격파 · 꼬리 치기 · 선인장 연속 · 새끼 공룡 · 구멍 뚫고 탭 이동.
#       2페이즈에 거대 익룡으로 진화: 급강하 · 깃털 · 탭 폭풍 · 영상 속에 숨기 · 광고 창. 익룡 2마리.
#       착지 직후 1초 경직 동안만 데미지를 다 받는다 (평소엔 절반).
#   구간 3 파일 융합 블랙홀 (%appdata%\Local\Temp): 흡입 인력장 · 파편 8방향(2페이즈 16방향, 회전 반대).
#       시스템 파일을 빨아들이면 HP 100 회복. 스크롤바(사다리)를 붙잡고 있으면 끌려가지 않는다.
#       바탕 화면 그림 파일 · 아이콘 · 작업 표시줄 단추 · 다른 창까지 빨아들이고, 삼킨 것을 던진다. 쓰러지면 흩뿌린다.
import math
import random

import fs
import gfx
import sites
import sound
from fx import Effect, Ring, Spark, snap, BLOCK
from monsters import Monster, Popup
from config import *

YT_RED = (255, 0, 0)


def draw_pixels(rows, l, b, px, color, flip=False):
    n = len(rows)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '#':
                x = l + ((len(row) - 1 - c) if flip else c) * px
                gfx.fill(x, b + (n - 1 - r) * px, px, px, color)


# ==================================================================== 보스 탄
class FloorShot:
    """바닥을 따라 미끄러지는 탄: 공룡 착지 충격파, 선인장"""

    def __init__(self, win, x, y, vx, value, kind):
        self.win, self.x, self.y, self.vx = win, x, y, vx
        self.value, self.kind = value, kind
        self.dead = False
        self.age = 0.0

    def update(self, dt, game):
        self.age += dt
        self.x += self.vx * dt
        if self.win not in game.wm.visible():
            self.dead = True
            return
        l, b, w, h = self.win.app.content
        if not l - 40 <= self.x <= l + w + 40 or self.age > (0.9 if self.kind == 'wave' else 4):
            self.dead = True

    def rect(self):
        if self.kind == 'wave':
            return self.x - 14, self.y, 28, 26
        return self.x - 12, self.y, 24, 48

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        x, y, w, h = self.rect()
        if self.kind == 'wave':
            a = int(220 * max(0.0, 1 - self.age / 0.9))
            for i in range(3):
                gfx.fill(x + i * 8, y, 6, 10 + i * 6 if self.vx > 0 else 22 - i * 6, (83, 83, 83, a))
        else:
            c = (83, 83, 83)
            gfx.fill(x + 8, y, 8, h, c)                         # 크롬 공룡 게임 선인장
            gfx.fill(x, y + 18, 4, 16, c)
            gfx.fill(x + 4, y + 18, 4, 4, c)
            gfx.fill(x + 20, y + 24, 4, 14, c)
            gfx.fill(x + 16, y + 24, 4, 4, c)
        gfx.pop_clip()


class Shard:
    """블랙홀 파편: 사방으로 날아가는 깨진 파일 조각"""
    SPEED = 380

    def __init__(self, win, x, y, a, value=10):
        self.win, self.x, self.y = win, x, y
        self.vx, self.vy = math.cos(a) * self.SPEED, math.sin(a) * self.SPEED
        self.value = value
        self.dead = False
        self.age = 0.0

    def update(self, dt, game):
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.win not in game.wm.visible():
            self.dead = True
            return
        l, b, w, h = self.win.app.content
        if not (l <= self.x <= l + w and b <= self.y <= b + h) or self.age > 4:
            self.dead = True

    def rect(self):
        return self.x - 8, self.y - 8, 16, 16

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        gfx.fill(self.x - 8, self.y - 8, 16, 16, (250, 250, 250))
        gfx.frame(self.x - 8, self.y - 8, 16, 16, (120, 60, 200))
        gfx.fill(self.x - 4, self.y + 2, 8, 2, (120, 60, 200))
        gfx.fill(self.x - 4, self.y - 2, 6, 2, (120, 60, 200))
        gfx.pop_clip()


# ==================================================================== 크롬 공룡 (2페이즈: 거대 익룡)
DINO = [
    '..........######..',
    '.........##.######',
    '.........#########',
    '.........#########',
    '.........#####....',
    '.........########.',
    '#.......#####.....',
    '#.....#######.....',
    '##...#########....',
    '###.##########....',
    '##############....',
    '.############.....',
    '..##########......',
    '...########.......',
    '....###..##.......',
    '....##....#.......',
    '....#.....#.......',
    '....##....##......',
]
PTERO = [
    '....#.......',
    '...##.......',
    '..###.......',
    '.#####......',
    '###########.',
    '..#########.',
    '.....####...',
]
# 거대 익룡 (왼쪽을 본다): 날개 위 · 날개 아래
GIANT_UP = [
    '..........##............',
    '..........####..........',
    '..........#####.........',
    '.....#....######........',
    '....##....#######.......',
    '...###....########......',
    '..#####...########......',
    '.#######..#########.....',
    '########################',
    '....####################',
    '......################..',
    '.......##############...',
    '........############....',
    '..........#######.......',
    '...........##..##.......',
    '...........#...#........',
]
GIANT_DOWN = [
    '........................',
    '.....#..................',
    '....##..................',
    '...###..................',
    '..#####.................',
    '.########...............',
    '########################',
    '....####################',
    '......################..',
    '.......##############...',
    '........############....',
    '........########........',
    '........#######.........',
    '........######..........',
    '........####............',
    '........##..............',
]


class PageHole(Effect):
    """페이지에 뚫린 구멍: 벌어졌다가 오므라든다. 보스가 탭 사이를 오가는 통로"""

    def __init__(self, win, x, y, r=70, life=0.9):
        super().__init__(win)
        self.x, self.y, self.r, self.life = x, y, r, life

    def paint(self, k):
        r = self.r * min(1.0, k * 5, (1 - k) * 5)
        for i in range(int(-r // 8), int(r // 8) + 1):
            y = i * 8
            jag = (i * 5 % 3) * 8
            half = max(0.0, r * r - y * y) ** 0.5 + jag
            gfx.fill(self.x - half - 8, self.y + y, half * 2 + 16, 8, (150, 150, 150))
            gfx.fill(self.x - half, self.y + y, half * 2, 8, (16, 16, 22))
        for n in range(6):                              # 안쪽으로 빨려 드는 글자 조각
            a = n * 1.05 + k * 9
            gfx.fill(self.x + math.cos(a) * r * (0.9 - k * 0.6), self.y + math.sin(a) * r * (0.9 - k * 0.6), 8, 8,
                     (66, 133, 244) if n % 2 else (234, 67, 53))


class Feather(Shard):
    """익룡 깃털: 부채꼴로 날아간다"""
    SPEED = 430

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        a = math.atan2(self.vy, self.vx)
        for i in range(5):
            s = 9 - i if i else 5
            gfx.fill(self.x - math.cos(a) * i * 6 - s / 2, self.y - math.sin(a) * i * 6 - s / 2, s, s,
                     (200, 60, 50) if i == 0 else (83, 83, 83))
        gfx.pop_clip()


class MiniDino(Monster):
    """새끼 공룡: 뛰어다니며 포인터에게 달려든다"""
    PX = 2
    w = h = 36
    max_hp = 14
    contact_damage = 6
    RUN, JUMP = 190, 760

    def __init__(self, folder, rx, ry=0.0):
        super().__init__(folder, rx, ry)
        self.pace = random.uniform(0.8, 1.2)
        self.wait = random.uniform(0.3, 0.9)

    def think(self, dt, game):
        p = game.player
        if p.win is not self.win or p.dead:
            self.vx = 0
            return
        self.wait -= dt
        cx, cy = self.center()
        px, py = p.center()
        if self.on_ground:
            self.facing = 1 if px > cx else -1
            self.vx = self.facing * self.RUN * self.pace
            if self.wait <= 0 and (py > cy + 60 or abs(px - cx) < 150):
                self.vy = self.JUMP
                self.wait = random.uniform(0.7, 1.5)

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        bob = 3 if self.on_ground and int(self.anim_t * 12) % 2 else 0
        draw_pixels(DINO, x, y + bob, self.PX, WHITE if self.flash > 0 else (83, 83, 83), self.facing < 0)
        if self.hp < self.max_hp:
            gfx.fill(x, y + h + 6, w, 4, (60, 60, 60))
            gfx.fill(x, y + h + 6, w * max(0, self.hp) / self.max_hp, 4, CLOSE_RED)
        gfx.pop_clip()


class ChromeDino(Monster):
    boss = True
    PX = 7
    max_hp = 400
    GRAVITY = 2600
    MAX_TABS, MAX_MINIS, MAX_ADS = 6, 4, 2
    HIDE_HITS = 3                       # 영상 속에 숨었을 때 이만큼 맞으면 튀어나온다

    def __init__(self, folder, rx, ry=0.0):
        self.w = self.h = 18 * self.PX
        super().__init__(folder, rx, ry)
        self.title = '크롬 공룡'
        self.state, self.timer = 'ambush', 0.6
        self.facing = 1
        self.phase = 1
        self.form = 'dino'              # dino | ptero
        self.summoned = False
        self.cactus_left = 0
        self.last = None                # 방금 쓴 공격 (연달아 쓰지 않는다)
        self.aim = (0, 0)               # 급강하 목표 (내용 영역 기준)
        self.trail = []                 # 급강하 잔상
        self.hops = 0                   # 탭 구멍을 몇 번 더 지날지
        self.tick = 0.0                 # 탭 폭풍 · 영상 속 공격 간격
        self.hide_tab = None            # 숨어 있는 유튜브 탭
        self.hide_hits = 0
        self.ads = []                   # 띄운 광고 창

    @property
    def speed(self):
        return 1.3 if self.phase == 2 else 1.0

    @property
    def gone(self):
        """구멍 속에 있어서 보이지도 맞지도 않는다"""
        return self.state in ('hole', 'peek')

    @property
    def contact_damage(self):
        return 0 if self.gone or self.state in ('hide', 'morph', 'stagger') else 10

    # ---------------------------------------------------------------- 자리
    def screen_in_video(self):
        """숨어 있는 영상 화면에서 창 안에 보이는 부분 (없으면 None)"""
        if self.win is None:
            return None
        l, b, w, h = self.win.app.player_rect
        al, ab, aw, ah = self.area()
        x0, y0, x1, y1 = max(l, al), max(b, ab), min(l + w, al + aw), min(b + h, ab + ah)
        return (x0, y0, x1 - x0, y1 - y0) if x1 - x0 > 60 and y1 - y0 > 50 else None

    def rect(self):
        if self.gone:
            return -9999, -9999, 1, 1
        if self.state == 'hide':
            v = self.screen_in_video()
            if v:
                l, b, w, h = v
                return (l + (w - 110) * (0.5 + 0.45 * math.sin(self.anim_t * 1.7)),
                        b + max(0, h - 80) * (0.45 + 0.35 * math.sin(self.anim_t * 2.9)), 110, 76)
        return super().rect()

    def place(self, x, y):
        """몸 가운데를 화면 (x, y)로 (창 안으로 밀어 넣는다)"""
        l, b, w, h = self.area()
        self.rx = min(max(x - l - self.w / 2, 0), max(0, w - self.w))
        self.ry = min(max(y - b - self.h / 2, 0), max(0, h - self.h))

    # ---------------------------------------------------------------- 맞기
    def hit(self, damage, kind, from_x):
        # 경직 중이 아니면 절반만 들어간다. 밀리지도 기절하지도 않는다
        if self.gone or self.state == 'morph':
            return
        if self.state != 'stagger':
            damage = max(1, damage // 2)
        if self.state == 'hide':
            self.hide_hits += 1
        self.hp -= damage
        self.flash = 0.12
        if self.hp <= 0:
            self.dead = True
        self.last_damage = damage

    # ---------------------------------------------------------------- 매 프레임
    def update(self, dt, game):
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt
        self.stun = 0.0
        self.burn = self.slow = 0.0
        self.update_ads(dt, game)
        if self.phase == 1 and self.hp <= self.max_hp // 2 and not self.gone:
            self.enrage(game)
        self.think(dt, game)
        self.physics(dt, game)

    def enrage(self, game):
        """2페이즈: 몸이 부풀며 거대 익룡으로 바뀐다"""
        self.phase = 2
        self.state, self.timer = 'morph', 1.8
        self.vx = self.vy = 0
        game.effects.append(Popup(self.win, *self.center(), '분노!', CLOSE_RED, 26))
        game.impact(0.1, 0.8, 12)
        sound.play('boom')
        if not self.summoned:
            self.summoned = True
            l, b, w, h = self.area()
            for i in (0, 1):
                game.monsters.append(Ptero(self.folder, 60 + i * (w - 180), h - 120))

    def evolve(self, game):
        cx, cy = self.center()
        self.form, self.title = 'ptero', '크롬 익룡'
        self.w, self.h = 24 * self.PX, 16 * self.PX
        self.place(cx, cy + 60)
        self.state, self.timer = 'hover', 0.8
        game.impact(0.12, 0.6, 12)
        sound.play('bsod')
        for i in range(3):
            game.effects.append(Ring(self.win, cx, cy, 70 + i * 50, (234, 67, 53)))
        game.effects.append(Spark(self.win, cx, cy, (83, 83, 83), 16))
        game.section.hint('giant', '크롬 공룡이 익룡으로 진화했다!', '바닥에 내리꽂은 직후가 기회입니다.',
                          '영상 속에 숨으면 세 번 때리거나 그 탭을 닫으세요.')

    def physics(self, dt, game):
        l, b, w, h = self.area()
        if self.state in ('hole', 'peek', 'hide', 'morph'):
            return
        if self.form == 'ptero':
            if self.state == 'stagger':
                self.vx, self.vy = 0, self.vy - self.GRAVITY * dt
            self.rx += self.vx * dt
            self.ry += self.vy * dt
            self.rx = min(max(self.rx, 0), max(0, w - self.w))
            self.ry = min(max(self.ry, 0), max(0, h - self.h))
            if self.ry <= 0:
                self.vy = max(0, self.vy)
            return
        if self.ry > 0 or self.vy > 0:
            self.vy -= self.GRAVITY * dt
        self.rx += self.vx * dt
        self.ry += self.vy * dt
        self.rx = min(max(self.rx, 0), max(0, w - self.w))
        if self.ry <= 0:
            if self.vy < 0:
                self.ry, self.vy = 0.0, 0.0
                self.land(game)
            self.ry = 0.0

    def land(self, game):
        if self.state not in ('stomp', 'ambush'):
            return
        self.crash(game, 20)

    def crash(self, game, damage, stun=1.0):
        """바닥에 부딪힘: 양옆 충격파 + 경직"""
        self.vx = self.vy = 0
        cx = self.center()[0]
        _, b, _, _ = self.area()
        game.impact(0.06, 0.3, 8)
        for d in (-1, 1):
            game.bullets.append(FloorShot(self.win, cx + d * self.w / 2, b, d * 520, 10, 'wave'))
        p = game.player
        if p.win is self.win and abs(p.center()[0] - cx) < self.w / 2 + 10 and p.y < b + 40:
            game.hurt_player(damage, cx)
        self.stagger(game, stun)

    def stagger(self, game, stun):
        self.state, self.timer = 'stagger', stun
        cx = self.center()[0]
        game.effects.append(Popup(self.win, cx, self.area()[1] + self.ry + self.h + 30, '경직!', (255, 200, 0), 20))

    # ---------------------------------------------------------------- 생각
    def think(self, dt, game):
        p = game.player
        self.timer -= dt * (1.0 if self.state in ('stagger', 'morph', 'hide', 'peek') else self.speed)
        if self.state == 'morph':
            if self.timer <= 0:
                self.evolve(game)
            return
        if self.state == 'ambush':
            return                      # 검색창에서 튀어나와 떨어지는 중 (착지하면 경직)
        l, b, w, h = self.area()
        if self.state == 'hole':
            self.in_hole(game)
            return
        if self.state == 'peek':
            if self.timer <= 0:
                self.come_out(game)
            return
        if self.state == 'hide':
            self.in_video(dt, game)
            return
        cx, cy = self.center()
        px, py = p.center() if p.win is self.win else (cx, cy)
        if self.state in ('idle', 'stagger', 'windup', 'hover') and (self.ry == 0 or self.form == 'ptero'):
            self.facing = 1 if px >= cx else -1
        if self.state == 'burrow':
            self.vx = self.vy = 0
            if self.timer <= 0:
                self.state, self.timer = 'hole', 0.45
                sound.play('throw')
        elif self.form == 'dino':
            self.think_dino(dt, game, px, cx)
        else:
            self.think_ptero(dt, game, px, py, cx, cy)

    def think_dino(self, dt, game, px, cx):
        p = game.player
        l, b, w, h = self.area()
        if self.state in ('idle', 'stagger'):
            self.vx = 0
            if self.timer <= 0:
                self.next_attack(game, px, cx)
        elif self.state == 'windup':     # 꼬리 치기 준비
            if self.timer <= 0:
                if p.win is self.win and abs(px - cx) < self.w / 2 + 110 and p.y < b + self.h * 0.7:
                    game.hurt_player(15, cx)
                game.effects.append(Popup(self.win, cx - self.facing * 90, b + 40, '휘익', (83, 83, 83), 18))
                self.state, self.timer = 'idle', 0.7
        elif self.state == 'cactus':
            if self.timer <= 0:
                game.bullets.append(FloorShot(self.win, cx + self.facing * self.w / 2, b, self.facing * 460, 10,
                                              'cactus'))
                self.cactus_left -= 1
                self.timer = 0.5
                if self.cactus_left <= 0:
                    self.state, self.timer = 'idle', 0.9
        elif self.state == 'roar':
            if self.timer <= 0:
                self.call_minis(game, 2)
                self.state, self.timer = 'idle', 0.9

    def next_attack(self, game, px, cx):
        roll = random.random()
        if self.last != 'roar' and roll < 0.18 and self.minis(game) < self.MAX_MINIS:
            self.last = 'roar'
            self.state, self.timer = 'roar', 0.5
        elif self.last != 'burrow' and roll < 0.38:
            self.burrow(game, 1)
        elif abs(px - cx) < self.w / 2 + 100 and random.random() < 0.6:
            self.last = 'windup'
            self.state, self.timer = 'windup', 0.35
        elif random.random() < 0.5:
            self.last = 'stomp'
            self.state = 'stomp'
            self.vy = 1150
            self.vx = (px - cx) / 0.88 * self.speed
        else:
            self.last = 'cactus'
            self.state, self.timer = 'cactus', 0.2
            self.cactus_left = 3

    def think_ptero(self, dt, game, px, py, cx, cy):
        l, b, w, h = self.area()
        if self.state in ('idle', 'stagger'):
            if self.timer <= 0:
                self.state, self.timer = 'hover', 0.9
                self.vy = 320
        elif self.state == 'hover':
            # 포인터 위쪽에서 크게 맴돈다
            tx = px + math.sin(self.anim_t * 2.1) * 240
            ty = min(b + h - self.h / 2 - 10, py + 210 + math.sin(self.anim_t * 3.3) * 50)
            self.vx = max(-420, min(420, (tx - cx) * 3))
            self.vy = max(-380, min(380, (ty - cy) * 3))
            if self.timer <= 0:
                self.next_flight(game, px, py)
        elif self.state == 'aim':        # 급강하 조준: 빨간 선
            self.vx = self.vy = 0
            if self.timer > 0.25:
                self.aim = (px - l, 0)
            self.facing = 1 if self.aim[0] + l >= cx else -1
            if self.timer <= 0:
                self.start_dive()
        elif self.state == 'dive':
            self.trail = (self.trail + [(self.rx, self.ry)])[-6:]
            if self.ry <= 0 or self.timer <= 0:
                self.trail = []
                self.crash(game, 20, 1.3)
        elif self.state == 'feathers':
            self.vx = self.vy = 0
            if self.timer <= 0:
                a = math.atan2(py - cy, px - cx)
                for i in range(-2, 3):
                    game.bullets.append(Feather(self.win, cx, cy, a + i * 0.22, 8))
                sound.play('shoot')
                self.cactus_left -= 1
                self.timer = 0.55
                if self.cactus_left <= 0:
                    self.state, self.timer = 'hover', 1.0
        elif self.state == 'storm':      # 탭 폭풍: 탭이 막 열리고 닫히고 바뀐다
            self.vx = math.sin(self.anim_t * 5) * 620
            self.vy = math.cos(self.anim_t * 7) * 320
            self.facing = 1 if self.vx > 0 else -1
            self.tick -= dt
            if self.tick <= 0:
                self.tick = 0.32
                self.shuffle_tabs(game)
            if self.timer <= 0:
                self.start_aim()
        elif self.state == 'roar':
            self.vx = self.vy = 0
            if self.timer <= 0:
                self.call_minis(game, 3)
                self.state, self.timer = 'hover', 0.8

    FLIGHTS = ('aim', 'aim', 'feathers', 'burrow', 'burrow', 'hide', 'storm', 'roar', 'ads')

    def next_flight(self, game, px, py):
        pool = [f for f in self.FLIGHTS if f != self.last and not (f == 'roar' and self.minis(game) >= self.MAX_MINIS)]
        pick = random.choice(pool)
        self.last = pick
        if pick == 'aim':
            self.start_aim()
        elif pick == 'feathers':
            self.state, self.timer, self.cactus_left = 'feathers', 0.4, 2
        elif pick == 'burrow':
            self.burrow(game, random.choice((2, 3)))
        elif pick == 'hide':
            self.go_hide(game)
        elif pick == 'storm':
            self.state, self.timer, self.tick = 'storm', 3.0, 0.0
        elif pick == 'roar':
            self.state, self.timer = 'roar', 0.5
        else:
            self.open_ads(game)
            self.state, self.timer = 'hover', 1.0

    def start_aim(self):
        self.state, self.timer = 'aim', 0.8

    def start_dive(self):
        l, b, w, h = self.area()
        dx, dy = self.aim[0] - (self.rx + self.w / 2), self.aim[1] - self.ry
        d = math.hypot(dx, dy) or 1
        self.vx, self.vy = dx / d * 980, min(-200, dy / d * 980)
        self.state, self.timer = 'dive', 2.0
        self.trail = []
        sound.play('dash')

    # ---------------------------------------------------------------- 탭
    def open_tab(self, game, url):
        """탭을 새로 열고 그리로 옮긴다. 너무 많으면 먼저 연 보스 탭을 닫는다"""
        app = self.win.app
        mine = [t for t in app.tabs if t.boss]
        if len(mine) >= self.MAX_TABS:
            self.close_tab(mine[0])
        app.new_tab(url)
        app.tab.boss, app.tab.born = True, self.anim_t
        app.tab.playing = url.startswith('youtube.com/watch')
        app.switch_tab(app.active)
        sound.play('click')
        return app.tab

    def close_tab(self, tab):
        app = self.win.app
        if tab in app.tabs and len(app.tabs) > 1:
            app.close_tab(app.tabs.index(tab))

    def shuffle_tabs(self, game):
        app = self.win.app
        mine = [t for t in app.tabs if t.boss]
        roll = random.random()
        if len(mine) < 3 or roll < 0.4:
            self.open_tab(game, self.wild())
        elif roll < 0.65:
            app.switch_tab(random.choice([i for i in range(len(app.tabs)) if i != app.active] or [app.active]))
            sound.play('click')
        else:
            self.close_tab(random.choice(mine))
            sound.play('click')
        game.impact(0.0, 0.1, 3)

    def wild(self):
        now = self.win.app.url
        return random.choice([u for u in sites.WILD if u != now])

    # ---------------------------------------------------------------- 구멍으로 탭 이동
    def burrow(self, game, hops):
        self.last = 'burrow'
        self.hops = hops
        self.state, self.timer = 'burrow', 0.35
        x, y = self.center()
        game.effects.append(PageHole(self.win, x, y, 95))
        game.impact(0.0, 0.2, 5)
        sound.play('crack')

    def in_hole(self, game):
        """구멍 속: 다른 탭으로 옮겨 가서 새 구멍을 뚫는다"""
        if self.timer > 0:
            return
        if random.random() < 0.6 or len(self.win.app.tabs) < 2:
            self.open_tab(game, self.wild())
        else:
            app = self.win.app
            app.switch_tab(random.choice([i for i in range(len(app.tabs)) if i != app.active]))
        l, b, w, h = self.area()
        p = game.player
        px = p.center()[0] if p.win is self.win else l + w / 2
        self.hops -= 1
        if self.hops > 0:                       # 얼굴만 내밀었다가 또 다른 탭으로
            x, y = l + random.uniform(0.15, 0.85) * w, b + random.uniform(0.3, 0.8) * h
            game.effects.append(PageHole(self.win, x, y, 70, 0.6))
            sound.play('crack')
            self.timer = 0.5
            return
        x = px + random.choice((-1, 1)) * random.uniform(120, 260) if self.form == 'ptero' else px
        self.place(x, b + h * 0.78)
        game.effects.append(PageHole(self.win, l + self.rx + self.w / 2, b + self.ry + self.h / 2, 110, 1.0))
        sound.play('crack')
        self.state, self.timer = 'peek', 0.5

    def come_out(self, game):
        l, b, w, h = self.area()
        cx = l + self.rx + self.w / 2
        game.effects.append(Spark(self.win, cx, b + self.ry + self.h / 2, (16, 16, 22), 12))
        game.impact(0.0, 0.2, 6)
        if self.form == 'dino':
            self.state, self.vx, self.vy = 'stomp', 0, -60
        else:
            p = game.player
            self.aim = ((p.center()[0] if p.win is self.win else cx) - l, 0)
            self.start_dive()

    # ---------------------------------------------------------------- 영상 속에 숨기
    def go_hide(self, game):
        x, y = self.center()
        game.effects.append(PageHole(self.win, x, y, 100, 0.6))
        self.hide_tab = self.open_tab(game, 'youtube.com/watch?v=' + random.choice(('v1', 'v2', 'v3', 'v4', 'v5')))
        self.hide_tab.scroll = 0
        self.hide_hits = 0
        self.vx = self.vy = 0
        self.state, self.timer, self.tick = 'hide', 8.0, 1.2
        sound.play('throw')
        game.effects.append(Popup(self.win, x, y, '영상 속으로 숨었다!', YT_RED, 22))

    def in_video(self, dt, game):
        app = self.win.app
        v = self.screen_in_video()
        if self.hide_tab not in app.tabs or app.tab is not self.hide_tab:
            self.kicked(game, '탭에서 쫓겨났다!')       # 그 탭을 닫거나 다른 탭으로 옮겼다
            return
        if v is None:
            if self.timer < 7.0:                        # 창이 너무 작아 영상이 안 보인다
                self.kicked(game, '들켰다!')
            return
        if self.hide_hits >= self.HIDE_HITS:
            self.kicked(game, '영상에서 끌려 나왔다!')
            return
        x, y, w, h = self.rect()
        p = game.player
        self.tick -= dt
        if self.tick <= 0 and p.win is self.win:
            self.tick = 1.4
            a = math.atan2(p.center()[1] - y - h / 2, p.center()[0] - x - w / 2)
            self.facing = 1 if math.cos(a) > 0 else -1
            for i in (-1, 0, 1):
                game.bullets.append(Feather(self.win, x + w / 2, y + h / 2, a + i * 0.25, 8))
            if self.minis(game) < 2:
                self.call_minis(game, 1)
        if self.timer <= 0:                             # 끝까지 못 찾으면 스스로 튀어나와 급강하
            self.place(x + w / 2, y + h / 2)
            self.state = 'hover'
            self.start_aim()

    def kicked(self, game, why):
        x, y, w, h = self.rect()
        self.place(x + w / 2, y + h / 2)
        game.effects.append(Spark(self.win, x + w / 2, y + h / 2, YT_RED, 16))
        game.effects.append(Popup(self.win, x + w / 2, y + h + 20, why, YT_RED, 20))
        game.impact(0.08, 0.35, 9)
        sound.play('crack')
        self.vy = 0
        self.hide_tab = None
        self.stagger(game, 2.0)

    # ---------------------------------------------------------------- 새끼 공룡 · 광고 창
    def minis(self, game):
        return sum(1 for m in game.monsters if isinstance(m, MiniDino) and not m.dead)

    def call_minis(self, game, n):
        l, b, w, h = self.area()
        for _ in range(min(n, self.MAX_MINIS - self.minis(game))):
            rx = random.uniform(0.05, 0.95) * max(0, w - MiniDino.w)
            mini = MiniDino(self.folder, rx, h * 0.7)
            mini.win = self.win
            game.monsters.append(mini)
            game.effects.append(PageHole(self.win, l + rx + 18, b + h * 0.7 + 18, 34, 0.7))
        sound.play('notify')
        game.effects.append(Popup(self.win, *self.center(), '크아앙!', (83, 83, 83), 24))
        game.impact(0.0, 0.25, 6)

    def open_ads(self, game):
        l, b, w, h = self.win.rect()
        for i in range(self.MAX_ADS - len(self.ads)):
            aw, ah = sites.AdPopup.size
            x = min(W - aw, max(0, l + random.choice((-0.15, 0.1, 0.6, 0.85)) * w))
            y = min(H - ah, max(TASKBAR_H, b + random.uniform(0.2, 0.8) * h))
            self.ads.append(game.wm.open(sites.AdPopup(int(x), int(y))))
        sound.play('error')

    def update_ads(self, dt, game):
        for win in list(self.ads):
            win.app.left -= dt
            if win not in game.wm.windows:
                self.ads.remove(win)
            elif win.app.left <= 0:
                game.wm.close(win)
                self.ads.remove(win)

    def cleanup(self, game):
        """쓰러졌다: 새끼 · 익룡 · 광고 창을 치우고 보스가 연 탭을 닫는다"""
        for m in game.monsters:
            if isinstance(m, (MiniDino, Ptero)) and m.folder is self.folder:
                m.dead = True
        for win in self.ads:
            if win in game.wm.windows:
                game.wm.close(win)
        self.ads = []
        if self.win is not None and self.win in game.wm.windows:
            app = self.win.app
            keep = [t for t in app.tabs if not t.boss]
            if keep:
                app.tabs[:] = keep
                app.switch_tab(min(app.active, len(keep) - 1))
            else:
                app.tabs[:] = [app.tab]
                app.tab.boss = False
                app.switch_tab(0)
                app.go('google.com')

    # ---------------------------------------------------------------- 그리기
    def draw(self):
        if self.gone:
            return
        if self.state == 'hide':
            self.draw_in_video()
            return
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        if self.state == 'burrow':              # 구멍으로 빨려 들며 작아진다
            k = max(0.1, min(1.0, self.timer / 0.35))
            px = max(1, int(self.PX * k))
            rows = DINO if self.form == 'dino' else GIANT_UP
            draw_pixels(rows, x + w / 2 - len(rows[0]) * px / 2, y + h / 2 - len(rows) * px / 2, px, (83, 83, 83),
                        (self.facing < 0) == (self.form == 'dino'))
        elif self.form == 'dino':
            self.draw_dino(x, y, w, h)
        else:
            self.draw_giant(x, y, w, h)
        gfx.pop_clip()

    def draw_dino(self, x, y, w, h):
        c = WHITE if self.flash > 0 else (83, 83, 83) if self.state != 'stagger' else (130, 130, 130)
        rows, px, flip = DINO, self.PX, self.facing < 0
        if self.state == 'morph':                               # 깜빡이며 익룡으로 부푼다
            k = 1 - max(0.0, self.timer / 1.8)
            jitter = random.randint(-4, 4)
            if int(self.anim_t * (6 + 20 * k)) % 2:
                rows, flip = GIANT_UP, not flip
            c = (234, 67, 53) if int(self.anim_t * 20) % 2 else (83, 83, 83)
            px = int(self.PX * (1 + 0.15 * k))
            gfx.text('진화 중...', x + w / 2, y + h + 44, 20, CLOSE_RED, FONT_BOLD, align='center')
            x, y = x + w / 2 - len(rows[0]) * px / 2 + jitter, y + k * 60
        draw_pixels(rows, x, y, px, c, flip)
        if self.state == 'morph':
            return
        ex = x + (11 if self.facing > 0 else 6) * self.PX
        if self.state == 'stagger':                             # 눈이 x
            gfx.fill(ex, y + 16 * self.PX, self.PX, self.PX, WHITE)
        else:                                                   # 노려보는 빨간 눈
            gfx.fill(ex, y + 16 * self.PX, self.PX, self.PX, (234, 67, 53))
        if self.state in ('windup', 'roar'):
            gfx.text('!', x + w / 2, y + h + 20, 28, CLOSE_RED, FONT_BOLD, align='center')

    def draw_giant(self, x, y, w, h):
        l, b, _, _ = self.area()
        if self.state == 'aim':
            tx, ty = l + self.aim[0], b + self.aim[1]
            cx, cy = x + w / 2, y + h / 2
            if int(self.anim_t * 14) % 2:
                for i in range(0, 20):
                    gfx.fill(cx + (tx - cx) * i / 20 - 3, cy + (ty - cy) * i / 20 - 3, 6, 6, (234, 67, 53, 200))
            gfx.frame(tx - 60, ty, 120, 12, (234, 67, 53), 3)
        for i, (rx, ry) in enumerate(self.trail):
            draw_pixels(GIANT_UP, l + rx, b + ry, self.PX, (234, 67, 53, 25 + i * 14), self.facing > 0)
        if self.state == 'dive':
            rows = GIANT_UP
        elif self.state == 'stagger':
            rows = GIANT_DOWN
        else:
            rate = 14 if self.state in ('feathers', 'storm') else 7
            rows = GIANT_UP if int(self.anim_t * rate) % 2 else GIANT_DOWN
        c = WHITE if self.flash > 0 else (130, 130, 130) if self.state == 'stagger' else (70, 70, 74)
        draw_pixels(rows, x + self.PX // 2, y - self.PX // 2, self.PX, (0, 0, 0, 45), self.facing > 0)  # 그림자
        draw_pixels(rows, x, y, self.PX, c, self.facing > 0)
        head = 8 if rows is GIANT_UP else 6                      # 눈: 머리 줄 바로 위
        ex = x + ((24 - 1 - 5) if self.facing > 0 else 5) * self.PX
        gfx.fill(ex, y + (16 - head) * self.PX, self.PX, self.PX, WHITE if self.state == 'stagger' else (255, 60, 50))
        if self.state == 'roar':
            gfx.text('!', x + w / 2, y + h + 20, 28, CLOSE_RED, FONT_BOLD, align='center')

    def draw_in_video(self):
        v = self.screen_in_video()
        if v is None:
            return
        gfx.push_clip(*self.area())
        gfx.push_clip(*v)
        l, b, w, h = v
        x, y, rw, rh = self.rect()
        rows = GIANT_UP if int(self.anim_t * 7) % 2 else GIANT_DOWN
        px = 4
        shift = random.randint(-3, 3) if random.random() < 0.2 else 0
        draw_pixels(rows, x + 4 + shift, y, px, (255, 0, 70, 120), self.facing > 0)     # 색이 어긋난 화면 노이즈
        draw_pixels(rows, x - 4 - shift, y, px, (0, 200, 255, 120), self.facing > 0)
        draw_pixels(rows, x, y, px, WHITE if self.flash > 0 else (30, 30, 34), self.facing > 0)
        for i in range(0, int(h), 6):
            gfx.fill(l, b + i, w, 2, (0, 0, 0, 50))
        gfx.text('● LIVE  숨은 공룡 %d / %d' % (self.hide_hits, self.HIDE_HITS), l + 16, b + h - 20, 15, YT_RED, FONT_BOLD)
        gfx.pop_clip()
        gfx.pop_clip()


class Ptero(Monster):
    """2페이즈에 날아오는 익룡: 사인 곡선으로 오르내리며 포인터에게 다가온다"""
    PX = 5
    w, h = 12 * 5, 7 * 5
    max_hp = 30
    contact_damage = 10

    def __init__(self, folder, rx, ry):
        super().__init__(folder, rx, ry)
        self.base = ry

    def physics(self, dt, game):
        l, b, w, h = self.area()
        self.rx = min(max(self.rx + self.vx * dt, 0), w - self.w)
        self.ry = min(max(self.base + math.sin(self.anim_t * 3) * 50, 0), h - self.h)

    def think(self, dt, game):
        p = game.player
        if p.win is self.win:
            px, py = p.center()
            cx, cy = self.center()
            self.facing = 1 if px > cx else -1
            self.vx = self.facing * 140
            l, b, w, h = self.area()
            self.base += max(-80 * dt, min(80 * dt, (py - b - self.h / 2) - self.base))

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        flap = PTERO if int(self.anim_t * 6) % 2 else PTERO[::-1]
        draw_pixels(flap, x, y, self.PX, WHITE if self.flash > 0 else (83, 83, 83), self.facing > 0)
        gfx.pop_clip()


class Debris(Effect):
    """날아가는 아이콘 · 그림 조각. 안으로(빨려 듦)는 나선을 그리며 작아지고, 밖으로(토해 냄)는 목표 자리까지 날아간다.
    화면 전체를 가로지르므로 창 안으로 자르지 않는다"""

    def __init__(self, hole, x, y, icon, life=1.3, out=False, target=None, picture=None):
        super().__init__(hole.win, clip=False)
        self.hole, self.icon, self.life, self.out, self.picture = hole, icon, life, out, picture
        self.start = (x, y)
        self.c = target or hole.center()
        self.spin = 0.0 if target else random.choice((-1, 1)) * random.uniform(2.5, 4.5)
        self.arrive = None              # 다 날아가면 부를 일

    def update(self, dt, game):
        self.t += dt
        if self.t >= self.life:
            self.dead = True
            if self.arrive:
                self.arrive()

    def pos(self, k):
        if not self.out and self.hole.win is not None and not self.hole.dead:
            self.c = self.hole.center()
        sx, sy = self.start
        cx, cy = self.c
        if self.out:                    # 블랙홀(start)에서 목표(c)로 포물선
            e = 1 - (1 - k) ** 2
            return sx + (cx - sx) * e, sy + (cy - sy) * e + math.sin(k * math.pi) * 160, e
        e = k * k
        r0, a0 = math.hypot(sx - cx, sy - cy), math.atan2(sy - cy, sx - cx)
        a = a0 + self.spin * e
        return cx + math.cos(a) * r0 * (1 - e), cy + math.sin(a) * r0 * (1 - e), 1 - e

    def paint(self, k):
        x, y, s = self.pos(k)
        size = 48 if s > 0.66 else 32 if s > 0.33 else 16
        if self.picture is not None:
            self.picture.draw_fit(snap(x - size / 2), snap(y - size / 2), size, size)
        else:
            gfx.icon(self.icon, size if size != 48 else 32, snap(x - size / 2), snap(y - size / 2))


class Streak(Effect):
    """화면 곳곳에서 블랙홀 창으로 빨려 드는 빛줄기 (4px 블록 줄)"""
    life = 0.7

    def __init__(self, hole, x, y, color):
        super().__init__(hole.win, clip=False)
        self.hole, self.x, self.y, self.color = hole, x, y, color

    def paint(self, k):
        cx, cy = self.hole.center() if self.hole.win is not None and not self.hole.dead else (self.x, self.y)
        for i in range(6):
            q = min(1.0, k * 1.3 + i * 0.035)
            x, y = self.x + (cx - self.x) * q, self.y + (cy - self.y) * q
            gfx.fill(snap(x), snap(y), BLOCK, BLOCK, self.color + (int(220 * (1 - i / 6)),))


class Flash(Effect):
    """창 안이 잠깐 번쩍: 시스템 파일을 삼키면 블루스크린 색, 변신하면 흰빛"""

    def __init__(self, win, color, life=0.35, sad=False):
        super().__init__(win)
        self.color, self.life, self.sad = color, life, sad

    def paint(self, k):
        l, b, w, h = self.win.client_rect()
        gfx.fill(l, b, w, h, self.color + (int(200 * (1 - k)),))
        if self.sad:
            gfx.text(':(', l + 60, b + h - 90, 80, (255, 255, 255, int(255 * (1 - k))), FONT_SEMILIGHT)


class Implode(Effect):
    """쓰러질 때: 흰빛으로 쪼그라들었다가 터진다"""
    life = 1.6

    def __init__(self, win, x, y, r):
        super().__init__(win)
        self.x, self.y, self.r = x, y, r

    def paint(self, k):
        if k < 0.55:
            q = k / 0.55
            r = int(self.r * (1 - q) + 6)
            gfx.circle(snap(self.x), snap(self.y), r + 10, (190, 120, 255))
            gfx.circle(snap(self.x), snap(self.y), r, WHITE)
        else:
            q = (k - 0.55) / 0.45
            l, b, w, h = self.win.client_rect()
            gfx.fill(l, b, w, h, (255, 255, 255, int(220 * (1 - q))))
            r = 30 + q * 700
            for i in range(48):
                a = i * math.pi / 24
                gfx.fill(snap(self.x + math.cos(a) * r), snap(self.y + math.sin(a) * r * 0.8), 8, 8,
                         (255, 255, 255) if i % 2 else (190, 120, 255))


class ZipBomb:
    """압축 폭탄: 포물선으로 날아가 바닥에 떨어지면 지퍼가 깜빡이다 터진다. 블랙홀 가까이서 터지면 블랙홀도 맞는다"""
    FUSE, RADIUS, DAMAGE = 1.4, 120, 18
    GRAVITY = 1500

    def __init__(self, win, x, y, vx, vy):
        self.win, self.x, self.y, self.vx, self.vy = win, x, y, vx, vy
        self.value = 0                  # 몸통에 닿아도 안 아프다 (폭발만 아프다)
        self.fuse = None
        self.dead = False
        self.age = 0.0

    def update(self, dt, game):
        self.age += dt
        if self.win not in game.wm.visible():
            self.dead = True
            return
        l, b, w, h = self.win.app.content
        if self.fuse is None:
            self.vy -= self.GRAVITY * dt
            self.x = min(max(self.x + self.vx * dt, l + 14), l + w - 14)
            self.y += self.vy * dt
            if self.y <= b:
                self.y, self.fuse = b, self.FUSE
                sound.play('click')
            return
        self.fuse -= dt
        if self.fuse <= 0:
            self.dead = True
            game.explode(self.win, self.x, self.y + 12, self.RADIUS, self.DAMAGE)
            for i in range(6):
                game.bullets.append(Shard(self.win, self.x, self.y + 14, math.pi * (i + 0.5) / 6, 8))
            game.effects.append(Flash(self.win, (255, 210, 60), 0.2))

    def rect(self):
        return -9999, -9999, 1, 1           # 몸통은 닿아도 안 아프고 사라지지도 않는다 (폭발만 아프다)

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        x, y = snap(self.x - 14), snap(self.y)
        hot = self.fuse is not None and int(self.fuse * (14 if self.fuse < 0.5 else 6)) % 2
        body = (255, 90, 60) if hot else (240, 190, 40)
        draw_pixels(ZIP, x, y, 4, body)
        for i in range(5):                                      # 지퍼
            gfx.fill(x + 12, y + 2 + i * 4, 4, 2, (70, 70, 70) if i % 2 else (200, 200, 200))
        if self.fuse is not None:
            r = int(self.RADIUS * (1 - self.fuse / self.FUSE))
            for i in range(16):
                a = i * math.pi / 8
                gfx.fill(snap(self.x + math.cos(a) * r), snap(self.y + 12 + math.sin(a) * r), 4, 4, (255, 90, 60, 160))
        gfx.pop_clip()


ZIP = ['..####.', '.######', '#######', '#######', '#######', '#######']


class ItemShot(Shard):
    """블랙홀이 삼킨 것을 던진다: 아이콘, 또는 그림 파일(그 그림 모양 그대로)"""
    SPEED = 400

    ICON = 48                           # 아이콘은 바탕 화면 크기 그대로

    def __init__(self, win, x, y, a, icon, picture=None):
        super().__init__(win, x, y, a, 16 if picture is not None else 10)
        self.icon, self.picture = icon, picture
        self.turn = random.choice((-1, 1)) * random.uniform(6, 10)      # 빙글빙글 돌며 날아간다
        # 그림은 포인터가 들었을 때와 같은 크기 (길이 56~190px)
        self.size = picture.length if picture is not None else self.ICON

    def rect(self):
        r = self.size * 0.36
        return self.x - r, self.y - r, 2 * r, 2 * r

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        if self.picture is not None:
            a = self.age * self.turn
            half = self.picture.length / 2                 # draw는 손잡이를 기준으로 그린다: 가운데로 옮긴다
            self.picture.draw(self.x - math.cos(a) * half, self.y - math.sin(a) * half, a, 1)
        else:
            s = self.ICON
            wob = int(math.sin(self.age * self.turn) * 4)
            gfx.icon(self.icon, s, snap(self.x - s / 2), snap(self.y - s / 2 + wob))
        gfx.pop_clip()


# ==================================================================== 파일 융합 블랙홀
class Blackhole(Monster):
    """%appdata%\\Local\\Temp 창에 생긴 블랙홀. 창 안에서 싸우지만 윈도우 전체를 빨아들인다:
    바탕 화면의 그림 파일(포인터의 무기)을 삼키고, 뻔한 폴더(사진 · 문서 · 다운로드 ...)를 스스로 열어 뒤지고,
    프로그램 아이콘은 창에 막혀 창 둘레로 몰려들고, 작업 표시줄 단추와 다른 창의 단추까지 뜯어 간다.
    삼킨 것은 던지고, 쓰러지면 바탕 화면과 열린 폴더 창에 흩뿌린다. 숨기려면 직접 만든 폴더 안에 넣으면 된다"""
    boss = True
    max_hp = 500
    contact_damage = 0
    BASE = 120                          # 처음 크기 (삼킬수록 커진다)
    PULL, CORE, CORE_DAMAGE = 300, 70, 15
    CYCLE = [('suck', 4.0), ('rest', 1.2), ('shards', 0.0), ('rest', 1.0), ('shards', 0.0), ('rest', 1.4)]
    ZIPS = {1: 0, 2: 2, 3: 3}           # 쉬는 틈마다 던지는 압축 폭탄 수
    THROW = {1: 1.6, 2: 1.0, 3: 0.6}    # 삼킨 것을 던지는 간격 (초)
    RAID = 7.0                          # 2페이즈부터 폴더를 뒤지는 간격
    EAT = {1: (2.0, 4.5), 2: (1.2, 2.8), 3: (0.6, 1.4)}    # 바탕 화면 물건을 하나 삼키는 간격 (무작위)
    PALETTES = {1: ((120, 60, 200), (70, 30, 140), (160, 90, 255)),
                2: ((150, 70, 255), (60, 140, 255), (200, 160, 255)),
                3: ((255, 120, 40), (255, 220, 120), (255, 60, 90))}

    def __init__(self, folder, rx, ry=0.0):
        self.w = self.h = self.BASE
        super().__init__(folder, rx, ry)
        self.step = -1
        self.state, self.timer = 'rest', 2.0
        self.phase = 1
        self.spin = 0.0
        self.core_cd = 0.0
        self.placed = False
        self.mass = 0                   # 삼킨 양: 크기 · 흡입력 · 표시 용량
        self.stomach = []               # 삼킨 파일 노드 (쓰러지면 흩뿌린다)
        self.eaten = []                 # 삼킨 창 (원래대로 되돌린다)
        self.orig = {}                  # 끌려온 창의 원래 자리
        self.taken_bar = []             # 뜯어 간 작업 표시줄 단추
        self.taken_caps = []            # 뜯어 간 다른 창의 단추 (창, 이름)
        self.reserved = set()           # 뱉은 파일이 내려앉을 바탕 화면 칸 (날아가는 중)
        self.eat_t = self.icon_t = self.throw_t = 0.0
        self.raid_t = 3.0
        self.raid = None                # (열어 둔 폴더 창, 닫을 때까지 남은 초, 이미 털었나)
        self.streak_t = 0.0
        self.shake_t = 0.0
        self.finished = False
        self.eat_t = random.uniform(*self.EAT[1])
        self.ate = 0                    # 지금까지 삼킨 바탕 화면 물건 수 (휴지통은 두 번째 안에 꼭 먹는다)
        self.frenzy = None              # 3페이즈 난동: ('spew' | 'gulp', 남은 초)

    # ---------------------------------------------------------------- 크기 · 이름
    @property
    def scale(self):
        return 1 + min(0.7, self.mass * 0.025) + (0.15 if self.phase == 3 else 0)

    @property
    def title(self):
        gb = 128 * 2 ** (self.mass // 4)
        size = '%dGB' % gb if gb < 1024 else '%.1fTB' % (gb / 1024)
        return '파일 융합 블랙홀 · 용량 %s' % size

    def feed(self, n):
        self.mass += n

    def resize(self):
        cx, cy = self.rx + self.w / 2, self.ry + self.h / 2
        self.w = self.h = int(self.BASE * min(1.5, self.scale))
        self.rx, self.ry = cx - self.w / 2, cy - self.h / 2

    def hit(self, damage, kind, from_x):
        self.hp -= damage
        self.flash = 0.12
        self.mass = max(0, self.mass - 1)       # 때리면 삼킨 것을 조금씩 흘린다
        if self.hp <= 0:
            self.dead = True

    # ---------------------------------------------------------------- 매 프레임
    def update(self, dt, game):
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt
        self.stun = self.burn = self.slow = 0.0
        self.vx = self.vy = 0.0
        l, b, w, h = self.area()
        if not self.placed:             # 폴더 창 한가운데에 자리 잡는다
            self.rx, self.ry = (w - self.w) / 2, (h - self.h) / 2 + 20
            self.placed = True
        self.resize()
        self.rx = min(max(self.rx, 0), max(0, w - self.w))
        self.ry = min(max(self.ry, 0), max(0, h - self.h))
        self.check_phase(game)
        direction = -1 if self.phase == 2 else 1
        self.spin += dt * (5 if self.state == 'suck' else 1.5) * direction * (1.6 if self.phase == 3 else 1)
        self.core_cd = max(0.0, self.core_cd - dt)
        self.timer -= dt
        if self.timer <= 0:
            self.step = (self.step + 1) % len(self.CYCLE)
            self.state, self.timer = self.CYCLE[self.step]
            if self.state == 'suck':
                sound.play('hum')
            if self.state == 'shards':
                self.burst(game)
                self.state, self.timer = 'rest', 0.3
            elif self.state == 'rest' and self.step == 1:
                self.throw_zips(game)
        self.eat_t -= dt
        if self.eat_t <= 0 and self.frenzy is None:
            self.eat_t = random.uniform(*self.EAT[self.phase])
            if self.phase >= 2 and random.random() < 0.45:
                self.eat_button(game) or self.eat_one(game)
            else:
                self.eat_one(game) or (self.phase >= 2 and self.eat_button(game))
        if self.phase == 3:
            self.rampage(dt, game)
        if self.state == 'suck' and self.frenzy is None:
            self.suck(dt, game)
        elif self.state != 'suck' and self.frenzy is None:
            self.throw_t -= dt
            if self.throw_t <= 0:
                self.throw_t = self.THROW[self.phase]
                self.throw_loot(game)
        self.raid_folders(dt, game)
        if self.phase == 3:
            self.shake_t -= dt
            if self.shake_t <= 0:
                self.shake_t = 0.9
                game.impact(0.0, 0.25, 4)

    def check_phase(self, game):
        want = 3 if self.hp <= self.max_hp * 0.15 else 2 if self.hp <= self.max_hp // 2 else 1
        if want <= self.phase:
            return
        self.phase = want
        cx, cy = self.center()
        c = self.PALETTES[want][2]
        game.impact(0.12, 0.7, 12)
        game.effects.append(Flash(self.win, WHITE, 0.5))
        for i in range(4):
            game.effects.append(Ring(self.win, cx, cy, 60 + i * 70, c))
        game.effects.append(Spark(self.win, cx, cy, c, 20))
        sound.play('boom')
        if want == 2:
            game.effects.append(Popup(self.win, cx, cy + 90, '역회전! 윈도우를 집어삼킨다', c, 24))
            game.section.hint('hole2', '블랙홀이 폴더를 뒤지기 시작했다',
                              '사진 · 문서 · 다운로드 같은 뻔한 폴더와 열어 둔 폴더 창의 그림을 훔칩니다.',
                              '그림은 직접 만든 폴더 안에 넣어 두면 안전합니다.')
        else:
            game.effects.append(Popup(self.win, cx, cy + 90, '붕괴 직전!', c, 30))

    # ---------------------------------------------------------------- 창 안 공격
    def burst(self, game):
        cx, cy = self.center()
        n = {1: 8, 2: 16, 3: 24}[self.phase]
        for i in range(n):
            a = self.spin + i * math.pi * 2 / n
            game.bullets.append(Shard(self.win, cx, cy, a))
        game.effects.append(Ring(self.win, cx, cy, self.w * 0.8, self.PALETTES[self.phase][2]))
        sound.play('shoot')

    def throw_zips(self, game):
        p = game.player
        cx, cy = self.center()
        for i in range(self.ZIPS[self.phase]):
            tx = p.center()[0] + random.uniform(-160, 160) if p.win is self.win else cx + random.uniform(-300, 300)
            game.bullets.append(ZipBomb(self.win, cx, cy, (tx - cx) / 0.9, 620 + i * 90))
        if self.ZIPS[self.phase]:
            sound.play('throw')

    def throw_loot(self, game):
        """삼킨 그림 · 아이콘을 포인터에게 던진다 (3페이즈는 부채꼴로 세 개)"""
        p = game.player
        if p.win is not self.win or p.dead or (not self.stomach and not self.mass):
            return
        cx, cy = self.center()
        a = math.atan2(p.center()[1] - cy, p.center()[0] - cx)
        for d in ((-0.25, 0, 0.25) if self.phase == 3 else (0,)):
            node = random.choice(self.stomach) if self.stomach else None
            pic = getattr(node, 'picture', None) if node else None
            icon = node.icon if node else random.choice(('text_file', 'image_file', 'folder', 'exe'))
            game.bullets.append(ItemShot(self.win, cx, cy, a + d, icon, pic))
        sound.play('throw')

    def suck(self, dt, game):
        cx, cy = self.center()
        p = game.player
        force = self.PULL * (1 + min(0.4, self.mass * 0.015)) * (1.3 if self.phase == 3 else 1)
        if p.win is self.win and not p.dead:
            px, py = p.center()
            d = math.hypot(cx - px, cy - py) or 1
            k = min(1.0, max(0.3, 1 - d / 900))
            p.pull = ((cx - px) / d * force * k, (cy - py) / d * force * k)
            if d < self.CORE * self.scale and self.core_cd <= 0 and not p.ladder:
                self.core_cd = 0.5
                game.hurt_player(self.CORE_DAMAGE, cx)
        for m in game.monsters:
            if isinstance(m, SysFile) and m.win is self.win and not m.dead:
                mx, my = m.center()
                d = math.hypot(cx - mx, cy - my) or 1
                m.rx += (cx - mx) / d * 55 * dt
                m.ry += (cy - my) / d * 55 * dt
                if d < 50 * self.scale:
                    m.dead = True       # 빨려 들어갔다
                    self.hp = min(self.max_hp, self.hp + 100)
                    self.feed(5)
                    game.effects.append(Flash(self.win, (0, 120, 215), 0.6, True))
                    game.effects.append(Popup(self.win, cx, cy + 70, '%s 흡수 +100' % m.name, (160, 90, 255), 20))
                    sound.play('bsod')
        self.streak_t -= dt
        if self.streak_t <= 0:                  # 화면 곳곳에서 빛줄기가 이 창으로 빨려 든다
            self.streak_t = 0.05
            c = self.PALETTES[self.phase]
            x, y = random.choice(((random.uniform(0, W), H), (random.uniform(0, W), TASKBAR_H),
                                  (0, random.uniform(TASKBAR_H, H)), (W, random.uniform(TASKBAR_H, H))))
            game.effects.append(Streak(self, x, y, random.choice(c)))
        self.icon_t -= dt
        if self.icon_t <= 0:
            self.icon_t = 0.35
            self.pull_icons(game)
        if self.phase >= 2:
            self.pull_windows(dt, game)

    # ---------------------------------------------------------------- 윈도우 전체를 빨아들인다
    def where_on_screen(self, node, game):
        """그 파일이 지금 화면 어디에 보이는가 (바탕 화면 칸 · 열린 폴더 창). 안 보이면 None"""
        import desktop
        if node.parent is fs.DESKTOP_FOLDER and node.pos is not None:
            l, b, w, h = desktop.cell_rect(*node.pos)
            return l + w / 2, b + h - 30
        for win in game.wm.visible():
            for n, (l, b, w, h) in getattr(win.app, 'items', []):
                if n is node and getattr(win.app, 'node', None) is node.parent:
                    return l + w / 2, b + h / 2
        return None

    def reachable(self, game):
        """찾아낼 수 있는 그림 파일: 바탕 화면, 뻔한 폴더, 지금 열려 있는 폴더 창 (직접 만든 폴더 속은 못 찾는다)"""
        folders = [fs.DESKTOP_FOLDER] + self.obvious()
        for win in game.wm.visible():
            node = getattr(win.app, 'node', None)
            if getattr(win.app, 'group', '') == 'explorer' and node is not None and node not in folders:
                folders.append(node)
        found = [n for f in folders for n in f.children if getattr(n, 'picture', None) is not None]
        return found + [n for n in fs.DESKTOP_FOLDER.children if n not in found and not self.hiding_place(n)]

    @staticmethod
    def hiding_place(node):
        """직접 만든 폴더는 숨는 곳이라 삼키지 않는다"""
        return node.kind == fs.FOLDER and getattr(node, 'mine', False)

    @staticmethod
    def obvious():
        return [fs.PICTURES, fs.DOWNLOADS, fs.DOCUMENTS] + [n for n in fs.DOCUMENTS.children if n.kind == fs.FOLDER
                                                             and n.name != '숨겨진 폴더']

    def eat_one(self, game, life=1.2):
        """보이는 그림 · 바탕 화면 아이콘 하나를 빨아들인다. 휴지통은 두 번째 안에 꼭 먹는다. 삼켰으면 True"""
        seen = [(n, self.where_on_screen(n, game)) for n in self.reachable(game)]
        seen = [(n, xy) for n, xy in seen if xy is not None]
        if not seen:
            return False
        trash = [s for s in seen if s[0].resolve() is fs.TRASH]
        node, (x, y) = trash[0] if trash and (self.ate >= 1 or random.random() < 0.4) else random.choice(seen)
        self.ate += 1
        self.swallow(node, game)
        pic = getattr(node, 'picture', None)
        d = Debris(self, x, y, node.icon, life, picture=pic)
        d.arrive = lambda: self.feed(2 if pic is not None else 1)
        game.effects.append(d)
        sound.play('grab')
        if node.resolve() is fs.TRASH:
            game.effects.append(Popup(self.win, *self.center(), '휴지통 흡수!', (200, 160, 255), 22))
        return True

    eat_picture = eat_one

    # ---------------------------------------------------------------- 3페이즈: 뱉다가 삼키다가
    def rampage(self, dt, game):
        """붕괴 직전: 삼킨 것을 마구 뱉어 바탕 화면에 흩뿌렸다가 다시 마구 빨아들인다"""
        if self.frenzy is None:
            self.frenzy_t = getattr(self, 'frenzy_t', 2.5) - dt
            if self.frenzy_t <= 0:
                self.frenzy = ('spew', random.uniform(0.7, 1.2))
                self.frenzy_n = 6                       # 뱉기 · 삼키기를 번갈아 여섯 번
                self.tick = 0.0
            return
        mode, left = self.frenzy
        left -= dt
        self.tick -= dt
        cx, cy = self.center()
        p = game.player
        if p.win is self.win and not p.dead:            # 뱉을 땐 밀어내고 삼킬 땐 끌어당긴다
            px, py = p.center()
            d = math.hypot(cx - px, cy - py) or 1
            k = 0.8 if mode == 'spew' else 1.1
            sign = -1 if mode == 'spew' else 1
            p.pull = (sign * (cx - px) / d * self.PULL * k, sign * (cy - py) / d * self.PULL * k)
        if self.tick <= 0:
            if mode == 'spew':
                self.tick = 0.14
                if self.stomach:
                    node = random.choice(self.stomach)
                    self.stomach.remove(node)
                    self.spit(node, cx, cy, game, desktop_only=True, life=random.uniform(0.5, 0.8))
                a = random.uniform(0, math.pi * 2)
                game.bullets.append(Shard(self.win, cx, cy, a))
            else:
                self.tick = 0.18
                self.eat_one(game, life=0.55)
            c = self.PALETTES[3][2 if mode == 'spew' else 1]
            game.effects.append(Ring(self.win, cx, cy, self.w * (1.1 if mode == 'spew' else 0.6), c))
        if left <= 0:
            self.frenzy_n -= 1
            if self.frenzy_n <= 0:
                self.frenzy = None
                self.frenzy_t = random.uniform(3.0, 5.0)
            else:
                nxt = 'gulp' if mode == 'spew' else 'spew'
                self.frenzy = (nxt, random.uniform(0.6, 1.1))
                game.impact(0.0, 0.3, 7)
                sound.play('boom' if nxt == 'spew' else 'hum')
                game.effects.append(Popup(self.win, cx, cy + 90, '퉤!' if nxt == 'spew' else '후루룩!',
                                          self.PALETTES[3][2], 26))
        else:
            self.frenzy = (mode, left)

    def swallow(self, node, game):
        if node.parent is not None:
            node.parent.remove(node)
        node.pos = None
        self.stomach.append(node)
        dk = game.desktop
        if dk.selected is node:
            dk.selected = None
        dk.picked = [n for n in dk.picked if n is not node]
        if dk.press and dk.press[0] is node:
            dk.press, dk.dragging = None, False

    def eat_button(self, game):
        """작업 표시줄 단추나 다른 창의 제목 표시줄 단추를 뜯어 간다 (시작 단추는 남긴다)"""
        bar = game.taskbar
        bar_left = [(name, x, w) for name, x, w in bar.zones(game.wm)
                    if name not in ('start', 'desktop') and name not in bar.eaten]
        caps = [(win, name, (bl, bb, bw, bh)) for win in game.wm.visible() if win is not self.win
                for name, bl, bb, bw, bh in win.caption_buttons() if name not in win.torn]
        if self.phase < 2 or not (bar_left or caps):
            return False
        if caps and (not bar_left or random.random() < 0.35):
            win, name, (bl, bb, bw, bh) = random.choice(caps)
            win.torn[name] = 1e9                        # 쓰러뜨릴 때까지 돌아오지 않는다
            self.taken_caps.append((win, name))
            x, y, icon = bl + bw / 2, bb + bh / 2, 'exe'
        else:
            name, x0, w = random.choice(bar_left)
            bar.eaten.add(name)
            self.taken_bar.append(name)
            x, y = x0 + w / 2, TASKBAR_H / 2
            icon = bar.icon_of(name)
        d = Debris(self, x, y, icon, 1.0)
        d.arrive = lambda: self.feed(1)
        game.effects.append(d)
        sound.play('crack')
        return True

    def pull_icons(self, game):
        """바탕 화면의 프로그램 · 파일 아이콘이 이 창으로 끌려오다 창에 막혀 둘레에 몰린다"""
        import desktop as dk
        l, b, w, h = self.win.rect()
        blocked = lambda c: _touch(dk.cell_rect(*c), (l, b, w, h))
        icons = [n for n in fs.DESKTOP_FOLDER.children if n.pos is not None and getattr(n, 'picture', None) is None
                 and not self.hiding_place(n)]
        used = {n.pos for n in icons} | {n.pos for n in fs.DESKTOP_FOLDER.children if n.pos is not None}
        hx, hy = self.center()
        for n in icons:
            col, row = n.pos
            if blocked((col, row)):
                continue
            cl, cb, cw, ch = dk.cell_rect(col, row)
            dx, dy = hx - (cl + cw / 2), hy - (cb + ch / 2)
            steps = []
            if abs(dx) > cw * 0.6:
                steps.append((col + (1 if dx > 0 else -1), row))
            if abs(dy) > ch * 0.6:
                steps.append((col, row + (1 if dy < 0 else -1)))         # 행은 위에서 아래로 는다
            for c in steps:
                if 0 <= c[0] < dk.COLS and 0 <= c[1] < dk.ROWS and c not in used and not blocked(c):
                    used.discard(n.pos)
                    n.pos = c
                    used.add(c)
                    break

    def pull_windows(self, dt, game):
        """2페이즈부터: 다른 창들이 이 창 쪽으로 끌려와 부서지며 먹힌다"""
        hx, hy = self.center()
        speed = 70 if self.phase == 2 else 140
        wm = game.wm
        for win in list(wm.visible()):
            if win is self.win or win.state != 'normal' or win in self.eaten or (self.raid and win is self.raid[0]):
                continue
            l, b, w, h = win.rect()
            cx, cy = l + w / 2, b + h / 2
            d = math.hypot(hx - cx, hy - cy) or 1
            if win not in self.orig:
                self.orig[win] = (win.x, win.y)
                self.behind(win, wm)
            win.x += (hx - cx) / d * speed * dt
            win.y += (hy - cy) / d * speed * dt
            if random.random() < dt * 2:
                win.cracks.append((random.uniform(0, w), random.uniform(0, h)))
                win.crack_t = CRACK_HEAL
            if d < 160:
                self.eat_window(win, game)

    def behind(self, win, wm):
        """싸우는 창을 가리지 않게 그 뒤로 보낸다"""
        if win in wm.windows and self.win in wm.windows and wm.windows.index(win) > wm.windows.index(self.win):
            wm.windows.remove(win)
            wm.windows.insert(wm.windows.index(self.win), win)

    def eat_window(self, win, game):
        game.wm.minimize(win)
        win.cracks = []
        self.eaten.append(win)
        self.feed(3)
        self.hp = min(self.max_hp, self.hp + 15)
        cx, cy = self.center()
        for i in range(6):
            a = i * math.pi / 3
            game.effects.append(Debris(self, cx + math.cos(a) * 260, cy + math.sin(a) * 200, win.app.icon, 0.9))
        game.effects.append(Popup(self.win, cx, cy + 90, '창 흡수: ' + win.title[:16], (200, 160, 255), 18))
        game.impact(0.04, 0.3, 6)
        sound.play('crack')

    def raid_folders(self, dt, game):
        """2페이즈부터: 그림이 있을 만한 폴더를 스스로 열어 뒤지고 닫는다"""
        import explorer
        if self.raid is not None:
            win, left, robbed = self.raid
            left -= dt
            if win not in game.wm.windows:
                self.raid = None
                return
            if not robbed and left < 1.8:
                robbed = True
                for node in [n for n in win.app.node.children if getattr(n, 'picture', None) is not None][:3]:
                    xy = self.where_on_screen(node, game) or win.rect()[:2]
                    self.swallow(node, game)
                    d = Debris(self, xy[0], xy[1], node.icon, 1.1, picture=node.picture)
                    d.arrive = lambda: self.feed(2)
                    game.effects.append(d)
                    sound.play('grab')
            if left <= 0:
                if game.player.win is not win:
                    game.wm.close(win)
                self.raid = None
            else:
                self.raid = (win, left, robbed)
            return
        if self.phase < 2:
            return
        self.raid_t -= dt
        if self.raid_t > 0:
            return
        self.raid_t = self.RAID / (1.5 if self.phase == 3 else 1)
        full = [f for f in self.obvious() if any(getattr(n, 'picture', None) is not None for n in f.children)]
        weird = [fs.ROOT.children[7].children[2], fs.ROOT.children[7].children[0], fs.DOWNLOADS, fs.PICTURES]
        folder = random.choice(full or weird)
        hl, hb, hw, hh = self.win.rect()
        x = W - 560 if hl + hw / 2 < W / 2 else 40
        app = explorer.Explorer(folder)
        app.size = (520, 380)
        win = game.wm.open(app)
        win.x, win.y = x, H - 430
        self.behind(win, game.wm)
        game.wm.focus(self.win)
        self.raid = (win, 2.6, False)
        game.effects.append(Popup(self.win, *self.center(), '%s 폴더를 뒤진다!' % folder.name, (200, 160, 255), 20))
        sound.play('click')

    # ---------------------------------------------------------------- 쓰러질 때
    def finale(self, game):
        """흰빛으로 쪼그라들었다가 삼킨 것을 바탕 화면과 열린 폴더 창에 흩뿌린다"""
        if self.finished:
            return
        self.finished = True
        game.taskbar.eaten.difference_update(self.taken_bar)
        for win, name in self.taken_caps:
            win.torn.pop(name, None)
        for win in self.eaten + list(self.orig):
            if win in game.wm.windows:
                if win.state == 'min':
                    win.state = win.saved_state
                win.x, win.y = self.orig.get(win, (win.x, win.y))
                win.cracks = []
        if self.raid and self.raid[0] in game.wm.windows and game.player.win is not self.raid[0]:
            game.wm.close(self.raid[0])
        self.raid = None
        if self.win is None:
            cx, cy = W / 2, H / 2
        else:
            cx, cy = self.center()
            game.effects.append(Implode(self.win, cx, cy, self.w))
        for node in self.stomach:
            self.spit(node, cx, cy, game)
        self.stomach = []
        for i in range(12):
            a = i * math.pi / 6
            d = Debris(self, cx, cy, random.choice(('text_file', 'image_file', 'folder', 'exe')), 1.1, True,
                       (cx + math.cos(a) * 500, cy + math.sin(a) * 340))
            game.effects.append(d)
        game.impact(0.15, 0.9, 14)
        sound.play('boom')

    def spit(self, node, cx, cy, game, desktop_only=False, life=None):
        """삼킨 파일 하나를 바탕 화면이나 열린 폴더 창 아무 데나 날려 보낸다 (닿으면 그 자리에 생긴다)"""
        import desktop as dk
        folders = [win for win in game.wm.visible() if getattr(win.app, 'group', '') == 'explorer'
                   and fs.can_modify(win.app.node) and win is not self.win]
        file_like = node.kind in (fs.FILE, fs.FOLDER)
        if folders and file_like and not desktop_only and random.random() < 0.5:
            win = random.choice(folders)
            dest, cell = win.app.node, None
            l, b, w, h = win.client_rect()
            target = (random.uniform(l + 40, l + w - 40), random.uniform(b + 40, b + h - 60))
        else:
            used = {n.pos for n in fs.DESKTOP_FOLDER.children if n.pos is not None} | self.reserved
            free = [(c, r) for c in range(dk.COLS) for r in range(dk.ROWS) if (c, r) not in used]
            dest, cell = fs.DESKTOP_FOLDER, random.choice(free) if free else None
            if cell:
                self.reserved.add(cell)
            cl, cb, cw, ch = dk.cell_rect(*cell) if cell else (W / 2, H / 2, 0, 0)
            target = (cl + cw / 2, cb + ch - 30)

        def land():
            self.reserved.discard(cell)
            if node.parent is None:
                node.name = fs._free_name(node, dest)
                dest.add(node)
                node.pos = cell
        d = Debris(self, cx, cy, node.icon, life or random.uniform(0.9, 1.5), True, target, getattr(node, 'picture', None))
        d.arrive = land
        game.effects.append(d)

    # ---------------------------------------------------------------- 그리기
    def draw(self):
        cx, cy = self.center()
        k = self.scale
        outer, inner, glow = self.PALETTES[self.phase]
        if self.flash > 0:
            outer = inner = WHITE
        gfx.push_clip(*self.area())
        self.draw_lens(cx, cy, k, glow)
        if self.state == 'suck':
            for i in range(16):
                a = self.spin * 0.6 + i * math.pi / 8
                r = (170 - (self.anim_t * 180 + i * 23) % 130) * k
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8
                gfx.fill(snap(x), snap(y), 8, 4, glow + (170,))
        if self.phase == 3:
            self.draw_jets(cx, cy, k, glow)
        # 뒤쪽 강착 원반 → 까만 핵 → 앞쪽 원반 (기울어진 원반이 핵을 감싼 것처럼)
        self.draw_disc(cx, cy, k, outer, inner, back=True)
        core = int(34 * k)
        pulse = int(2 * math.sin(self.anim_t * 6)) * 2
        gfx.circle(snap(cx), snap(cy), core + 8 + pulse, glow if self.phase >= 2 else (40, 10, 80))  # 광자 고리
        gfx.circle(snap(cx), snap(cy), core + 4, BLACK)
        gfx.circle(snap(cx), snap(cy), core, BLACK)
        gfx.circle(snap(cx), snap(cy), int(core * 0.55), (20, 0, 40) if self.phase < 3 else (60, 0, 10))
        self.draw_orbit(cx, cy, k)
        self.draw_disc(cx, cy, k, outer, inner, back=False)
        if self.phase == 3 and int(self.anim_t * 10) % 3 == 0:              # 핵이 지직거린다
            gfx.fill(snap(cx - core), snap(cy + random.randint(-core, core)), core * 2, 4, (255, 255, 255, 120))
        gfx.pop_clip()

    def draw_lens(self, cx, cy, k, glow):
        """빛이 휘는 테두리: 핵 둘레로 4px 블록 동심원이 일렁인다"""
        for ring in range(3):
            r = (110 + ring * 34 + 6 * math.sin(self.anim_t * 3 + ring)) * k
            n = 40 + ring * 8
            for i in range(n):
                if (i + ring) % 3:
                    continue
                a = i * math.pi * 2 / n - self.spin * (0.2 + ring * 0.1)
                gfx.fill(snap(cx + math.cos(a) * r), snap(cy + math.sin(a) * r * 0.85), 4, 4,
                         glow + (110 - ring * 30,))

    def draw_orbit(self, cx, cy, k):
        """삼킨 그림 · 아이콘이 핵 둘레를 돈다 (많이 먹을수록 많이)"""
        shown = self.stomach[-6:]
        for i, node in enumerate(shown):
            a = self.spin * 0.8 + i * math.pi * 2 / max(1, len(shown))
            x, y = cx + math.cos(a) * 70 * k, cy + math.sin(a) * 70 * k * 0.32
            if math.sin(a) > 0:
                continue                                # 앞쪽 반만 (뒤쪽은 핵에 가린다)
            pic = getattr(node, 'picture', None)
            if pic is not None:
                pic.draw_fit(snap(x - 12), snap(y - 12), 24, 24)
            else:
                gfx.icon(node.icon, 24, snap(x - 12), snap(y - 12))

    def draw_disc(self, cx, cy, k, outer, inner, back):
        rings = [(64, 22, outer, 1.0), (50, 16, inner, -1.4)]
        if self.phase >= 2:
            rings.insert(0, (82, 28, inner, 0.7))
        if self.phase == 3:
            rings.insert(0, (100, 34, outer, -0.5))
        for r, n, c, sp in rings:
            for i in range(n):
                a = self.spin * sp + i * math.pi * 2 / n
                s = math.sin(a)
                if (s > 0) != back:
                    continue
                x, y = cx + math.cos(a) * r * k, cy + s * r * k * (0.32 if self.phase >= 2 else 0.9)
                size = 8 if i % 3 else 12
                gfx.fill(snap(x) - size // 2, snap(y) - size // 2, size, size, c)

    def draw_jets(self, cx, cy, k, glow):
        for d in (-1, 1):
            for i in range(18):
                y = cy + d * (40 + i * 18) * k
                wobble = math.sin(self.anim_t * 20 + i) * 6
                wdt = max(4, int((18 - i) * 1.2))
                gfx.fill(snap(cx - wdt / 2 + wobble), snap(y), snap(wdt) or 4, 12, glow + (200 - i * 10,))


def _touch(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


class SysFile(Monster):
    """블랙홀이 노리는 시스템 파일. 공격하면 데미지 대신 블랙홀 반대쪽으로 밀려난다 (지키는 방법)"""
    w, h = 64, 70
    max_hp = 1
    contact_damage = 0
    guard = True                        # 적이 아니다 (구간 클리어 조건에서 뺀다)

    def __init__(self, folder, rx, ry, name, icon='text_file'):
        super().__init__(folder, rx, ry)
        self.name, self.icon = name, icon

    def hit(self, damage, kind, from_x):
        hole = next((m for m in getattr(self, 'neighbors', []) if isinstance(m, Blackhole)), None)
        cx, cy = self.center()
        hx, hy = hole.center() if hole else (from_x, cy)
        d = math.hypot(cx - hx, cy - hy) or 1
        self.vx, self.vy = (cx - hx) / d * 420, (cy - hy) / d * 420
        self.flash = 0.15

    def update(self, dt, game):
        self.neighbors = [m for m in game.monsters if m.win is self.win]
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt
        l, b, w, h = self.area()
        self.rx = min(max(self.rx + self.vx * dt, 0), w - self.w)
        self.ry = min(max(self.ry + self.vy * dt, 0), h - self.h)
        self.vx *= 1 - min(1.0, 4 * dt)
        self.vy *= 1 - min(1.0, 4 * dt)

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        if self.flash > 0:
            gfx.fill(x, y, w, h, (204, 232, 255))
        gfx.icon(self.icon, 48, x + 8, y + 20)
        gfx.text(self.name, x + w / 2, y + 8, 11, BLACK, align='center')
        gfx.pop_clip()

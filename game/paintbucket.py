# 페인트통: 그림판 툴바에서 뜯어 얻는 도구 (구간 4).
#   우클릭을 꾹: 포인터 둘레에 원형 색 메뉴 → 놓는 쪽 색을 고른다
#   좌클릭: 창 배경을 그 색으로 칠한다 (모든 프로그램). 창 밖에서 누르면 누른 창을 칠한다
#   R: 들고 있던 다른 무기와 바꿔 든다
# 무기 속성과 같은 색으로 칠한 창 안에서는 그림 무기가 그 속성의 원거리 공격을 함께 쏜다 (휘두르기도 그대로).
import math
import random

import gfx
import sound
from config import *

# 속성 → 칠하는 색. 원형 메뉴 순서 (위에서부터 시계 방향)
PAINTS = [('fire', (229, 57, 53), '불'), ('shock', (250, 200, 30), '번개'), ('leaf', (56, 168, 72), '풀'),
          ('ice', (30, 136, 229), '얼음'), ('heavy', (110, 110, 122), '묵직함')]
COLOR = {e: c for e, c, n in PAINTS}
NAME = {e: n for e, c, n in PAINTS}
WHEEL_R, WHEEL_IN = 74, 22          # 원형 메뉴 반지름 (포인터 64px보다 조금 크게), 가운데 = 취소

BUCKET = ['..######..', '.#......#.', '#........#', '##########', '#########.', '.#######..', '.#######..',
          '..#####...', '..#####...']


# ---------------------------------------------------------------- 창 배경색
def paint_of(win):
    """창 배경 속성 (없으면 None). 폴더 창은 폴더 노드에 칠해져서 다시 열어도 그대로다"""
    if win is None:
        return None
    node = getattr(win.app, 'node', None)
    if node is not None and getattr(win.app, 'group', '') == 'explorer':
        return getattr(node, 'paint', None)
    return getattr(win, 'paint', None)


def set_paint(win, element):
    node = getattr(win.app, 'node', None)
    if node is not None and getattr(win.app, 'group', '') == 'explorer':
        node.paint = element
    else:
        win.paint = element


def shade(c, k):
    """어둡게 (k = 남길 밝기)"""
    return tuple(int(v * k) for v in c)


def tint(c, k):
    """하얗게 섞기 (k = 흰색 비율)"""
    return tuple(int(v + (255 - v) * k) for v in c)


def snap4(v):
    return int(v) // 4 * 4


def outlined(x, y, s, color, edge):
    """4px 칸에 맞춘 네모 하나: 2px 테두리 + 속 (같은 색 배경에서도 보이게)"""
    l, b = snap4(x - s / 2), snap4(y - s / 2)
    gfx.fill(l - 2, b - 2, s + 4, s + 4, edge)
    gfx.fill(l, b, s, s, color)


def element_at(win):
    return paint_of(win)


def attack_element(kind):
    """monster.hit의 kind에서 공격 속성 ('drawing:fire' → 'fire'). 속성 없는 공격(찌르기 · 단추)은 None"""
    if isinstance(kind, str) and ':' in kind:
        e = kind.split(':', 1)[1]
        return e if e in COLOR else None
    return None


def colors_match(kind, win, target):
    """색 적을 맞히는 조건: 무기 속성 = 배경색 = 그 적(칸)의 색"""
    return attack_element(kind) == paint_of(win) == target


# ---------------------------------------------------------------- 무기
class PaintBucket:
    kind = 'bucket'

    def __init__(self, source=None):
        self.source = source            # 뜯어 온 그림판 (버리면 아이콘이 돌아간다)
        self.element = 'fire'
        self.wheel = False              # 우클릭을 누르고 있는 중
        self.pick = None                # 메뉴에서 마우스가 가리키는 속성

    @property
    def color(self):
        return COLOR[self.element]

    def drop(self):
        if self.source is not None:
            self.source.bucket_taken = False

    def info(self):
        return ['우클릭을 꾹: 색 고르기   좌클릭: 창 배경 칠하기', 'R: 다른 무기와 바꿔 들기']

    def draw(self, hx, hy, a, mirror):
        l = hx - 14 + (6 if mirror > 0 else -6)
        draw_bucket(l, hy - 18, 3, self.color)

    def draw_icon(self, l, b, size):
        draw_bucket(l, b, max(1, size // 10), self.color)

    # ---------------------------------------------------------------- 원형 메뉴
    def aim(self, cx, cy, mx, my):
        d = math.hypot(mx - cx, my - cy)
        if d < WHEEL_IN:
            return None
        a = (math.pi / 2 - math.atan2(my - cy, mx - cx)) % (math.pi * 2)       # 위가 0, 시계 방향
        return PAINTS[int((a + math.pi / len(PAINTS)) // (math.pi * 2 / len(PAINTS))) % len(PAINTS)][0]

    def choose(self):
        if self.pick:
            self.element = self.pick
            sound.play('click')
        self.wheel, self.pick = False, None

    def draw_wheel(self, cx, cy):
        n = len(PAINTS)
        gfx.circle(int(cx), int(cy), WHEEL_R + 6, (20, 20, 20, 170))
        for i, (e, c, name) in enumerate(PAINTS):
            mid = math.pi / 2 - i * math.pi * 2 / n
            on = e == self.pick
            r0, r1 = WHEEL_IN + 4, WHEEL_R + (6 if on else 0)
            for k in range(-6, 7):                      # 부채꼴을 4px 블록으로
                a = mid + k * (math.pi / n) / 7
                for r in range(r0, r1, 6):
                    gfx.fill(int(cx + math.cos(a) * r) // 4 * 4, int(cy + math.sin(a) * r) // 4 * 4, 6, 6,
                             c if on or e == self.element else tuple(int(v * 0.7) for v in c))
            tx, ty = cx + math.cos(mid) * (WHEEL_R + 22), cy + math.sin(mid) * (WHEEL_R + 22)
            gfx.text(name, tx, ty, 13 if on else 11, WHITE, FONT_BOLD, align='center')
        gfx.circle(int(cx), int(cy), WHEEL_IN, (40, 40, 40))
        gfx.frame(int(cx) - 12, int(cy) - 12, 24, 24, WHITE)
        gfx.symbol(chr(0xE711), cx, cy, 10, WHITE)


def draw_bucket(l, b, px, color):
    rows = BUCKET
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '#':
                inside = 0 < c < 9 and r > 3
                gfx.fill(l + c * px, b + (len(rows) - 1 - r) * px, px, px, color if inside else (50, 50, 50))
    gfx.fill(l + 2 * px, b + (len(rows) - 3) * px, 6 * px, px, color)


# ---------------------------------------------------------------- 색칠
class Splash:
    """칠할 때 창 위에 번지는 물감"""

    def __init__(self, win, x, y, color):
        self.win, self.x, self.y, self.color = win, x, y, color
        self.t, self.dead = 0.0, False
        self.drops = [(random.uniform(0, math.pi * 2), random.uniform(30, 120)) for _ in range(14)]

    def update(self, dt, game):
        self.t += dt
        self.dead = self.t > 0.45

    def draw(self):
        gfx.push_clip(*self.win.client_rect())
        k = self.t / 0.45
        r = int(20 + 260 * k)
        gfx.circle(int(self.x), int(self.y), r, self.color + (int(170 * (1 - k)),))
        for a, d in self.drops:
            x, y = self.x + math.cos(a) * d * (0.4 + k), self.y + math.sin(a) * d * (0.4 + k)
            gfx.fill(int(x) // 4 * 4, int(y) // 4 * 4, 8, 8, self.color)
        gfx.pop_clip()


# ---------------------------------------------------------------- 원거리 공격 (색 배경 + 그림 무기)
class PaintShot:
    """배경색 속성의 원거리 탄.
    불: 길게 뻗는 레이저(관통)  얼음: 고드름 셋  풀: 적을 쫓는 씨앗(맞히면 HP 2)  번개: 맞으면 둘 더 튀는 번개  묵직함: 포물선 포탄(폭발)"""
    name = 'paintshot'
    SPEC = {'fire': (2600, 0.8, 99, 0.35), 'ice': (1300, 0.45, 1, 0.9), 'leaf': (700, 0.9, 1, 2.0),
            'shock': (1800, 0.7, 1, 0.8), 'heavy': (900, 1.2, 1, 2.0)}     # 속도, 데미지 배율, 관통 수, 수명

    def __init__(self, x, y, a, win, element, base, game):
        speed, k, self.pierce, self.life = self.SPEC[element]
        self.x, self.y, self.x0, self.y0 = x, y, x, y
        self.vx, self.vy = math.cos(a) * speed, math.sin(a) * speed
        self.win, self.element, self.game = win, element, game
        self.damage = max(2, int(round(base * k)))
        self.dead, self.hits, self.age, self.trail = False, [], 0.0, []
        self.kind = element

    def rect(self):
        s = 26 if self.element == 'heavy' else 16
        return self.x - s / 2, self.y - s / 2, s, s

    def strike(self, m, game):
        m.hit(self.damage, 'paint:' + self.element, self.x)
        e = self.element
        if e == 'ice':
            m.slow = max(m.slow, 2.0)
        elif e == 'leaf':
            game.heal(2, big=False)
        elif e == 'shock':
            self.chain(m, game)
        elif e == 'heavy':
            self.blast(game)
        return self.damage

    def chain(self, first, game):
        """번개: 맞은 적에서 가까운 적 둘에게 튄다"""
        from monsters import Popup
        from fx import Spark
        hit, cur = [first], first
        for _ in range(2):
            cx, cy = cur.center()
            near = [m for m in game.monsters if m.win is self.win and not m.dead and m not in hit]
            if not near:
                break
            nxt = min(near, key=lambda m: math.hypot(m.center()[0] - cx, m.center()[1] - cy))
            if math.hypot(nxt.center()[0] - cx, nxt.center()[1] - cy) > 420:
                break
            nxt.hit(self.damage, 'paint:shock', cx)
            nxt.stun = max(nxt.stun, 0.6)
            game.effects.append(Bolt(self.win, (cx, cy), nxt.center()))
            game.effects.append(Spark(self.win, *nxt.center(), COLOR['shock'], 8))
            hit.append(nxt)
            cur = nxt

    def blast(self, game):
        from fx import Ring
        game.effects.append(Ring(self.win, self.x, self.y, 110, COLOR['heavy']))
        for m in game.monsters:
            if m.win is self.win and not m.dead and m not in self.hits:
                if math.hypot(m.center()[0] - self.x, m.center()[1] - self.y) < 110:
                    m.hit(self.damage, 'paint:heavy', self.x)
                    self.hits.append(m)
        game.impact(0.04, 0.2, 6)
        sound.play('boom')
        self.dead = True

    def struck(self, m):
        self.hits.append(m)
        if len(self.hits) >= self.pierce:
            self.dead = True

    def update(self, dt):
        self.age += dt
        self.trail = ([(self.x, self.y)] + self.trail)[:8]
        if self.element == 'leaf':                       # 가까운 적 쪽으로 천천히 꺾인다
            near = [m for m in self.game.monsters if m.win is self.win and not m.dead and m not in self.hits]
            if near:
                tx, ty = min((m.center() for m in near), key=lambda c: math.hypot(c[0] - self.x, c[1] - self.y))
                want = math.atan2(ty - self.y, tx - self.x)
                cur = math.atan2(self.vy, self.vx)
                diff = (want - cur + math.pi) % (math.pi * 2) - math.pi
                cur += max(-5 * dt, min(5 * dt, diff))
                sp = math.hypot(self.vx, self.vy)
                self.vx, self.vy = math.cos(cur) * sp, math.sin(cur) * sp
        if self.element == 'heavy':
            self.vy -= 1400 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.win is None or self.win.state == 'min':
            self.dead = True
            return
        l, b, w, h = self.win.client_rect()
        if not (l <= self.x <= l + w and b <= self.y <= b + h) or self.age > self.life:
            if self.element == 'heavy' and not self.dead and self.y <= b + 4:
                self.y = b + 4
                self.blast(self.game)
            self.dead = True

    # 같은 색 배경 위에서도 보이게: 진한 테두리 → 속성 색 → 하얀 심지 (색 테마는 그대로)
    def draw(self):
        gfx.push_clip(*self.win.client_rect())
        c = COLOR[self.element]
        dark, light = shade(c, 0.28), tint(c, 0.55)
        e = self.element
        pulse = int(self.age * 30) % 2
        if self.age < 0.09:                              # 쏘는 순간 손끝에서 터지는 고리
            r = 10 + self.age * 260
            for i in range(10):
                a = i * math.pi / 5
                outlined(self.x0 + math.cos(a) * r, self.y0 + math.sin(a) * r, 6, light, dark)
        if e == 'fire':                                  # 손에서 끝까지 이어진 굵은 레이저
            n = max(1, int(math.hypot(self.x - self.x0, self.y - self.y0) / 6))
            fade = max(0.0, 1 - self.age / self.life)
            pts = [(self.x0 + (self.x - self.x0) * i / n, self.y0 + (self.y - self.y0) * i / n) for i in range(n + 1)]
            for x, y in pts:
                gfx.fill(snap4(x) - 8, snap4(y) - 8, 16, 16, dark + (int(220 * fade),))
            for x, y in pts:
                gfx.fill(snap4(x) - 6, snap4(y) - 6, 12, 12, c + (int(255 * fade),))
            for x, y in pts:
                gfx.fill(snap4(x) - 2 - pulse * 2, snap4(y) - 2 - pulse * 2, 4 + pulse * 4, 4 + pulse * 4,
                         (255, 250, 220, int(255 * fade)))
            for i in range(4):                           # 끝에서 튀는 불똥
                a = self.age * 40 + i * 1.6
                outlined(self.x + math.cos(a) * 14, self.y + math.sin(a) * 14, 6, tint(c, 0.3), dark)
        else:
            for i, (x, y) in enumerate(self.trail[1:]):  # 꼬리: 진한 테두리가 있는 빛 조각
                s = max(4, 10 - i)
                gfx.fill(snap4(x) - s // 2 - 2, snap4(y) - s // 2 - 2, s + 4, s + 4, dark + (200 - i * 24,))
                gfx.fill(snap4(x) - s // 2, snap4(y) - s // 2, s, s, light + (220 - i * 24,))
            a = math.atan2(self.vy, self.vx)
            if e == 'ice':                               # 진행 방향으로 뾰족한 고드름
                for k, s in ((-12, 6), (-6, 10), (0, 12), (6, 8), (12, 4)):
                    outlined(self.x + math.cos(a) * k, self.y + math.sin(a) * k, s, light, dark)
                outlined(self.x, self.y, 4, WHITE, WHITE)
            elif e == 'leaf':                            # 빙글빙글 도는 잎 네 장 + 씨앗
                for i in range(4):
                    b = self.age * 12 + i * math.pi / 2
                    outlined(self.x + math.cos(b) * 9, self.y + math.sin(b) * 9, 8, light, dark)
                outlined(self.x, self.y, 10, c, dark)
                outlined(self.x, self.y, 4, WHITE, WHITE)
            elif e == 'shock':                           # 지직거리는 번개 공
                for i in range(3):
                    j = random.uniform(-8, 8)
                    outlined(self.x - math.cos(a) * (8 + i * 8) + j, self.y - math.sin(a) * (8 + i * 8) - j, 6,
                             light, dark)
                outlined(self.x, self.y, 16, c, dark)
                outlined(self.x, self.y, 8 + pulse * 4, WHITE, WHITE)
            else:                                        # 묵직한 포탄
                outlined(self.x, self.y, 24, c, dark)
                outlined(self.x - 4, self.y + 4, 8, light, light)
                b = self.age * 8
                outlined(self.x + math.cos(b) * 8, self.y + math.sin(b) * 8, 4, WHITE, WHITE)
        gfx.pop_clip()


class Bolt:
    """번개가 튄 자리: 지그재그 4px 줄"""

    def __init__(self, win, a, b):
        self.win, self.a, self.b = win, a, b
        self.t, self.dead = 0.0, False
        self.pts = None

    def update(self, dt, game):
        self.t += dt
        self.dead = self.t > 0.25

    def draw(self):
        (x0, y0), (x1, y1) = self.a, self.b
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 16))
        if self.pts is None:
            self.pts = [(x0 + (x1 - x0) * i / n + random.uniform(-10, 10), y0 + (y1 - y0) * i / n + random.uniform(-10, 10))
                        for i in range(n + 1)]
        gfx.push_clip(*self.win.client_rect())
        c = COLOR['shock']
        for layer, (s, col) in enumerate(((10, shade(c, 0.28)), (6, c), (2, WHITE))):     # 테두리 → 노랑 → 흰 심지
            for (ax, ay), (bx, by) in zip(self.pts, self.pts[1:]):
                m = max(1, int(math.hypot(bx - ax, by - ay) / 4))
                for i in range(m + 1):
                    x, y = snap4(ax + (bx - ax) * i / m), snap4(ay + (by - ay) * i / m)
                    gfx.fill(x - s // 2 + 2, y - s // 2 + 2, s, s, col)
        gfx.pop_clip()


def ranged(player, mx, my, game):
    """색칠된 창 안에서 그림 무기를 휘두를 때 함께 쏘는 탄들.
    무기 속성과 배경색이 같을 때만 나간다 (빨간 무기 + 빨간 배경 = 불 레이저)"""
    e = paint_of(player.win) if player.inside else None
    if e is None or not player.has('drawing') or player.weapon.element != e:
        return []
    hx, hy = player.hand()
    a = math.atan2(my - hy, mx - hx)
    base = player.weapon.damage
    if e == 'ice':
        shots = [PaintShot(hx, hy, a + d, player.win, e, base, game) for d in (-0.1, 0, 0.1)]
    else:
        shots = [PaintShot(hx, hy, a, player.win, e, base, game)]
    sound.play({'fire': 'dash', 'ice': 'shoot', 'leaf': 'throw', 'shock': 'crack', 'heavy': 'throw'}[e])
    return shots

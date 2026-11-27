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

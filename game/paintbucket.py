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

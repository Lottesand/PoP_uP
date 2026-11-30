# 캡처 도구: Win + Shift + S (또는 PrtSc) → 화면이 멈추고 어두워진다 → 끌어서 사각형을 고르면
# 그 부분이 도트 그림으로 바뀌어 '사진\스크린샷\캡처 N.png'로 저장된다. 그림 파일이라 그대로 무기가 된다.
#   가장 많은 색(배경)은 투명하게 빠진다. 무기 속성은 남은 색으로 정해진다 (빨간 걸 찍으면 불).
import ctypes
import math

import pico2d.pico2d as p2
from pico2d import Image
from sdl2 import (SDL_Rect, SDL_RenderReadPixels, SDL_CreateTexture, SDL_UpdateTexture, SDL_DestroyTexture,
                  SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STATIC)

import fs
import gfx
import sound
from config import *

MAX_CELLS = 48                  # 무기 그림의 긴 변 칸 수 (너무 크면 사기라서)
MIN_SIZE = 12                   # 이보다 작게 고르면 취소
FOLDER_NAME = '스크린샷'

state = None                    # None | 'pending'(다음 그림에서 화면을 뜬다) | 'pick'(사각형 고르는 중)
frame = None                    # 멈춘 화면 RGBA (W x H, 위에서부터)
image = None                    # 멈춘 화면 텍스처
press = None                    # 끌기 시작점
mouse = (0, 0)
count = 0
last = None                     # 마지막으로 저장한 노드 (테스트용)


def active():
    return state is not None


def begin():
    """캡처 시작: 다음 그림을 그린 뒤 화면을 떠서 멈춘다"""
    global state, press
    if state is None:
        state, press = 'pending', None
        sound.play('click')


def cancel():
    global state, press, image
    state, press = None, None
    if image is not None:
        SDL_DestroyTexture(image.texture)
        image = None


def grab():
    """render 끝에서 부른다: 지금 그린 화면 전체를 떠 둔다"""
    global state, frame, image
    if state != 'pending':
        return
    buf = (ctypes.c_ubyte * (W * H * 4))()
    SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_ABGR8888, buf, W * 4)
    frame = bytes(buf)
    tex = SDL_CreateTexture(p2.renderer, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STATIC, W, H)
    SDL_UpdateTexture(tex, None, buf, W * 4)
    image = Image(tex)
    state = 'pick'


# ---------------------------------------------------------------- 입력 (게임 좌표, 왼쪽 아래 원점)
def mouse_down(mx, my):
    global press
    if state == 'pick':
        press = (mx, my)


def mouse_move(mx, my):
    global mouse
    mouse = (mx, my)


def mouse_up(mx, my):
    global press
    if state != 'pick' or press is None:
        return None
    x0, y0 = press
    press = None
    l, b, w, h = min(x0, mx), min(y0, my), abs(mx - x0), abs(my - y0)
    if w < MIN_SIZE or h < MIN_SIZE:
        return None
    node = save(cut(l, b, w, h))
    cancel()
    return node


def selection():
    if press is None:
        return None
    (x0, y0), (x1, y1) = press, mouse
    return min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)


# ---------------------------------------------------------------- 도트 그림으로
def cut(l, b, w, h):
    """멈춘 화면의 사각형 → 칸 그림 (가장 많은 색은 투명)"""
    from drawing import Drawing
    cell = max(2, math.ceil(max(w, h) / MAX_CELLS))
    cols, rows = max(1, int(w // cell)), max(1, int(h // cell))
    top = H - (b + h)                                   # 화면 버퍼는 위에서부터
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            x = int(l + c * cell + cell / 2)
            y = int(top + r * cell + cell / 2)
            i = (min(H - 1, max(0, y)) * W + min(W - 1, max(0, x))) * 4
            row.append(tuple(v // 8 * 8 for v in frame[i:i + 3]))     # 비슷한 색은 묶는다
        grid.append(row)
    counts = {}
    for row in grid:
        for c in row:
            counts[c] = counts.get(c, 0) + 1
    back = max(counts, key=counts.get)
    cells = [[None if c == back else c for c in row] for row in grid]
    if not any(any(row) for row in cells):
        cells = grid                                    # 한 가지 색뿐이면 통째로
    ys = [y for y, row in enumerate(cells) if any(row)]
    xs = [x for x in range(cols) if any(cells[y][x] for y in ys)]
    return Drawing([row[xs[0]:xs[-1] + 1] for row in cells[ys[0]:ys[-1] + 1]])


def folder():
    node = next((n for n in fs.PICTURES.children if n.name == FOLDER_NAME), None)
    if node is None:
        node = fs.PICTURES.add(fs.Node(FOLDER_NAME))
        node.mine = True                                # 블랙홀은 여기까지 뒤지지 않는다 (직접 만든 폴더처럼)
    return node


def save(picture):
    global count, last
    import toast
    count += 1
    dest = folder()
    node = dest.add(fs.Node(dest.unique_name('캡처 %d' % count, '.png'), fs.FILE, icon='image_file'))
    node.picture = picture
    last = node
    sound.play('grab')
    toast.show('캡처가 저장되었습니다', '사진 > 스크린샷 > %s' % node.name,
               '포인터에게 끌어다 놓거나 사진 창에서 집으면 무기가 됩니다.', icon='image_file')
    return node


# ---------------------------------------------------------------- 그리기
def draw():
    if state != 'pick' or image is None:
        return
    image.draw_to_origin(0, 0, W, H)
    sel = selection()
    shade = (0, 0, 0, 120)
    if sel and sel[2] > 0 and sel[3] > 0:
        l, b, w, h = sel
        gfx.fill(0, 0, W, b, shade)
        gfx.fill(0, b + h, W, H - b - h, shade)
        gfx.fill(0, b, l, h, shade)
        gfx.fill(l + w, b, W - l - w, h, shade)
        gfx.frame(l, b, w, h, WHITE, 2)
        gfx.text('%d x %d' % (w, h), l + 4, b - 14, 12, WHITE, FONT_BOLD)
    else:
        gfx.fill(0, 0, W, H, shade)
    # 위쪽 가운데 캡처 도구 막대
    bw = 420
    gfx.round_rect((W - bw) // 2, H - 70, bw, 50, 8, (43, 43, 43))
    gfx.symbol(chr(0xF407), (W - bw) // 2 + 30, H - 45, 18, WHITE)
    gfx.text('사각형 캡처: 끌어서 고르기   ·   Esc 취소', (W - bw) // 2 + 56, H - 45, 14, WHITE)
    mx, my = mouse                                      # 십자 커서
    gfx.fill(mx - 12, my, 24, 1, WHITE)
    gfx.fill(mx, my - 12, 1, 24, WHITE)

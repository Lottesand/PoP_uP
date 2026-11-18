# 화면 출력: 게임은 늘 1920x1080 한 장(텍스처)에 그리고, 그 그림을 고른 해상도의 창에 늘이거나 줄여서 보여 준다.
# 그래서 해상도를 바꿔도 게임 안 좌표와 판정은 그대로다. 마우스 좌표만 to_game으로 되돌린다.
# 밝기 · 야간 모드도 여기서 마지막에 덧칠한다.
import ctypes
import time

import pico2d.pico2d as p2
from pico2d import clear_canvas, update_canvas
from sdl2 import *

import gfx
import settings
from config import *

target = None                   # 1920x1080 그림 (init 전이면 None = 창에 바로 그린다)
pending = None                  # 되돌릴 (이전 해상도, 이전 전체 화면, 기한): '디스플레이 설정을 유지하시겠습니까?'
KEEP_SECONDS = 15
_fps_t, _fps_n, fps = 0.0, 0, 0


def init():
    """main에서 한 번: 저장해 둔 해상도로 창을 맞춘다"""
    make_target()
    apply()
    # 윈도우 키와 Alt+Tab을 진짜 윈도우 대신 게임이 받는다 (밖으로 나가는 칸은 Alt+Tab 목록 맨 끝)
    SDL_SetHint(SDL_HINT_ALLOW_ALT_TAB_WHILE_GRABBED, b'0')
    SDL_SetHint(SDL_HINT_GRAB_KEYBOARD, b'1')
    SDL_SetWindowKeyboardGrab(p2.window, SDL_TRUE)
    settings.listeners.append(changed)


def make_target():
    global target
    if target is not None:
        SDL_DestroyTexture(target)
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'1')        # 늘이고 줄일 때 부드럽게
    target = SDL_CreateTexture(p2.renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET, W, H)
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    SDL_SetTextureBlendMode(target, SDL_BLENDMODE_NONE)


def changed(key):
    if key in ('resolution', 'fullscreen'):
        apply()


def available():
    """이 모니터에서 고를 수 있는 해상도"""
    mode = SDL_DisplayMode()
    out = list(settings.RESOLUTIONS)
    if SDL_GetDesktopDisplayMode(max(0, SDL_GetWindowDisplayIndex(p2.window)), mode) == 0:
        out = [r for r in out if r[0] <= mode.w and r[1] <= mode.h]
    return out or [settings.RESOLUTIONS[-1]]


def apply():
    if target is None:
        return
    w, h = settings.get('resolution')
    full = settings.get('fullscreen')
    # 전체 화면은 모니터 크기를 그대로 두고 게임 화면을 거기에 맞춘다
    SDL_SetWindowFullscreen(p2.window, SDL_WINDOW_FULLSCREEN_DESKTOP if full else 0)
    if not full:
        SDL_SetWindowSize(p2.window, w, h)
        SDL_SetWindowPosition(p2.window, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED)
    gfx.forget_targets()            # 창 크기가 바뀌면 렌더 타깃 그림이 지워질 수 있다
    make_target()


def minimize():
    """게임 창을 내리고 진짜 윈도우로 나간다"""
    SDL_MinimizeWindow(p2.window)


def change(key, value):
    """해상도 · 전체 화면을 바꾸고 15초 안에 [변경한 설정 유지]를 누르지 않으면 되돌린다"""
    global pending
    if settings.get(key) == value:
        return False
    old = pending[:2] if pending else (list(settings.get('resolution')), settings.get('fullscreen'))
    pending = old + (time.time() + KEEP_SECONDS,)
    settings.set(key, value, store=False)
    return True


def keep():
    global pending
    pending = None
    settings.save()


def revert():
    global pending
    if pending is None:
        return
    res, full, _ = pending
    pending = None
    settings.set('resolution', list(res), store=False)
    settings.set('fullscreen', full, store=False)
    settings.save()


def left():
    return max(0, int(pending[2] - time.time() + 0.999)) if pending else 0


def tick():
    if pending is not None and time.time() >= pending[2]:
        revert()


# ------------------------------------------------------------ 좌표
def fit(ww, wh):
    """창 (ww, wh) 안에 16:9 그림이 놓이는 (x, y, w, h). 남는 곳은 검은 띠"""
    k = min(ww / W, wh / H)
    w, h = int(round(W * k)), int(round(H * k))
    return (ww - w) // 2, (wh - h) // 2, w, h


def window_size():
    w, h = ctypes.c_int(), ctypes.c_int()
    SDL_GetWindowSize(p2.window, ctypes.byref(w), ctypes.byref(h))
    return w.value, h.value


def map_point(x, y, ww, wh):
    ox, oy, w, h = fit(ww, wh)
    return (min(W - 1, max(0, int((x - ox) * W / max(1, w)))), min(H - 1, max(0, int((y - oy) * H / max(1, h)))))


def to_game(x, y):
    """창 안 마우스 좌표 → 게임 좌표 (둘 다 왼쪽 위 원점)"""
    if target is None:
        return x, y
    return map_point(x, y, *window_size())


# ------------------------------------------------------------ 그리기
def begin():
    if target is not None:
        SDL_SetRenderTarget(p2.renderer, target)
    clear_canvas()


def overlay():
    if settings.get('night_light'):
        gfx.fill(0, 0, W, H, (255, 140, 20, int(settings.get('night_strength') * 0.9)))
    if settings.get('brightness') < 100:
        gfx.fill(0, 0, W, H, (0, 0, 0, int((100 - settings.get('brightness')) * 2)))


def draw_fps():
    global _fps_t, _fps_n, fps
    now = time.time()
    _fps_n += 1
    if now - _fps_t >= 0.5:
        fps = int(round(_fps_n / (now - _fps_t))) if _fps_t else 0
        _fps_t, _fps_n = now, 0
    if settings.get('show_fps'):
        gfx.fill(W - 84, H - 30, 80, 26, (0, 0, 0, 170))
        gfx.text('%d FPS' % fps, W - 44, H - 17, 13, (110, 255, 110), FONT_BOLD, align='center')


def present():
    draw_fps()
    overlay()
    if target is not None:
        SDL_SetRenderTarget(p2.renderer, None)
        SDL_SetRenderDrawColor(p2.renderer, 0, 0, 0, 255)
        SDL_RenderClear(p2.renderer)
        ow, oh = ctypes.c_int(), ctypes.c_int()
        SDL_GetRendererOutputSize(p2.renderer, ctypes.byref(ow), ctypes.byref(oh))
        SDL_RenderCopy(p2.renderer, target, None, SDL_Rect(*fit(ow.value, oh.value)))
    update_canvas()

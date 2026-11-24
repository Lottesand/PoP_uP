# 윈도우 기능: 시작 메뉴 전원 · 작업 표시줄 팝업 · 설정 앱 · 해상도 · 소리
import ctypes
import json
import os
import sys
import tempfile
import time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice
import pico2d.pico2d as p2
from sdl2 import *
import gfx, game_framework as gf, settings, display, sound, textbox, toast, shell
import play_mode as pm, login_mode as lm, power_mode as pw, boot_mode, settings_app, flyouts
from config import *

TMP = os.path.join(tempfile.mkdtemp(), 'settings.json')
settings.load(TMP)
open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
gf.frame_time = 1 / 60
gf.running = True
pm.TUTORIAL = False; pm.level.SPAWNING = False
gf.stack = [pm]; pm.init()
display.init(); sound.init()
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def click(x, y):
    pm.mouse_move(x, y); pm.mouse_down(x, y); pm.mouse_up(x, y)


def zone(name):
    return next((x + w / 2, 20) for n, x, w in pm.taskbar.zones(pm.wm) if n == name)


def start_item(key):
    l, b, w, h = dict(pm.start.items())[key]
    click(l + w / 2 if key[0] != 'rail' else l + 20, b + h / 2)


def frame():
    gf.stack[-1].update(); gf.stack[-1].draw()


def ev(kind, **kw):
    e = SDL_Event(); e.type = kind
    if kind in (SDL_KEYDOWN, SDL_KEYUP):
        e.key.keysym.sym = kw['key']
    else:
        e.motion.x, e.motion.y = kw['x'], kw['y']
    SDL_PushEvent(ctypes.byref(e))


def pixel(x, y):
    """창에 실제로 나간 색 대신 게임 그림(타깃)의 색"""
    buf = (ctypes.c_ubyte * 4)()
    SDL_SetRenderTarget(p2.renderer, display.target)
    SDL_RenderReadPixels(p2.renderer, SDL_Rect(x, H - 1 - y, 1, 1), SDL_PIXELFORMAT_ABGR8888, buf, 4)
    SDL_SetRenderTarget(p2.renderer, None)
    return tuple(buf[:3])


frame()
# ---------------------------------------------------------------- 시작 메뉴
click(*zone('start'))
check('start button opens the menu', pm.start.open)
frame()
start_item(('rail', 'power'))
check('power button opens sleep / shutdown / restart', pm.start.open and pm.start.popup == 'power')
frame()
start_item(('power', 'shutdown'))
check('shutdown shows the closing screen over the game', gf.stack[-1] is pw and pw.kind == 'shutdown')
for _ in range(130):
    gf.stack[-1].update()
    if not gf.running:
        break
gf.stack[-1].draw()
check('then really quits without relaunch', not gf.running and not gf.relaunch)
gf.running = True; gf.pop_mode()
pw.start('restart')
for _ in range(130):
    gf.stack[-1].update()
check('restart quits and asks for a relaunch', not gf.running and gf.relaunch)
gf.running = True; gf.relaunch = False; gf.pop_mode()

# 절전 → 깨우기 → 잠금 화면 → 로그인 → 하던 게임
marker = pm.wm.open(__import__('apps').Notepad(None))
pm.player.left = True
pw.start('sleep')
check('sleep pauses the game and releases keys', gf.stack == [pm, pw] and not pm.player.left)
for _ in range(30):
    frame()
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
ev(SDL_KEYDOWN, key=SDLK_SPACE); gf.stack[-1].handle_events()
check('a key wakes it to the lock screen', gf.stack == [pm, lm])
lm.click(500, 500)
for _ in range(40):
    frame()
l, b, w, h = lm.button_rect(); lm.click(l + 5, b + 5)
for _ in range(130):
    gf.stack[-1].update()
check('logging in returns to the same game', gf.stack == [pm] and marker in pm.wm.windows)
check('login plays the startup sound', 'startup' in sound.played)
pm.wm.close(marker)

# ---------------------------------------------------------------- 윈도우 키 (진짜 SDL 이벤트)
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
ev(SDL_KEYDOWN, key=SDLK_LGUI); ev(SDL_KEYUP, key=SDLK_LGUI); pm.handle_events()
check('Win key opens start', pm.start.open)
ev(SDL_KEYDOWN, key=SDLK_LGUI); ev(SDL_KEYUP, key=SDLK_LGUI); pm.handle_events()
check('Win key again closes it', not pm.start.open)
ev(SDL_KEYDOWN, key=SDLK_LGUI); ev(SDL_KEYDOWN, key=SDLK_i); ev(SDL_KEYUP, key=SDLK_LGUI); pm.handle_events()
check('Win+I opens settings, not start', pm.wm.find('settings') and not pm.start.open)
pm.wm.close(pm.wm.find('settings'))

# ---------------------------------------------------------------- 소리
click(*zone('volume')); frame()
check('speaker icon opens the volume flyout', pm.panel and pm.panel.key == 'volume')
l, b, w, h = pm.panel.rect()
rect, fn, (sl, sw, lo, hi) = next(z for z in pm.panel.hot.zones if z[2])
pm.mouse_down(sl + sw * 0.2, b + 74)
check('slider sets the volume', settings.get('volume') == 20)
pm.mouse_move(sl + sw, b + 74)
check('dragging moves it', settings.get('volume') == 100)
pm.mouse_up(sl + sw, b + 74)
pm.mouse_move(sl, b + 110)
check('releasing stops the drag', settings.get('volume') == 100)
wav = sound._wavs.get('hit')
check('sounds are loaded' if p2.audio_on else 'no audio device', wav is not None or not p2.audio_on)
sound.set_volume(50)
check('50%% volume halves the sound', wav is None or wav.get_volume() == 64)
settings.set('vol_game', 50)
check('app volume multiplies', wav is None or wav.get_volume() == 32)
check('system sounds keep their own volume', wav is None or sound._wavs['ding'].get_volume() == 64)
settings.toggle('mute')
check('mute silences', wav is None or wav.get_volume() == 0)
pm.wheel(1)
check('wheel over the flyout changes and unmutes', settings.get('volume') == 52 and not settings.get('mute'))
settings.set('vol_game', 100)
click(700, 700)
check('clicking outside closes the flyout', pm.panel is None)
pm.mouse = zone('volume'); pm.wheel(-1)
check('wheel over the speaker icon lowers the volume', settings.get('volume') == 50)

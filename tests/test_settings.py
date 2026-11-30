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

# ---------------------------------------------------------------- 다른 팝업
for name in ('network', 'clock', 'action', 'chevron', 'ime', 'search', 'taskview'):
    click(*zone(name)); frame()
    good = pm.panel is not None and pm.panel.key == name
    click(*zone(name))
    check('%s panel opens and closes' % name, good and pm.panel is None)
c = flyouts.Clock(pm); c.year, c.month = 2026, 12; c.turn(1)
check('calendar turns the year', (c.year, c.month) == (2027, 1))
pm.open_panel('search'); pm.panel.box.insert('소리'); frame()
check('typing in search keeps focus', textbox.focus is pm.panel.box)
check('search finds settings pages', pm.panel.results and pm.panel.results[0][1] == '시스템 설정')
pm.panel.open_first()
check('enter opens the sound page', pm.wm.find('settings').app.page == 'sound' and textbox.focus is None)
pm.open_panel('search'); pm.panel.box.insert('차단기'); frame()
check('search does not reveal the hidden breaker', not pm.panel.results)
pm.close_panel()
toast.show('제목', '내용')
check('a notification pops up and is kept', len(toast.toasts) == 1 and len(toast.history) == 1)
settings.set('focus_assist', True); toast.show('조용히', '내용')
check('focus assist only keeps it', len(toast.toasts) == 1 and len(toast.history) == 2)
settings.set('focus_assist', False)
pm.open_panel('action'); frame()
pm.panel.tile('night_light')
check('action center tile toggles night light', settings.get('night_light'))
settings.set('night_light', False); pm.close_panel()

# ---------------------------------------------------------------- 설정 앱: 모든 페이지를 그린다
app = pm.wm.find('settings').app
app.go(None); frame()
bad = []
for dark in (False, True):
    settings.set('dark_app', dark)
    settings.set('dark_shell', not dark)
    for page in settings_app.PAGES:
        app.go(page)
        try:
            frame()
        except Exception as e:
            bad.append((page, e))
        if app.page != page or not app.hot.zones:
            bad.append(page)
check('every page draws %s' % bad, not bad)
settings.set('dark_app', False); settings.set('dark_shell', True)
check('every category has a page', all(settings_app.first_page(c) for c in settings_app.CATEGORIES))
app.go('display'); frame()
for rect, fn, slide in app.hot.zones:
    if slide:
        pm.mouse_down(slide[0] + slide[1] / 2, rect[1] + 14); pm.mouse_up(0, 0)
        break
check('brightness slider in the window', settings.get('brightness') == 60)
frame()
dim = pixel(1500, 500)
settings.set('brightness', 100); frame()
check('brightness darkens the picture', sum(dim) < sum(pixel(1500, 500)))
settings.set('bg_kind', 'color'); settings.set('bg_color', [16, 137, 62]); frame()
check('solid background color', pixel(1800, 900) == (16, 137, 62))
settings.set('bg_kind', 'picture')
settings.set('search_mode', 'hidden'); settings.set('taskview_button', False)
check('search box and task view can be hidden', [z[0] for z in pm.taskbar.zones(pm.wm)][1][0] == 'app')
settings.set('search_mode', 'box'); settings.set('taskview_button', True)
settings.set('shake', False); settings.set('hitstop', False); pm.impact(0.1, 0.3, 9)
check('shake and hitstop can be turned off', pm.hitstop == 0 and pm.shake_t == 0)
settings.set('shake', True); settings.set('hitstop', True)

# ---------------------------------------------------------------- 해상도
check('letterbox keeps 16:9', display.fit(1366, 768) == (0, 0, 1365, 768) or display.fit(1366, 768)[2] <= 1366)
check('1024x768 gets black bars', display.fit(1024, 768) == (0, 96, 1024, 576))
check('mouse maps back to game coordinates', display.map_point(640, 360, 1280, 720) == (960, 540)
      and display.map_point(0, 0, 1280, 720) == (0, 0) and display.map_point(99999, 99999, 1280, 720) == (W - 1, H - 1))
shell.change_display('resolution', [1280, 720]); frame()
check('changing the resolution resizes the real window', display.window_size() == (1280, 720))
check('asks to keep it', pm.wm.find('confirm:display') is not None and display.left() > 10)
check('not saved before confirming', json.load(open(TMP, encoding='utf-8'))['resolution'] == [1920, 1080])
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
seen = []
real, pm.mouse_move = pm.mouse_move, lambda x, y: seen.append((x, y))      # 진짜 마우스 이벤트가 섞여 들어올 수 있다
ev(SDL_MOUSEMOTION, x=640, y=360); pm.handle_events()
pm.mouse_move = real
check('real mouse event is scaled', (960, H - 1 - 540) in seen)
display.pending = display.pending[:2] + (time.time() - 1,)
frame()
check('no answer: goes back', display.window_size() == (1920, 1080) or settings.get('resolution') == [1920, 1080])
frame()
check('dialog closes itself', pm.wm.find('confirm:display') is None)
shell.change_display('resolution', [1280, 720]); frame()
dialog = pm.wm.find('confirm:display')
dialog.app.hot.zones[0][1]()
check('keep: saved', display.pending is None and json.load(open(TMP, encoding='utf-8'))['resolution'] == [1280, 720])
lm.init(); lm.state = 'login'; lm.draw()
check('blurred login background survives a resize', sum(pixel(300, 800)) > 0)
shell.change_display('fullscreen', True); frame()
check('full screen', SDL_GetWindowFlags(p2.window) & SDL_WINDOW_FULLSCREEN_DESKTOP)
display.revert(); frame()
check('revert leaves full screen', not settings.get('fullscreen') and display.window_size() == (1280, 720))

# ---------------------------------------------------------------- 저장
settings.set('volume', 33)
settings.reset()
settings.load(TMP)
check('settings come back after a restart', settings.get('volume') == 33 and settings.get('resolution') == [1280, 720])
with open(TMP, 'w', encoding='utf-8') as f:
    json.dump({'volume': 'loud', 'resolution': [7, 7], 'accent': [1, 2], 'mute': 3, 'nope': 1}, f)
settings.reset(); settings.load(TMP)
check('a broken file falls back to defaults', settings.values == settings.DEFAULTS)
# 작업 표시줄 오른쪽 클릭
pm.right_down(*zone('start'))
check('right click on start opens the power menu', shell.menu and any(i and '종료' in i.label for i in shell.menu.items))
pm.close_menus()
pm.key_down(pm.SDLK_ESCAPE)
check('Esc pauses the game by putting it to sleep', gf.stack[-1] is pw and pw.kind == 'sleep')
gf.pop_mode()
settings.set('screen_off', 1); pm.idle_t = 61; pm.update()
check('idle time turns the screen off', gf.stack[-1] is pw and pw.kind == 'sleep')
sound.close()
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

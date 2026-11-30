# 캡처 도구: Win + Shift + S / PrtSc → 화면 멈춤 → 사각형 고르기 → 사진\스크린샷\캡처 N.png → 그림 무기
import ctypes
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
from sdl2 import *
import gfx, fs, shell, textbox, game_framework as gf, play_mode as pm, snip, paintbucket as pb
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False
gf.frame_time = 1 / 60
gf.stack = [pm]; pm.init()
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def frame():
    clear_canvas(); pm.render()


def ev(kind, **kw):
    e = SDL_Event(); e.type = kind
    if kind in (SDL_KEYDOWN, SDL_KEYUP):
        e.key.keysym.sym = kw['key']
        e.key.keysym.mod = kw.get('mod', 0)
    elif kind == SDL_MOUSEMOTION:
        e.motion.x, e.motion.y = kw['x'], H - 1 - kw['y']
    else:
        e.button.button, e.button.x, e.button.y = SDL_BUTTON_LEFT, kw['x'], H - 1 - kw['y']
    SDL_PushEvent(ctypes.byref(e))


# 빨갛게 칠한 창 하나를 찍는다
shell.open_folder(fs.DOCUMENTS); win = pm.wm.active
win.x, win.y, win.w, win.h = 300, 300, 700, 420
fs.DOCUMENTS.paint = 'fire'
frame()
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
ev(SDL_KEYDOWN, key=SDLK_LGUI); ev(SDL_KEYDOWN, key=SDLK_LSHIFT, mod=KMOD_LSHIFT)
ev(SDL_KEYDOWN, key=SDLK_s, mod=KMOD_LSHIFT)
mode = pm.player.mode
pm.handle_events()
ev(SDL_KEYUP, key=SDLK_s); ev(SDL_KEYUP, key=SDLK_LSHIFT); ev(SDL_KEYUP, key=SDLK_LGUI)   # 캡처 도구가 뜬 뒤에 뗀다
pm.handle_events()
check('Win + Shift + S starts the snipping tool (not search, no mode switch)', snip.active() and pm.panel is None
      and pm.player.mode == mode and not pm.start.open)
x0 = pm.player.x
pm.player.right = True
pm.update()
check('the world freezes while snipping', pm.player.x == x0)
pm.player.right = False
frame()
check('the screen is frozen into an image', snip.state == 'pick' and snip.frame is not None)
frame()
l, b = win.x + 250, win.y + 60
ev(SDL_MOUSEMOTION, x=l, y=b); ev(SDL_MOUSEBUTTONDOWN, x=l, y=b)
ev(SDL_MOUSEMOTION, x=l + 300, y=b + 260); ev(SDL_MOUSEBUTTONUP, x=l + 300, y=b + 260)
pm.handle_events()
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
ev(SDL_KEYDOWN, key=SDLK_a); pm.handle_events()
check('after snipping, A moves the pointer (Win key is not stuck)', pm.player.left and pm.panel is None)
ev(SDL_KEYUP, key=SDLK_a); pm.handle_events()
node = snip.last
check('dragging a box saves a capture into Pictures\\Screenshots', node is not None and node.parent.name == snip.FOLDER_NAME
      and node.parent.parent is fs.PICTURES and node.name.startswith('캡처 1'))
pic = node.picture
check('the capture becomes a pixel picture no bigger than 48 cells', pic is not None and max(pic.w, pic.h) <= snip.MAX_CELLS
      and pic.n > 0)
check('the most common color (background) is cut out', any(c is None for row in pic.cells for c in row))
check('snipping ends and the game runs again', not snip.active())
pm.key_down(pm.SDLK_LSHIFT)
pm.equip_drop(node, pm.player.x + 20, pm.player.y + 30)
check('it can be equipped as a weapon like any picture', pm.player.weapon is pic)
check('a red capture becomes a fire weapon', pic.element == 'fire')
# 너무 작게 고르거나 Esc면 취소
snip.begin(); frame()
pm.snip_event(type('E', (), {'type': SDL_MOUSEBUTTONDOWN, 'button': SDL_BUTTON_LEFT, 'x': 100, 'y': 100})())
pm.snip_event(type('E', (), {'type': SDL_MOUSEBUTTONUP, 'button': SDL_BUTTON_LEFT, 'x': 104, 'y': 104})())
check('a tiny box saves nothing', snip.last is node and snip.state == 'pick')
pm.snip_event(type('E', (), {'type': SDL_KEYDOWN, 'key': SDLK_ESCAPE})())
check('Esc cancels', not snip.active())
SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT)
ev(SDL_KEYUP, key=SDLK_PRINTSCREEN)
pm.handle_events()
check('PrtSc opens it too', snip.active())
snip.cancel()
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

# 구간 4 휴지통: 페인트통 · 창 칠하기 · 색 배경 원거리 공격 · 흰 폴더 사슬 · 리본 아이콘 잡몹 · 폭주 팔레트 · USB
import ctypes
import os
import random
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import pico2d.pico2d as p2
from sdl2 import SDL_RenderReadPixels, SDL_Rect, SDL_PIXELFORMAT_ABGR8888
import gfx, fs, shell, textbox, game_framework, play_mode as pm, paint, trash, paintbucket as pb
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
random.seed(4)
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def step(sec, draw=True):
    for i in range(max(1, int(sec * 60))):
        pm.hitstop = 0
        pm.update()
        if draw and i % 4 == 0:
            frame()


def frame():
    clear_canvas(); pm.render()


def pixel(x, y):
    buf = (ctypes.c_ubyte * 4)()
    SDL_RenderReadPixels(p2.renderer, SDL_Rect(int(x), H - 1 - int(y), 1, 1), SDL_PIXELFORMAT_ABGR8888, buf, 4)
    return tuple(buf[:3])


P, S = pm.player, pm.section
S.skip_to(pm, 'trash')
check('section 4 starts after the blackhole', S.state == 'trash' and trash.quest is S.quest and not fs.TRASH.locked)
Q = S.quest
for w in list(pm.wm.windows):
    pm.wm.close(w)
shell.open_folder(fs.TRASH); tw = pm.wm.active
tw.x, tw.y, tw.w, tw.h = 100, 120, 900, 640
frame()
names = [n.name for n, r in tw.app.items]
check('the trash shows the paint tool but not the white folder', trash.TOOL_NAME in names and '흰 폴더' not in names)
fs.restore(Q.tool)
step(0.1)
check('restoring the tool adds a paint bucket to Paint', paint.Paint.bucket_ready)
pm.open_app('paint'); pw = pm.wm.active
pw.x, pw.y = 1000, 200
frame()
bl, bb, bw, bh = pw.app.bucket_rect
check('the bucket icon is on the Paint toolbar', bw > 0)
pm.key_down(pm.SDLK_LSHIFT)
P.enter(pw, (bl + 18, bb - 40))
pm.mouse_down(bl + bw / 2, bb + bh / 2)
check('tearing it off equips the paint bucket', P.has('bucket') and pw.app.bucket_taken)
B = P.weapon
# 원형 색 메뉴
cx, cy = P.center()
pm.right_down(cx, cy)
check('holding right click opens the color wheel', B.wheel)
pm.mouse_move(cx, cy + 60)
check('pointing up picks the top color', B.pick == 'fire')
pm.mouse_move(cx - 60, cy + 10)
frame()
picked = B.pick
B.choose()
check('releasing chooses that color', B.element == picked == 'heavy' and not B.wheel)
pm.right_down(cx, cy); pm.mouse_move(cx + 2, cy + 2); B.choose()
check('releasing in the middle cancels', B.element == 'heavy')
B.element = 'ice'
# 칠하기 (창 안에서 · 창 밖에서)
pm.mouse_down(pw.x + 300, pw.y + 300)
check('left click paints the window it is in', pb.paint_of(pw) == 'ice')
frame()
l, b, w, h = pw.client_rect()
c = pixel(l + 30, b + 30)
check('the white parts really turn blue on screen', c[2] > c[0] + 60 and c[2] > 150)
P.force_out(); P.mode = 'on'
P.x, P.y = 40, TASKBAR_H
pm.mouse_down(tw.x + 400, tw.y + 300)
check('clicking another window from outside paints it (folder windows keep the color)', fs.TRASH.paint == 'ice')
frame()
names = [n.name for n, r in tw.app.items]
check('on a painted trash the lonely white folder shows up', '흰 폴더' in names)
gl, gb, gw, gh = next(r for n, r in tw.app.items if n.name == '흰 폴더')

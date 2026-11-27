# 블랙홀 개편: 바탕 화면 그림 · 아이콘 · 작업 표시줄 단추 · 다른 창을 빨아들이고, 폴더를 뒤지고, 삼킨 것을 던지고, 쓰러지면 흩뿌린다
import os
import random
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import gfx, fs, shell, textbox, game_framework, play_mode as pm, sound, desktop as dk
from bosses import Blackhole, ZipBomb, Shard, Debris, Implode, ItemShot
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
random.seed(3)
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def step(sec, draw=True):
    for i in range(max(1, int(sec * 60))):
        pm.hitstop = 0
        pm.update()
        if draw and i % 3 == 0:
            clear_canvas(); pm.render()


def pictures_in(folder):
    return [n for n in folder.children if getattr(n, 'picture', None) is not None]


P, S = pm.player, pm.section
S.skip_to(pm, 'appdata')
P.force_out()
for w in list(pm.wm.windows):
    pm.wm.close(w)
# 그림 하나는 직접 만든 폴더에 숨겨 둔다
safe = fs.new_folder(fs.DESKTOP_FOLDER)
hidden = pictures_in(fs.DESKTOP_FOLDER)[0]
fs.move(hidden, safe)
on_desk = pictures_in(fs.DESKTOP_FOLDER)
check('setup: a picture on the desktop and one hidden in my folder', on_desk and hidden.parent is safe)
pm.open_app('notepad'); note = pm.wm.active
note.x, note.y = 60, 600
shell.open_folder(fs.TEMP); twin = pm.wm.active
twin.x, twin.y, twin.w, twin.h = 640, 80, 1000, 700
step(0.3)
hole = S.hole
cl, cb, cw, ch = twin.app.content
pm.key_down(pm.SDLK_LSHIFT)
P.enter(twin, (cl + 100, cb + 100)); P.invincible = 9999
step(0.2)
check('title shows the swallowed size', '128GB' in hole.title)
trash_icon = next(n for n in fs.DESKTOP_FOLDER.children if n.resolve() is fs.TRASH)
hole.state, hole.timer = 'suck', 99
counts = []
for _ in range(60 * 30):
    pm.hitstop = 0
    pm.update()
    counts.append(len(hole.stomach))
    if len(counts) % 3 == 0:
        clear_canvas(); pm.render()
jumps = [b - a for a, b in zip(counts, counts[1:]) if b != a]
check('desktop icons are swallowed one at a time', jumps and all(j == 1 for j in jumps))
gaps = [i for i, (a, b) in enumerate(zip(counts, counts[1:])) if b != a]
gaps = [y - x for x, y in zip(gaps, gaps[1:])]
check('at random intervals (2~4.5 s)', len(set(gaps)) > 2 and min(gaps) >= 110 and max(gaps) <= 280)
check('the recycle bin is always among the first two', trash_icon in hole.stomach[:2])
check('pictures and program icons are eaten too', all(n in hole.stomach for n in on_desk if n.parent is None)
      and any(n.kind == fs.APP for n in hole.stomach))
check('my own folder (and what is inside) is never eaten', safe.parent is fs.DESKTOP_FOLDER and hidden.parent is safe)
check('it grows as it eats', hole.w > Blackhole.BASE)
l, b, w, h = twin.rect()
left = [n for n in fs.DESKTOP_FOLDER.children if n.pos is not None and n is not safe]
check('icons still waiting never get pulled under the window', all(not dk._touch(dk.cell_rect(*n.pos), (l, b, w, h))
                                                                   for n in left if n.pos[0] * 76 < l - 80))
check('phase 1 keeps the taskbar and other windows', not pm.taskbar.eaten and (note.x, note.y) == (60, 600))
# 삼킨 것을 던진다
hole.state, hole.timer, hole.throw_t = 'rest', 99, 0
step(0.05, False)
shots = [b for b in pm.bullets if isinstance(b, ItemShot)]
shots = [b for b in shots if b.picture is not None]
while not shots:
    hole.throw_t = 0; random.seed(len(pm.bullets)); step(0.02, False)
    shots = [b for b in pm.bullets if isinstance(b, ItemShot) and b.picture is not None]
shot = shots[0]
check('it throws what it swallowed, as big as when the pointer holds it',
      shot.size == shot.picture.length and shot.rect()[2] > 40)
icon_shots = [b for b in pm.bullets if isinstance(b, ItemShot) and b.picture is None]
check('thrown icons are desktop size (48px)', all(b.size == 48 for b in icon_shots))
clear_canvas(); pm.render()
step(0.3)

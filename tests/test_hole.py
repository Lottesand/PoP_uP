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

# ---------------------------------------------------------------- 2페이즈
pm.bullets.clear()
hole.hp = 240
hole.state, hole.timer = 'rest', 99
step(0.1)
check('phase 2 at half HP', hole.phase == 2)
backup = fs.DOCUMENTS.children[1]
check('setup: the photo backup folder has pictures', pictures_in(backup))
hole.raid_t = 0
found_raid = False
for _ in range(60 * 20):
    pm.hitstop = 0
    pm.update()
    if hole.raid is not None:
        found_raid = True
    elif found_raid:
        hole.raid_t = min(hole.raid_t, 0.1)
    if not pictures_in(backup):
        break
check('it opens obvious folders by itself and steals their pictures', found_raid and not pictures_in(backup))
step(3.0, False)
check('then closes the folder it opened', hole.raid is None and not any(w.app.group == 'explorer' and w is not twin
                                                                         for w in pm.wm.windows))
hole.state, hole.timer = 'suck', 99
step(14.0)
check('it rips buttons off the taskbar', len(pm.taskbar.eaten) >= 2 and 'start' not in pm.taskbar.eaten)
gone = next(iter(pm.taskbar.eaten))
x = next(x for n, x, w in pm.taskbar.zones(pm.wm) if n == gone)
check('a ripped taskbar button cannot be clicked', pm.taskbar.hit(x + 4, 20, pm.wm) is None)
step(10.0, False)
check('other windows get dragged in and swallowed', note.state == 'min' and note in hole.eaten)
hole.state, hole.timer = 'rest', 1
# 압축 폭탄은 그대로
hx, hy = hole.center()
hp = hole.hp
z = ZipBomb(twin, hx, hy, 0, 0)
z.y, z.fuse = hy - 60, 0.01
pm.bullets.append(z)
step(0.1, False)
check('a zip exploding next to the hole still hurts it', hole.hp < hp)
check('no event horizon any more', not hasattr(hole, 'horizon') and not hasattr(P, 'heavy'))

# ---------------------------------------------------------------- 3페이즈 · 쓰러짐
for b in pm.bullets:
    b.dead = True
hole.hp = 60
hole.state, hole.timer, hole.step = 'rest', 0, 1
step(0.02, False)
check('phase 3 below 15%: 24 shards', hole.phase == 3 and sum(isinstance(b, Shard) for b in pm.bullets) == 24)
before = len(hole.stomach)
hole.frenzy_t = 0
landed = ate = 0
modes = set()
for _ in range(60 * 6):
    pm.hitstop = 0
    pm.update()
    if hole.frenzy:
        modes.add(hole.frenzy[0])
    if len(hole.stomach) < before:
        landed += 1
    if _ % 4 == 0:
        clear_canvas(); pm.render()
check('phase 3 rampage: spews and gulps by turns', modes == {'spew', 'gulp'})
check('spewed things really land on the desktop', any(n.parent is fs.DESKTOP_FOLDER for n in fs.DESKTOP_FOLDER.children) and landed)
step(6.0, False)
check('the rampage ends and comes back later', hole.frenzy is None or hole.frenzy_n < 6)
shell.open_folder(fs.DOWNLOADS); dl = pm.wm.active
dl.x, dl.y = 20, 500
pm.wm.focus(twin)
eaten = list(hole.stomach)
bar = set(hole.taken_bar)
hole.hp = 1
hole.hit(5, 'close', 0)
hole.frenzy = None
step(0.1)
eaten = [n for n in eaten if n.parent is None and n in hole.stomach] or eaten
check('defeat: implodes and spits everything out', any(isinstance(e, Implode) for e in pm.effects)
      and sum(isinstance(e, Debris) and e.out for e in pm.effects) >= len(eaten))
step(1.8, False)
homes = {n.parent for n in eaten}
check('swallowed files land on the desktop or in open folder windows', eaten and all(n.parent is not None for n in eaten)
      and homes <= {fs.DESKTOP_FOLDER, fs.DOWNLOADS})
check('desktop ones get a free cell', all(n.pos is not None for n in eaten if n.parent is fs.DESKTOP_FOLDER))
check('taskbar buttons come back', bar and not pm.taskbar.eaten)
check('swallowed windows come back where they were', note.state == 'normal' and (int(note.x), int(note.y)) == (60, 600))
check('section 3 clear after the show', S.state == 'trash' and not fs.TRASH.locked)
check('hum sound exists', 'hum' in sound.GAME and os.path.exists(os.path.join(ASSETS, 'sounds', 'hum.wav')))
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

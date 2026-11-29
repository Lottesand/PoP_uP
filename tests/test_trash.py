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
c = pixel(gl + gw / 2, gb + gh - 30)
check('and it is still white', min(c) > 240)
pm.mouse_down(tw.x + 400, tw.y + 300)
check('painting the same color again turns it white again', fs.TRASH.paint is None)
fs.TRASH.paint = 'fire'
frame()
ghost = Q.folders[0]
tw.app.open(ghost)
step(0.2)
check('opening it restores it to the desktop and goes in: a red folder', ghost.parent is fs.DESKTOP_FOLDER
      and tw.app.node is ghost and pb.paint_of(tw) == 'fire')
mobs = [m for m in pm.monsters if isinstance(m, trash.FlyIcon) and m.folder is ghost]
check('torn ribbon icons fly around in it', len(mobs) == len(trash.STAGES[0][2]) and all(m.win is tw for m in mobs))
blue = next(m for m in mobs if m.element == 'ice')
hp = blue.hp; blue.hit(10, 'drawing:fire', 0)
check('a blue icon ignores a red weapon on a red background', blue.hp == hp and blue.immune_t > 0)
red = next(m for m in mobs if m.element == 'fire')
hp = red.hp; red.hit(10, 'drawing:ice', 0)
check('a red icon ignores a blue weapon even on red', red.hp == hp)
red.hit(10, 'poke', 0)
check('and plain pokes', red.hp == hp)
red.hit(10, 'drawing:fire', 0)
check('red weapon + red background hits the red icon', red.hp == hp - 10)
# 색 배경 원거리 공격: 그림 무기를 휘두르면 배경색 탄이 함께
P.take_weapon(fs.DOCUMENTS.children[1].children[0].picture)
check('the bucket goes to the pocket when a drawing is picked', P.has('drawing') and P.pocket is B)
P.enter(tw, (tw.app.content[0] + 80, tw.app.content[1] + 20))
shots = {}
own = P.weapon.element
ghost.paint = 'shock' if own != 'shock' else 'ice'
P.swing_cd = 0; pm.thrown.clear(); pm.poke(P.x + 400, P.y + 80)
check('a weapon on a different color background stays melee only', not any(isinstance(t, pb.PaintShot) for t in pm.thrown))
for e in ('fire', 'ice', 'leaf', 'shock', 'heavy'):
    ghost.paint = e
    P.weapon.element = e                          # 무기 속성과 배경색이 같을 때만
    P.swing_cd = 0
    pm.thrown.clear()
    pm.poke(P.x + 400, P.y + 80)
    shots[e] = [t for t in pm.thrown if isinstance(t, pb.PaintShot)]
P.weapon.element = own
check('weapon color = background color fires that ranged shot', all(shots[e] and shots[e][0].element == e for e in shots)
      and len(shots['ice']) == 3)
ghost.paint = None
P.swing_cd = 0; pm.thrown.clear(); pm.poke(P.x + 400, P.y + 80)
check('white background: melee only', not any(isinstance(t, pb.PaintShot) for t in pm.thrown))
ghost.paint = 'fire'
P.weapon.element = 'fire'
x, y = red.center()
P.swing_cd = 0; pm.thrown.clear()
P.x, P.y = tw.app.content[0] + 10, y - 32
pm.poke(x, y)
hp = red.hp
step(0.3)
check('the fire laser hits from afar', red.hp < hp)
check('R swaps back to the bucket', P.swap_pocket() and P.has('bucket') and P.pocket.kind == 'drawing')
P.swap_pocket()
# 무기 칸 규칙: 한 칸은 늘 페인트통
pics = [n.picture for n in fs.DOCUMENTS.children[1].children[:2]]
P.swap_pocket()                               # 페인트통을 든 채로
P.take_weapon(pics[1])
check('picking a drawing while holding the bucket: drawing in hand, bucket in pocket, old drawing gone',
      P.weapon is pics[1] and P.pocket is B and P.other is pics[1])
P.swap_pocket(); P.swap_pocket()
P.take_weapon(pics[0])
check('never two drawings at once (any order, any R presses)', P.bucket is B and P.other is pics[0]
      and sum(1 for w in (P.weapon, P.pocket) if w is not None and w.kind == 'drawing') == 1)
P.swap_pocket()
check('E drops the other weapon, never the bucket', P.drop_weapon() and P.weapon is B and P.pocket is None
      and not P.drop_weapon() and P.has('bucket'))
P.take_weapon(pics[0])
pm.player.dead = True
pm.respawn(); P = pm.player
check('the bucket survives a blue screen', P.bucket is B and P.other is None)
pm.key_down(pm.SDLK_LSHIFT) if P.mode == 'off' else None
P.enter(tw, (tw.app.content[0] + 80, tw.app.content[1] + 20))
P.take_weapon(pics[0]); P.swap_pocket(); P.swap_pocket()
# 잡몹 다 잡기 → 메모 → 힌트 색으로 칠해야 다음 흰 폴더
for m in mobs:
    ghost.paint = m.element
    m.hit(999, 'drawing:' + m.element, 0)
step(0.2)
check('all icons down: a memo tells the hint color', 0 in Q.cleared and any(n.name == '메모.txt' for n in ghost.children))
nxt = Q.folders[1]
ghost.paint = 'fire'
frame()
check('the next white folder stays hidden in the wrong color', nxt not in [n for n, r in tw.app.items])
ghost.paint = trash.STAGES[0][3]
frame()
check('and appears in the hint color', nxt in [n for n, r in tw.app.items])
# 2 · 3단계는 건너뛴다
for st in (1, 2):
    tw.app.open(Q.folders[st]); step(0.2)
    for m in [m for m in pm.monsters if isinstance(m, trash.FlyIcon) and m.folder is Q.folders[st]]:
        m.dead = True
    step(0.1)
    Q.folders[st].paint = trash.STAGES[st][3]
check('three stages: red, blue, green', [trash.STAGES[i][1] for i in range(3)] == ['fire', 'ice', 'leaf'] and Q.cleared == {0, 1, 2})
tw.app.open(Q.room)
step(0.3)
boss = Q.boss
check('the last white folder holds the runaway palette', isinstance(boss, trash.Palette) and boss.win is tw)
P.invincible = 9999
seen = set()
boss.recolor_t = 0.5
for _ in range(60 * 12):
    pm.hitstop = 0
    pm.update(); seen.add(pb.paint_of(tw))
check('it keeps repainting the window by itself', len(seen) >= 3)
e = pb.paint_of(tw)
other = next(k for k in boss.wells if k != e)
hp = boss.wells[other]
boss.hit(20, 'drawing:' + other, 0)
check('a weapon of another color does nothing', boss.wells[other] == hp and boss.wells[e] == boss.WELL_HP)
boss.hit(20, 'drawing:' + e, 0)
check('weapon color = background color breaks that color well only', boss.wells[e] < boss.WELL_HP and boss.wells[other] == hp)
boss.wells[e] = 0; boss.hp = sum(boss.wells.values())
hp = boss.hp; boss.hit(20, 'drawing:' + e, 0)
check('a broken color does nothing (repaint it yourself)', boss.hp == hp and boss.immune_t > 0)
frame()
for k in list(boss.wells):
    tw.app.node.paint = k
    boss.recolor_t = 99
    boss.hit(999, 'drawing:' + k, 0)
step(0.3)
usb = next(n for n in fs.ROOT.children if n.custom_icon == 'usb')
check('palette down: USB drive (E:) can be opened', boss.dead and not usb.locked and usb.children)
check('section 4 clear, section 5 starts', S.state == 'zip' and any(w.app.title == '구간 4 클리어' for w in pm.wm.windows))
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

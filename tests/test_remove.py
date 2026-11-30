# 구간 6: 폭주 CMD 점프맵 → 차단기 [끄기] 밟기 → CMD 버그 줄(중단점) → 안전하게 제거 → 종료 화면 엔딩
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import gfx, fs, apps, textbox, game_framework as gf, play_mode as pm, remove, power_mode as pw, boot_mode
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False
gf.frame_time = 1 / 60
gf.running = True
gf.stack = [pm]; pm.init()
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def step(sec, draw=True):
    for i in range(max(1, int(sec * 60))):
        pm.hitstop = 0
        gf.stack[-1].update()
        if draw and i % 6 == 0:
            frame()


def frame():
    clear_canvas(); gf.stack[-1].render()


def click(x, y):
    pm.mouse_move(x, y); pm.mouse_down(x, y); pm.mouse_up(x, y)


def usb_zone():
    return next((x + w / 2, 20) for n, x, w in pm.taskbar.zones(pm.wm) if n == 'usb')


P, S = pm.player, pm.section
S.skip_to(pm, 'remove')
Q = S.remove_quest
check('section 6 waits for the USB icon', S.state == 'remove' and Q.phase == 'idle' and not remove.locked())
click(*usb_zone())
check('safely removing starts the CMD rampage', Q.phase == 'chaos' and pm.wm.find('cmd_rogue') is not None
      and remove.locked())
cmd = Q.cmd
step(0.5)
# 마우스 잠금
note = pm.wm.open(apps.Notepad(None)); note.x, note.y = 300, 300
name, bl, bb, bw, bh = note.caption_buttons()[0]
click(bl + 5, bb + 5)
check('mouse cannot press the close button', note in pm.wm.windows)
w0 = note.w
pm.mouse_down(note.x + note.w + 2, note.y - 2); pm.mouse_move(note.x + note.w + 80, note.y - 40); pm.mouse_up(0, 0)
check('or resize windows', note.w == w0)
x0 = note.x
tx, ty = note.x + 150, note.y + note.h - 15
pm.mouse_down(tx, ty); pm.mouse_move(tx + 100, ty); pm.mouse_up(tx + 100, ty)
check('but windows can still be dragged', note.x == x0 + 100)
click(*next((x + 5, 20) for n, x, w in pm.taskbar.zones(pm.wm) if n == 'start'))
check('taskbar and start menu are locked too', not pm.start.open)
pm.wm.close(note)
# 명령이 천천히 하나씩
step(remove.GAP * 0.9)
check('commands come slowly, one at a time', len(Q.shown) == 1 and Q.color)
step(remove.GAP * 5)
check('all five commands ran', [k for k, t in Q.shown] == [k for k, t in remove.COMMANDS])
check('color flips the screen, start makes a staircase of warnings', Q.color and len(Q.popups) == 4
      and all(w in pm.wm.windows for w in Q.popups))
check('shutdown counts down, move hides icons', Q.countdown is not None and Q.countdown < remove.SHUTDOWN and Q.hidden)
br = Q.breaker
check('the internet breaker opens up high', br in pm.wm.windows and br.y + br.h > H * 0.8)
frame()
# 계단이 이어져 있다: 한 칸 위 경고창까지 점프로 닿는다 (2단 점프 약 280px)
tops = sorted(w.y + w.h for w in Q.popups)
check('the warning boxes form a reachable staircase', all(b - a <= 260 for a, b in zip(tops, tops[1:])))
# 차단기 [끄기]를 밟는다
pm.key_down(pm.SDLK_LSHIFT)
P.enter(br, (br.x + br.w - 100, br.y + br.h - 120)); P.invincible = 9999
frame()
l, b, w, h = br.app.buttons['off']
P.x, P.y, P.vy = l + 20, b + h + 2, -10
step(0.3)
check('stepping on [끄기] cuts the internet', not apps.Browser.online and Q.phase == 'fix')
bugs = [m for m in pm.monsters if isinstance(m, remove.BugLine)]
check('every executed command line turns into a bug', len(bugs) == 4 and Q.left() == 4)
step(0.2)
check('bugs crawl on their own lines inside CMD', all(m.win is cmd and abs(m.center()[1] - cmd.app.line_y(m.line)) < 2
                                                      for m in bugs))
hp = bugs[0].hp; bugs[0].hit(30, 'drawing:fire', 0)
check('only breakpoints fix them', bugs[0].hp == hp)
color_bug = next(m for m in bugs if m.key == 'color')
color_bug.hit(99, 'breakpoint', 0)
check('fixing a line undoes what it did', not Q.color and remove.locked())
for m in bugs:
    m.hit(99, 'breakpoint', 0)
step(0.2)
check('all fixed: the mouse is free again and everything is back', Q.phase == 'ready' and not remove.locked()
      and Q.countdown is None and not Q.hidden and not Q.wobble)
# 안전하게 제거
P.force_out(); P.mode = 'off'
click(*usb_zone())
check('not zipped: refused', Q.phase == 'ready' and gf.stack[-1] is pm)
P.zipped = True
click(*usb_zone())
check('zipped: the ending starts (shutdown screen)', gf.stack[-1] is pw and pw.kind == 'ending')
step(2.0)
check('then "an app is blocking shutdown" with the credits', pw.ending == 'blocked')
frame()
name, l, b, w, h = pw.ending_buttons()[1]
pw.ending_click(l + 5, b + 5)
check('cancel goes back to the desktop', gf.stack[-1] is pm)
click(*usb_zone())
step(2.0)
name, l, b, w, h = pw.ending_buttons()[0]
pw.ending_click(l + 5, b + 5)
step(2.0)
check('[그래도 종료] ends the game and boots it again (login screen)', not gf.running and gf.relaunch)
gf.running, gf.relaunch = True, False

# ---------------------------------------------------------------- 카운트다운이 끝나면 처음부터
gf.stack = [pm]
S.skip_to(pm, 'remove')
Q = S.remove_quest
Q.start(pm)
Q.countdown = 0.05
Q.shown.append(('shutdown', 'x'))
step(0.1)
check('time up: reboot screen', gf.stack[-1] is boot_mode)
step(3.0)
check('then section 6 starts over', gf.stack[-1] is pm and Q.phase == 'chaos' and Q.shown == [] and Q.countdown is None)
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

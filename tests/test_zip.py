# 구간 5: USB 설계도를 카카오톡으로 PC 주인에게 → compress.py → VS Code 버그 줄 (디버그 건) → 압축(Z)
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import gfx, fs, shell, textbox, game_framework, play_mode as pm, messenger as ms, player as pl
from debuggun import DebugGun, Shot
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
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


P, S = pm.player, pm.section
S.skip_to(pm, 'zip')
Q = S.zip_quest
check('section 5 starts after the palette', S.state == 'zip' and ms.quest is Q)
usb = ms.usb_drive()
plan = next(n for n in usb.children if n.name == ms.SEND_NAME)
check('the unlocked USB holds the blueprint to send', not usb.locked and plan)
pm.open_app('kakao'); kw = pm.wm.active
kw.x, kw.y = 1400, 200
step(5.0)
check('the PC owner starts talking', [t for w, t in Q.messages if w == 'owner'][-1] == ms.HELLO[-1][1])
check('kakao shows the chat, not the login screen', kw.app.steps)
# 엉뚱한 파일을 보내면 다른 답
note = next(n for n in fs.DESKTOP_FOLDER.children if n.name == '탈출 계획.txt')
l, b, w, h = kw.client_rect()
check('dragging a file over the chat says it will be sent', shell.drop_label(note, l + w / 2, b + h / 2).endswith('보내기'))
shell.drop(note, l + w / 2, b + h / 2)
step(1.5)
check('a wrong file gets a puzzled answer and no code', ('me', note.name) in Q.messages and Q.received is None
      and note.parent is fs.DESKTOP_FOLDER)
shell.drop(plan, l + w / 2, b + h / 2)
step(12.0)
code = Q.received
check('sending the blueprint brings compress.py to the desktop', code is not None and code.parent is fs.DESKTOP_FOLDER
      and code.pos is not None and plan.parent is usb)
check('the owner tells you to debug it', 'VS Code' in Q.messages[-1][1])
# VS Code에 끌어다 놓기
pm.open_app('vscode'); vw = pm.wm.active
vw.x, vw.y, vw.w, vw.h = 300, 120, 1100, 700
vl, vb, vww, vwh = vw.client_rect()
check('dragging it over VS Code offers to open it', shell.drop_label(code, vl + 600, vb + 300) == '→ VS Code에서 열기')
shell.drop(code, vl + 600, vb + 300)
frame()
check('it opens as a compress.py tab', Q.opened and vw.app.tab == ms.CODE_FILE and vw.app.content[2] > 0)
rx, ry, rw, rh = vw.app.run_rect
pm.mouse_down(rx + 5, ry + 5); pm.mouse_up(rx + 5, ry + 5)
step(0.2)
bugs = [m for m in pm.monsters if isinstance(m, ms.CodeBug)]
check('running it fails and bugs crawl out of the broken lines', bugs and len(bugs) == len(ms.ERRORS)
      and 'Error' in Q.output[2] and all(b.win is vw for b in bugs))
check('each bug sits on its own broken line', all(abs(b.center()[1] - vw.app.line_y(b.line)) < 2 for b in bugs))
hp = bugs[0].hp
bugs[0].hit(50, 'drawing:fire', 0); bugs[0].hit(50, 'poke', 0)
check('only breakpoints catch code bugs', bugs[0].hp == hp and bugs[0].immune_t > 0)
# 디버그 건으로 잡기
pm.key_down(pm.SDLK_LSHIFT)
P.enter(vw, (vl + 300, vb + 160)); P.invincible = 9999
P.take_weapon(DebugGun(vw.app))
for bug in bugs:
    for _ in range(200):
        if bug.dead:
            break
        bx, by = bug.center()
        P.shot_cd = 0
        pm.poke(bx, by)
        step(0.05, False)
check('debug gun shots kill every bug', all(b.dead for b in bugs))
check('their lines turn green (fixed)', Q.fixed == set(ms.ERRORS))
frame()
check('cannot zip yet', not P.toggle_zip())
P.switch_cd = 0; pm.switch_mode()            # Shift OFF: 마우스로 ▶ 누르기
pm.mouse_down(rx + 5, ry + 5); pm.mouse_up(rx + 5, ry + 5)
step(0.2)
check('running the fixed code unlocks compression', pl.Pointer.can_zip and '해금' in Q.output[-1])
check('section 5 clear', S.state == 'remove' and any(w.app.title == '구간 5 클리어' for w in pm.wm.windows))
# 압축(Z)
pm.key_down(pm.SDLK_z)
check('Z zips the pointer', P.zipped)
frame()
P.switch_cd = 0; pm.switch_mode()            # 다시 공격 모드
shots = len(pm.thrown)
P.shot_cd = 0
pm.mouse_down(vl + 500, vb + 300)
check('zipped pointer cannot attack', len(pm.thrown) == shots)
P.dead = True
pm.respawn(); P = pm.player
check('it stays zipped after a blue screen', P.zipped)
pm.key_down(pm.SDLK_z)
check('Z again unzips', not P.zipped)
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

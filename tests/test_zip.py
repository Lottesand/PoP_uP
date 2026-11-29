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

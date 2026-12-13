# 카카오톡 대화창 스크롤: 말이 넘쳐도 최신 말이 입력란 위에 보이고, 휠로 지난 말을 보며, 말풍선이 창 밖으로 나가지 않는다
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import gfx, textbox, game_framework, play_mode as pm, messenger as ms
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def frame():
    clear_canvas(); pm.render()


pm.section.skip_to(pm, 'zip')
Q = ms.quest
pm.open_app('kakao'); kw = pm.wm.active
app = kw.app
l, b, w, h = kw.client_rect()
a_top, a_bot = b + h - 60, b + 56


def tops():
    frame()
    return [y for x0, x1, y in app.steps]


def inside(ys):
    return all(a_bot < y <= a_top for y in ys)


Q.messages[:] = [('owner', '안녕?'), ('me', '누구세요')]
ys = tops()
check('a short chat starts from the top', ys and ys[0] > a_top - 30 and app.chat_max == 0)
for k in range(10):
    Q.messages.append(('me', '테스트 파일 %d.txt' % k))
    Q.messages.append(('owner', '이건 아니야. 다른 걸 보내 봐. 조금 긴 문장이라 줄이 바뀌는지도 보자'))
Q.messages.append(('owner', '마지막 말'))
ys = tops()
check('a long chat can scroll', app.chat_max > 0 and app.chat_scroll == 0)
check('every bubble you can stand on is inside the chat area', inside(ys))
check('the newest message sits just above the input box', ys and a_bot + 32 <= ys[-1] <= a_bot + 80)
last = ys[-1]
pm.mouse = (l + w / 2, b + h / 2)
pm.wheel(2)
ys = tops()
check('the wheel goes up through the window manager', app.chat_scroll == 120 and inside(ys))
check('scrolling up pushes the newest message down out of view', not ys or ys[-1] != last)
app.wheel(999)
ys = tops()
check('at the very top the first message shows', app.chat_scroll == app.chat_max and ys and ys[0] > a_top - 30)
app.wheel(-999)
ys = tops()
check('scrolling back down returns to the newest', app.chat_scroll == 0 and ys[-1] == last)
Q.messages.append(('owner', '새 말'))
ys = tops()
check('a new message stays in view at the bottom', a_bot + 32 <= ys[-1] <= a_bot + 80 and inside(ys))

close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

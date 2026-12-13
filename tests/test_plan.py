# 바탕 화면 탈출 계획.txt: 구간 순서대로 7단계 + 힌트, 메모장에서 가로로 안 잘리고 처음부터 다 보인다
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
import gfx, fs, shell, textbox, apps, game_framework, play_mode as pm
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


plan = next(n for n in fs.DESKTOP_FOLDER.children if n.name == '탈출 계획.txt')
lines = list(plan.lines)
steps = [s for s in lines if s[:1].isdigit()]
check('the plan has 7 numbered steps in order', [s.split('.')[0] for s in steps] == [str(i) for i in range(1, 8)])
text = '\n'.join(lines)
for word in ('인터넷 차단기', '구글 검색창', 'Temp', '스크롤바', '그림판', '카카오톡', 'VS Code', '안전하게 제거', '압축(Z)'):
    check('it hints at ' + word, word in text)
check('each step has at least one hint under it',
      all(lines[lines.index(s) + 1].startswith('   - ') for s in steps))
shell.open_text(plan)
win = pm.wm.active
clear_canvas(); pm.render()
l, b, w, h = win.client_rect()
left, top = win.app.text_origin()
check('no line runs past the notepad scrollbar', max(gfx.text_width(s, apps.Notepad.FONT_SIZE) for s in lines) < w - 17 - 12)
check('the whole plan is visible without scrolling', int((h - 46) // apps.Notepad.LINE_H) >= len(lines) and win.app.first == 0)
check('the taller window still fits on screen', win.y >= TASKBAR_H and win.y + win.h <= H)

close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

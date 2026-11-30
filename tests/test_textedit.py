# 메모장 글자: 끌어서 고르기 · Shift+화살표 · Ctrl+A/C/X/V · 편집 메뉴 · 오른쪽 클릭
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
from sdl2 import *
import gfx, fs, shell, textbox, clipboard, apps, game_framework as gf, play_mode as pm
from config import *

clipboard.use_system = False            # 진짜 윈도우 클립보드는 건드리지 않는다
open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
gf.frame_time = 1 / 60
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def frame():
    clear_canvas(); pm.render()


def key(sym, mod=0):
    e = textbox.Event(SDL_KEYDOWN)
    e.key, e.mod, e.repeat = sym, mod, 0
    if not pm.ctrl_shortcut(e):
        pm.typing_key(e)


plan = next(n for n in fs.DESKTOP_FOLDER.children if n.name == '탈출 계획.txt')
shell.open_text(plan); win = pm.wm.active
win.x, win.y = 300, 300
frame()
app = win.app
box = app.box
left, top = app.text_origin()
lh, size = app.LINE_H, app.FONT_SIZE
line0 = box.lines[0]                    # '1. 바탕화면에서 나가는 길 찾기'
# 끌어서 고르기: 첫 줄 처음부터 '1. 바탕화면'까지
x_end = left + gfx.text_width(line0[:7], size)
pm.mouse_down(left + 1, top - lh / 2); pm.mouse_move(x_end, top - lh / 2); pm.mouse_up(x_end, top - lh / 2)
check('dragging over text selects it', box.selected_text() == line0[:7])
frame()
key(SDLK_c, KMOD_LCTRL)
check('Ctrl+C copies the selection', clipboard.get_text() == line0[:7])
key(SDLK_END)
check('moving without Shift drops the selection', box.selection() is None)
key(SDLK_v, KMOD_LCTRL)
check('Ctrl+V pastes at the cursor', box.lines[0] == line0 + line0[:7] and box.dirty)
# 여러 줄 고르기
pm.mouse_down(left + 1, top - lh / 2)
pm.mouse_move(left + gfx.text_width(box.lines[2][:3], size), top - lh * 2.5)
pm.mouse_up(0, 0)
check('dragging down selects across lines', box.selected_text().count('\n') == 2)
key(SDLK_x, KMOD_LCTRL)
check('Ctrl+X cuts it out', clipboard.get_text().count('\n') == 2 and len(box.lines) == len(plan.lines) - 2)
key(SDLK_HOME)
key(SDLK_RIGHT, KMOD_LSHIFT); key(SDLK_RIGHT, KMOD_LSHIFT); key(SDLK_RIGHT, KMOD_LSHIFT)
check('Shift + arrows select', len(box.selected_text()) == 3)
box.insert('X')
check('typing replaces the selection', box.selection() is None and box.lines[box.row][box.col - 1] == 'X')
key(SDLK_a, KMOD_LCTRL)
check('Ctrl+A selects everything', box.selected_text() == box.text)
key(SDLK_BACKSPACE)
check('Backspace deletes the selection', box.text == '')
# 편집 메뉴 · 오른쪽 클릭
box.insert('안녕 포인터')
name, r = next((n, r) for n, r in app.menus if n.startswith('편집'))
pm.mouse_down(r[0] + 3, r[1] + 3); pm.mouse_up(r[0] + 3, r[1] + 3)
labels = [i.label.split()[0] for i in shell.menu.items if i] if shell.menu else []
check('the 편집 menu lists cut · copy · paste · delete · select all',
      labels == ['잘라내기(T)', '복사(C)', '붙여넣기(P)', '삭제(L)', '모두'])
check('cut and copy are greyed out with nothing selected', not shell.menu.items[0].enabled and shell.menu.items[2].enabled)
shell.close_menu()
box.select_all()
items = app.context(left + 5, top - 5)
next(i for i in items if i and i.label.startswith('복사')).action()
check('right-click 복사 works', clipboard.get_text() == '안녕 포인터')
# 주소창 같은 한 줄 입력란도 된다
clipboard.text = '줄1\n줄2'
line = textbox.TextBox(None, [''])
line.paste()
check('pasting into a one-line box joins the lines', line.text == '줄1 줄2')
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

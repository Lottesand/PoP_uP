# 파일 복사 · 잘라내기 · 붙여넣기 (바탕 화면 · 탐색기), 그림판 새로 만들기 · 열기 · 저장 · 다른 이름으로 저장 · 그림 끌어다 놓기
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
from sdl2 import SDL_KEYDOWN, SDLK_c, SDLK_x, SDLK_v, SDLK_s, SDLK_n, SDLK_o, KMOD_LCTRL
import gfx, fs, shell, textbox, clipboard, game_framework as gf, play_mode as pm, paint
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
gf.frame_time = 1 / 60
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def frame():
    clear_canvas(); pm.render()


def ctrl(key):
    e = textbox.Event(SDL_KEYDOWN)
    e.key, e.mod, e.repeat = key, KMOD_LCTRL, 0
    return pm.ctrl_shortcut(e)


def named(folder, name):
    return [n for n in folder.children if n.name == name]


desk = fs.DESKTOP_FOLDER
plan = named(desk, '탈출 계획.txt')[0]
# ---------------------------------------------------------------- 바탕 화면: Ctrl+C / Ctrl+V
pm.desktop.selected, pm.desktop.focused = plan, True
check('Ctrl+C on the desktop copies the selected icon', ctrl(SDLK_c) and clipboard.items == [plan])
check('Ctrl+V pastes a copy next to it', ctrl(SDLK_v) and named(desk, '탈출 계획 - 복사본.txt'))
copy1 = named(desk, '탈출 계획 - 복사본.txt')[0]
check('the copy is a separate file with the same text', copy1 is not plan and copy1.lines == plan.lines
      and copy1.pos is not None and copy1.pos != plan.pos)
ctrl(SDLK_v)
check('pasting again numbers it', named(desk, '탈출 계획 - 복사본 (2).txt'))
# ---------------------------------------------------------------- 탐색기: 다른 폴더로 붙여넣기 · 잘라내기
shell.open_folder(fs.DOWNLOADS); dw = pm.wm.active
frame()
ctrl(SDLK_v)
check('Ctrl+V in a folder window pastes there with the original name', named(fs.DOWNLOADS, '탈출 계획.txt'))
pic = named(desk, '공룡.png')[0]
items = pm.desktop.context(*[v + 10 for v in __import__('desktop').cell_rect(*pic.pos)[:2]])
cut = next(i for i in items if i and i.label.startswith('잘라내기'))
cut.action()
check('context menu cut', clipboard.mode == 'cut' and clipboard.items == [pic])
dw.app.paste()
check('pasting a cut file moves it', pic.parent is fs.DOWNLOADS and not named(desk, '공룡.png') and not clipboard.items)
check('the moved picture is still a weapon picture', pic.picture is not None)
# 폴더째 복사
backup = fs.DOCUMENTS.children[1]
clipboard.copy([backup])
clipboard.paste(fs.DOWNLOADS)
dup = named(fs.DOWNLOADS, backup.name)[0]
check('copying a folder copies what is inside', len(dup.children) == len(backup.children)
      and dup.children[0] is not backup.children[0] and dup.children[0].picture is backup.children[0].picture)
clipboard.copy([fs.DOCUMENTS])
check('a folder cannot be pasted into itself', clipboard.paste(fs.DOCUMENTS.children[0]) == [])
check('cannot paste into a locked place', not clipboard.can_paste(fs.APPDATA) and not clipboard.can_paste(fs.ROOT))
pm.wm.close(dw)

# ---------------------------------------------------------------- 그림판
pm.open_app('paint'); pw = pm.wm.active
pw.x, pw.y = 200, 150
frame()
app = pw.app
l, b, w, h = pw.client_rect()
check('dragging a picture over Paint offers to edit it', shell.drop_label(pic, l + 200, b + 200) == '→ 그림판에서 편집')
shell.drop(pic, l + 200, b + 200)
check('dropping it opens the picture on the canvas', app.file is pic and sum(app.ink) > 20 and pic.parent is fs.DOWNLOADS)
check('the title shows the file', app.title.startswith('공룡.png'))
before = pic.picture
app.set_cell(0, 0, (237, 28, 36)); app.changed()
check('Ctrl+S saves over the same file', ctrl(SDLK_s) and pic.picture is not before and pic.parent is fs.DOWNLOADS)
for win in list(pm.wm.windows):
    if win is not pw:
        pm.wm.close(win)
pm.wm.focus(pw)
fl, fb, fw, fh = app.file_tab
pm.mouse_down(fl + 5, fb + 5); pm.mouse_up(fl + 5, fb + 5)
labels = [i.label.split()[0] for i in pm.shell.menu.items if i] if pm.shell.menu else []
check('the 파일 tab opens 새로 만들기 · 열기 · 저장 · 다른 이름으로 저장', labels[:4] == ['새로', '열기(O)', '저장(S)', '다른'])
pm.shell.close_menu()
app.save_as()
dlg = pm.wm.active
check('save as asks for a name (typing goes to the box)', dlg.app.title == '다른 이름으로 저장' and textbox.focus is dlg.app.box)
dlg.app.box.set_text('내 공룡')
node = dlg.app.save()
check('save as makes a new file next to the old one', node is not None and node.name == '내 공룡.png'
      and node.parent is fs.DOWNLOADS and app.file is node and pic.parent is fs.DOWNLOADS)
ctrl(SDLK_n)
check('Ctrl+N: a fresh blank canvas', app.file is None and not any(app.ink))
ctrl(SDLK_o)
od = pm.wm.active
frame()
check('Ctrl+O lists picture files to open', od.app.title == '열기' and any(n is node for r, n in od.app.rows))
r = next(r for r, n in od.app.rows if n is node)
od.app.mouse_down(r[0] + 5, r[1] + 5, 0)
check('clicking one opens it', app.file is node and any(app.ink) and od not in pm.wm.windows)
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

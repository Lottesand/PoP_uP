# 그림판: 마우스로 그리고 지우고 채운다. 그린 선은 Shift ON으로 이 창에 들어오면 밟을 수 있는 발판이 된다.
# 캔버스는 4px 칸으로 된 도트판이라 게임 도트와 굵기가 같다.
import ctypes
from collections import deque

import pico2d.pico2d as p2
from pico2d import Image
from sdl2 import SDL_CreateTexture, SDL_UpdateTexture, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STREAMING

import gfx
import uiblocks
import apps
from apps import App
from config import *

CW, CH = 200, 120                  # 캔버스 칸 수
CELL = 4                           # 한 칸 = 화면 4px
RIBBON_TABS_H, RIBBON_H, STATUS_H = 24, 92, 24
TOOLS = [('pencil', '연필', 1), ('brush', '브러시', 3), ('eraser', '지우개', 5), ('fill', '채우기', 0)]
COLORS = [(0, 0, 0), (127, 127, 127), (136, 0, 21), (237, 28, 36), (255, 127, 39), (255, 242, 0),
          (34, 177, 76), (0, 162, 232), (63, 72, 204), (163, 73, 164), (255, 255, 255), (195, 195, 195)]
PAPER = (255, 255, 255)


class Paint(App):
    group = 'paint'
    key, icon = 'paint', 'paint'
    size = (CW * CELL + 60, CH * CELL + 220)
    min_size = (520, 400)
    bucket_ready = False                # 휴지통에서 그림판 도구를 복원하면 페인트통 아이콘이 생긴다
    bucket_taken = False
    bucket_rect = (0, 0, 0, 0)

    def touches_bucket(self, mx, my):
        l, b, w, h = self.bucket_rect
        return self.bucket_ready and not self.bucket_taken and l - 6 <= mx < l + w + 6 and b - 6 <= my < b + h + 6

    def __init__(self):
        self.pixels = bytearray(b'\xff' * (CW * CH * 4))      # RGBA, 처음엔 흰 종이
        self.ink = bytearray(CW * CH)                         # 칠해진 칸 (발판 계산용)
        self.color, self.tool = (0, 0, 0), 'pencil'
        self.texture = None
        self.dirty = True
        self.drawing = False
        self.last = None
        self.canvas = (0, 0, 0, 0)
        self.ui = []                                          # (사각형, 할 일)
        self.cursor_cell = None
        self.plat_cache = None
        self.file = None                                      # 저장한 그림 파일 (fs 노드)

    @property
    def title(self):
        return (self.file.name if self.file else '제목 없음') + ' - 그림판'

    # ---------------------------------------------------------------- 저장
    def save(self):
        """Ctrl+S / [저장]: 하얀 칸은 투명으로, 칠한 부분만 잘라 바탕 화면에 .png로 저장하고 사진 앱으로 연다"""
        import fs
        import shell
        from drawing import Drawing
        picture = Drawing.from_canvas(self.pixels, CW, CH)
        if picture is None:
            shell.error('그림판', '저장할 그림이 없습니다.', '', '캔버스에 무언가를 그린 다음 저장하세요.')
            return None
        if self.file is None or self.file.parent is None:
            desk = fs.DESKTOP_FOLDER
            self.file = desk.add(fs.Node(desk.unique_name('그림', '.png'), fs.FILE, icon='image_file'))
        self.file.picture = picture
        shell.open_node(self.file)
        return self.file

    def shortcut(self, key):
        """Ctrl+N 새로 만들기 · Ctrl+O 열기 · Ctrl+S 저장 · Ctrl+Shift+S 다른 이름으로 저장"""
        from sdl2 import SDLK_s, SDLK_n, SDLK_o, SDL_GetModState, KMOD_SHIFT
        if key == SDLK_s:
            self.save_as() if SDL_GetModState() & KMOD_SHIFT else self.save()
        elif key == SDLK_n:
            self.new()
        elif key == SDLK_o:
            self.open_dialog()
        else:
            return False
        return True

    # ---------------------------------------------------------------- 파일 메뉴
    def file_menu(self, x, y):
        import shell
        from context_menu import Item, SEP
        shell.show_menu([Item('새로 만들기(N)   Ctrl+N', self.new), Item('열기(O)   Ctrl+O', self.open_dialog), SEP,
                         Item('저장(S)   Ctrl+S', self.save), Item('다른 이름으로 저장(A)   Ctrl+Shift+S', self.save_as)],
                        x, y)

    def new(self):
        self.clear()
        self.file = None

    def open_dialog(self):
        import shell
        shell.wm.open(OpenDialog(self))

    def save_as(self):
        import shell
        shell.wm.open(SaveAsDialog(self))

    def save_named(self, name, folder=None):
        """다른 이름으로 저장: 새 파일로 저장한다 (같은 이름이 있으면 번호를 붙인다)"""
        import fs
        import shell
        from drawing import Drawing
        picture = Drawing.from_canvas(self.pixels, CW, CH)
        if picture is None:
            shell.error('그림판', '저장할 그림이 없습니다.', '', '캔버스에 무언가를 그린 다음 저장하세요.')
            return None
        if folder is None:
            here = self.file.parent if self.file is not None else None
            folder = here if here is not None and fs.can_modify(here) else fs.DESKTOP_FOLDER
        name = name.strip() or '그림'
        base = name[:-4] if name.lower().endswith('.png') else name
        self.file = folder.add(fs.Node(folder.unique_name(base, '.png'), fs.FILE, icon='image_file'))
        self.file.picture = picture
        return self.file

    def load(self, node):
        """그림 파일을 캔버스에 펼친다 (크면 줄여서 가운데에). 저장하면 그 파일이 고쳐진다"""
        pic = getattr(node, 'picture', None)
        if pic is None:
            return False
        self.clear()
        k = min(1.0, CW / pic.w, CH / pic.h)
        w, h = max(1, int(pic.w * k)), max(1, int(pic.h * k))
        ox, oy = (CW - w) // 2, (CH - h) // 2
        for y in range(h):
            row = pic.cells[min(pic.h - 1, int(y / k))]
            for x in range(w):
                c = row[min(pic.w - 1, int(x / k))]
                if c is not None:
                    self.set_cell(ox + x, oy + y, tuple(c))
        self.file = node
        self.changed()
        return True

    def accept_file(self, node):
        """그림 파일을 그림판 창에 끌어다 놓으면 연다"""
        return self.load(node)

    # ---------------------------------------------------------------- 칠하기
    def set_cell(self, cx, cy, c):
        if 0 <= cx < CW and 0 <= cy < CH:
            i = (cy * CW + cx) * 4
            self.pixels[i:i + 3] = bytes(c)
            self.ink[cy * CW + cx] = 0 if c == PAPER else 1

    def stamp(self, cx, cy):
        size = dict((t, s) for t, _, s in TOOLS)[self.tool]
        c = PAPER if self.tool == 'eraser' else self.color
        r = size // 2
        for dy in range(-r, size - r):
            for dx in range(-r, size - r):
                self.set_cell(cx + dx, cy + dy, c)
        self.changed()

    def stroke(self, a, b):
        (x0, y0), (x1, y1) = a, b
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.stamp(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n))

    def flood(self, cx, cy):
        """페인트통: 같은 색으로 이어진 칸을 모두 바꾼다"""
        def at(x, y):
            i = (y * CW + x) * 4
            return tuple(self.pixels[i:i + 3])
        old = at(cx, cy)
        if old == self.color:
            return
        todo = deque([(cx, cy)])
        seen = {(cx, cy)}
        while todo:
            x, y = todo.popleft()
            self.set_cell(x, y, self.color)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < CW and 0 <= ny < CH and (nx, ny) not in seen and at(nx, ny) == old:
                    seen.add((nx, ny))
                    todo.append((nx, ny))
        self.changed()

    def changed(self):
        self.dirty = True
        self.plat_cache = None

    def clear(self):
        self.pixels[:] = b'\xff' * (CW * CH * 4)
        self.ink[:] = bytes(CW * CH)
        self.changed()

    # ---------------------------------------------------------------- 마우스
    def cell_at(self, mx, my):
        l, b, w, h = self.canvas
        if not (l <= mx < l + w and b <= my < b + h):
            return None
        return int((mx - l) // CELL), int((b + h - 1 - my) // CELL)

    def mouse_down(self, mx, my, now):
        fl, fb, fw, fh = getattr(self, 'file_tab', (0, 0, 0, 0))
        if fl <= mx < fl + fw and fb <= my < fb + fh:
            self.file_menu(fl, fb)
            return
        for (l, b, w, h), act in self.ui:
            if l <= mx < l + w and b <= my < b + h:
                act()
                return
        cell = self.cell_at(mx, my)
        if cell is None:
            return
        if self.tool == 'fill':
            self.flood(*cell)
            return
        self.drawing = True
        self.last = cell
        self.stamp(*cell)

    def mouse_drag(self, mx, my):
        self.cursor_cell = self.cell_at(mx, my)
        if not self.drawing:
            return
        l, b, w, h = self.canvas
        cell = (min(CW - 1, max(0, int((mx - l) // CELL))), min(CH - 1, max(0, int((b + h - 1 - my) // CELL))))
        self.stroke(self.last, cell)
        self.last = cell

    def mouse_move(self, mx, my):
        self.cursor_cell = self.cell_at(mx, my) if mx is not None else None

    def mouse_up(self, mx, my):
        self.drawing = False

    # ---------------------------------------------------------------- 발판
    def platforms(self):
        """칠해진 칸 중 바로 위가 빈 칸인 윗면을 발판으로 (창 안에서 밟고 올라설 수 있다)"""
        if self.plat_cache is None:
            segs = []
            for y in range(CH):
                x = 0
                while x < CW:
                    if self.ink[y * CW + x] and (y == 0 or not self.ink[(y - 1) * CW + x]):
                        x0 = x
                        while x < CW and self.ink[y * CW + x] and (y == 0 or not self.ink[(y - 1) * CW + x]):
                            x += 1
                        segs.append((x0, x, y))
                    else:
                        x += 1
            self.plat_cache = segs
        l, b, w, h = self.canvas
        top = b + h
        return [(l + x0 * CELL, l + x1 * CELL, top - y * CELL) for x0, x1, y in self.plat_cache]

    # ---------------------------------------------------------------- 그리기
    def upload(self):
        if self.texture is None:
            tex = SDL_CreateTexture(p2.renderer, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STREAMING, CW, CH)
            self.texture = Image(tex)
        if self.dirty:
            buf = (ctypes.c_ubyte * len(self.pixels)).from_buffer(self.pixels)
            SDL_UpdateTexture(self.texture.texture, None, buf, CW * 4)
            self.dirty = False

    def button(self, l, b, w, h, label, on, act):
        gfx.fill(l, b, w, h, (204, 232, 255) if on else (245, 246, 247))
        gfx.frame(l, b, w, h, (153, 209, 255) if on else (220, 220, 220))
        gfx.text(label, l + w / 2, b + h / 2, 12, align='center')
        self.ui.append(((l, b, w, h), act))
        uiblocks.add('btn:' + label, l, b, w, h)

    def draw(self, l, b, w, h, active):
        top = b + h
        self.ui = []
        gfx.fill(l, b, w, h, (201, 211, 226))
        # 리본 탭
        gfx.fill(l, top - RIBBON_TABS_H, w, RIBBON_TABS_H, WHITE)
        gfx.fill(l, top - RIBBON_TABS_H, 50, RIBBON_TABS_H, (25, 121, 202))
        gfx.text('파일', l + 25, top - 12, 12, WHITE, align='center')
        gfx.text('홈', l + 70, top - 12, 12)
        gfx.text('보기', l + 104, top - 12, 12)
        self.file_tab = (l, top - RIBBON_TABS_H, 50, RIBBON_TABS_H)
        for key, x0, tw in (('파일', l, 50), ('홈', l + 54, 32), ('보기', l + 86, 36)):
            uiblocks.add('ribbon:' + key, x0, top - RIBBON_TABS_H, tw, RIBBON_TABS_H)
        ry = top - RIBBON_TABS_H - RIBBON_H
        gfx.fill(l, ry, w, RIBBON_H, (245, 246, 247))
        gfx.line(l, ry, l + w, ry, (218, 219, 220))
        # 도구
        x = l + 10
        for i, (tool, label, size) in enumerate(TOOLS):
            bx, by = x + (i % 2) * 64, ry + 52 - (i // 2) * 30
            self.button(bx, by, 60, 26, label, self.tool == tool, lambda t=tool: setattr(self, 'tool', t))
        gfx.text('도구', x + 62, ry + 10, 12, (90, 90, 90), align='center')
        x += 140
        self.bucket_rect = (0, 0, 0, 0)
        if self.bucket_ready:
            import paintbucket
            self.bucket_rect = (x, ry + 34, 36, 36)
            if self.bucket_taken:
                gfx.frame(*self.bucket_rect, (170, 170, 170))         # 뜯겨 나간 자리
            else:
                gfx.fill(*self.bucket_rect, (255, 244, 200))
                paintbucket.draw_bucket(x + 3, ry + 38, 3, (229, 57, 53))
                gfx.frame(*self.bucket_rect, (255, 160, 0), 2)
            gfx.text('페인트통', x + 18, ry + 22, 11, (90, 90, 90), align='center')
            x += 46
        gfx.line(x, ry + 6, x, ry + RIBBON_H - 6, (226, 227, 228))
        self.button(x + 10, ry + 52, 70, 26, '모두 지우기', False, self.clear)
        self.button(x + 10, ry + 22, 70, 26, '저장 (Ctrl+S)', False, self.save)
        gfx.text('이미지', x + 45, ry + 10, 12, (90, 90, 90), align='center')
        x += 90
        gfx.line(x, ry + 6, x, ry + RIBBON_H - 6, (226, 227, 228))
        # 색 1 (지금 색) + 팔레트
        gfx.fill(x + 12, ry + 30, 40, 40, self.color)
        gfx.frame(x + 10, ry + 28, 44, 44, (60, 60, 60), 2)
        gfx.text('색 1', x + 32, ry + 10, 12, (90, 90, 90), align='center')
        x += 66
        for i, c in enumerate(COLORS):
            sx, sy = x + (i % 6) * 24, ry + 54 - (i // 6) * 24
            gfx.fill(sx, sy, 20, 20, c)
            gfx.frame(sx, sy, 20, 20, (60, 60, 60) if c == self.color else (160, 160, 160), 2 if c == self.color else 1)
            self.ui.append(((sx, sy, 20, 20), lambda c=c: setattr(self, 'color', c)))
            uiblocks.add('color:%d' % i, sx, sy, 20, 20)
        gfx.text('색', x + 70, ry + 10, 12, (90, 90, 90), align='center')
        # 캔버스
        self.canvas = (l + 6, ry - 6 - CH * CELL, CW * CELL, CH * CELL)
        cl, cb, cw, ch = self.canvas
        gfx.fill(cl + 3, cb - 3, cw, ch, (150, 160, 175))           # 종이 그림자
        self.upload()
        self.texture.draw_to_origin(cl, cb, cw, ch)
        # 상태 표시줄
        gfx.fill(l, b, w, STATUS_H, (240, 240, 240))
        if self.cursor_cell:
            gfx.text('%d, %dpx' % (self.cursor_cell[0] * CELL, self.cursor_cell[1] * CELL), l + 30, b + 12, 12)
        gfx.text('%d × %d픽셀' % (cw, ch), l + 200, b + 12, 12)


apps.APPS['paint'] = Paint


# ==================================================================== 열기 · 다른 이름으로 저장 창
def picture_files():
    """열 수 있는 그림 파일: 바탕 화면 · 사진 (스크린샷 포함) · 다운로드 · 문서 속 폴더 한 단계"""
    import fs
    seen, out = set(), []
    folders = [fs.DESKTOP_FOLDER, fs.PICTURES, fs.DOWNLOADS] + [n for n in fs.PICTURES.children if n.kind == fs.FOLDER]
    folders += [n for n in fs.DOCUMENTS.children if n.kind == fs.FOLDER and not n.locked and n.name != '숨겨진 폴더']
    for f in folders:
        for n in f.children:
            if getattr(n, 'picture', None) is not None and id(n) not in seen:
                seen.add(id(n))
                out.append((f, n))
    return out


class OpenDialog(App):
    group, icon = 'dialog', 'paint'
    caption = ('close',)
    resizable = taskbar = False
    center = True
    size = (520, 420)
    title = '열기'
    _n = 0

    def __init__(self, paint):
        OpenDialog._n += 1
        self.key = 'paint-open#%d' % OpenDialog._n
        self.paint = paint
        self.rows = []
        self.hover = None

    def mouse_move(self, mx, my):
        self.hover = None
        if mx is not None:
            self.hover = next((n for (l, b, w, h), n in self.rows if l <= mx < l + w and b <= my < b + h), None)

    def mouse_down(self, mx, my, now):
        import shell
        for (l, b, w, h), node in self.rows:
            if l <= mx < l + w and b <= my < b + h:
                self.paint.load(node)
                shell.close(self)
                return

    def draw(self, l, b, w, h, active):
        top = b + h
        gfx.fill(l, b, w, h, WHITE)
        gfx.text('열 그림 파일을 고르세요', l + 16, top - 20, 13)
        self.rows = []
        files = picture_files()
        if not files:
            gfx.text('그림 파일이 없습니다.', l + 16, top - 60, 12, (120, 120, 120))
        for i, (folder, node) in enumerate(files[:8]):
            y = top - 50 - (i + 1) * 42
            r = (l + 10, y, w - 20, 40)
            if node is self.hover:
                gfx.fill(*r, (229, 243, 255))
            node.picture.draw_fit(l + 16, y + 4, 32, 32)
            gfx.text(node.name, l + 58, y + 26, 13)
            gfx.text(folder.name, l + 58, y + 10, 11, (120, 120, 120))
            self.rows.append((r, node))


class SaveAsDialog(App):
    group, icon = 'dialog', 'paint'
    caption = ('close',)
    resizable = taskbar = False
    center = True
    size = (460, 170)
    title = '다른 이름으로 저장'
    _n = 0

    def __init__(self, paint):
        import textbox
        SaveAsDialog._n += 1
        self.key = 'paint-saveas#%d' % SaveAsDialog._n
        self.paint = paint
        name = paint.file.name[:-4] if paint.file is not None and paint.file.name.endswith('.png') else '그림'
        self.box = textbox.TextBox(self, [name], on_enter=lambda s: self.save())
        self.button = (0, 0, 0, 0)
        textbox.set_focus(self.box)

    def save(self):
        import shell
        import textbox
        node = self.paint.save_named(self.box.text)
        textbox.set_focus(None)
        shell.close(self)
        return node

    def mouse_down(self, mx, my, now):
        import textbox
        bl, bb, bw, bh = self.button
        if bl <= mx < bl + bw and bb <= my < bb + bh:
            self.save()
        else:
            textbox.set_focus(self.box)

    def draw(self, l, b, w, h, active):
        import textbox
        top = b + h
        gfx.fill(l, b, w, h, WHITE)
        gfx.text('파일 이름:', l + 16, top - 30, 13)
        box = (l + 100, top - 44, w - 170, 28)
        gfx.frame(*box, ACCENT if textbox.focus is self.box else (160, 160, 160))
        gfx.push_clip(*box)
        self.box.draw(l + 106, top - 18, 24, 13, BLACK, textbox.focus is self.box)
        gfx.pop_clip()
        gfx.text('.png', l + w - 62, top - 30, 13, (120, 120, 120))
        here = self.paint.file.parent if self.paint.file is not None else None
        gfx.text('저장 위치: ' + (here.name if here is not None else '바탕 화면'), l + 16, top - 70, 12, (120, 120, 120))
        self.button = (l + w - 110, b + 14, 96, 28)
        gfx.fill(*self.button, (225, 225, 225))
        gfx.frame(*self.button, ACCENT)
        gfx.text('저장(S)', l + w - 62, b + 28, 12, align='center')

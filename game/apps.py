# 창 안에 그려지는 프로그램 화면들. draw(l, b, w, h, active)는 창의 내용 영역을 받는다.
import time
import gfx
import uiblocks
import textbox
from config import *

G_BACK, G_FWD, G_REFRESH, G_SEARCH = '\uE72B', '\uE72A', '\uE72C', '\uE721'


class App:
    key = 'app'            # 같은 키의 창은 하나만 연다
    group = 'app'          # 작업 표시줄 단추 묶음
    title = ''
    icon = 'folder'
    size = (800, 520)
    min_size = (WIN_MIN_W, WIN_MIN_H)
    caption = ('min', 'max', 'close')
    resizable = True
    taskbar = True
    center = False

    def draw(self, l, b, w, h, active):
        gfx.fill(l, b, w, h, WHITE)

    def mouse_down(self, mx, my, now):
        pass

    def mouse_move(self, mx, my):
        pass

    def mouse_drag(self, mx, my):
        """창 안에서 누른 채 움직임 (창 밖으로 나가도 계속 온다)"""
        pass

    def mouse_up(self, mx, my):
        pass

    def context(self, mx, my):
        return None

    def wheel(self, dy):
        pass

    def platforms(self):
        """창 안(Shift ON)에서 밟을 수 있는 발판 (x0, x1, y). 화면 좌표"""
        return []

    def ladders(self):
        """W/S로 오르내리는 스크롤바 사각형들 (l, b, w, h). 화면 좌표"""
        return []


# ==================================================================== 메시지 상자
class MessageBox(App):
    group = 'dialog'
    icon = 'explorer'
    caption = ('close',)
    resizable = False
    taskbar = False
    center = True
    _count = 0

    def __init__(self, title, lines, kind='error', on_ok=None, pos=None):
        MessageBox._count += 1
        self.key = 'dialog#%d' % MessageBox._count
        self.title, self.lines, self.kind = title, list(lines), kind
        self.on_ok = on_ok              # [확인]을 누르거나 밟았을 때 할 일
        self.pos = pos                  # (x, y)를 주면 가운데 대신 그 자리에 연다
        self.center = pos is None
        w = max(gfx.text_width(ln, 12) for ln in self.lines) + 100
        self.size = (max(360, w), TITLE_H + 40 + 20 * len(self.lines) + 50)
        self.button = (0, 0, 0, 0)

    def draw(self, l, b, w, h, active):
        top = b + h
        gfx.fill(l, b, w, h, WHITE)
        cy = top - 24 - 10 * (len(self.lines) - 1)
        if self.kind == 'warning':
            gfx.triangle(l + 38, cy, 34, (255, 185, 0))
            gfx.text('!', l + 38, cy - 3, 20, BLACK, FONT_BOLD, align='center')
        else:
            gfx.circle(l + 38, cy, 16, CLOSE_RED if self.kind == 'error' else ACCENT)
            gfx.symbol('\uE8BB' if self.kind == 'error' else '\uE946', l + 38, cy, 14, WHITE)
        for i, ln in enumerate(self.lines):
            gfx.text(ln, l + 68, top - 24 - i * 20, 12)
        gfx.fill(l, b, w, 46, (240, 240, 240))
        self.button = (l + w - 100, b + 11, 88, 24)
        bl, bb, bw, bh = self.button
        gfx.fill(bl, bb, bw, bh, (225, 225, 225))
        gfx.frame(bl, bb, bw, bh, ACCENT if active else (173, 173, 173))
        gfx.text('확인', bl + bw / 2, bb + bh / 2, 12, align='center')

    def platforms(self):
        # 포인터가 창 안에서 [확인] 단추를 밟을 수 있다
        bl, bb, bw, bh = self.button
        return [(bl, bl + bw, bb + bh)] if bw else []

    def press(self):
        import shell
        shell.close(self)
        if self.on_ok:
            self.on_ok()

    def stepped_by(self, player):
        bl, bb, bw, bh = self.button
        return bw and abs(player.y - (bb + bh)) < 1 and player.x + 42 > bl and player.x + 6 < bl + bw

    def mouse_down(self, mx, my, now):
        bl, bb, bw, bh = self.button
        if bl <= mx < bl + bw and bb <= my < bb + bh:
            self.press()


# ==================================================================== 메모장
class Notepad(App):
    group = 'notepad'
    icon = 'notepad'
    size = (640, 460)
    LINE_H, FONT_SIZE = 20, 14
    _count = 0

    def __init__(self, node):
        Notepad._count += 1
        self.node = node
        self.key = 'notepad:%d' % node.id if node else 'notepad#%d' % Notepad._count
        self.box = textbox.TextBox(self, list(node.lines) if node else [''], multiline=True, on_save=self.save)
        self.area = (0, 0, 0, 0)
        self.first = 0                 # 맨 위에 보이는 줄
        n = len(self.box.lines)        # 긴 메모(탈출 계획 등)는 처음부터 다 보이게 창을 키운다 (최대 700)
        self.size = (self.size[0], max(self.size[1], min(700, TITLE_H + 46 + self.LINE_H * n + 8)))

    @property
    def title(self):
        name = self.node.name if self.node else '제목 없음'
        return ('*' if self.box.dirty else '') + name + ' - Windows 메모장'

    @property
    def lines(self):
        return self.box.lines

    def save(self):
        """Ctrl+S: 파일에 쓴다. 제목 없는 문서는 바탕 화면에 새 텍스트 문서로 저장한다"""
        import fs
        if self.node is None:
            self.node = fs.DESKTOP_FOLDER.add(fs.Node(fs.DESKTOP_FOLDER.unique_name('제목 없음', '.txt'), fs.FILE))
        self.node.lines = list(self.box.lines)
        self.box.dirty = False

    menus = []
    selecting = False

    def text_origin(self):
        l, b, w, h = self.area
        return l + 6, b + h - 4 + self.first * self.LINE_H

    def mouse_down(self, mx, my, now):
        for name, (ml, mb, mw, mh) in self.menus:
            if ml <= mx < ml + mw and mb <= my < mb + mh:
                self.menu(name, ml, mb)
                return
        l, b, w, h = self.area
        if l <= mx < l + w and b <= my < b + h:
            textbox.set_focus(self.box)
            left, top = self.text_origin()
            self.box.click(mx, my, left, top, self.LINE_H, self.FONT_SIZE)
            self.selecting = True

    def mouse_drag(self, mx, my):
        """누른 채 끌면 글자를 고른다"""
        if self.selecting:
            left, top = self.text_origin()
            self.box.drag_to(mx, my, left, top, self.LINE_H, self.FONT_SIZE)

    def mouse_up(self, mx, my):
        self.selecting = False

    def menu(self, name, x, y):
        import shell
        from context_menu import Item, SEP
        box = self.box
        has = box.selection() is not None
        if name.startswith('파일'):
            items = [Item('저장(S)   Ctrl+S', self.save)]
        elif name.startswith('편집'):
            items = [Item('잘라내기(T)   Ctrl+X', box.cut, enabled=has), Item('복사(C)   Ctrl+C', box.copy, enabled=has),
                     Item('붙여넣기(P)   Ctrl+V', box.paste), Item('삭제(L)   Del', box.delete_selection, enabled=has), SEP,
                     Item('모두 선택(A)   Ctrl+A', box.select_all)]
        else:
            return
        textbox.set_focus(box)
        shell.show_menu(items, x, y)

    def context(self, mx, my):
        from context_menu import Item, SEP
        box = self.box
        has = box.selection() is not None
        textbox.set_focus(box)
        return [Item('잘라내기(T)', box.cut, enabled=has), Item('복사(C)', box.copy, enabled=has),
                Item('붙여넣기(P)', box.paste), Item('삭제(D)', box.delete_selection, enabled=has), SEP,
                Item('모두 선택(A)', box.select_all)]

    def wheel(self, dy):
        self.first = max(0, min(len(self.box.lines) - 1, self.first - dy * 3))

    def draw(self, l, b, w, h, active):
        top = b + h
        gfx.fill(l, b, w, h, WHITE)
        x = l + 8
        self.menus = []
        for m in ('파일(F)', '편집(E)', '서식(O)', '보기(V)', '도움말(H)'):
            tw = gfx.text(m, x, top - 10, 12)
            uiblocks.add('menu:' + m, x - 5, top - 20, tw + 10, 20)
            self.menus.append((m, (x - 5, top - 20, tw + 10, 20)))
            x += tw + 14
        gfx.line(l, top - 20, l + w, top - 20, (240, 240, 240))
        # 글자 영역: 커서가 보이도록 위아래로 넘긴다
        self.area = (l, b + 22, w - 17, h - 42)
        rows = max(1, int((h - 46) // self.LINE_H))
        if self.box.row < self.first:
            self.first = self.box.row
        elif self.box.row >= self.first + rows:
            self.first = self.box.row - rows + 1
        gfx.push_clip(*self.area)
        self.box.draw(l + 6, top - 24, self.LINE_H, self.FONT_SIZE, TEXT, textbox.focus is self.box,
                      self.first, rows + 1)
        gfx.pop_clip()
        # 상태 표시줄 · 스크롤바
        gfx.fill(l, b, w, 22, (240, 240, 240))
        gfx.line(l, b + 22, l + w, b + 22, (220, 220, 220))
        x = l + w - 30
        pos = 'Ln %d, Col %d' % (self.box.row + 1, self.box.col + 1)
        for part in ('UTF-8', 'Windows (CRLF)', '100%', 'pos'):
            part = pos if part == 'pos' else part
            tw = gfx.text(part, x, b + 11, 12, align='right')
            uiblocks.add('status:' + ('pos' if part == pos else part), x - tw - 6, b + 2, tw + 12, 18)
            x -= tw + 34
            gfx.line(x + 18, b + 2, x + 18, b + 20, (210, 210, 210))
        self.scrollbar = (l + w - 17, b + 22, 17, h - 42)
        gfx.fill(*self.scrollbar, (240, 240, 240))
        n = max(1, len(self.box.lines))
        bar_h = max(30, (h - 76) * min(1.0, rows / n))
        k = self.first / max(1, n - rows) if n > rows else 0
        gfx.fill(l + w - 13, top - 37 - bar_h - (h - 76 - bar_h) * k, 9, bar_h, (194, 194, 194))

    def ladders(self):
        return [self.scrollbar] if hasattr(self, 'scrollbar') else []


# ==================================================================== 웹 브라우저 오류 화면의 공룡 (browser.py가 씀)
DINO = [
    '..........######..',
    '.........##.######',
    '.........#########',
    '.........#########',
    '.........#####....',
    '.........########.',
    '#.......#####.....',
    '#.....#######.....',
    '##...#########....',
    '###.##########....',
    '##############....',
    '.############.....',
    '..##########......',
    '...########.......',
    '....###..##.......',
    '....##....#.......',
    '....#.....#.......',
    '....##....##......',
]


def draw_dino(l, b, px, color=(83, 83, 83)):
    rows = len(DINO)
    for r, row in enumerate(DINO):
        for c, ch in enumerate(row):
            if ch == '#':
                gfx.fill(l + c * px, b + (rows - 1 - r) * px, px, px, color)


# ==================================================================== Visual Studio Code
CODE = [
    [('def ', (86, 156, 214)), ('escape', (220, 220, 170)), ('(pointer):', (212, 212, 212))],
    [('    ', None), ('if ', (197, 134, 192)), ('not ', (86, 156, 214)), ('pointer.has_key(', (212, 212, 212)),
     ("'usb'", (206, 145, 120)), ('):', (212, 212, 212))],
    [('        ', None), ('raise ', (197, 134, 192)), ('PermissionError', (78, 201, 176)),
     ('(', (212, 212, 212)), ("'E: 접근 거부'", (206, 145, 120)), (')', (212, 212, 212))],
    [('    ', None), ('zip_file ', (156, 220, 254)), ('= ', (212, 212, 212)), ('compress', (220, 220, 170)),
     ('(pointer)', (212, 212, 212))],
    [('    ', None), ('usb.', (156, 220, 254)), ('copy', (220, 220, 170)), ('(zip_file)', (212, 212, 212))],
    [('    ', None), ('usb.', (156, 220, 254)), ('safely_remove', (220, 220, 170)), ('()', (212, 212, 212))],
]


class VSCode(App):
    group = 'vscode'
    key, title, icon = 'vscode', 'escape.py - Visual Studio Code', 'vscode'
    size = (960, 600)
    debug_taken = False                 # [\uC2E4\uD589 \uBC0F \uB514\uBC84\uADF8] \uC544\uC774\uCF58\uC744 \uB72F\uC5B4 \uAC14\uB294\uAC00 (\uB514\uBC84\uADF8 \uAC74)
    debug_rect = (0, 0, 0, 0)

    content = (0, 0, 0, 0)              # compress.py를 열면 편집 영역 (코드 버그가 산다)

    @property
    def node(self):
        import messenger
        return messenger.CODE_NODE

    def touches_debug(self, mx, my):
        l, b, w, h = self.debug_rect
        return not self.debug_taken and l - 6 <= mx < l + w + 6 and b - 6 <= my < b + h + 6

    def accept_file(self, node):
        """파일을 끌어다 놓았다: compress.py면 탭으로 연다"""
        import messenger
        if getattr(node, 'code', False) and messenger.quest is not None:
            return messenger.quest.open_code(self)
        return False

    def line_y(self, i):
        import messenger
        return messenger.line_y(self, i)

    def platforms(self):
        import messenger
        return messenger.editor_platforms(self)

    def mouse_down(self, mx, my, now):
        import messenger
        import play_mode
        messenger.editor_click(self, mx, my, play_mode)

    def draw(self, l, b, w, h, active):
        import debuggun
        top = b + h
        gfx.fill(l, b, w, h, (30, 30, 30))
        gfx.fill(l, b + 22, 48, h - 22, (51, 51, 51))
        # \uD65C\uB3D9 \uD45C\uC2DC\uC904: \uD0D0\uC0C9\uAE30 \u00B7 \uAC80\uC0C9 \u00B7 \uC18C\uC2A4 \uC81C\uC5B4 \u00B7 \uC2E4\uD589 \uBC0F \uB514\uBC84\uADF8 \u00B7 \uD655\uC7A5
        for i, g in enumerate(('\uE8A5', G_SEARCH, '\uE8CB', None, '\uEA86')):
            cy = top - 28 - i * 48
            if g is None:
                self.debug_rect = (l + 12, cy - 12, 24, 24)
                if self.debug_taken:
                    gfx.frame(l + 12, cy - 12, 24, 24, (90, 90, 90))     # \uB72F\uACA8 \uB098\uAC04 \uC790\uB9AC
                else:
                    debuggun.icon().draw_fit(*self.debug_rect)
                continue
            gfx.symbol(g, l + 24, cy, 18, (200, 200, 200) if i == 0 else (130, 130, 130))
            uiblocks.add('activity:%d' % i, l + 8, cy - 16, 32, 32)
        gfx.fill(l + 48, b + 22, 200, h - 22, (37, 37, 38))
        gfx.text('탐색기', l + 64, top - 18, 11, (187, 187, 187))
        for i, name in enumerate(('escape.py', 'pointer.py', 'usb_key.txt')):
            if i == 0:
                gfx.fill(l + 48, top - 54 - i * 22, 200, 22, (55, 55, 61))
            gfx.text(name, l + 76, top - 43 - i * 22, 13, (204, 204, 204))
            uiblocks.add('file:' + name, l + 50, top - 54 - i * 22, 196, 22)
        import messenger
        handled = messenger.draw_editor(self, l, b, w, h)
        if not handled and not (messenger.quest and messenger.quest.opened):
            gfx.fill(l + 248, top - 35, 140, 35, (30, 30, 30))
            gfx.fill(l + 388, top - 35, w - 388, 35, (37, 37, 38))
            gfx.text('escape.py', l + 268, top - 17, 13, WHITE)
            uiblocks.add('tab', l + 248, top - 35, 140, 35)
        for i, row in enumerate(CODE if not handled else []):
            y = top - 60 - i * 20
            gfx.text(str(i + 1), l + 290, y, 13, (133, 133, 133), align='right')
            if i == 1:
                debuggun.draw_breakpoint(l + 264, y, 6)               # 중단점 (총알과 같은 빨간 점)
            x = l + 310
            for s, c in row:
                x += gfx.text(s, x, y, 13, c) if c else gfx.text_width(s, 13)
        gfx.fill(l, b, w, 22, (0, 122, 204))
        gfx.text('Python 3.15', l + w - 20, b + 11, 12, WHITE, align='right')
        gfx.text('main', l + 30, b + 11, 12, WHITE)
        uiblocks.add('status:python', l + w - 104, b, 92, 22)
        uiblocks.add('status:main', l + 20, b, 60, 22)


# ==================================================================== 카카오톡
class Kakao(App):
    group = 'kakao'
    key, title, icon = 'kakao', '카카오톡', 'kakao'
    size = (380, 600)

    steps = []

    def platforms(self):
        return self.steps                       # 말풍선 윗면

    chat_scroll = 0                             # 대화를 위로 올린 만큼 (0 = 맨 아래, 최신 말)
    chat_max = 0

    def wheel(self, dy):
        """휠을 올리면 지난 말을 본다 (끝은 그릴 때 맞춘다)"""
        self.chat_scroll = max(0, min(self.chat_max, self.chat_scroll + dy * 60))

    def accept_file(self, node):
        """파일을 대화창에 끌어다 놓으면 보낸다"""
        import messenger
        return messenger.quest.send(node) if messenger.quest is not None else False

    def draw(self, l, b, w, h, active):
        import messenger
        if messenger.draw_chat(self, l, b, w, h):
            return
        gfx.fill(l, b, w, h, (254, 229, 0))
        cx, cy = l + w / 2, b + h * 0.62
        gfx.icon('kakao', 48, cx - 24, cy - 24)
        uiblocks.add('logo', cx - 28, cy - 28, 56, 56)
        uiblocks.add('id', cx - 120, cy - 110, 240, 40)
        uiblocks.add('pw', cx - 120, cy - 151, 240, 40)
        uiblocks.add('login', cx - 120, cy - 200, 240, 40)
        gfx.fill(cx - 120, cy - 110, 240, 40, WHITE)
        gfx.text('카카오계정 (이메일 또는 전화번호)', cx - 110, cy - 90, 12, (170, 170, 170))
        gfx.fill(cx - 120, cy - 151, 240, 40, WHITE)
        gfx.text('비밀번호', cx - 110, cy - 131, 12, (170, 170, 170))
        gfx.fill(cx - 120, cy - 200, 240, 40, (246, 246, 246))
        gfx.text('로그인', cx, cy - 180, 13, (180, 180, 180), align='center')


# ==================================================================== 명령 프롬프트
class Terminal(App):
    group = 'terminal'
    key, title, icon = 'terminal', '명령 프롬프트', 'terminal'
    size = (720, 420)

    def draw(self, l, b, w, h, active):
        top = b + h
        gfx.fill(l, b, w, h, (12, 12, 12))
        lines = ['Microsoft Windows [Version 10.0.19045.5247]', '(c) Microsoft Corporation. All rights reserved.', '',
                 'C:\\Users\\Pointer>']
        for i, ln in enumerate(lines):
            gfx.text(ln, l + 6, top - 14 - i * 18, 14, (204, 204, 204))
            if ln:
                uiblocks.add('line:%d' % i, l + 4, top - 23 - i * 18, gfx.text_width(ln, 14) + 6, 18)
        if active and int(time.time() * 2) % 2 == 0:
            gfx.fill(l + 8 + gfx.text_width(lines[-1], 14), top - 14 - 3 * 18 - 8, 9, 3, (204, 204, 204))


# ==================================================================== 프로그램 목록
APPS = {'vscode': VSCode, 'kakao': Kakao, 'terminal': Terminal}

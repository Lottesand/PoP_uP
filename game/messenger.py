# 구간 5 압축 (docs/구간5-6_결정_Q1-Q4.md)
#   USB (E:)의 설계도 파일을 카카오톡 대화창에 끌어다 놓아 PC 주인에게 보낸다 → 답장과 함께 compress.py가 온다
#   compress.py를 VS Code에 끌어다 놓고 ▶ 실행 → 오류 줄마다 버그. 디버그 건(중단점)으로만 잡힌다
#   버그를 다 잡고 다시 ▶ → 압축(Z) 해금
import math
import random

import fs
import gfx
import sound
import textbox
import uiblocks
from monsters import Monster, Popup
from config import *

CONTACT = 'PC 주인'                  # 나중에 '교수님'으로 바꿀 수 있게 한곳에
SEND_NAME = '포인터_설계도.txt'
CODE_FILE = 'compress.py'
CODE_NODE = fs.Node('VS Code 편집기', fs.FILE)      # 버그 몬스터가 사는 곳 (VS Code 편집 영역)
KAKAO_BG, KAKAO_YELLOW, KAKAO_BROWN = (178, 199, 217), (254, 229, 0), (60, 30, 30)

# 주인이 보내는 말: (보낸 사람, 내용, 앞 말과의 간격 초). 'me' = 포인터, 'file' = 파일 말풍선
HELLO = [('owner', '...?', 1.0), ('owner', '내 컴퓨터가 왜 혼자 켜져 있지?', 1.6), ('owner', '거기 누구 있어요?', 1.6)]
REPLY = [('owner', '이거... 내가 만든 커서 설계도잖아?', 1.4), ('owner', '설마 커서가 살아서 움직이는 거야?', 1.6),
         ('owner', 'USB로 나오고 싶은 거면 몸을 줄여야 해.', 1.8), ('owner', '압축 코드 보내 줄게.', 1.4),
         ('file', CODE_FILE, 1.2), ('owner', '급하게 짜서 버그가 있을 거야. VS Code에서 디버그해 봐!', 1.6)]

# compress.py: (줄, 버그 줄인가)
COMPRESS = [
    ('import zipfile', False),
    ('from pointer import body, face, hand', False),
    ('', False),
    ('def compress(pointer):', False),
    ('    zf = zipfile.ZipFile("pointer.zip", "w"', True),
    ('    for part in (body, face hand):', True),
    ('        zf.write(part, compres=zipfile.ZIP_DEFLATED)', True),
    ('    zf.close()', False),
    ('    return pointer.shrink(0)', True),
    ('', False),
    ('compress(pointer)', False),
]
FIXED = {4: '    zf = zipfile.ZipFile("pointer.zip", "w")', 5: '    for part in (body, face, hand):',
         6: '        zf.write(part, compress_type=zipfile.ZIP_DEFLATED)', 8: '    return pointer.shrink(0.25)'}
ERRORS = {4: 'SyntaxError: \'(\' was never closed', 5: 'SyntaxError: invalid syntax. Perhaps you forgot a comma?',
          6: "TypeError: write() got an unexpected keyword argument 'compres'", 8: 'ValueError: size must be > 0'}
LINE_H = 24

quest = None


# ==================================================================== 버그 몬스터 (코드 줄에 산다)
class CodeBug(Monster):
    """오류 줄을 기어 다니는 버그. 디버그 건의 중단점에만 잡힌다 (그 밖의 공격은 '무효')"""
    w, h = 40, 22
    max_hp = 12
    contact_damage = 6

    def __init__(self, line):
        super().__init__(CODE_NODE, 40, 0)
        self.line = line
        self.dir = random.choice((-1, 1))
        self.speed = random.uniform(60, 110)
        self.immune_t = 0.0

    def hit(self, damage, kind, from_x):
        if kind != 'breakpoint':
            self.immune_t = 0.6
            sound.play('click')
            return
        super().hit(damage, kind, from_x)
        self.vx = 0
        if self.dead and quest is not None:
            quest.fixed.add(self.line)
            sound.play('ding')

    def update(self, dt, game):
        self.flash = max(0.0, self.flash - dt)
        self.immune_t = max(0.0, self.immune_t - dt)
        self.anim_t += dt
        if self.stun > 0:
            self.stun -= dt
            return
        l, b, w, h = self.area()
        self.ry = self.win.app.line_y(self.line) - b - self.h / 2
        self.rx += self.dir * self.speed * dt * (0.4 if self.slow > 0 else 1)
        self.slow = max(0.0, self.slow - dt)
        if self.rx < 30 or self.rx > min(w - self.w, 520):
            self.dir = -self.dir
            self.rx = min(max(self.rx, 30), min(w - self.w, 520))

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        c = WHITE if self.flash > 0 else (90, 200, 90) if self.stun > 0 else (230, 60, 60)
        legs = 2 if int(self.anim_t * 10) % 2 else 0
        for i in range(3):
            gfx.fill(x + 6 + i * 12, y - 2 + (legs if i % 2 else 2 - legs), 4, 4, (40, 40, 40))
            gfx.fill(x + 6 + i * 12, y + h - 2 - (legs if i % 2 else 2 - legs), 4, 4, (40, 40, 40))
        gfx.fill(x + 4, y + 2, w - 8, h - 4, c)
        head = x + w - 8 if self.dir > 0 else x
        gfx.fill(head, y + 6, 8, 10, (40, 40, 40))
        gfx.fill(head + (4 if self.dir > 0 else 0), y + 14, 4, 4, WHITE)
        if self.immune_t > 0:
            gfx.text('중단점으로만!', x + w / 2, y + h + 14, 12, (255, 200, 200), FONT_BOLD, align='center')
        gfx.pop_clip()


# ==================================================================== 진행
class Quest:
    def __init__(self):
        self.messages = []              # 화면에 나온 말 (보낸 사람, 내용)
        self.queue = list(HELLO)        # 앞으로 나올 말
        self.wait = 1.2
        self.sent = False
        self.received = None            # 받은 compress.py 노드
        self.opened = False             # VS Code에 compress.py 탭이 있는가
        self.ran = 0                    # ▶ 실행 횟수
        self.output = []                # 터미널 출력 줄
        self.fixed = set()
        self.bugs_out = False
        self.unlocked = False
        self.unread = 0
        usb = usb_drive()
        if not any(n.name == SEND_NAME for n in usb.children):
            usb.add(fs.Node(SEND_NAME, fs.FILE, lines=['[포인터 v1.0 설계도]', '몸: 48x64', '표정: @_@  #_#  x_x',
                                                       '만든 사람: PC 주인']))

    def update(self, dt, game):
        import toast
        if self.queue:
            self.wait -= dt
            if self.wait <= 0:
                who, text, gap = self.queue.pop(0)
                self.messages.append((who, text))
                self.unread += 1
                sound.play('notify')
                if who == 'file':
                    self.deliver(game)
                if self.queue:
                    self.wait = self.queue[0][2]
                elif not self.sent:
                    toast.show('카카오톡 - %s' % CONTACT, text, 'USB (E:)의 파일을 대화창에 끌어다 놓아 보내 보세요.',
                               icon='kakao')
        return self.unlocked

    def send(self, node):
        """대화창에 파일을 끌어다 놓았다"""
        self.messages.append(('me', node.name))
        sound.play('click')
        if node.name == SEND_NAME and not self.sent:
            self.sent = True
            self.queue, self.wait = list(REPLY), REPLY[0][2]
        elif not self.sent:
            self.queue.append(('owner', '그건 뭐예요? 무서운데...', 1.2))
            if len(self.queue) == 1:
                self.wait = 1.2
        return True

    def deliver(self, game):
        """주인이 보낸 compress.py가 바탕 화면에 저장된다"""
        import toast
        import desktop
        node = fs.Node(CODE_FILE, fs.FILE, icon='vscode', lines=[s for s, bug in COMPRESS])
        node.code = True
        used = {n.pos for n in fs.DESKTOP_FOLDER.children if n.pos is not None}
        fs.DESKTOP_FOLDER.add(node)
        node.pos = desktop.nearest_free(used, (1, 1))
        self.received = node
        toast.show('파일을 받았습니다', '%s - 바탕 화면에 저장됨' % CODE_FILE, 'VS Code에 끌어다 놓거나 더블클릭해서 여세요.',
                   icon='vscode')

    # ---------------------------------------------------------------- VS Code
    def open_code(self, app):
        if self.received is None:
            return False
        self.opened = True
        app.tab = CODE_FILE
        return True

    def run(self, app, game):
        """▶ 실행: 고치지 않은 줄이 있으면 오류와 함께 버그가 기어 나온다"""
        self.ran += 1
        left = [i for i, (s, bug) in enumerate(COMPRESS) if bug and i not in self.fixed]
        if left:
            i = left[0]
            self.output = ['> python compress.py', '  File "compress.py", line %d' % (i + 1), ERRORS[i],
                           '오류 줄의 버그를 디버그 건(중단점)으로 잡으세요. (%d개 남음)' % len(left)]
            sound.play('error')
            if not self.bugs_out:
                self.bugs_out = True
                for j in left:
                    bug = CodeBug(j)
                    bug.rx = 40 + j * 37 % 300
                    game.monsters.append(bug)
                game.section.hint('codebug', '코드 속 버그', '오류 줄을 기어 다니는 버그는 디버그 건의 중단점으로만 잡힙니다.',
                                  'VS Code 왼쪽 [실행 및 디버그] 아이콘을 뜯으면 디버그 건.')
            return
        self.output = ['> python compress.py', 'pointer.zip 생성 완료 (64KB → 16KB)', '압축 기능이 해금되었습니다. [Z] 키로 압축 · 풀기']
        if not self.unlocked:
            self.unlocked = True
            import player
            player.Pointer.can_zip = True
            sound.play('clear')


def usb_drive():
    return next(n for n in fs.ROOT.children if n.kind == fs.DRIVE and n.custom_icon == 'usb')


# ==================================================================== 카카오톡 대화창
def draw_chat(app, l, b, w, h):
    """대화가 시작됐으면 대화창을 그린다 (아니면 False: 원래 로그인 화면)"""
    if quest is None:
        return False
    top = b + h
    quest.unread = 0
    gfx.fill(l, b, w, h, KAKAO_BG)
    gfx.fill(l, top - 56, w, 56, (169, 189, 206))
    gfx.round_rect(l + 12, top - 48, 40, 40, 14, (240, 240, 240))
    gfx.symbol(chr(0xE77B), l + 32, top - 28, 18, (150, 150, 150))
    gfx.text(CONTACT, l + 62, top - 28, 15, BLACK, FONT_BOLD)
    uiblocks.add('chat-head', l + 12, top - 48, 40, 40)
    app.steps = []
    shown = []
    for who, text in quest.messages:                     # 쌓기 전에 말마다 차지하는 높이를 잰다
        lines = gfx.wrap(text, w - 140, 13, max_lines=4) if who != 'file' else [text]
        shown.append((who, lines, 66 if who == 'file' else len(lines) * 20 + 22))
    # 대화 칸: 머리 아래 ~ 입력란 위. 넘치면 맨 아래(최신)가 보이게 붙이고, 휠로 위(지난 말)를 본다
    a_top, a_bot = top - 60, b + 56
    area = a_top - a_bot
    total = sum(sh for _, _, sh in shown) + 10
    app.chat_max = max(0, total - area)
    app.chat_scroll = max(0, min(app.chat_max, getattr(app, 'chat_scroll', 0)))
    y = (a_bot + total - app.chat_scroll if total > area else a_top) - 10
    gfx.push_clip(l, a_bot, w, area)
    for who, lines, sh in shown:
        if y - sh > a_top or y < a_bot:                  # 대화 칸 밖: 그리지도 밟지도 않는다
            y -= sh
            continue
        bh = len(lines) * 20 + 12
        bw = max(gfx.text_width(s, 13) for s in lines) + 24
        if who == 'me':
            x = l + w - 14 - bw
            gfx.round_rect(x, y - bh, bw, bh, 8, KAKAO_YELLOW)
        elif who == 'file':
            bw = 200
            x = l + 60
            gfx.round_rect(x, y - 56, bw, 56, 8, WHITE)
            gfx.icon('vscode', 32, x + 10, y - 46)
            gfx.text(lines[0], x + 52, y - 20, 13, BLACK, FONT_BOLD)
            gfx.text('저장됨 · 바탕 화면', x + 52, y - 40, 11, (130, 130, 130))
            if y <= a_top:
                app.steps.append((x, x + bw, y))
            y -= 66
            continue
        else:
            x = l + 60
            gfx.round_rect(l + 12, y - 40, 40, 40, 14, (240, 240, 240))
            gfx.round_rect(x, y - bh, bw, bh, 8, WHITE)
        for i, s in enumerate(lines):
            gfx.text(s, x + 12, y - 16 - i * 20, 13, BLACK)
        if y <= a_top:                                   # 말풍선 윗면은 발판 (윗면이 보일 때만)
            app.steps.append((x, x + bw, y))
            if y - bh >= a_bot:
                uiblocks.add('bubble:%d' % len(app.steps), x, y - bh, bw, bh)
        y -= bh + 10
    gfx.pop_clip()
    if app.chat_max > 0:                                 # 스크롤 막대: 지금 보이는 자리
        bar_h = max(30, area * area / total)
        k = app.chat_scroll / app.chat_max               # 0 = 맨 아래
        gfx.fill(l + w - 7, a_bot + (area - bar_h) * k, 4, bar_h, (120, 140, 160, 160))
    gfx.fill(l, b, w, 52, WHITE)
    gfx.text('파일을 끌어다 놓으면 보낼 수 있습니다', l + 16, b + 26, 12, (160, 160, 160))
    gfx.round_rect(l + w - 70, b + 10, 56, 32, 6, KAKAO_YELLOW)
    gfx.text('전송', l + w - 42, b + 26, 12, (120, 110, 60), align='center')
    uiblocks.add('send', l + w - 70, b + 10, 56, 32)
    return True


# ==================================================================== VS Code 편집기
def draw_editor(app, l, b, w, h):
    """compress.py 탭이 있으면 탭 · 코드 · ▶ · 터미널을 그린다 (아니면 False)"""
    app.content = (0, 0, 0, 0)
    if quest is None or not quest.opened:
        return False
    top = b + h
    tabs = ['escape.py', CODE_FILE]
    app.tab_rects = []
    for i, name in enumerate(tabs):
        x = l + 248 + i * 140
        on = getattr(app, 'tab', CODE_FILE) == name
        gfx.fill(x, top - 35, 140, 35, (30, 30, 30) if on else (45, 45, 45))
        gfx.text(name, x + 20, top - 17, 13, WHITE if on else (150, 150, 150))
        app.tab_rects.append(((x, top - 35, 140, 35), name))
        uiblocks.add('tab:' + name, x, top - 35, 140, 35)
    gfx.fill(l + 528, top - 35, w - 528, 35, (37, 37, 38))
    app.run_rect = (l + w - 44, top - 31, 28, 28)
    gfx.play_triangle(l + w - 30, top - 17, 14, (115, 201, 145))
    uiblocks.add('run', *app.run_rect)
    if getattr(app, 'tab', CODE_FILE) != CODE_FILE:
        return False                                       # escape.py는 원래대로
    term_h = 110
    app.content = (l + 248, b + 22 + term_h, w - 248, h - 22 - term_h - 35)
    app.code_top = top - 60
    for i, (s, bug) in enumerate(COMPRESS):
        y = app.line_y(i)
        broken = bug and i not in quest.fixed
        if bug and i in quest.fixed:
            gfx.fill(l + 248, y - 11, w - 248, 22, (30, 70, 40))
        elif broken and quest.bugs_out:
            gfx.fill(l + 248, y - 11, w - 248, 22, (90, 30, 30))
            for x in range(int(l + 310), int(l + 310 + gfx.text_width(s, 13)), 6):
                gfx.fill(x, y - 10, 3, 2, (240, 70, 70))      # 빨간 물결 밑줄
        gfx.text(str(i + 1), l + 290, y, 13, (133, 133, 133), align='right')
        text = FIXED[i] if bug and i in quest.fixed else s
        color = (140, 220, 160) if bug and i in quest.fixed else (212, 212, 212)
        gfx.text(text, l + 310, y, 13, color)
    # 터미널
    tb = b + 22
    gfx.fill(l + 248, tb, w - 248, term_h, (24, 24, 24))
    gfx.line(l + 248, tb + term_h, l + w, tb + term_h, (70, 70, 70))
    gfx.text('터미널', l + 260, tb + term_h - 12, 11, (187, 187, 187))
    for i, s in enumerate(quest.output):
        c = (240, 110, 110) if 'Error' in s else (140, 220, 160) if '해금' in s or '완료' in s else (204, 204, 204)
        gfx.text(s, l + 260, tb + term_h - 32 - i * 18, 12, c)
    return True


def line_y(app, i):
    return app.code_top - i * LINE_H


def editor_platforms(app):
    """코드 줄 몇 개는 밟을 수 있는 발판 (버그를 쫓아 올라간다)"""
    if quest is None or not quest.opened or getattr(app, 'tab', CODE_FILE) != CODE_FILE:
        return []
    l, b, w, h = app.content
    return [(l + 40, l + 560, app.line_y(i) - 12) for i in (1, 4, 6, 8)]


def editor_click(app, mx, my, game):
    inside = lambda r: r[0] <= mx < r[0] + r[2] and r[1] <= my < r[1] + r[3]
    for r, name in getattr(app, 'tab_rects', []):
        if inside(r):
            app.tab = name
            return True
    if quest is not None and quest.opened and inside(getattr(app, 'run_rect', (0, 0, 0, 0))):
        app.tab = CODE_FILE
        quest.run(app, game)
        return True
    return False


# ==================================================================== 압축된 포인터 (zip 파일 모습)
ZIP_ROWS = ['..######....', '.########...', '############', '############', '#####..#####', '#####..#####',
            '############', '#####..#####', '#####..#####', '############', '#####..#####', '############',
            '############', '############']


def draw_zipped(x, y, t, face):
    """압축된 포인터: 노란 폴더 + 지퍼, 얼굴은 그대로"""
    px = 4
    l, b = x + 1, y + int(abs(math.sin(t * 6)) * 3)
    for r, row in enumerate(ZIP_ROWS):
        for c, ch in enumerate(row):
            if ch == '#':
                gfx.fill(l + c * px, b + (len(ZIP_ROWS) - 1 - r) * px, px, px,
                         (240, 190, 40) if r > 1 else (220, 160, 20))
    for i in range(7):                                     # 지퍼
        gfx.fill(l + 20, b + 4 + i * 7, 8, 4, (70, 70, 70) if i % 2 else (210, 210, 210))
    gfx.text(face, l + 24, b + 30, 11, BLACK, FONT_BOLD, align='center')

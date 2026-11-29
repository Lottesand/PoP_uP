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
            sound.play('startup')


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
    y = top - 70
    shown = []
    for who, text in quest.messages:                     # 아래에서 위로 쌓으려고 높이를 먼저 잰다
        lines = gfx.wrap(text, w - 140, 13, max_lines=4) if who != 'file' else [text]
        shown.append((who, lines))
    total = sum(len(ls) * 20 + 22 for who, ls in shown)
    y = min(top - 70, b + 64 + total)
    for who, lines in shown:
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
            app.steps.append((x, x + bw, y))
            y -= 66
            continue
        else:
            x = l + 60
            gfx.round_rect(l + 12, y - 40, 40, 40, 14, (240, 240, 240))
            gfx.round_rect(x, y - bh, bw, bh, 8, WHITE)
        for i, s in enumerate(lines):
            gfx.text(s, x + 12, y - 16 - i * 20, 13, BLACK)
        app.steps.append((x, x + bw, y))                  # 말풍선 윗면은 발판
        uiblocks.add('bubble:%d' % len(app.steps), x, y - bh, bw, bh)
        y -= bh + 10
    gfx.fill(l, b, w, 52, WHITE)
    gfx.text('파일을 끌어다 놓으면 보낼 수 있습니다', l + 16, b + 26, 12, (160, 160, 160))
    gfx.round_rect(l + w - 70, b + 10, 56, 32, 6, KAKAO_YELLOW)
    gfx.text('전송', l + w - 42, b + 26, 12, (120, 110, 60), align='center')
    uiblocks.add('send', l + w - 70, b + 10, 56, 32)
    return True

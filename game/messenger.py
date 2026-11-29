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

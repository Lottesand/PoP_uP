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

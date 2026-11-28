# 구간 4 휴지통: 페인트통 · 흰 폴더 사슬 · 날아다니는 리본 아이콘 잡몹 · 보스 '폭주 팔레트'
# 흐름 (docs/구간4_결정_Q1-Q8.md)
#   휴지통의 '그림판 도구' 복원 → 그림판 툴바에 페인트통이 생김 → 뜯어 장착
#   휴지통을 칠하면 혼자 흰 폴더가 드러남 → 열면(복원) 빨간 폴더, 잡몹 → 다 잡고 힌트 색으로 칠하면 다음 흰 폴더
#   빨강 → 파랑 → 초록, 그 다음 흰 폴더 안에 폭주 팔레트. 쓰러뜨리면 USB 드라이브 (E:) 안을 볼 수 있다
import math
import random

import fs
import gfx
import sound
import paintbucket as pb
from monsters import Monster, Popup
from config import *

# 단계: (폴더 이름, 처음 칠해진 색, 잡몹 색들, 다음 흰 폴더가 보이는 힌트 색)
STAGES = [('흰 폴더', 'fire', ['fire', 'fire', 'ice', 'fire', 'ice'], 'ice'),
          ('하얀 폴더', 'ice', ['ice', 'leaf', 'ice', 'fire', 'leaf', 'ice'], 'leaf'),
          ('새하얀 폴더', 'leaf', ['leaf', 'shock', 'heavy', 'leaf', 'shock', 'ice'], 'shock')]
BOSS_ROOM = '폭주한 팔레트'
TOOL_NAME = '그림판 도구 (페인트통).dll'
# 리본에서 뜯겨 나온 아이콘 (Segoe MDL2): 정렬 · 보기 · 새 폴더 · 잘라내기 · 복사 · 붙여넣기 · 삭제 · 이름 바꾸기
GLYPHS = [0xE8CB, 0xE8FD, 0xE8F4, 0xE8C6, 0xE8C8, 0xE77F, 0xE74D, 0xE8AC]


def ghost_folder(name, origin):
    n = fs.Node(name)
    n.ghost = True                      # 흰 배경에서는 안 보이는 하얀 폴더
    n.origin = origin
    return n

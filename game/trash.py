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


# ==================================================================== 잡몹: 뜯겨 날아다니는 리본 아이콘
class FlyIcon(Monster):
    """무기 색 = 배경색 = 몸 색일 때만 맞는다 (아니면 '무효')"""
    w = h = 44
    max_hp = 30
    contact_damage = 8

    def __init__(self, folder, rx, ry, element):
        super().__init__(folder, rx, ry)
        self.element = element
        self.glyph = random.choice(GLYPHS)
        self.home = (rx, ry)
        self.t0 = random.uniform(0, 6)
        self.dive_t = random.uniform(2.0, 4.0)
        self.diving = 0.0
        self.immune_t = 0.0

    def hit(self, damage, kind, from_x):
        if not pb.colors_match(kind, self.win, self.element):
            self.immune_t = 0.5         # 무기 색 · 배경색 · 몸 색이 모두 같아야 맞는다
            sound.play('click')
            return
        super().hit(damage, kind, from_x)
        self.vy = 0

    def think(self, dt, game):
        p = game.player
        self.immune_t = max(0.0, self.immune_t - dt)
        l, b, w, h = self.area()
        if self.diving > 0:
            self.diving -= dt
            return
        self.dive_t -= dt
        if self.dive_t <= 0 and p.win is self.win and not p.dead:
            self.dive_t = random.uniform(2.5, 4.5)
            self.diving = 0.6
            px, py = p.center()
            cx, cy = self.center()
            d = math.hypot(px - cx, py - cy) or 1
            self.vx, self.vy = (px - cx) / d * 520, (py - cy) / d * 520
            return
        # 집 근처를 둥실둥실 (포인터 쪽으로 조금씩 옮긴다)
        hx, hy = self.home
        if p.win is self.win:
            px, py = p.center()
            hx += max(-30 * dt, min(30 * dt, (px - l - self.w / 2) - hx))
            self.home = (hx, hy)
        t = self.anim_t + self.t0
        tx, ty = hx + math.sin(t * 1.3) * 60, hy + math.sin(t * 2.1) * 30
        self.vx, self.vy = (tx - self.rx) * 3, (ty - self.ry) * 3

    def physics(self, dt, game):
        l, b, w, h = self.area()
        self.rx = min(max(self.rx + self.vx * dt, 0), max(0, w - self.w))
        self.ry = min(max(self.ry + self.vy * dt, 40), max(40, h - self.h))

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        c = pb.COLOR[self.element]
        bob = 2 if int(self.anim_t * 6) % 2 else 0
        gfx.fill(x + 4, y - 4 + bob, w, h, (0, 0, 0, 60))
        gfx.fill(x, y + bob, w, h, WHITE if self.flash > 0 else c)
        gfx.frame(x, y + bob, w, h, (40, 40, 40), 2)
        for i in range(0, w, 8):                          # 뜯긴 아래 가장자리
            gfx.fill(x + i, y + bob - (4 if i % 16 else 0), 4, 4, c)
        gfx.symbol(chr(self.glyph), x + w / 2, y + h / 2 + bob, 20, WHITE)
        if self.diving > 0:
            gfx.frame(x - 3, y - 3 + bob, w + 6, h + 6, CLOSE_RED, 2)
        if self.immune_t > 0:
            gfx.text('무효', x + w / 2, y + h + 14, 13, (90, 90, 90), FONT_BOLD, align='center')
        if self.hp < self.max_hp:
            gfx.fill(x, y + h + 4, w, 4, (60, 60, 60))
            gfx.fill(x, y + h + 4, w * max(0, self.hp) / self.max_hp, 4, CLOSE_RED)
        gfx.pop_clip()


# ==================================================================== 보스: 폭주 팔레트
class Blob:
    """팔레트가 떨어뜨리는 물감 방울: 바닥에 닿으면 잠깐 웅덩이가 된다"""

    def __init__(self, win, x, y, element):
        self.win, self.x, self.y, self.element = win, x, y, element
        self.vy, self.dead, self.age, self.pool = -60.0, False, 0.0, 0.0
        self.value = 10

    def update(self, dt, game):
        self.age += dt
        if self.win not in game.wm.visible():
            self.dead = True
            return
        l, b, w, h = self.win.app.content
        if self.pool > 0:
            self.pool -= dt
            self.dead = self.pool <= 0
            return
        self.vy -= 1500 * dt
        self.y += self.vy * dt
        if self.y <= b:
            self.y, self.pool = b, 1.6

    def rect(self):
        if self.pool > 0:
            return self.x - 40, self.y, 80, 10
        return self.x - 10, self.y - 10, 20, 20

    def draw(self):
        gfx.push_clip(*self.win.app.content)
        c = pb.COLOR[self.element]
        if self.pool > 0:
            gfx.fill(self.x - 40, self.y, 80, 8, c)
            gfx.fill(self.x - 28, self.y + 8, 56, 4, c)
        else:
            gfx.fill(self.x - 8, self.y - 8, 16, 16, c)
            gfx.fill(self.x - 4, self.y + 8, 8, 6, c)
        gfx.pop_clip()


class Palette(Monster):
    """그림판 색 팔레트가 폭주했다. 공중에 떠서 창 배경색을 제멋대로 바꾼다.
    몸의 물감 칸 다섯 개가 약점: 무기 색과 배경색이 같을 때 그 색 칸만 부서진다. 다 부수면 쓰러진다.
    페인트통으로 배경을 다시 칠해 남은 칸 색으로 맞추는 게 요령"""
    boss = True
    title = '폭주 팔레트'
    w, h = 240, 160
    WELL_HP = 90
    contact_damage = 10

    def __init__(self, folder, rx, ry=0.0):
        super().__init__(folder, rx, ry)
        self.wells = {e: self.WELL_HP for e, c, n in pb.PAINTS}
        self.max_hp = self.hp = self.WELL_HP * len(self.wells)
        self.recolor_t, self.warn = 2.0, None       # 다음 색 바꾸기까지, 바꿀 색 (깜빡이는 예고)
        self.attack_t, self.state, self.timer = 2.5, 'float', 0.0
        self.sweep_y = None
        self.immune_t = 0.0
        self.placed = False

    @property
    def phase(self):
        return 2 if self.hp <= self.max_hp // 2 else 1

    def hit(self, damage, kind, from_x):
        """무기 색 = 배경색인 공격만, 그 색 칸을 깎는다 (노란 무기 + 노란 배경 = 노란 칸)"""
        e = pb.attack_element(kind)
        if e is None or e != pb.paint_of(self.win) or self.wells.get(e, 0) <= 0:
            self.immune_t = 0.5
            self.why = ('그 색 칸은 이미 부서졌다' if e and e == pb.paint_of(self.win) else
                        '무기 색과 배경색이 같아야 한다')
            sound.play('click')
            return
        self.wells[e] = max(0, self.wells[e] - damage)
        self.hp = sum(self.wells.values())
        self.flash = 0.12
        if self.wells[e] == 0:
            sound.play('boom')
            self.broke = e
        if self.hp <= 0:
            self.dead = True

    def update(self, dt, game):
        self.flash = max(0.0, self.flash - dt)
        self.immune_t = max(0.0, self.immune_t - dt)
        self.anim_t += dt
        self.stun = self.burn = self.slow = 0.0
        l, b, w, h = self.area()
        if not self.placed:
            self.rx, self.ry, self.placed = (w - self.w) / 2, h - self.h - 30, True
        if getattr(self, 'broke', None):
            game.effects.append(Popup(self.win, *self.center(), '%s 칸 파괴!' % pb.NAME[self.broke], pb.COLOR[self.broke], 22))
            game.impact(0.08, 0.3, 8)
            self.broke = None
        # 둥실둥실 좌우로
        self.rx = (w - self.w) / 2 + math.sin(self.anim_t * 0.7) * (w - self.w) * 0.42
        self.ry = max(0, h - self.h - 30 + math.sin(self.anim_t * 1.6) * 20)
        self.recolor(dt, game)
        self.attack(dt, game)

    def recolor(self, dt, game):
        self.recolor_t -= dt
        if self.warn is None and self.recolor_t <= 0.7:
            now = pb.paint_of(self.win)
            self.warn = random.choice([e for e, c, n in pb.PAINTS if e != now])
        if self.recolor_t <= 0:
            pb.set_paint(self.win, self.warn)
            x, y = self.center()
            game.effects.append(pb.Splash(self.win, x, y, pb.COLOR[self.warn]))
            sound.play('throw')
            self.warn = None
            lo, hi = (2.5, 5.0) if self.phase == 1 else (1.2, 3.0)
            self.recolor_t = random.uniform(lo, hi)     # 여러 빈도로 제멋대로

    def attack(self, dt, game):
        l, b, w, h = self.area()
        p = game.player
        if self.state == 'sweep':
            self.timer -= dt
            if self.timer <= 0:
                if p.win is self.win and abs(p.center()[1] - self.sweep_y) < 40:
                    game.hurt_player(18, self.center()[0])
                game.effects.append(Popup(self.win, l + w / 2, self.sweep_y + 30, '쓱-', (90, 90, 90), 22))
                self.state, self.sweep_y = 'float', None
            return
        self.attack_t -= dt
        if self.attack_t > 0:
            return
        self.attack_t = random.uniform(1.8, 3.0) / (1.3 if self.phase == 2 else 1)
        roll = random.random()
        if roll < 0.45:                                  # 물감 방울 비
            for i in range(4 + self.phase):
                x = l + random.uniform(0.05, 0.95) * w
                game.bullets.append(Blob(self.win, x, b + h - 10 - random.uniform(0, 80),
                                         random.choice([e for e, c, n in pb.PAINTS])))
            sound.play('shoot')
        elif roll < 0.75 and p.win is self.win:          # 붓질: 포인터 높이를 가로로 쓸어 버린다 (예고 0.8초)
            self.state, self.timer, self.sweep_y = 'sweep', 0.8, p.center()[1]
        else:                                            # 리본 아이콘 부르기
            alive = sum(1 for m in game.monsters if isinstance(m, FlyIcon) and m.folder is self.folder and not m.dead)
            for _ in range(min(2, 4 - alive)):
                e = random.choice([e for e, v in self.wells.items() if v > 0] or ['fire'])
                game.monsters.append(FlyIcon(self.folder, random.uniform(0, w - 44), h * 0.5, e))
            sound.play('notify')

    # ---------------------------------------------------------------- 생김새 (4px 도트)
    GW, GH = 60, 40                     # 몸 칸 수 (한 칸 = 4px)
    WOOD = {'o': (70, 40, 20), 'h': (238, 204, 150), 'b': (206, 160, 100), 's': (164, 116, 64), 'g': (184, 136, 80)}
    WELLS = [(16, 29), (26, 33), (37, 33), (47, 29), (53, 20)]       # 물감 칸 자리 (칸 좌표, 아래가 0)
    _runs = None

    @classmethod
    def body_runs(cls):
        """팔레트 판 모양을 한 번만 계산해 둔다: (행, 시작 칸, 끝 칸, 종류) 가로 줄들
        종류: o 테두리 · h 밝은 면 · b 바탕 · s 그늘 · g 나뭇결"""
        if cls._runs is not None:
            return cls._runs
        gw, gh = cls.GW, cls.GH

        def inside(c, r):
            dx, dy = (c + 0.5 - gw / 2) / (gw / 2 - 0.5), (r + 0.5 - gh / 2) / (gh / 2 - 0.5)
            if dx * dx + dy * dy > 1:
                return False
            if (c - 11) ** 2 + (r - 21) ** 2 < 4.2 ** 2:          # 엄지 구멍
                return False
            if (c - 2) ** 2 + (r - 6) ** 2 < 8.5 ** 2:            # 왼쪽 아래 홈 (팔레트 모양)
                return False
            return True

        runs = []
        for r in range(gh):
            row = []
            for c in range(gw):
                if not inside(c, r):
                    row.append(None)
                    continue
                if not all(inside(c + dc, r + dr) for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    k = 'o'
                else:
                    nx, ny = (c - gw / 2) / gw, (r - gh / 2) / gh
                    light = -nx * 0.8 + ny * 1.2              # 왼쪽 위가 밝다
                    k = 'h' if light > 0.38 else 's' if light < -0.34 else 'b'
                    if k == 'b' and (r * 7 + c // 9) % 11 == 0:
                        k = 'g'                                 # 나뭇결
                row.append(k)
            c = 0
            while c < gw:
                if row[c] is None:
                    c += 1
                    continue
                c0, k = c, row[c]
                while c < gw and row[c] == k:
                    c += 1
                runs.append((r, c0, c, k))
        cls._runs = runs
        return runs

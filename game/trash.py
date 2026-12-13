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
            sound.play('splash')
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

    def well_pos(self, i):
        x, y, w, h = self.rect()
        c, r = self.WELLS[i]
        return x + c * 4 + 2, y + r * 4 + 2

    def draw(self):
        gfx.push_clip(*self.area())
        x, y, w, h = self.rect()
        x, y = int(x) // 4 * 4, int(y) // 4 * 4
        l, b, aw, ah = self.area()
        if self.sweep_y is not None and int(self.anim_t * 12) % 2:
            gfx.fill(l, self.sweep_y - 36, aw, 72, (200, 40, 40, 70))
            gfx.frame(l, self.sweep_y - 36, aw, 72, (200, 40, 40), 2)
        # 바닥 그림자
        sw = int(w * 0.7 * (1 - min(0.4, (y - b) / 900)))
        for i in range(3):
            gfx.fill(x + w / 2 - sw / 2 + i * 12, b + 2 + i * 4, sw - i * 24, 4, (0, 0, 0, 50))
        rage = self.phase == 2
        warn = pb.COLOR[self.warn] if self.warn and int(self.anim_t * 10) % 2 else None
        wood = dict(self.WOOD)
        if self.flash > 0:
            wood = {k: WHITE for k in wood}
        elif rage:                                          # 화가 나면 판이 붉게 달아오른다
            k = 0.5 + 0.5 * math.sin(self.anim_t * 8)
            wood = {key: (min(255, c[0] + int(40 * k)), c[1], c[2]) for key, c in wood.items()}
        if warn:
            wood['o'] = warn                                # 다음에 칠할 색으로 테두리가 깜빡인다
        for r, c0, c1, k in self.body_runs():
            gfx.fill(x + c0 * 4, y + r * 4, (c1 - c0) * 4, 4, wood[k])
        self.draw_brush(x, y)
        for i, (e, c, n) in enumerate(pb.PAINTS):
            self.draw_well(i, e, c)
        if self.immune_t > 0:
            gfx.text(getattr(self, 'why', ''), x + w / 2, y + h + 18, 13, (60, 60, 60), FONT_BOLD, align='center')
        gfx.pop_clip()

    def draw_well(self, i, e, c):
        wx, wy = self.well_pos(i)
        wx, wy = int(wx) // 4 * 4, int(wy) // 4 * 4
        if self.wells[e] <= 0:                              # 부서진 칸: 말라붙은 구멍과 금
            for dx, dy in ((-8, 0), (-4, 4), (0, 0), (4, -4), (8, 4), (-4, -8), (0, -4)):
                gfx.fill(wx + dx - 2, wy + dy - 2, 4, 4, (60, 36, 18))
            gfx.fill(wx - 12, wy - 2, 4, 4, tuple(v // 2 for v in c))
            gfx.fill(wx + 8, wy + 8, 4, 4, tuple(v // 2 for v in c))
            return
        on = pb.paint_of(self.win) == e
        dark = tuple(int(v * 0.55) for v in c)
        grow = 4 if on and int(self.anim_t * 6) % 2 else 0
        for row in range(-4, 5):                            # 울퉁불퉁한 물감 덩어리 (가장자리 칸은 어둡게)
            half = int((4.6 + (0.6 if (row + i) % 3 == 0 else 0)) ** 2 - row * row) if abs(row) <= 4 else -1
            if half < 0:
                continue
            half = int(half ** 0.5)
            gfx.fill(wx - half * 4 - 4 - grow, wy + row * 4 - 2, (half * 2 + 2) * 4 + 2 * grow, 4, dark)
            if half > 0:
                gfx.fill(wx - half * 4 - grow, wy + row * 4 - 2, half * 2 * 4 + 2 * grow, 4, c)
        gfx.fill(wx - 8, wy + 6, 8, 4, WHITE)               # 반짝이
        gfx.fill(wx - 4, wy + 10, 4, 4, (255, 255, 255, 160))
        drip = int((self.anim_t * 2 + i * 0.37) % 1.0 * 6)  # 아래로 흘러내리는 방울
        gfx.fill(wx + 4, wy - 18, 4, 4 + drip * 2, c)
        if drip >= 4:
            gfx.fill(wx + 4, wy - 26 - (drip - 4) * 8, 4, 4, c)
        k = self.wells[e] / self.WELL_HP                    # 남은 양: 위에 작은 막대
        gfx.fill(wx - 16, wy + 22, 32, 4, (40, 30, 20))
        gfx.fill(wx - 16, wy + 22, int(32 * k) // 4 * 4 or 4, 4, c)
        if on:
            gfx.frame(wx - 24, wy - 24, 48, 52, WHITE, 2)

    def draw_brush(self, x, y):
        """판에 꽂힌 붓: 자루는 나무, 털은 지금 배경색으로 젖어 있다"""
        e = pb.paint_of(self.win)
        tip = pb.COLOR[e] if e else (240, 240, 240)
        wob = int(math.sin(self.anim_t * 5) * 1)
        for i in range(12):                                 # 자루 (오른쪽 아래로 비스듬히)
            gfx.fill(x + (44 + i) * 4, y + (6 - i // 2 + wob) * 4 - 4, 8, 8, (120, 70, 30) if i % 4 else (90, 50, 20))
        gfx.fill(x + 40 * 4, y + 8 * 4, 12, 8, (190, 190, 200))     # 쇠고리
        for i in range(4):
            gfx.fill(x + (37 - i) * 4, y + (9 + (i % 2)) * 4, 8, 8, tip)



# ==================================================================== 진행
quest = None                    # 지금 진행 중인 Quest (탐색기가 흰 폴더를 보일지 묻는다)


def visible(node):
    return quest is not None and quest.revealed(node)


class Quest:
    """Section('trash')이 매 프레임 부른다"""

    def __init__(self):
        self.tool = fs.Node(TOOL_NAME, fs.FILE, icon='paint')
        self.tool.origin = fs.ROOT.children[7].children[0]              # C:\Program Files
        fs.TRASH.add(self.tool)
        self.unlocked = False
        self.folders = []
        prev = fs.TRASH
        origin = fs.DESKTOP_FOLDER
        for name, color, mobs, hint in STAGES:
            node = ghost_folder(name, origin)
            node.paint, node.stage = color, len(self.folders)
            prev.add(node)
            self.folders.append(node)
            prev, origin = node, node
        self.room = ghost_folder(BOSS_ROOM, prev)
        self.room.paint = 'heavy'
        prev.add(self.room)
        self.spawned = set()
        self.cleared = set()
        self.boss = None
        self.done = False

    def revealed(self, node):
        """그 흰 폴더가 보이고 열 수 있는가"""
        parent = node.parent
        if parent is fs.TRASH:
            return getattr(parent, 'paint', None) is not None
        stage = getattr(parent, 'stage', None)
        if stage is None:
            return True
        return stage in self.cleared and getattr(parent, 'paint', None) == STAGES[stage][3]

    def update(self, game):
        import paint
        import toast
        if not self.unlocked and self.tool.parent is not fs.TRASH:
            self.unlocked = True
            paint.Paint.bucket_ready = True
            sound.play('usb')
            toast.show('그림판에 새 도구가 생겼습니다', '그림판 툴바의 페인트통 아이콘을 공격 모드로 뜯으세요.',
                       '우클릭을 꾹: 색 고르기   좌클릭: 창 배경 칠하기', icon='paint')
        from level import window_for
        for node in self.folders:
            win = window_for(node, game.wm)
            if win is None:
                continue
            if node.stage not in self.spawned:
                self.spawned.add(node.stage)
                l, b, w, h = win.app.content
                for i, e in enumerate(STAGES[node.stage][2]):
                    game.monsters.append(FlyIcon(node, 60 + (i * 157) % max(1, int(w - 120)), h * 0.45 + (i % 3) * 60, e))
                game.section.hint('stage%d' % node.stage, '리본 아이콘들이 뜯겨 날아다닌다',
                                  '무기 색 · 배경색 · 몸 색이 모두 같을 때만 맞습니다. 페인트통(R)으로 배경을 맞춰 가며 잡으세요.',
                                  '색칠된 창에서는 그림 무기가 원거리 공격도 함께 쏩니다.')
            if node.stage in self.spawned and node.stage not in self.cleared:
                if not any(isinstance(m, FlyIcon) and m.folder is node and not m.dead for m in game.monsters):
                    self.cleared.add(node.stage)
                    hint = STAGES[node.stage][3]
                    note = fs.Node('메모.txt', fs.FILE, lines=['다음 문은 %s 바탕에서만 보인다.' % pb.NAME[hint]])
                    node.add(note)
                    sound.play('ding')
                    toast.show('다음 흰 폴더의 단서', '"다음 문은 %s 바탕에서만 보인다."' % pb.NAME[hint], icon='notepad')
        if self.boss is None:
            win = window_for(self.room, game.wm)
            if win is not None:
                l, b, w, h = win.app.content
                self.boss = Palette(self.room, (w - Palette.w) / 2, max(0, h - Palette.h - 30))
                game.monsters.append(self.boss)
                game.impact(0.1, 0.5, 10)
                toast.show('폭주 팔레트', '창 배경색을 제멋대로 바꿉니다. 무기 색과 배경색이 같을 때 그 색 칸만 부서집니다.',
                           '페인트통으로 남은 칸 색을 직접 칠하세요.', icon='paint')
        elif self.boss.dead and not self.done:
            self.done = True
            unlock_usb()
            return True
        return False


def unlock_usb():
    usb = next(n for n in fs.ROOT.children if n.kind == fs.DRIVE and n.custom_icon == 'usb')
    usb.locked = False
    if not usb.children:
        usb.add(fs.Node('탈출구.txt', fs.FILE, lines=['이 드라이브로 나가려면 크기를 줄여야 한다.',
                                                    '압축된 포인터만 통과할 수 있다. (.zip)']))
        usb.add(fs.Node('pointer_home', children=[]))


def open_ghost(node):
    """흰 폴더를 열면 복원된다 (휴지통에 있던 첫 폴더는 원래 자리로 나온다)"""
    if node.parent is fs.TRASH:
        fs.restore(node)
    node.ghost = False
    return node

# 설정 앱 · 작업 표시줄 팝업이 같이 쓰는 부품: 켬/끔 스위치, 슬라이더, 단추, 라디오.
# 그리면서 누를 자리를 등록하고(zone), 마우스 입력은 마지막으로 그린 자리를 보고 처리한다.
import gfx
import settings
from config import *


def g(code):
    """Segoe MDL2 Assets 기호 번호 → 글자"""
    return chr(code)


def inside(mx, my, r):
    l, b, w, h = r
    return l <= mx < l + w and b <= my < b + h


class Hot:
    def __init__(self):
        self.zones = []                # (사각형, 할 일, 슬라이더면 (왼쪽, 폭, 최소, 최대))
        self.mouse = None
        self.drag = None
        self.clip = None               # 이 사각형 밖은 눌러지지 않는다 (스크롤 영역)

    def begin(self):
        self.zones = []
        self.clip = None

    def _cut(self, rect):
        if self.clip is None:
            return rect
        l, b, w, h = rect
        cl, cb, cw, ch = self.clip
        nl, nb = max(l, cl), max(b, cb)
        return nl, nb, max(0, min(l + w, cl + cw) - nl), max(0, min(b + h, cb + ch) - nb)

    def zone(self, rect, fn, slide=None):
        """누를 자리를 등록한다. 마우스가 올라와 있으면 True"""
        rect = self._cut(rect)
        self.zones.append((rect, fn, slide))
        return self.over(rect)

    def over(self, rect):
        return self.mouse is not None and inside(*self.mouse, rect)

    # ---------------------------------------------------------------- 입력
    def press(self, mx, my):
        """눌린 것이 있으면 True"""
        self.mouse = (mx, my)
        for rect, fn, slide in reversed(self.zones):
            if inside(mx, my, rect):
                if slide:
                    self.drag = (fn, slide)
                    self.slide(mx)
                else:
                    fn()
                return True
        return False

    def slide(self, mx):
        fn, (l, w, lo, hi) = self.drag
        k = min(1.0, max(0.0, (mx - l) / w))
        fn(int(round(lo + (hi - lo) * k)))

    def move(self, mx, my):
        self.mouse = None if mx is None else (mx, my)
        if self.drag and mx is not None:
            self.slide(mx)

    def release(self):
        self.drag = None

    # ---------------------------------------------------------------- 부품
    def slider(self, l, cy, w, value, lo, hi, setter, fg=BLACK, line=(150, 150, 150)):
        rect = (l - 6, cy - 14, w + 12, 28)
        hot = self.zone(rect, setter, (l, w, lo, hi)) or (self.drag is not None and self.drag[1][0] == l)
        x = l + w * (value - lo) / (hi - lo)
        c = settings.accent()
        gfx.fill(l, cy - 1, w, 2, line)
        gfx.fill(l, cy - 1, x - l, 2, c)
        gfx.round_rect(x - 4, cy - 12, 8, 24, 4, fg if hot else c)

    def toggle(self, l, cy, on, fn, fg=BLACK):
        """윈도우 10 스위치 (44x20) + 켬/끔"""
        rect = (l, cy - 12, 100, 24)
        hot = self.zone(rect, fn)
        bg = settings.accent()
        if on:
            gfx.round_rect(l, cy - 10, 44, 20, 10, settings.accent_light() if hot else bg)
            gfx.circle(l + 33, cy, 5, WHITE)
        else:
            gfx.round_rect(l, cy - 10, 44, 20, 10, fg)
            inner = (235, 235, 235) if sum(fg) < 380 else (45, 45, 45)
            gfx.round_rect(l + 2, cy - 8, 40, 16, 8, inner)
            gfx.circle(l + 11, cy, 5, fg)
        gfx.text('켬' if on else '끔', l + 56, cy, 14, fg)

    def button(self, l, b, w, label, fn, dark=False, accent=False, h=32, enabled=True):
        rect = (l, b, w, h)
        hot = self.zone(rect, fn) if enabled else False
        if accent:
            bg, fg = settings.accent_light() if hot else settings.accent(), WHITE
        else:
            bg = (85, 85, 85) if dark else (204, 204, 204)
            if hot:
                gfx.frame(l - 2, b - 2, w + 4, h + 4, (130, 130, 130), 2)
            fg = WHITE if dark else BLACK
        gfx.fill(l, b, w, h, bg)
        gfx.text(label, l + w / 2, b + h / 2, 14, fg if enabled else (140, 140, 140), align='center')

    def radio(self, l, cy, label, on, fn, fg=BLACK, bg=WHITE):
        hot = self.zone((l, cy - 14, 40 + gfx.text_width(label, 14), 28), fn)
        c = settings.accent() if on else fg
        gfx.circle(l + 10, cy, 10, c)
        gfx.circle(l + 10, cy, 8, bg)
        if on or hot:
            gfx.circle(l + 10, cy, 5, fg if on else (160, 160, 160))
        gfx.text(label, l + 30, cy, 14, fg)

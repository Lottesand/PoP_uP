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

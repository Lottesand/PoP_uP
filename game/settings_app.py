# 윈도우 10 설정 앱: 홈(범주 타일) → 왼쪽 탐색 + 오른쪽 내용. 여기서 바꾸는 값이 곧 게임 설정이다.
import time

import display
import fs
import gfx
import settings
import shell
import sound
import toast
import uiblocks
from apps import App, APPS
from context_menu import Item
from ui import Hot, g
from config import *

NAV_W = 300
# 범주 → (이름, 설명, 기호)
CATEGORIES = {
    'system': ('시스템', '디스플레이, 소리, 알림, 전원', 0xE770),
    'devices': ('장치', '마우스, 키보드', 0xE772),
    'network': ('네트워크 및 인터넷', '이더넷, 상태', 0xE774),
    'personal': ('개인 설정', '배경, 색, 시작', 0xE771),
    'apps': ('앱', '앱 및 기능', 0xE71D),
    'accounts': ('계정', '사용자 정보, 로그인', 0xE77B),
    'timelang': ('시간 및 언어', '날짜, 언어', 0xE775),
    'gaming': ('게임', '화면 효과, FPS 표시', 0xE7FC),
    'ease': ('접근성', '조준선, 화면 흔들림', 0xE776),
    'update': ('업데이트 및 보안', 'Windows 업데이트, 복구', 0xE777),
}
# 페이지 → (범주, 이름, 기호)
PAGES = {
    'display': ('system', '디스플레이', 0xE7F4), 'sound': ('system', '소리', 0xE767),
    'notify': ('system', '알림 및 작업', 0xE91C), 'focus': ('system', '집중 지원', 0xE708),
    'power': ('system', '전원 및 절전', 0xE7E8), 'storage': ('system', '저장소', 0xEDA2),
    'about': ('system', '정보', 0xE946),
    'devices': ('devices', '연결된 장치', 0xE702), 'mouse': ('devices', '마우스', 0xE962),
    'keyboard': ('devices', '키보드', 0xE765),
    'net': ('network', '상태', 0xE774),
    'background': ('personal', '배경', 0xE91B), 'colors': ('personal', '색', 0xE790),
    'lockscreen': ('personal', '잠금 화면', 0xE72E), 'start': ('personal', '시작', 0xE8FC),
    'taskbar': ('personal', '작업 표시줄', 0xE75B),
    'appsfeat': ('apps', '앱 및 기능', 0xE71D),
    'account': ('accounts', '사용자 정보', 0xE77B),
    'time': ('timelang', '날짜 및 시간', 0xE775), 'language': ('timelang', '언어', 0xE8C1),
    'game': ('gaming', '게임 화면', 0xE7FC),
    'crosshair': ('ease', '조준선', 0xE8B0), 'motion': ('ease', '화면 효과', 0xE790),
    'update': ('update', 'Windows 업데이트', 0xE777), 'security': ('update', 'Windows 보안', 0xEA18),
    'recovery': ('update', '복구', 0xE81C),
}


def first_page(cat):
    return next(p for p, (c, name, code) in PAGES.items() if c == cat)


def res_label(r):
    return '%d × %d%s' % (r[0], r[1], ' (권장)' if tuple(r) == (W, H) else '')


class Settings(App):
    group = key = 'settings'
    title, icon = '설정', 'settings'
    size = (1100, 720)
    min_size = (760, 460)

    def __init__(self):
        self.page = None               # None = 홈
        self.hot = Hot()
        self.scroll, self.content_h, self.view_h = 0, 0, 0
        self.checking = 0.0            # 업데이트 확인을 누른 시각
        self.scrollbar = (0, 0, 0, 0)

    # ---------------------------------------------------------------- 입력
    def go(self, page):
        self.page = page if page in PAGES else None
        self.scroll = 0

    def mouse_down(self, mx, my, now):
        self.hot.press(mx, my)

    def mouse_move(self, mx, my):
        self.hot.move(mx, my)

    def mouse_drag(self, mx, my):
        self.hot.move(mx, my)

    def mouse_up(self, mx, my):
        if self.hot.drag and self.page == 'sound':
            sound.play('ding')
        self.hot.release()

    def wheel(self, dy):
        self.scroll = max(0, min(max(0, self.content_h - self.view_h), self.scroll - dy * 60))

    def ladders(self):
        return [self.scrollbar] if self.page and self.content_h > self.view_h else []

    # ---------------------------------------------------------------- 그리기
    def draw(self, l, b, w, h, active):
        dark = settings.get('dark_app')
        self.dark = dark
        self.bg, self.fg, self.dim = ((0, 0, 0), WHITE, (160, 160, 160)) if dark else (WHITE, BLACK, (105, 105, 105))
        self.side = (31, 31, 31) if dark else (230, 230, 230)
        gfx.fill(l, b, w, h, self.bg)
        self.hot.begin()
        if self.page is None:
            self.draw_home(l, b, w, h)
        else:
            self.draw_page(l, b, w, h)

    def draw_home(self, l, b, w, h):
        top = b + h
        gfx.text('Windows 설정', l + w / 2, top - 46, 26, self.fg, FONT_SEMILIGHT, align='center')
        cols = max(2, min(4, int(w // 260)))
        cw, ch = 250, 100
        x0 = l + (w - cols * cw) / 2
        for i, (cat, (name, desc, code)) in enumerate(CATEGORIES.items()):
            x, y = x0 + (i % cols) * cw, top - 100 - (i // cols + 1) * ch
            rect = (x + 4, y + 4, cw - 8, ch - 8)
            if self.hot.zone(rect, lambda c=cat: self.go(first_page(c))):
                gfx.frame(*rect, self.dim, 2)
            gfx.symbol(g(code), x + 36, y + ch / 2, 26, settings.accent())
            gfx.text(name, x + 68, y + ch / 2 + 12, 14, self.fg)
            gfx.text(desc, x + 68, y + ch / 2 - 10, 12, self.dim)
            uiblocks.add('cat:' + cat, *rect)

    def draw_page(self, l, b, w, h):
        top = b + h
        cat, title, code = PAGES[self.page]
        nav = min(NAV_W, w * 0.36)
        gfx.fill(l, b, nav, h, self.side)
        rows = [('home', '홈', 0xE80F)] + [(p, n, c) for p, (k, n, c) in PAGES.items() if k == cat]
        for i, (key, name, icon) in enumerate(rows):
            y = top - 20 - (i + 1) * 42 - (44 if i else 0)
            rect = (l, y, nav, 42)
            if self.hot.zone(rect, lambda k=key: self.go(None if k == 'home' else k)) or key == self.page:
                gfx.fill(*rect, self.fg + (22,))
            if key == self.page:
                gfx.fill(l, y + 8, 4, 26, settings.accent())
            gfx.symbol(g(icon), l + 28, y + 21, 16, self.fg)
            gfx.text(name, l + 54, y + 21, 14, self.fg)
            uiblocks.add('nav:' + key, l + 8, y + 2, nav - 16, 38)
        gfx.text(CATEGORIES[cat][0], l + 18, top - 84, 15, self.fg, FONT_BOLD)
        # 오른쪽 내용 (스크롤)
        x, cw = l + nav, w - nav
        area = (x, b, cw, h)
        gfx.push_clip(*area)
        self.hot.clip = area
        self.x, self.w = x + 28, cw - 72
        self.y = top - 46 + self.scroll
        start = self.y
        gfx.text(title, self.x, self.y, 26, self.fg, FONT_SEMILIGHT)
        self.y -= 46
        getattr(self, 'page_' + self.page)()
        self.content_h, self.view_h = start - self.y + 80, h
        self.scroll = max(0, min(max(0, self.content_h - h), self.scroll))
        self.hot.clip = None
        gfx.pop_clip()
        self.scrollbar = (l + w - 17, b, 17, h)
        if self.content_h > h:
            gfx.fill(*self.scrollbar, self.side)
            bar = max(30, h * h / self.content_h)
            gfx.fill(l + w - 13, top - bar - (h - bar) * self.scroll / (self.content_h - h), 9, bar, (150, 150, 150))

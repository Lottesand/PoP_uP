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
            sound.play('beep')                 # 음량을 놓으면 윈도우 기본 경고음으로 크기를 들려준다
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

    # ---------------------------------------------------------------- 줄 부품 (self.y를 내려가며 그린다)
    def head(self, s):
        self.y -= 14
        gfx.text(s, self.x, self.y, 19, self.fg, FONT_SEMILIGHT)
        self.y -= 34

    def para(self, s, dim=True):
        for ln in gfx.wrap(s, self.w, 13, max_lines=4):
            gfx.text(ln, self.x, self.y, 13, self.dim if dim else self.fg)
            self.y -= 22
        self.y -= 6

    def switch(self, label, key, fn=None):
        gfx.text(label, self.x, self.y, 14, self.fg)
        self.y -= 28
        uiblocks.add('switch:' + key, self.x, self.y - 13, 90, 26)
        self.hot.toggle(self.x, self.y, settings.get(key), fn or (lambda: settings.toggle(key)), self.fg)
        self.y -= 38

    def slide(self, label, key, lo=0, hi=100, setter=None, unit=''):
        gfx.text(label, self.x, self.y, 14, self.fg)
        self.y -= 30
        sw = min(320, self.w - 70)
        self.hot.slider(self.x, self.y, sw, settings.get(key), lo, hi, setter or (lambda v: settings.set(key, v)),
                        self.fg, self.dim)
        gfx.text('%d%s' % (settings.get(key), unit), self.x + sw + 20, self.y, 16, self.fg)
        self.y -= 40

    def combo(self, label, value, options, pick, key):
        """options: [(값, 이름)]. 누르면 목록(메뉴)이 펼쳐진다"""
        gfx.text(label, self.x, self.y, 14, self.fg)
        self.y -= 34
        cw = min(320, self.w)
        rect = (self.x, self.y - 16, cw, 32)
        name = next((n for v, n in options if v == value), str(value))

        def openlist():
            shell.show_menu([Item(n, lambda v=v: pick(v), bold=v == value) for v, n in options],
                            rect[0], rect[1])

        hot = self.hot.zone(rect, openlist)
        gfx.fill(*rect, self.bg)
        gfx.frame(*rect, self.fg if hot else self.dim, 2)
        gfx.text(name, self.x + 10, self.y, 14, self.fg)
        gfx.symbol(g(0xE70D), self.x + cw - 18, self.y, 11, self.fg)
        uiblocks.add('combo:' + key, *rect)
        self.y -= 44

    def radios(self, label, key, options):
        gfx.text(label, self.x, self.y, 14, self.fg)
        self.y -= 32
        for v, name in options:
            self.hot.radio(self.x, self.y, name, settings.get(key) == v, lambda v=v: settings.set(key, v),
                           self.fg, self.bg)
            self.y -= 34
        self.y -= 4

    def button(self, label, fn, accent=False, w=None):
        bw = w or max(120, gfx.text_width(label, 14) + 36)
        self.hot.button(self.x, self.y - 20, bw, label, fn, self.dark, accent)
        uiblocks.add('button:' + label, self.x, self.y - 20, bw, 32)
        self.y -= 50

    def swatches(self, key, colors):
        size, per = 44, max(4, int(min(self.w, 400) // 48))
        for i, c in enumerate(colors):
            x, y = self.x + (i % per) * 48, self.y - 36 - (i // per) * 48
            rect = (x, y, size, size)
            if self.hot.zone(rect, lambda c=c: settings.set(key, list(c))):
                gfx.frame(x - 2, y - 2, size + 4, size + 4, self.dim, 2)
            gfx.fill(*rect, c)
            if tuple(settings.get(key)) == c:
                gfx.frame(*rect, self.fg, 2)
                gfx.symbol(g(0xE73E), x + size / 2, y + size / 2, 14, WHITE)
        self.y -= ((len(colors) - 1) // per + 1) * 48 + 14

    def rows(self, pairs):
        for k, v in pairs:
            gfx.text(k, self.x, self.y, 13, self.fg)
            gfx.text(v, self.x + 170, self.y, 13, self.dim)
            self.y -= 24
        self.y -= 10

    # ---------------------------------------------------------------- 시스템
    def page_display(self):
        self.head('밝기 및 색')
        self.slide('기본 제공 디스플레이의 밝기 변경', 'brightness', 20)
        self.switch('야간 모드', 'night_light')
        if settings.get('night_light'):
            self.slide('야간 모드 강도', 'night_strength')
        self.head('배율 및 레이아웃')
        cur = tuple(settings.get('resolution'))
        self.combo('디스플레이 해상도', cur, [(r, res_label(r)) for r in display.available()],
                   lambda r: shell.change_display('resolution', list(r)), 'resolution')
        self.para('게임 창의 크기가 고른 해상도로 바뀝니다.')
        self.switch('전체 화면', 'fullscreen',
                    lambda: shell.change_display('fullscreen', not settings.get('fullscreen')))

    def page_sound(self):
        self.head('출력')
        self.slide('마스터 볼륨', 'volume', setter=sound.set_volume)
        self.switch('음 소거', 'mute')
        self.head('앱 볼륨')
        self.slide('시스템 소리', 'vol_system')
        self.slide('PoP_uP (게임 효과음)', 'vol_game')
        self.button('테스트', lambda: sound.play('notify'))

    def page_notify(self):
        self.head('알림')
        self.switch('앱 및 다른 보낸 사람의 알림 받기', 'notify')
        self.switch('알림에 소리 재생 허용', 'notify_sound')
        self.button('알림 시험', lambda: toast.show('알림 시험', '알림이 이렇게 보입니다.', icon='settings'))

    def page_focus(self):
        self.para('게임에 집중할 수 있도록 알림을 화면에 띄우지 않고 알림 센터로 바로 보냅니다.')
        self.switch('집중 지원', 'focus_assist')

    def page_power(self):
        self.combo('다음 시간이 경과하면 PC를 절전 상태로 전환', settings.get('screen_off'),
                   [(0, '안 함'), (1, '1분'), (3, '3분'), (5, '5분'), (10, '10분'), (30, '30분')],
                   lambda v: settings.set('screen_off', v), 'screen_off')
        self.para('절전 중에는 게임이 멈춥니다. 아무 키나 누르면 잠금 화면이 나옵니다.')
        import power_mode
        self.button('지금 절전', lambda: power_mode.start('sleep'))

    def page_storage(self):
        def count(node):
            return 1 + sum(count(c) for c in node.children)
        self.head('로컬 디스크 (C:)')
        groups = [('문서', fs.DOCUMENTS), ('바탕 화면', fs.DESKTOP_FOLDER), ('사진', fs.PICTURES),
                  ('다운로드', fs.DOWNLOADS), ('휴지통', fs.TRASH)]
        total = max(1, max(count(n) - 1 for name, n in groups))
        for name, node in groups:
            n = count(node) - 1
            gfx.text(name, self.x, self.y, 14, self.fg)
            gfx.text('항목 %d개' % n, self.x + min(400, self.w), self.y, 13, self.dim, align='right')
            self.y -= 20
            gfx.fill(self.x, self.y - 4, min(400, self.w), 8, self.side)
            gfx.fill(self.x, self.y - 4, min(400, self.w) * n / total, 8, settings.accent())
            self.y -= 32

    def page_about(self):
        self.head('장치 사양')
        self.rows([('장치 이름', 'POP-UP-PC'), ('프로세서', 'Pointer(TM) i7 CPU'), ('설치된 RAM', '16.0GB'),
                   ('시스템 종류', '64비트 운영 체제, x64 기반 프로세서'),
                   ('게임 화면', '%d × %d (표시: %d × %d)' % ((W, H) + display.window_size()))])
        self.head('Windows 사양')
        self.rows([('에디션', 'Windows 10 Pro'), ('버전', '22H2'), ('OS 빌드', '19045.5247')])

    # ---------------------------------------------------------------- 장치 · 네트워크
    def page_devices(self):
        self.head('마우스, 키보드 및 펜')
        self.rows([('마우스', '연결됨'), ('키보드', '연결됨'), ('USB 드라이브 (E:)', '사용 중')])

    def page_mouse(self):
        self.para('Shift OFF: 창 · 아이콘 · 메뉴를 다루는 보통 마우스', False)
        self.para('Shift ON: 좌클릭 공격 / 집기, 우클릭 던지기 / 대쉬', False)
        self.slide('조준선 크기', 'crosshair', 50, 250, unit='%')

    def page_keyboard(self):
        self.head('포인터 조작')
        self.rows([('A / D', '이동'), ('W / S', '스크롤바 오르내리기'), ('Space', '점프 (공중에서 한 번 더)'),
                   ('Shift', '공격 모드 전환'), ('E', '무기 버리기'), ('Q', '먹어서 HP 회복')])
        self.head('Windows 단축키')
        self.rows([('Win', '시작 메뉴'), ('Win + I', '설정'), ('Win + E', '파일 탐색기'), ('Win + D', '바탕 화면 보기'),
                   ('Win + A', '알림 센터'), ('Win + S', '검색'), ('Win + Tab', '작업 보기'), ('Alt + Tab', '창 전환'), ('Win + Shift + S', '화면 캡처 (그림 무기)')])

    def page_net(self):
        online = APPS['browser'].online
        self.head('네트워크 상태')
        gfx.symbol(g(0xE7F4), self.x + 30, self.y - 20, 40, self.fg)
        gfx.symbol(g(0xE73E if online else 0xE711), self.x + 110, self.y - 20, 20,
                   settings.accent() if online else CLOSE_RED)
        gfx.symbol(g(0xE774), self.x + 190, self.y - 20, 40, self.fg)
        self.y -= 80
        self.para('인터넷에 연결되어 있습니다.' if online else '인터넷에 연결되어 있지 않습니다.', False)
        self.para('' if online else '인터넷 차단기가 연결을 막고 있습니다. 문서 폴더 어딘가에 있는 차단기를 찾아야 합니다.')

    # ---------------------------------------------------------------- 개인 설정
    def page_background(self):
        pw = min(320, self.w)
        ph = pw * 9 / 16
        from desktop import draw_wallpaper
        draw_wallpaper(self.x, self.y - ph, pw, ph)
        self.y -= ph + 30
        self.combo('배경', settings.get('bg_kind'), [('picture', '사진'), ('color', '단색')],
                   lambda v: settings.set('bg_kind', v), 'bg')
        if settings.get('bg_kind') == 'color':
            gfx.text('배경색 선택', self.x, self.y, 14, self.fg)
            self.y -= 24
            self.swatches('bg_color', settings.ACCENTS + [(0, 0, 0), (45, 125, 154), (135, 100, 184), (122, 117, 116)])

    def page_colors(self):
        self.radios('기본 Windows 모드 선택 (작업 표시줄 · 시작)', 'dark_shell', [(False, '밝게'), (True, '어둡게')])
        self.radios('기본 앱 모드 선택 (설정)', 'dark_app', [(False, '밝게'), (True, '어둡게')])
        self.switch('투명 효과', 'transparency')
        self.head('테마 컬러 선택')
        self.swatches('accent', settings.ACCENTS)
        self.switch('시작, 작업 표시줄 및 알림 센터에 테마 컬러 표시', 'accent_shell')

    def page_lockscreen(self):
        self.para('잠금 화면과 로그인 화면에는 바탕 화면과 같은 배경이 나옵니다.')
        import power_mode
        self.button('잠금 화면 보기', power_mode.lock)

    def page_start(self):
        self.switch('시작 메뉴에서 앱 목록 표시', 'start_apps')
        self.switch('시작 메뉴에 타일 표시', 'start_tiles')

    def page_taskbar(self):
        self.combo('검색', settings.get('search_mode'),
                   [('hidden', '숨김'), ('icon', '검색 아이콘 표시'), ('box', '검색 상자 표시')],
                   lambda v: settings.set('search_mode', v), 'search')
        self.switch('작업 보기 단추 표시', 'taskview_button')
        self.switch('시계에 초 표시', 'clock_seconds')

    # ---------------------------------------------------------------- 앱 · 계정 · 시간
    def page_appsfeat(self):
        from start_menu import LIST
        for key, name, icon in LIST:
            if not name:
                continue
            rect = (self.x, self.y - 24, min(480, self.w), 48)
            if self.hot.zone(rect, lambda k=key: shell.open_key(k)):
                gfx.fill(*rect, self.fg + (18,))
            gfx.icon(icon, 32, self.x + 8, self.y - 16)
            gfx.text(name, self.x + 54, self.y, 14, self.fg)
            uiblocks.add('app:' + key, *rect)
            self.y -= 52

    def page_account(self):
        from login_mode import draw_person, USER
        draw_person(int(self.x + 60), int(self.y - 50), 56, (199, 199, 199), WHITE)
        gfx.text(USER, self.x + 140, self.y - 36, 22, self.fg, FONT_SEMILIGHT)
        gfx.text('로컬 계정 · 관리자', self.x + 140, self.y - 64, 13, self.dim)
        self.y -= 140
        import power_mode
        self.button('잠금', power_mode.lock)
        self.button('로그아웃', lambda: power_mode.start('signout'))

    def page_time(self):
        from flyouts import clock_text
        t = time.localtime()
        self.head('현재 날짜 및 시간')
        gfx.text('%d년 %d월 %d일, %s' % (t.tm_year, t.tm_mon, t.tm_mday, clock_text(t)), self.x, self.y, 20, self.fg,
                 FONT_SEMILIGHT)
        self.y -= 46
        self.switch('24시간제 사용', 'clock24')
        self.switch('시계에 초 표시', 'clock_seconds')

    def page_language(self):
        self.rows([('Windows 표시 언어', '한국어'), ('기본 설정 언어', '한국어 (Microsoft 입력기)')])

    # ---------------------------------------------------------------- 게임 · 접근성
    def page_game(self):
        self.switch('FPS 표시', 'show_fps')
        self.switch('전체 화면', 'fullscreen',
                    lambda: shell.change_display('fullscreen', not settings.get('fullscreen')))
        self.page_motion()

    def page_motion(self):
        self.switch('화면 흔들림', 'shake')
        self.switch('때릴 때 잠깐 멈추는 효과', 'hitstop')

    def page_crosshair(self):
        self.slide('조준선 크기', 'crosshair', 50, 250, unit='%')

    # ---------------------------------------------------------------- 업데이트 · 복구
    def page_update(self):
        busy = self.checking and time.time() - self.checking < 2.0
        gfx.symbol(g(0xE895 if busy else 0xE73E), self.x + 24, self.y - 14, 30, settings.accent())
        gfx.text('업데이트 확인 중...' if busy else '최신 상태입니다.', self.x + 64, self.y - 14, 20, self.fg, FONT_SEMILIGHT)
        self.y -= 70
        self.button('업데이트 확인', self.check)

    def check(self):
        self.checking = time.time()

    def page_security(self):
        self.head('보호 영역')
        self.rows([('바이러스 및 위협 방지', '버그가 발견되었습니다'), ('방화벽 및 네트워크 보호', '조치 필요 없음'),
                   ('장치 보안', '조치 필요 없음')])

    def page_recovery(self):
        self.head('이 PC 초기화')
        self.para('모든 설정을 처음 상태로 되돌리고 게임을 다시 시작합니다. 진행 상황도 사라집니다.')
        self.button('시작', self.ask_reset)
        self.head('고급 시작 옵션')
        self.para('게임을 다시 시작합니다. 진행 상황은 저장되지 않습니다.')
        import power_mode
        self.button('지금 다시 시작', lambda: power_mode.start('restart'))

    def ask_reset(self):
        shell.wm.open(Confirm('reset', '이 PC 초기화', lambda: ['모든 설정을 처음 상태로 되돌립니다.', '계속하시겠습니까?'],
                              '초기화', '취소', self.do_reset))

    @staticmethod
    def do_reset():
        import power_mode
        settings.reset()
        settings.save()
        power_mode.start('restart')


class Confirm(App):
    """단추 두 개짜리 확인 창. lines는 그릴 때마다 부르는 함수 (남은 시간 표시)"""
    group, icon = 'dialog', 'settings'
    caption = ('close',)
    resizable = taskbar = False
    center = True
    size = (460, 190)

    def __init__(self, key, title, lines, yes, no, on_yes, on_no=None):
        self.key, self.title, self.lines = 'confirm:' + key, title, lines
        self.yes, self.no, self.on_yes, self.on_no = yes, no, on_yes, on_no
        self.hot = Hot()

    def answer(self, fn):
        shell.close(self)
        if fn:
            fn()

    def mouse_down(self, mx, my, now):
        self.hot.press(mx, my)

    def mouse_move(self, mx, my):
        self.hot.move(mx, my)

    def draw(self, l, b, w, h, active):
        self.hot.begin()
        gfx.fill(l, b, w, h, WHITE)
        for i, ln in enumerate(self.lines()):
            gfx.text(ln, l + 24, b + h - 34 - i * 26, 14)
        self.hot.button(l + w - 300, b + 16, 150, self.yes, lambda: self.answer(self.on_yes), accent=True)
        self.hot.button(l + w - 140, b + 16, 120, self.no, lambda: self.answer(self.on_no))


def ask_keep():
    """해상도를 바꾼 뒤: 15초 안에 답하지 않으면 되돌린다"""
    shell.wm.open(Confirm('display', '디스플레이 설정',
                          lambda: ['디스플레이 설정을 유지하시겠습니까?', '%d초 후에 이전 설정으로 되돌립니다.' % display.left()],
                          '변경한 설정 유지', '되돌리기', display.keep, display.revert))


APPS['settings'] = Settings

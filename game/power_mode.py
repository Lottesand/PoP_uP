# 전원: 시스템 종료(게임 끄기) · 다시 시작(게임을 새로 켜기) · 로그아웃 · 절전(검은 화면)
# 로그아웃과 절전은 게임을 멈춰 두고 로그인하면 하던 자리로 돌아온다.
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_BUTTON_LEFT

import game_framework
import gfx
import boot_mode
import display
import settings
import sound
import textbox
from config import *

DURATION = {'shutdown': 1.8, 'restart': 1.8, 'signout': 1.0}
TEXT_OF = {'shutdown': '시스템 종료 중', 'restart': '다시 시작 중', 'signout': '로그아웃하는 중', 'ending': '시스템 종료 중'}
kind = 'shutdown'
t = 0.0
ending = None                   # 엔딩: None(시스템 종료 중) → 'blocked'(앱이 막는 중 + 크레딧) → 'closing'
mouse = (0, 0)
ENDING_FIRST = 1.6              # '시스템 종료 중'을 보여 주는 시간


def start(name):
    """전원 동작을 시작한다. 플레이 중이면 게임을 멈춰 두고 그 위에 올린다"""
    global kind
    import login_mode
    import sys
    kind = name
    me = sys.modules[__name__]
    if game_framework.stack[-1] in (login_mode, me):
        game_framework.change_mode(me)
    else:
        game_framework.push_mode(me)


def lock():
    """잠금 화면 (Win+L). 로그인하면 하던 자리로"""
    import login_mode
    game_framework.push_mode(login_mode)


def init():
    global t, ending
    t, ending = 0.0, None
    if kind in ('shutdown', 'restart', 'ending'):
        sound.play('shutdown')
    elif kind == 'signout':
        sound.play('logoff')


def finish():
    pass


def pause():
    pass


def resume():
    pass


def wake():
    import login_mode
    game_framework.change_mode(login_mode)


def ending_buttons():
    """'앱이 종료를 막고 있습니다' 화면의 [그래도 종료] · [취소]"""
    return [('quit', W // 2 + 40, 120, 240, 52), ('cancel', W // 2 + 300, 120, 160, 52)]


def ending_click(mx, my):
    global ending, t
    for name, l, b, w, h in ending_buttons():
        if l <= mx < l + w and b <= my < b + h:
            sound.play('click')
            if name == 'quit':
                ending, t = 'closing', 0.0
            else:
                game_framework.pop_mode()           # 취소: 바탕 화면으로 (다시 USB 아이콘을 누르면 엔딩)
            return True
    return False


def handle_events():
    global mouse
    for event in textbox.get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif kind == 'ending' and ending == 'blocked':
            if event.type == SDL_MOUSEMOTION:
                mouse = (event.x, H - 1 - event.y)
            elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
                if ending_click(event.x, H - 1 - event.y):
                    return
        elif kind == 'sleep' and t > 0.3 and event.type in (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN):
            wake()
            return


def update():
    global t, ending
    t += min(game_framework.frame_time, 1 / 30)
    if kind == 'ending':
        if ending is None and t >= ENDING_FIRST:
            ending, t = 'blocked', 0.0
            sound.play('error')
        elif ending == 'closing' and t >= 1.8:
            game_framework.quit(relaunch=True)      # 끝: 다시 부팅 → 잠금 화면 · 로그인
        return
    if kind == 'sleep' or t < DURATION[kind]:
        return
    if kind == 'signout':
        wake()
    else:
        game_framework.quit(relaunch=kind == 'restart')


def render():
    if kind == 'sleep':
        gfx.fill(0, 0, W, H, BLACK)
        return
    if kind == 'ending' and ending == 'blocked':
        render_blocked()
        return
    gfx.fill(0, 0, W, H, settings.accent())
    tw = gfx.text_width(TEXT_OF[kind], 24, FONT_SEMILIGHT)
    boot_mode.draw_spinner(W // 2 - tw // 2 - 50, H // 2, t)
    gfx.text(TEXT_OF[kind], W // 2, H // 2, 24, WHITE, FONT_SEMILIGHT, align='center')


def render_blocked():
    """윈도우 종료할 때 뜨는 '앱 1개를 닫고 시스템을 종료하는 중' 화면. 막고 있는 앱 = 엔딩 크레딧"""
    import remove
    import play_mode
    gfx.fill(0, 0, W, H, settings.accent())
    gfx.text('앱 1개를 닫고 시스템을 종료하는 중', 160, H - 170, 40, WHITE, FONT_SEMILIGHT)
    gfx.text('이 앱이 시스템 종료를 막고 있습니다.', 164, H - 230, 18, WHITE)
    # 막고 있는 앱 카드
    cl, cb, cw, ch = 160, 230, 760, H - 520
    gfx.fill(cl, cb + ch - 64, cw, 64, (255, 255, 255, 40))
    gfx.icon('windows_logo', 32, cl + 16, cb + ch - 48)
    gfx.text('PoP_uP - 엔딩 크레딧', cl + 64, cb + ch - 32, 18, WHITE, FONT_BOLD)
    gfx.fill(cl, cb, cw, ch - 72, (0, 0, 0, 60))
    gfx.push_clip(cl, cb, cw, ch - 72)
    lines = list(remove.CREDITS)
    sec = getattr(play_mode, 'section', None)
    if sec is not None:
        m, s = divmod(int(sec.time), 60)
        lines += ['', '걸린 시간 %d분 %02d초' % (m, s), '블루스크린 %d번' % sec.deaths]
    scroll = (t * 36) % (len(lines) * 40 + ch)
    for i, ln in enumerate(lines):
        y = cb - 20 + scroll - i * 40
        size = 32 if i == 0 else 18
        gfx.text(ln, cl + cw / 2, y, size, WHITE, FONT_BOLD if i == 0 else FONT, align='center')
    gfx.pop_clip()
    # 포인터는 USB 안에 압축되어 있다
    import messenger
    messenger.draw_zipped(cl + cw + 120, cb + 40, t, '^_^')
    gfx.text('pointer.zip → USB 드라이브 (E:)', cl + cw + 140, cb + 20, 14, WHITE, align='center')
    for name, l, b, w, h in ending_buttons():
        hot = l <= mouse[0] < l + w and b <= mouse[1] < b + h
        gfx.fill(l, b, w, h, (255, 255, 255, 90 if hot else 50))
        gfx.frame(l, b, w, h, WHITE, 2)
        gfx.text('그래도 종료' if name == 'quit' else '취소', l + w / 2, b + h / 2, 18, WHITE, align='center')


def draw():
    display.begin()
    render()
    display.present()

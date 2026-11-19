# 전원: 시스템 종료(게임 끄기) · 다시 시작(게임을 새로 켜기) · 로그아웃 · 절전(검은 화면)
# 로그아웃과 절전은 게임을 멈춰 두고 로그인하면 하던 자리로 돌아온다.
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN

import game_framework
import gfx
import boot_mode
import display
import settings
import sound
import textbox
from config import *

DURATION = {'shutdown': 1.8, 'restart': 1.8, 'signout': 1.0}
TEXT_OF = {'shutdown': '시스템 종료 중', 'restart': '다시 시작 중', 'signout': '로그아웃하는 중'}
kind = 'shutdown'
t = 0.0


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
    global t
    t = 0.0
    if kind in ('shutdown', 'restart'):
        sound.play('shutdown')


def finish():
    pass


def pause():
    pass


def resume():
    pass


def wake():
    import login_mode
    game_framework.change_mode(login_mode)


def handle_events():
    for event in textbox.get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif kind == 'sleep' and t > 0.3 and event.type in (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN):
            wake()
            return


def update():
    global t
    t += min(game_framework.frame_time, 1 / 30)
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
    gfx.fill(0, 0, W, H, settings.accent())
    tw = gfx.text_width(TEXT_OF[kind], 24, FONT_SEMILIGHT)
    boot_mode.draw_spinner(W // 2 - tw // 2 - 50, H // 2, t)
    gfx.text(TEXT_OF[kind], W // 2, H // 2, 24, WHITE, FONT_SEMILIGHT, align='center')


def draw():
    display.begin()
    render()
    display.present()

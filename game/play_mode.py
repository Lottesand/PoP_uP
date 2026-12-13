# 바탕화면 플레이 모드: 바탕화면 · 창 · 작업 표시줄 · 시작 메뉴 · 오른쪽 클릭 메뉴에 마우스 입력을 나눠 준다
from pico2d import *

import sys
import math
import random
import pico2d.pico2d
import game_framework
import gfx
import display
import fs
import shell
import level
import flyouts
import power_mode
import paintbucket
import remove
import snip
import settings
import sound
import toast
import textbox
import uiblocks
from monsters import BugWorm, Popup
from fx import PokeTrail, Spark, Ring, Mote, ElementBurst, Heal
from config import *
from context_menu import Item, SEP
from desktop import Desktop
from taskbar import Taskbar, group_windows
from start_menu import StartMenu
from os_window import WindowManager
from player import Pointer, draw_crosshair, POKE_DAMAGE, BREAK_HITS

desktop = None
taskbar = None
start = None
panel = None                       # 작업 표시줄에서 연 팝업 (flyouts)
win_down = win_combo = False       # 윈도우 키를 누르고 있는가 · 그동안 다른 키를 눌렀는가
idle_t = 0.0                       # 입력 없이 흐른 시간 (전원 및 절전)
wm = None
player = None
thrown = []
monsters = []
bullets = []
effects = []
spawner = None
hitstop = 0.0                      # 맞는 순간 세상이 잠깐 멈춘다 (남은 초)
shake_t, shake_amp = 0.0, 0         # 화면 흔들림
checkpoint = (160, TASKBAR_H)      # HP 0 → 블루스크린 → 재부팅 뒤 여기서 다시 시작
section = None
TUTORIAL = True                    # False면 시작 경고창 없이 (테스트용)
dead_t = 0.0
mouse = (0, 0)
cursor_hidden = False
PLAYER_KEYS = {SDLK_a: 'left', SDLK_d: 'right', SDLK_w: 'up', SDLK_s: 'down', SDLK_SPACE: 'jump'}


def open_app(key):
    shell.open_key(key)


def init():
    global desktop, taskbar, start, wm, player, thrown, spawner
    wm = WindowManager()
    shell.wm = wm
    shell.on_player, shell.over_player = equip_drop, can_equip_drop
    shell.close_menu()
    desktop = Desktop()
    taskbar = Taskbar()
    start = StartMenu()
    global panel, win_down, idle_t
    panel, win_down, idle_t = None, False, 0.0
    player = Pointer(*checkpoint)
    thrown = []
    monsters[:] = level.spawn()
    spawner = level.Spawner()
    bullets.clear()
    effects.clear()
    toast.clear()
    global section
    section = level.Section()
    if TUTORIAL:
        section.start(sys.modules[__name__])
    else:
        section.state = 'explore'


def finish():
    sound.music(None)


def pause():
    """잠금 · 절전 · 블루스크린이 위에 올라온다: 누르고 있던 것을 모두 놓는다"""
    global cursor_hidden, win_down
    player.left = player.right = player.up = player.down = False
    close_menus()
    textbox.set_focus(None)
    wm.drag = wm.pressed = wm.capture = None
    desktop.press, desktop.dragging, desktop.band = None, False, None
    win_down = cursor_hidden = False
    show_cursor()
    sound.music(None)                       # 잠금 · 절전 · 블루스크린 동안은 음악도 멈춘다


def resume():
    global idle_t
    idle_t = 0.0
    if player.dead:
        respawn()


def respawn():
    global player, dead_t
    zipped = player.zipped
    bucket = player.bucket                  # 페인트통은 다시 시작해도 남는다
    if player.other is not None:
        player.other.drop()                 # 다른 무기는 제자리로 (디버그 건 아이콘 · 사진 창)
    player = Pointer(*checkpoint)
    if bucket is not None:
        player.take_weapon(bucket)
    player.zipped = zipped
    thrown.clear()
    dead_t = 0.0
    section.deaths += 1


# ---------------------------------------------------------------- 시작 메뉴 · 작업 표시줄 팝업
def close_panel():
    global panel
    if panel is not None:
        old, panel = panel, None
        old.closed()


def close_menus():
    shell.close_menu()
    start.close()
    close_panel()


def open_panel(name):
    """같은 것을 다시 누르면 닫힌다"""
    global panel
    again = panel is not None and panel.key == name
    close_menus()
    if not again:
        panel = flyouts.PANELS[name](sys.modules[__name__])


def toggle_start():
    was = start.open
    close_menus()
    if not was:
        start.toggle()


def show_desktop():
    for win in wm.windows:
        if win.state != 'min':
            wm.minimize(win)


def start_click(key):
    """시작 메뉴에서 고른 것"""
    if key is None:
        return
    start.close()
    if isinstance(key, tuple):
        name = key[1]
        if name == 'account':
            shell.open_settings('account')
        elif name == 'lock':
            power_mode.lock()
        else:
            power_mode.start(name)
    elif key == 'settings':
        shell.open_settings()
    else:
        open_app(key)


def overlay_down(mx, my):
    """열린 시작 메뉴 · 팝업이 클릭을 가져가면 True (공격 모드에서도 먼저 받는다)"""
    if start.open and start.contains(mx, my):
        start_click(start.click(mx, my))
        return True
    if panel is not None and panel.contains(mx, my):
        panel.mouse_down(mx, my)
        return True
    return False


def taskbar_menu(mx, my):
    """작업 표시줄 오른쪽 클릭"""
    name = taskbar.hit(mx, my, wm)
    if name == 'start':
        return [Item('앱 및 기능(F)', lambda: shell.open_settings('appsfeat')),
                Item('전원 옵션(O)', lambda: shell.open_settings('power')),
                Item('시스템(Y)', lambda: shell.open_settings('about')),
                Item('네트워크 연결(W)', lambda: shell.open_settings('net')), SEP,
                Item('설정(N)', lambda: shell.open_settings()), Item('파일 탐색기(E)', lambda: open_app('explorer')),
                Item('검색(S)', lambda: open_panel('search')), SEP,
                Item('종료 또는 로그아웃(U)', sub=[Item('로그아웃(I)', lambda: power_mode.start('signout')),
                                           Item('절전(S)', lambda: power_mode.start('sleep')),
                                           Item('시스템 종료(U)', lambda: power_mode.start('shutdown')),
                                           Item('다시 시작(R)', lambda: power_mode.start('restart'))]),
                Item('데스크톱(D)', show_desktop)]
    if name == 'volume':
        return [Item('볼륨 믹서 열기(M)', lambda: shell.open_settings('sound')), SEP,
                Item('소리 설정 열기(E)', lambda: shell.open_settings('sound'))]
    if name == 'network':
        return [Item('네트워크 및 인터넷 설정 열기', lambda: shell.open_settings('net'))]
    if name == 'clock':
        return [Item('날짜/시간 조정(A)', lambda: shell.open_settings('time'))]
    if isinstance(name, tuple):
        wins = group_windows(wm, name[1])
        out = [Item('새로 열기', lambda: open_app(name[1]))]
        if wins:
            out += [SEP, Item('모든 창 닫기' if len(wins) > 1 else '창 닫기', lambda: [wm.close(w) for w in wins])]
        return out
    return [Item('작업 보기 단추 표시(V)', lambda: settings.toggle('taskview_button'),
                 bold=settings.get('taskview_button')), SEP,
            Item('바탕 화면 보기(S)', show_desktop), SEP,
            Item('작업 표시줄 설정(T)', lambda: shell.open_settings('taskbar'))]


def taskbar_click(name):
    if name == 'start':
        toggle_start()
        return
    if name in flyouts.PANELS:
        open_panel(name)
        return
    close_menus()
    if name == 'usb' and section.state == 'remove':
        remove.quest.tray(sys.modules[__name__])
        return
    if name == 'usb':
        sound.play('usb')
        toast.show('USB 대용량 저장 장치', '지금은 장치를 제거할 수 없습니다.' if taskbar.usb_locked
                   else '장치를 안전하게 제거할 수 있습니다.', icon='usb')
    if isinstance(name, tuple):
        wins = group_windows(wm, name[1])
        if not wins:
            open_app(name[1])
        elif wm.active in wins:
            wm.minimize(wm.active)
        else:
            wm.focus(wins[-1])
    elif name == 'desktop':
        show_desktop()


def menu_click(mx, my):
    """열린 오른쪽 클릭 메뉴가 클릭을 가져가면 True"""
    if shell.menu is None:
        return False
    if shell.menu.contains(mx, my):
        if shell.menu.click(mx, my) == 'close':
            shell.close_menu()
        return True
    shell.close_menu()
    return False


def mouse_down(mx, my):
    now = get_time()
    textbox.set_focus(None)            # 입력란을 다시 누르면 그 프로그램이 다시 잡는다
    if remove.locked() and player.mode == 'off' and blocked_click(mx, my):
        return
    if shell.menu is None and overlay_down(mx, my):
        return
    if player.mode == 'on':
        close_menus()
        if player.zipped:
            return                              # 압축된 동안은 공격할 수 없다
        if player.has('bucket'):
            paint_click(mx, my)
            return
        if not player.grab(mx, my, wm) and not take_picture(mx, my) and not grab_block(mx, my):
            poke(mx, my)
        return
    if menu_click(mx, my):
        return
    if start.open and taskbar.hit(mx, my, wm) != 'start':
        start.close()
    name = taskbar.hit(mx, my, wm)
    if panel is not None and name != panel.key:
        close_panel()
    if name:
        taskbar.pressed = name
        return
    if wm.mouse_down(mx, my, now):
        desktop.focused = False
        return
    wm.deactivate()
    desktop.mouse_down(mx, my, now)


def overlay_at(mx, my):
    return start.contains(mx, my) or (panel is not None and panel.contains(mx, my))


def paint_click(mx, my):
    """페인트통 좌클릭: 들어가 있는 창(밖이면 누른 창)의 배경을 칠한다. 같은 색을 또 칠하면 흰색으로"""
    win = player.win if player.inside else wm.hit(mx, my)[0]
    if win is None:
        return
    e = player.weapon.element
    paintbucket.set_paint(win, None if paintbucket.paint_of(win) == e else e)
    effects.append(paintbucket.Splash(win, mx, my, paintbucket.COLOR[e]))
    sound.play('splash')


def blocked_click(mx, my):
    """구간 6 CMD 폭주 중: 마우스로는 버튼 · 작업 표시줄 · 시작 메뉴 · 창 크기 조절을 못 쓴다 (창 끌기만 된다)"""
    if start.open or panel is not None:
        close_menus()
        return True
    win, part = wm.hit(mx, my)
    if taskbar.hit(mx, my, wm) is not None or (win is not None and part[0] != 'title'):
        sound.play('click')
        effects.append(Popup(None, mx, my + 20, '잠김', (255, 90, 90), 14))
        return True
    return False


def right_down(mx, my):
    if player.mode == 'off' and remove.locked():
        return                                  # 오른쪽 클릭 메뉴로 창 닫기도 막는다
    if player.mode == 'on' and player.zipped:
        return
    if player.mode == 'on' and player.has('bucket'):
        player.weapon.wheel = True              # 누르고 있는 동안 원형 색 메뉴
        player.weapon.pick = None
        return
    if player.mode == 'on':
        t = player.throw(mx, my) or player.throw_weapon(mx, my)
        if t:
            sound.play('throw')
            thrown.append(t)
        elif player.f5(mx, my):
            px, py = player.center()
            effects.append(Ring(player.win if player.inside else player.layer, px, py, 40, (229, 20, 0),
                                clip=player.inside))
        elif player.dash(mx, my):
            px, py = player.center()
            effects.append(Spark(player.win if player.inside else player.layer, px, py - 20, WHITE, 6,
                                 clip=player.inside))
        return
    if taskbar.contains(mx, my):
        close_menus()
        shell.show_menu(taskbar_menu(mx, my), mx, TASKBAR_H + 4)
        return
    if overlay_at(mx, my):
        return
    close_menus()
    items = wm.context(mx, my)
    if items is None:
        wm.deactivate()
        items = desktop.context(mx, my)
    else:
        desktop.focused = False
    shell.show_menu(items, mx, my)


def mouse_up(mx, my):
    if panel is not None:
        panel.mouse_up() if hasattr(panel, 'mouse_up') else panel.hot.release()
    wm.mouse_up(mx, my)
    desktop.mouse_up(mx, my)
    if taskbar.pressed is not None:
        if taskbar.hit(mx, my, wm) == taskbar.pressed:
            taskbar_click(taskbar.pressed)
        taskbar.pressed = None


def mouse_move(mx, my):
    global mouse
    mouse = (mx, my)
    player.aim = (mx, my)
    if player.has('bucket') and player.weapon.wheel:
        player.weapon.pick = player.weapon.aim(*player.center(), mx, my)
    if panel is not None:
        panel.hot.move(mx, my)
    if player.mode == 'on':
        start.hover = start.hit(mx, my) if start.contains(mx, my) else None
        return
    wm.mouse_move(mx, my)
    if wm.drag:
        gfx.set_cursor(wm.cursor_for(mx, my))
        return
    if shell.menu:
        shell.menu.mouse_move(mx, my)
    on_menu = overlay_at(mx, my) or (shell.menu is not None and shell.menu.contains(mx, my))
    start.hover = start.hit(mx, my) if start.contains(mx, my) else None
    taskbar.hover = taskbar.hit(mx, my, wm) if not on_menu else None
    over_other = on_menu or taskbar.hover is not None or wm.hit(mx, my)[0] is not None
    if desktop.mouse_move(mx, my, over_other):
        gfx.set_cursor('arrow')
        return
    gfx.set_cursor('arrow' if on_menu or taskbar.hover else wm.cursor_for(mx, my))


def switch_mode():
    if not player.toggle(wm):
        return
    textbox.set_focus(None)
    if player.mode == 'on':
        # 침투 모드에서는 마우스가 조준선이 된다: 열린 메뉴와 끌던 창을 놓는다
        close_menus()
        wm.drag = wm.pressed = None
        desktop.press, desktop.dragging = None, False


def key_down(key):
    if key in PLAYER_KEYS:
        player.key(PLAYER_KEYS[key], True)
    elif key in (SDLK_LSHIFT, SDLK_RSHIFT):
        switch_mode()
    elif key == SDLK_e:
        if player.drop_weapon():
            sound.play('drop')
    elif key == SDLK_r:
        if player.swap_pocket():
            sound.play('swap')
    elif key == SDLK_z:
        if player.toggle_zip():
            px, py = player.center()
            effects.append(Ring(player.win if player.inside else player.layer, px, py, 50, (240, 190, 40),
                                clip=player.inside))
            sound.play('zip' if player.zipped else 'unzip')
    elif key == SDLK_q:
        held = player.held
        if player.eat():
            heal_fx(player.hp - player.heal_from, True)
        elif held and player.eat_cd > 0:
            px, py = player.center()
            effects.append(Popup(player.win, px, py + 50, '%d초 뒤에' % math.ceil(player.eat_cd), (200, 200, 200), 14))
    elif key == SDLK_ESCAPE:
        if shell.menu or start.open or panel:
            close_menus()
        else:
            power_mode.start('sleep')           # 일시정지 = 절전 (아무 키 → 잠금 화면 → 로그인하면 이어서)
    elif key == SDLK_DELETE:
        app = wm.active.app if wm.active else None
        if app is not None and hasattr(app, 'delete_selected'):
            app.delete_selected()
        elif app is None and desktop.selected is not None:
            desktop.delete(desktop.selected)
    elif key == SDLK_RETURN:
        if wm.active is None and desktop.selected is not None:
            shell.open_node(desktop.selected)
        elif wm.active and getattr(wm.active.app, 'selected', None) is not None:
            wm.active.app.open(wm.active.app.selected)


def alt_key(event):
    """Alt+Tab. 가져갔으면 True"""
    switching = panel is not None and panel.key == 'alttab'
    if event.key in (SDLK_LALT, SDLK_RALT):
        if event.type == SDL_KEYUP and switching:
            panel.choose()
        return True
    if event.type != SDL_KEYDOWN:
        return False
    if event.key == SDLK_TAB and event.mod & KMOD_ALT:
        if not switching:
            open_panel('alttab')
            panel.first()
        else:
            panel.step(-1 if event.mod & KMOD_SHIFT else 1)
        return True
    if switching:                       # 고르는 동안 다른 키(Shift 등)는 게임으로 보내지 않는다
        if event.key == SDLK_ESCAPE:
            close_panel()
        elif event.key in (SDLK_LEFT, SDLK_RIGHT):
            panel.step(1 if event.key == SDLK_RIGHT else -1)
        return True
    return False


def win_key(event):
    """윈도우 키와 윈도우 키 조합. 가져갔으면 True"""
    global win_down, win_combo
    if event.key in (SDLK_LGUI, SDLK_RGUI):
        if event.type == SDL_KEYDOWN:
            if not win_down:
                win_down, win_combo = True, False
        else:
            if win_down and not win_combo:
                toggle_start()          # 혼자 눌렀다 떼면 시작 메뉴
            win_down = False
        return True
    if not win_down or event.type != SDL_KEYDOWN:
        return False
    win_combo = True
    if event.repeat or remove.locked():
        return True                         # CMD 폭주 중에는 윈도우 키 조합도 막힌다
    if event.key == SDLK_i:
        close_menus()
        shell.open_settings()
    elif event.key == SDLK_e:
        close_menus()
        open_app('explorer')
    elif event.key == SDLK_d:
        close_menus()
        show_desktop()
    elif event.key == SDLK_s and event.mod & KMOD_SHIFT:
        close_menus()
        snip.begin()                        # Win + Shift + S: 캡처 도구
        win_down = False                    # 윈도우 키를 떼는 건 캡처 중에 일어난다: 눌린 채로 남지 않게
    elif event.key in (SDLK_a, SDLK_s, SDLK_TAB):
        open_panel({SDLK_a: 'action', SDLK_s: 'search', SDLK_TAB: 'taskview'}[event.key])
    elif event.key == SDLK_l:
        power_mode.lock()
    return True


def ctrl_shortcut(event):
    """Ctrl + 키를 맨 위 창의 앱에 먼저 준다 (Chrome의 Ctrl+T/W/N/L 등). 가져갔으면 True"""
    if not event.mod & KMOD_CTRL or event.repeat:
        return False
    if wm.active is None:
        return desktop.shortcut(event.key) if desktop.focused else False
    hook = getattr(wm.active.app, 'shortcut', None)
    return bool(hook and hook(event.key))


def typing_key(event):
    """입력란에 글자를 넣는 중이면 키를 입력란으로 보낸다. 가져갔으면 True"""
    box = textbox.focus
    if box is None:
        return False
    if event.key == SDLK_ESCAPE:
        textbox.set_focus(None)
        close_panel()
    elif event.key == SDLK_s and event.mod & KMOD_CTRL and box.on_save:
        box.on_save()
    else:
        box.key(event.key, event.mod)
    return True


def wheel(dy):
    if panel is not None and panel.contains(*mouse):
        panel.wheel(dy)
    elif taskbar.hit(*mouse, wm) == 'volume':
        sound.set_volume(settings.get('volume') + 2 * dy)      # 스피커 위에서 굴리면 음량
    elif not overlay_at(*mouse):
        wm.wheel(mouse[0], mouse[1], dy)


def snip_event(event):
    """캡처 중에는 마우스 · Esc를 캡처 도구가 가져간다"""
    if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        snip.cancel()
    elif event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP):
        mx, my = event.x, H - 1 - event.y
        snip.mouse_move(mx, my)
        if event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            snip.mouse_down(mx, my)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_RIGHT:
            snip.cancel()
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            snip.mouse_up(mx, my)
    elif event.type == SDL_KEYUP and event.key in PLAYER_KEYS:
        player.key(PLAYER_KEYS[event.key], False)


def handle_events():
    global idle_t
    for event in textbox.get_events():
        idle_t = 0.0
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key == SDLK_PRINTSCREEN:
            if not remove.locked():
                snip.begin()                    # PrtSc: 캡처 도구 (윈도우가 먼저 가져가면 안 올 수도 있다)
        elif snip.active():
            snip_event(event)
        elif event.type in (SDL_KEYDOWN, SDL_KEYUP) and (alt_key(event) or win_key(event)):
            if game_framework.stack[-1] is not sys.modules[__name__]:
                return                  # 잠금 화면으로 넘어갔다
        elif event.type == SDL_TEXTINPUT:
            if textbox.focus:
                textbox.focus.insert(event.text)
        elif event.type == SDL_TEXTEDITING:
            if textbox.focus:
                textbox.focus.compose(event.text)
        elif event.type == SDL_KEYDOWN:
            if ctrl_shortcut(event):
                continue
            if typing_key(event) or event.repeat:
                continue
            key_down(event.key)
        elif event.type == SDL_KEYUP and event.key in PLAYER_KEYS:
            player.key(PLAYER_KEYS[event.key], False)
        elif event.type == SDL_MOUSEWHEEL:
            wheel(event.y)
        elif event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP):
            mx, my = event.x, H - 1 - event.y
            if event.type == SDL_MOUSEMOTION:
                mouse_move(mx, my)
            elif event.button == SDL_BUTTON_LEFT:
                if event.type == SDL_MOUSEBUTTONDOWN:
                    mouse_down(mx, my)
                elif player.mode == 'off' or panel is not None:
                    mouse_up(mx, my)
            elif event.button == SDL_BUTTON_RIGHT and event.type == SDL_MOUSEBUTTONDOWN:
                right_down(mx, my)
            elif event.button == SDL_BUTTON_RIGHT and player.has('bucket') and player.weapon.wheel:
                player.weapon.choose()


def update():
    global cursor_hidden, dead_t, hitstop, shake_t, idle_t
    sound.music('bgm_boss' if visible_boss() is not None else 'bgm_calm')
    if snip.active():
        if cursor_hidden:
            cursor_hidden = False
            show_cursor()
        return                              # 캡처하는 동안 화면이 멈춘다
    dt = min(game_framework.frame_time, 1 / 30)
    display.tick()
    dialog = wm.find('confirm:display')
    if dialog is not None and display.pending is None:
        wm.close(dialog)                # 시간이 지나 되돌렸다
    idle_t += game_framework.frame_time
    if settings.get('screen_off') and idle_t >= settings.get('screen_off') * 60:
        power_mode.start('sleep')
        return
    shake_t = max(0.0, shake_t - dt)
    if hitstop > 0:
        hitstop -= dt                   # 멈춘 동안은 아무것도 움직이지 않는다
        return
    wm.update(dt)
    box = textbox.focus
    if box is not None:
        # 글자를 치는 동안 포인터는 멈춘다. 입력란 주인 창이 앞에서 사라지면 입력도 끝난다
        player.left = player.right = player.up = player.down = False
        if box.owner is not panel and (wm.active is None or wm.active.app is not box.owner):
            textbox.set_focus(None)
    player.band = desktop.band_rect() if desktop.band and not player.inside else None
    if player.band and player.ground == 'band':
        # 선택 상자를 끌어 올리면 그 위에 선 포인터도 같이 올라간다
        l, b, w, h = player.band
        if player.x + 42 > l and player.x + 6 < l + w:
            player.y = b + h
        else:
            player.ground = None
    elif player.ground == 'band':
        player.ground = None                # 마우스를 떼면 상자가 사라지고 떨어진다
    player.update(dt, wm)
    if player.dead:
        dead_t += dt
        if dead_t >= 0.6:               # x_x 표정을 잠깐 보여 준 뒤 블루스크린
            dead_t = -99
            import bsod_mode
            game_framework.push_mode(bsod_mode)
    for t in thrown:
        t.update(dt)
    update_world(dt)
    section.update(dt, sys.modules[__name__])
    toast.update(dt)
    # 창 안에서 메시지 상자의 [확인]을 밟으면 누른 것과 같다
    if player.inside and player.ground is not None and hasattr(player.win.app, 'stepped_by') \
            and player.win.app.stepped_by(player):
        player.win.app.press()
    thrown[:] = [t for t in thrown if not t.dead]
    # 침투 모드에서만 실제 마우스 커서를 숨긴다 (창이 닫혀 밖으로 밀려나도 다시 보이게)
    if (player.mode == 'on') != cursor_hidden:
        cursor_hidden = player.mode == 'on'
        if cursor_hidden:
            hide_cursor()
        else:
            show_cursor()


# ---------------------------------------------------------------- 전투
def impact(stop, shake, amp):
    """타격감: 잠깐 멈춤 + 화면 흔들림 (더 센 쪽을 남긴다)"""
    global hitstop, shake_t, shake_amp
    sound.play('heavy' if amp >= 6 else 'hit' if amp >= 4 else 'poke')
    if not settings.get('hitstop'):
        stop = 0.0
    if not settings.get('shake'):
        shake = amp = 0
    hitstop = max(hitstop, stop)
    shake_t = max(shake_t, shake)
    shake_amp = max(shake_amp if shake_t > 0 else 0, amp)


def grab_block(mx, my):
    """빈손이면 창 안 UI 조각 뜯기. 커서 밑에 몬스터가 있으면 뜯지 않고 찌른다"""
    if not player.inside:
        return False
    for m in monsters:
        if m.win is player.win and not m.dead:
            l, b, w, h = m.rect()
            if l - 16 <= mx <= l + w + 16 and b - 16 <= my <= b + h + 16:
                return False
    if not player.grab_block(mx, my):
        return False
    effects.append(Spark(player.win, mx, my, (200, 200, 200), 6))
    section.hint('block', 'UI 조각을 뜯었습니다', '어느 프로그램이든 단추 · 메뉴 · 탭 같은 조각은 뜯어 들 수 있습니다.',
                 '우클릭: 던지기 (클수록 아픔)   Q: 먹어서 HP 회복')
    return True


def heal(amount, big=True):
    """포인터 HP 회복 + 이펙트 (풀 속성 그림 무기 등에서 부른다)"""
    got = player.heal(amount)
    if got > 0:
        heal_fx(got, big)
    return got


def heal_fx(amount, big=True):
    layer = player.win if player.inside else player.layer
    effects.append(Heal(layer, player, big, clip=player.inside))
    px, py = player.center()
    effects.append(Popup(player.win if player.inside else None, px, py + 52, '+%d' % amount, (60, 220, 90),
                         22 if big else 15))


def can_equip_drop(node, mx, my):
    """끌고 온 그림 파일이 포인터 몸 위(조금 넉넉하게)에 있는가"""
    if getattr(node.resolve(), 'picture', None) is None or player.dead:
        return False
    return player.x - 20 <= mx <= player.x + 48 + 20 and player.y - 16 <= my <= player.y + 64 + 20


def equip_drop(node, mx, my):
    """그림 파일을 끌어다 포인터에게 놓으면 그 그림을 무기로 든다. 장착했으면 True"""
    if not can_equip_drop(node, mx, my):
        return False
    picture = node.resolve().picture
    player.take_weapon(picture)
    sound.play('grab')
    layer = player.win if player.inside else player.layer
    px, py = player.center()
    effects.append(Ring(layer, px, py + 6, 46, picture.color, clip=player.inside))
    effects.append(Spark(layer, px, py + 30, picture.color, 8, clip=player.inside))
    effects.append(Popup(player.win if player.inside else None, px, py + 50, '무기 장착!', picture.color, 18))
    section.hint('weapon', '그림 무기', 'Shift ON 공격 모드에서 좌클릭: 휘두르기',
                 '우클릭: 던지기 (그림 파일을 다시 끌어다 놓으면 또 장착)')
    return True


def take_picture(mx, my):
    """특수 무기 집기: 사진 창의 그림, VS Code의 [실행 및 디버그] 아이콘 (창 안에서 좌클릭)"""
    if not player.inside:
        return False
    app = player.win.app
    if hasattr(app, 'touches_bucket') and app.touches_bucket(mx, my):
        player.take_weapon(paintbucket.PaintBucket(app))
        app.bucket_taken = True
        px, py = player.center()
        effects.append(Ring(player.win, px, py + 10, 46, paintbucket.COLOR['fire']))
        effects.append(Popup(player.win, px, py + 50, '페인트통!', paintbucket.COLOR['fire'], 18))
        sound.play('grab')
        section.hint('bucket', '페인트통', '우클릭을 꾹 눌러 색을 고르고, 좌클릭으로 창 배경을 칠하세요.',
                     'R: 다른 무기와 바꿔 들기. 색칠된 창에서는 그림 무기가 원거리 공격도 쏩니다.')
        return True
    if hasattr(app, 'touches_debug') and app.touches_debug(mx, my):
        from debuggun import DebugGun
        player.take_weapon(DebugGun(app))
        app.debug_taken = True
        px, py = player.center()
        effects.append(Ring(player.win, px, py + 10, 46, player.weapon.color))
        effects.append(Popup(player.win, px, py + 50, '디버그 건!', player.weapon.color, 18))
        section.hint('gun', '디버그 건', '좌클릭: 중단점 발사 (맞은 적은 1.5초 얼어붙음)',
                     '우클릭: F5 Run 대쉬 (4초마다)   E: 버리기')
        return True
    if not hasattr(app, 'touches_picture') or not app.touches_picture(mx, my) or player.weapon is app.drawing:
        return False
    player.take_weapon(app.drawing)
    px, py = player.center()
    effects.append(Ring(player.win, px, py + 10, 46, player.weapon.color))
    effects.append(Popup(player.win, px, py + 50, '무기 장착!', player.weapon.color, 18))
    section.hint('weapon', '그림 무기', '좌클릭: 휘두르기 (그림의 모양대로 맞는다)',
                 '우클릭: 던지기 (사진 창에서 다시 집을 수 있음)')
    return True


def poke(mx, my):
    """기본 무기 찌르기: 창 안이면 몬스터를, 창 밖이면 창 테두리를 찌른다. 그림 무기를 들었으면 휘두른다"""
    if player.has('gun'):
        shot = player.shoot(mx, my)
        if shot:
            thrown.append(shot)
            sound.play('shoot')
        return
    if player.weapon is not None:
        tip = player.swing(mx, my)
        if tip is None:
            return
        sound.play('throw')
        tx, ty = tip
        thrown.extend(paintbucket.ranged(player, mx, my, sys.modules[__name__]))    # 색칠된 창: 원거리 탄도 함께
        swing_hits()                        # 첫 프레임에 닿은 적도 바로 맞는다
    else:
        tip = player.poke(mx, my)
        if tip is None:
            return
        sound.play('poke')
        tx, ty = tip
        hx, hy = player.hand()
        effects.append(PokeTrail(player.win if player.inside else player.layer, hx, hy, tx, ty,
                                 clip=player.inside))
    layer = player.win if player.inside else player.layer
    if player.inside and player.weapon is None:
        for m in monsters:
            if m.win is not player.win or m.dead:
                continue                    # 다른 폴더 몬스터는 창이 없어서 위치도 없다
            l, b, w, h = m.rect()
            if l - 12 <= tx <= l + w + 12 and b - 12 <= ty <= b + h + 12:
                m.hit(POKE_DAMAGE, 'poke', player.center()[0])
                effects.append(Spark(m.win, tx, ty))
                impact(0.03, 0.08, 2)
                effects.append(Popup(m.win, *m.center(), str(POKE_DAMAGE), (255, 200, 0)))
                return
    if player.inside:
        # 안쪽에서 창 테두리(내용 영역 가장자리)를 찔렀으면 금이 가고, 세 번째에 깨고 나간다
        win = player.win
        cl, cb, cw, ch = win.client_rect()
        edge = 10
        if cl + edge <= tx <= cl + cw - edge and cb + edge <= ty <= cb + ch - edge:
            return
        x, y = min(max(tx, cl), cl + cw), min(max(ty, cb), cb + ch)
        effects.append(Spark(win, x, y, (120, 120, 120), clip=False))
        sound.play('crack')
        if win.crack(x, y) >= BREAK_HITS:
            effects.append(Ring(win, x, y, 40, (60, 60, 60), clip=False))
            win.shatter()
            player.break_out(win, (x, y))
        return
    win = wm.hit(tx, ty)[0]
    if win is None or win in player.ghosts:
        return
    effects.append(Spark(layer, tx, ty, (120, 120, 120), clip=False))
    sound.play('crack')
    if win.crack(tx, ty) >= BREAK_HITS:
        effects.append(Ring(layer, tx, ty, 40, (60, 60, 60), clip=False))
        win.shatter()
        wm.focus(win)
        player.enter(win, (tx, ty))


def platforms(win):
    return win.app.platforms()


def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def explode(win, x, y, radius, damage):
    effects.append(Ring(win, x, y, radius))
    sound.play('boom')
    impact(0.08, 0.35, 10)
    effects.append(Spark(win, x, y, (255, 140, 0), 8))
    px, py = player.center()
    if player.win is win and (px - x) ** 2 + (py - y) ** 2 <= radius ** 2:
        hurt_player(damage, x)
    for m in monsters:
        if m.win is win and not m.dead:
            mx, my = m.center()
            if (mx - x) ** 2 + (my - y) ** 2 <= radius ** 2:
                m.hit(damage, 'blast', x)
                effects.append(Popup(win, mx, my + 20, str(damage)))
    if hasattr(win.app, 'split_at'):
        win.app.split_at(x, y, radius)


def hurt_player(damage, from_x):
    if player.hurt(damage, from_x):
        px, py = player.center()
        effects.append(Spark(player.win if player.inside else player.layer, px, py, CLOSE_RED, clip=player.inside))
        impact(0.05, 0.18, 5)
        effects.append(Popup(player.win, px, py + 44, '-%d' % damage))
        return True
    return False


def swing_hits():
    """그림 무기를 휘두르는 동안: 그림의 칠한 칸이 닿은 몬스터를 한 번씩 맞힌다"""
    if player.has('drawing') and player.swing_active():
        # 휘두르는 끝에서 속성 알갱이
        layer = player.win if player.inside else player.layer
        tx, ty = player.weapon_tip()
        for _ in range(2):
            effects.append(Mote(layer, tx + random.uniform(-6, 6), ty + random.uniform(-6, 6),
                                player.weapon.element, clip=player.inside))
    if not player.has('drawing') or not player.swing_active() or not player.inside:
        return
    pts = player.weapon_points()
    w = player.weapon
    for m in monsters:
        if m.win is not player.win or m.dead or m in player.swing_hits:
            continue
        l, b, mw, mh = m.rect()
        hit = next(((x, y) for x, y in pts if l - 4 <= x <= l + mw + 4 and b - 4 <= y <= b + mh + 4), None)
        if hit is None:
            continue
        player.swing_hits.append(m)
        damage = w.strike(m, sys.modules[__name__], player.center()[0])
        big = damage >= 20 or w.element == 'heavy'
        effects.append(ElementBurst(m.win, hit[0], hit[1], w.element, w.color, big))
        effects.append(Popup(m.win, *m.center(), str(damage), w.color, 24 if big else 20))
        impact(0.08 if big else 0.05, 0.2 if big else 0.15, 8 if big else 4)


def dash_hits():
    """F5 Run 대쉬: 지나가며 닿은 적을 한 번씩 관통 데미지"""
    if not player.dash_power or player.dash_t <= 0 or not player.inside:
        return
    body = (player.x, player.y, 48, 64)
    for m in monsters:
        if m.win is player.win and not m.dead and m not in player.dash_hits and overlap(body, m.rect()):
            player.dash_hits.append(m)
            m.hit(player.dash_power, 'f5', player.center()[0])
            mx, my = m.center()
            effects.append(Spark(m.win, mx, my, (229, 20, 0), 10))
            effects.append(Popup(m.win, mx, my + 24, str(player.dash_power), (229, 20, 0), 22))
            impact(0.05, 0.15, 6)


def shot_walls():
    """중단점이 창 테두리에 맞으면 금을 낸다. 세 번째에 부서진다
    창 밖에서: 부순 창이 3초 동안 열려서 걸어(대쉬해서) 들어갈 수 있다
    창 안에서: 부순 자리가 3초 동안 열려서 그쪽으로 가면 깨고 나간다"""
    for t in thrown:
        if t.name != 'breakpoint' or t.dead and not getattr(t, 'wall', None):
            continue
        if t.win is None:
            win = wm.hit(t.x, t.y)[0]
            if win is None or win in player.ghosts:
                continue
            t.dead = True
            x, y = t.x, t.y
            effects.append(Spark(player.layer, x, y, (229, 20, 0), 6, clip=False))
            if win.crack(x, y) >= BREAK_HITS:
                effects.append(Ring(player.layer, x, y, 40, (229, 20, 0), clip=False))
                win.shatter()
                win.hole = (win.hole[0], win.hole[1], 3.0)
                win.breach = 3.0
                section.hint('breach', '창이 뚫렸습니다', '3초 안에 걸어서(또는 대쉬로) 들어가세요.')
        elif t.wall:
            win, (x, y) = t.win, t.wall
            t.wall = None
            if win not in wm.visible():
                continue
            effects.append(Spark(win, x, y, (229, 20, 0), 6, clip=False))
            if win.crack(x, y) >= BREAK_HITS:
                effects.append(Ring(win, x, y, 40, (229, 20, 0), clip=False))
                win.shatter()
                win.hole = (win.hole[0], win.hole[1], 3.0)
                win.exit = (x, y, 3.0)
                section.hint('exit', '벽이 뚫렸습니다', '뚫린 자리로 가면 창 밖으로 나갑니다 (3초).')
    # 안쪽 벽이 뚫린 창: 그 자리 가까이 가면 깨고 나간다
    if player.inside and player.win.exit:
        x, y, _ = player.win.exit
        px, py = player.center()
        if abs(px - x) < 70 and abs(py - y) < 80:
            win = player.win
            win.exit = None
            player.break_out(win, (x, y))


def fight():
    swing_hits()
    dash_hits()
    shot_walls()
    for t in thrown:
        for m in monsters:
            if t.win is None or t.dead or m.dead or m.win is not t.win or m in t.hits:
                continue                    # 창 밖에서 던진 버튼은 몬스터(창 안에만 있음)를 못 맞힌다
            if overlap(t.rect(), m.rect()):
                if hasattr(t, 'strike'):
                    t.strike(m, sys.modules[__name__])
                    if t.name == 'drawing':
                        effects.append(ElementBurst(m.win, *m.center(), t.drawing.element, t.drawing.color, True))
                else:
                    m.hit(t.damage, getattr(t, 'kind', t.name), t.x)
                t.struck(m)
                mx, my = m.center()
                heavy = t.name == 'close'
                effects.append(Spark(m.win, mx, my, CLOSE_RED if heavy else (255, 200, 0), 10))
                effects.append(Ring(m.win, mx, my, 34, WHITE))
                effects.append(Popup(m.win, mx, my + 24, str(t.damage), (255, 200, 0), 22))
                impact(0.07 if heavy else 0.05, 0.2, 7 if heavy else 5)
    if not player.inside or player.dead:
        return
    body = (player.x, player.y, 48, 64)
    for m in monsters:
        if m.win is player.win and not m.dead and m.contact_damage and overlap(body, m.rect()):
            if hurt_player(m.contact_damage, m.center()[0]) and isinstance(m, BugWorm):
                m.bounce(player.center())
    for d in bullets:
        if d.win is player.win and overlap(body, d.rect()):
            d.dead = True
            hurt_player(d.value, d.x)


def update_world(dt):
    game = sys.modules[__name__]
    spawner.update(dt, game)
    player.pull = (0.0, 0.0)                # 블랙홀이 이번 프레임에 다시 정한다
    for m in monsters:
        m.win = level.window_for(m.folder, wm)
        if m.win is not None:
            m.update(dt, game)
    for d in bullets + effects:
        d.update(dt, game)
    fight()
    monster_sounds()
    monsters[:] = [m for m in monsters if not m.dead]
    bullets[:] = [d for d in bullets if not d.dead]
    effects[:] = [e for e in effects if not e.dead]


def draw_layer(win):
    """win 창 바로 위 층(None이면 바탕화면 층)에 있는 몬스터·탄·포인터·던진 버튼"""
    for m in monsters:
        if m.win is win and win is not None:
            m.draw()
    for d in bullets + effects:
        if d.win is win:
            d.draw()
    for t in thrown:
        if t.win is win:
            t.draw()
    if player.layer is win:
        player.draw()


def render():
    if shake_t > 0:
        # SDL 뷰포트는 음수 위치를 못 받아서, 0~진폭 사이로만 밀고 드러난 가장자리는 검게 둔다
        amp = max(1, int(shake_amp * min(1.0, shake_t / 0.2)))
        gfx.fill(0, 0, W, H, BLACK)
        ox, oy = random.randint(0, amp), random.randint(0, amp)
        SDL_RenderSetViewport(pico2d.pico2d.renderer, SDL_Rect(ox, oy, W, H))
    else:
        ox = oy = 0
    draw_scene()
    uiblocks.capture_pending(ox, oy)        # 이번 프레임에 뜯은 UI 조각의 모습을 떠 둔다
    snip.grab()                             # 캡처 시작: 이 화면을 떠서 멈춘다
    snip.draw()
    SDL_RenderSetViewport(pico2d.pico2d.renderer, None)


def draw_scene():
    desktop.draw()
    draw_layer(None)
    wm.draw(draw_layer)
    desktop.draw_drag()
    taskbar.draw(wm, start.open, panel.key if panel else None)
    player.draw_hud()
    draw_boss_bar()
    if remove.quest is not None:
        remove.quest.draw_overlay()
    toast.draw()
    start.draw()
    if panel is not None:
        panel.draw()
    if shell.menu:
        shell.menu.draw()
    if player.has('bucket') and player.weapon.wheel:
        player.weapon.draw_wheel(*player.center())
    if player.mode == 'on':
        draw_crosshair(*mouse)


def visible_boss():
    """보이는 창에 있는 살아 있는 보스 (없으면 None)"""
    return next((m for m in monsters if getattr(m, 'boss', False) and m.win is not None and not m.dead), None)


def monster_sounds():
    """잡몹이 쓰러지면 '뽁', 보스가 처음 보이는 창에 나타나면 포효"""
    for m in monsters:
        if m.win is None:
            continue
        if m.dead:
            if not getattr(m, 'boss', False):
                sound.play('pop')
        elif getattr(m, 'boss', False) and not getattr(m, 'roared', False):
            m.roared = True
            sound.play('roar')


def draw_boss_bar():
    """보스가 보이는 창에 있으면 화면 위쪽 가운데에 이름과 큰 HP 막대"""
    boss = visible_boss()
    if boss is None:
        return
    w, l, y = 720, (W - 720) // 2, H - 64
    gfx.fill(l - 12, y - 12, w + 24, 50, (0, 0, 0, 170))
    gfx.text(boss.title, l, y + 26, 14, WHITE, FONT_BOLD)
    if getattr(boss, 'phase', 1) == 2:
        gfx.text('2페이즈', l + w, y + 26, 12, (255, 120, 120), FONT_BOLD, align='right')
    gfx.fill(l, y, w, 12, (60, 60, 60))
    k = max(0, boss.hp) / boss.max_hp
    gfx.fill(l, y, int(w * k), 12, CLOSE_RED if getattr(boss, 'state', '') != 'stagger' else (255, 200, 0))
    gfx.frame(l, y, w, 12, (200, 200, 200))
    gfx.text('%d / %d' % (max(0, boss.hp), boss.max_hp), l + w / 2, y + 6, 10, WHITE, FONT_BOLD, align='center')


def draw():
    display.begin()
    render()
    display.present()

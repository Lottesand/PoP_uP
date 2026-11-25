# 크롬 공룡 2페이즈(거대 익룡 · 탭 이동 · 영상 숨기 · 새끼 공룡 · 광고 창), 새 사이트, Alt+Tab
import os
import random
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'game'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
from sdl2 import *
import gfx, fs, shell, apps, browser, sites, textbox, game_framework, play_mode as pm, level
from bosses import ChromeDino, MiniDino, Ptero, Feather, PageHole, FloorShot
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
random.seed(5)
ok = []


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def step(sec, draw=False):
    for i in range(max(1, int(sec * 60))):
        pm.hitstop = 0
        pm.update()
        if draw or i % 10 == 0:
            clear_canvas(); pm.render()


P, S = pm.player, pm.section
S.skip_to(pm, 'web')
pm.open_app('browser'); bwin = pm.wm.active; app = bwin.app
bwin.x, bwin.y = 300, 100
step(0.1)

# ---------------------------------------------------------------- 사이트
bad = []
for url in sites.WILD + [sites.NAMU + '없는문서', 'naver.com/search?q=%EC%9D%B5%EB%A3%A1'] + ['%s/%s' % (sites.CAFE, k) for k in sites.POSTS]:
    app.go(url)
    clear_canvas(); pm.render()
    l, b, w, h = app.content
    if any(not (l <= x0 < x1 <= l + w and b < y < b + h) for x0, x1, y in app.steps):
        bad.append(url)
check('every site draws and its platforms stay in the page %s' % bad, not bad)
app.go(sites.NAVER); clear_canvas(); pm.render()
check('naver has platforms and links to cafe and namuwiki', len(app.steps) >= 4
      and {sites.CAFE, sites.NAMU + '크롬_공룡'} <= {u for r, u in app.links if isinstance(u, str)})
x, y, w, h = app.nsearch_rect
pm.mouse_down(x + w / 2, y + h / 2); pm.mouse_up(0, 0)
check('naver search box takes text', textbox.focus is app.nsearch)
app.nsearch.set_text('공룡'); app.nsearch.on_enter('공룡')
check('naver search page', app.page_title == '공룡 : 네이버 검색')
check('google also finds the new sites', any(u.startswith('namu') for u, t in browser.search_sites('공룡')))
app.go('google.com')

# ---------------------------------------------------------------- 검색창을 건드리면 (잔몹이 남아 있어도) 공룡이 나온다
import textbox as tb
step(0.1)
check('not yet', S.dino is None)
x, y, w, h = app.search_rect
pm.mouse_down(x + w / 2, y + h / 2); pm.mouse_up(0, 0); step(0.05)
check('clicking the google search box brings the dino out', isinstance(S.dino, ChromeDino) and S.dino in pm.monsters)
pm.monsters.remove(S.dino); S.dino = None; tb.set_focus(None)
P.enter(bwin, (x + w / 2, y + h / 2)); step(0.05)
check('walking into the search box too', isinstance(S.dino, ChromeDino))
P.force_out(); pm.monsters.remove(S.dino); S.dino = None

# ---------------------------------------------------------------- 보스 등장
P.enter(bwin, (bwin.x + 500, bwin.y + 120)); P.invincible = 9999
for m in pm.monsters:
    if m.folder is fs.WEB:
        m.dead = True
step(0.1)
D = S.dino
D.state, D.timer = 'idle', 99
D.rx, D.ry, D.vx, D.vy = 300, 0, 0, 0
D.state, D.timer = 'roar', 0.1
step(0.2)
check('roar calls mini dinos', D.minis(pm) == 2)
mini = next(m for m in pm.monsters if isinstance(m, MiniDino))
P.x = bwin.x + (60 if mini.center()[0] > bwin.x + 550 else 1000)
d0 = abs(mini.center()[0] - P.center()[0])
step(1.5)
check('mini dinos run at the player', abs(mini.center()[0] - P.center()[0]) < max(100, d0 - 60))
D.state, D.timer = 'idle', 99
n = len(app.tabs)
random.seed(1)
D.burrow(pm, 1)
check('burrow makes a hole', any(isinstance(e, PageHole) for e in pm.effects))
hp = D.hp
seen_gone = False
for _ in range(150):
    pm.hitstop = 0
    pm.update()
    if D.gone:
        seen_gone = True
        D.hit(50, 'poke', 0)
    if D.state == 'stagger':
        break
check('untouchable inside the hole', seen_gone and D.hp == hp)
check('comes out on another tab and stomps', len(app.tabs) == n + 1 and app.tab.boss and D.state == 'stagger')

# ---------------------------------------------------------------- 진화
D.state, D.timer = 'idle', 99
D.hp = D.max_hp // 2
step(0.1)
check('phase 2 starts with a transformation', D.state == 'morph' and D.form == 'dino')
hp = D.hp; D.hit(30, 'close', 0)
check('no damage while transforming', D.hp == hp)
step(2.0, draw=True)
check('becomes a giant pterosaur', D.form == 'ptero' and D.title == '크롬 익룡' and D.w > 150)
D.state, D.timer, D.last = 'hover', 99, None
step(1.2)
check('it flies', D.ry > 100)
D.state, D.timer, D.cactus_left = 'feathers', 0.1, 2
step(0.2)
check('feathers fan out', sum(isinstance(b, Feather) for b in pm.bullets) == 5)
pm.bullets.clear()
D.start_aim(); step(0.4, draw=True)
x_aim = D.aim[0]
for _ in range(180):
    pm.hitstop = 0
    pm.update()
    if D.state == 'stagger':
        break
check('dive crashes into the floor: stagger + shockwaves', D.state == 'stagger' and D.ry < 5
      and sum(isinstance(b, FloorShot) for b in pm.bullets) == 2)
hp = D.hp; D.hit(10, 'close', 0)
check('full damage after the crash', hp - D.hp == 10)
D.state, D.timer, D.tick = 'storm', 3.0, 0.0
urls = set()
for _ in range(160):
    pm.hitstop = 0
    pm.update(); urls.add(app.url)
    D.timer = max(D.timer, 0.5)
check('tab storm visits several sites', len(urls) >= 3)
check('but never opens endless tabs', sum(t.boss for t in app.tabs) <= D.MAX_TABS)
D.state, D.timer = 'hover', 99
D.burrow(pm, 3)
urls = set()
for _ in range(240):
    pm.hitstop = 0
    pm.update(); urls.add((app.active, app.url))
    if D.state in ('dive', 'stagger'):
        break
check('hops through several tabs, then dives', len(urls) >= 3 and D.state in ('dive', 'stagger'))

# ---------------------------------------------------------------- 영상 속에 숨기
D.state, D.timer, D.trail = 'hover', 99, []
D.go_hide(pm)
step(0.5, draw=True)
check('hides in a youtube video', D.state == 'hide' and app.url.startswith('youtube.com/watch') and app.tab.playing)
v, r = D.screen_in_video(), D.rect()
check('its body is inside the video', v and v[0] <= r[0] and r[0] + r[2] <= v[0] + v[2] and v[1] <= r[1])
for _ in range(D.HIDE_HITS):
    D.hit(4, 'poke', 0)
step(0.1)
check('three hits drag it out, stunned', D.state == 'stagger' and D.timer > 1.5)
D.state, D.timer = 'hover', 99
D.go_hide(pm); step(0.3, draw=True)
app.close_tab()
step(0.1)
check('closing that tab kicks it out', D.state == 'stagger')
D.state, D.timer = 'hover', 99
D.go_hide(pm); step(8.5)
check('left alone it attacks by itself', D.state not in ('hide',))
# 광고 창
D.state, D.timer = 'hover', 99
D.open_ads(pm); step(0.1, draw=True)
check('opens ad windows', len(D.ads) == 2 and all(w in pm.wm.windows for w in D.ads))
check('the boss page is still the Chrome window', level.window_for(fs.WEB, pm.wm) is bwin)
step(5.2)
D.state, D.timer = 'hover', 99
check('ads close themselves', not D.ads)
# 오래 두고 봐도 멈추거나 죽지 않는다 (모든 행동이 섞인다)
D.hp = 9999
D.state, D.timer, D.last = 'hover', 0.1, None
kinds = set()
for i in range(60 * 90):
    pm.hitstop = 0
    pm.update(); kinds.add(D.state)
    if i % 6 == 0:
        clear_canvas(); pm.render()
check('90 seconds of every attack %s' % sorted({'hover', 'aim', 'dive', 'stagger', 'feathers', 'burrow', 'hole', 'peek',
                                                'hide', 'storm', 'roar'} - kinds),
      {'dive', 'feathers', 'peek', 'hide', 'storm', 'roar'} <= kinds and bwin in pm.wm.windows)
check('mini dinos stay few', D.minis(pm) <= D.MAX_MINIS)
D.open_ads(pm)
D.state = 'stagger'; D.hp = 1; D.hit(5, 'close', 0)
step(0.2)
check('when it dies tabs, ads and minis are cleaned up', S.state == 'appdata' and not any(t.boss for t in app.tabs)
      and not any(isinstance(m, (MiniDino, Ptero)) for m in pm.monsters)
      and not any(isinstance(w.app, sites.AdPopup) for w in pm.wm.windows))

# ---------------------------------------------------------------- Alt+Tab
P.force_out()
P.mode = 'off'
for w in list(pm.wm.windows):
    pm.wm.close(w)
pm.open_app('notepad'); a = pm.wm.active
pm.open_app('paint'); c = pm.wm.active


def key(sym, down=True, mod=0):
    e = textbox.Event(SDL_KEYDOWN if down else SDL_KEYUP)
    e.key, e.mod = sym, mod
    return pm.alt_key(e)


def alt_tab(*mods):
    key(SDLK_LALT)
    for m in mods:
        key(SDLK_TAB, mod=KMOD_LALT | m)
        clear_canvas(); pm.render()


alt_tab(0); check('Alt+Tab shows the list', pm.panel is not None and pm.panel.key == 'alttab')
key(SDLK_LALT, False)
check('letting go of Alt switches to the last window', pm.wm.active is a and pm.panel is None)
pm.wm.minimize(c)
alt_tab(0); key(SDLK_LALT, False)
check('restores a minimized window', pm.wm.active is c and c.state == 'normal')
alt_tab(0, 0)
check('Tab again moves on; the last cell is the way out', pm.panel.index == 2 == len(pm.panel.wins))
mode = P.mode
check('Shift while choosing does not change the mode', key(SDLK_LSHIFT) and P.mode == mode)
key(SDLK_TAB, mod=KMOD_LALT | KMOD_LSHIFT)
check('Shift+Tab goes back', pm.panel.index == 1)
key(SDLK_ESCAPE); key(SDLK_LALT, False)
check('Esc cancels', pm.panel is None and pm.wm.active is c)
browser.Browser.online = False
close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

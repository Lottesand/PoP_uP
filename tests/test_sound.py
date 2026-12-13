# 소리: 모든 소리 이름에 wav가 있는가, 무기 바꾸기 · 버리기 · 압축 · 페인트 · 잡몹 처치 · 보스 등장 · 구간 클리어
# 소리와 배경음악 (평소 ↔ 보스전, 잠금 · 절전이면 멈춤)
import glob
import os
import re
import struct
import sys
import wave
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'game'))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from pico2d import open_canvas, close_canvas, hide_lattice, clear_canvas
from sdl2 import SDLK_r, SDLK_e, SDLK_z
import gfx, fs, textbox, sound, game_framework, play_mode as pm, player as pl, paintbucket as pb
import make_sounds
from config import *

open_canvas(W, H); hide_lattice(); gfx.init(); textbox.init()
pm.TUTORIAL = False; pm.level.SPAWNING = False; pm.init()
game_framework.frame_time = 1 / 60
ok = []
SOUNDS = os.path.join(HERE, 'game', 'assets', 'sounds')


def check(n, c):
    ok.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n)


def step(sec):
    for _ in range(max(1, int(sec * 60))):
        pm.hitstop = 0
        pm.update()
        clear_canvas(); pm.render()


def heard(name):
    return name in sound.played


# ---- 이름 · 파일
used = set()
for path in glob.glob(os.path.join(HERE, 'game', '*.py')):
    src = open(path, encoding='utf-8').read()
    used |= set(re.findall(r"sound\.play\('([a-z_]+)'\)", src))
used |= {'fire', 'ice', 'leaf', 'zap', 'hit', 'heavy', 'poke'}     # 사전 · 식으로 고르는 소리
known = set(sound.SYSTEM + sound.GAME)
check('every sound the code plays is a known name', used <= known)
check('every known sound and track has a wav made by tools/make_sounds.py',
      all(os.path.exists(os.path.join(SOUNDS, n + '.wav')) for n in known | set(sound.MUSIC_GAIN))
      and known | set(sound.MUSIC_GAIN) <= set(make_sounds.SOUNDS) | set(make_sounds.MUSIC))
loops = []
for name in sound.MUSIC_GAIN:
    w = wave.open(os.path.join(SOUNDS, name + '.wav'))
    n = w.getnframes()
    data = struct.unpack('<%dh' % n, w.readframes(n))
    loops.append(n / w.getframerate() >= 10 and max(abs(v) for v in data) < 32000 and abs(data[0] - data[-1]) < 3000)
check('both music loops are 10 s+, do not clip and join end to start', all(loops))

# ---- 윈도우 시스템 소리는 진짜 윈도우 소리 (C:\Windows\Media)
same = []
for name, file in make_sounds.WINDOWS.items():
    src = os.path.join(make_sounds.MEDIA, file)
    if os.path.exists(src):
        same.append(open(src, 'rb').read() == open(os.path.join(SOUNDS, name + '.wav'), 'rb').read())
check('the Windows system sounds are the real ones from Windows Media (%d)' % len(same), same and all(same))
check('every Windows sound is a system sound (system volume)', set(make_sounds.WINDOWS) <= set(sound.SYSTEM))
import power_mode
sound.played.clear()
power_mode.kind = 'signout'; power_mode.init()
check('signing out plays the Windows log-off sound', heard('logoff'))
import explorer
sound.played.clear()
explorer.Explorer.empty_trash(type('E', (), {'node': fs.Node('빈 휴지통', fs.FOLDER)})())
check('emptying the recycle bin plays the recycle sound', heard('recycle'))

# ---- 평소 음악
step(0.1)
check('the desktop plays the calm music', sound.now_playing == 'bgm_calm')

# ---- 무기: R 바꾸기 · E 버리기
P = pm.player
P.take_weapon(pb.PaintBucket())
pic = fs.DOCUMENTS.children[1].children[0].picture
P.take_weapon(pic)
sound.played.clear()
pm.key_down(SDLK_r)
check('R swaps weapons with a click', heard('swap') and P.weapon.kind == 'bucket')
pm.key_down(SDLK_e)
check('E drops the other weapon with a thud', heard('drop') and P.other is None)

# ---- Z 압축 · 풀기
pl.Pointer.can_zip = True
sound.played.clear()
pm.key_down(SDLK_z); pm.key_down(SDLK_z)
check('Z zips then unzips with their own sounds', heard('zip') and heard('unzip'))
pl.Pointer.can_zip = False

# ---- 잡몹 처치 · 보스 등장 · 보스 음악
S = pm.section
S.skip_to(pm, 'web')
pm.open_app('browser'); bw = pm.wm.active
bw.x, bw.y, bw.w, bw.h = 260, 90, 1400, 900
step(0.2)
mob = next(m for m in pm.monsters if m.folder is fs.WEB and not m.dead)
sound.played.clear()
mob.dead = True
step(0.05)
check('a beaten monster pops', heard('pop'))
sound.played.clear()
S.ambush(pm, bw)
step(0.3)
check('the boss roars when it shows up', heard('roar') and S.dino.roared)
check('a visible boss switches to the boss music', sound.now_playing == 'bgm_boss')
sound.played.clear()
step(0.3)
check('it roars only once', not heard('roar'))
pm.wm.minimize(bw) if hasattr(pm.wm, 'minimize') else pm.wm.close(bw)
step(0.1)
check('hiding the boss window goes back to the calm music', sound.now_playing == 'bgm_calm')

# ---- 구간 클리어 · 잠금
sound.played.clear()
S.report(pm, '구간 테스트 클리어', '한 줄')
check('a section clear plays the fanfare', heard('clear'))
pm.pause()
check('lock · sleep · BSOD stop the music', sound.now_playing is None)
pm.resume()
step(0.05)
check('coming back starts it again', sound.now_playing == 'bgm_calm')

close_canvas()
print('%d/%d passed' % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)

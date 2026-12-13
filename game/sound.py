# 소리: assets/sounds/*.wav (tools/make_sounds.py가 만든다. 시스템 소리는 C:\Windows\Media의 진짜 윈도우 소리). 크기 = 마스터 음량 x (시스템 | 게임) 음량.
# init()을 부르기 전(테스트)이나 스피커가 없을 때는 조용히 아무 일도 하지 않는다.
import os
import time

import pico2d.pico2d as p2
from pico2d import load_wav

import settings
from config import ASSETS

SYSTEM = ('startup', 'shutdown', 'logoff', 'notify', 'error', 'beep', 'ding', 'click', 'usb', 'usb_out', 'recycle')
GAME = ('poke', 'hit', 'heavy', 'hurt', 'jump', 'throw', 'boom', 'bsod', 'eat', 'grab', 'shoot', 'crack', 'dash', 'hum',
        'swap', 'drop', 'zip', 'unzip', 'splash', 'pop', 'fire', 'ice', 'leaf', 'zap', 'roar', 'clear')
MUSIC_GAIN = {'bgm_calm': 0.9, 'bgm_boss': 0.45}      # 배경음악 크기 (효과음보다 작게)
_wavs = {}
_music = {}
now_playing = None              # 지금 흐르는 배경음악 이름 (테스트도 본다)
_last = {}
played = []                     # 최근에 낸 소리 이름들 (테스트용)


def init():
    if not p2.audio_on:
        return
    for name in SYSTEM + GAME:
        path = os.path.join(ASSETS, 'sounds', name + '.wav')
        if os.path.exists(path):
            _wavs[name] = load_wav(path)
    for name in MUSIC_GAIN:
        path = os.path.join(ASSETS, 'sounds', name + '.wav')
        if os.path.exists(path):
            _music[name] = p2.load_music(path)
    p2.Mix_AllocateChannels(24)
    apply()
    settings.listeners.append(changed)


def close():
    """창을 닫기 전에 소리 데이터를 놓는다"""
    music(None)
    _wavs.clear()
    _music.clear()


def changed(key):
    if key in ('volume', 'mute', 'vol_system', 'vol_game'):
        apply()


def level(kind='game'):
    """실제 크기 0~1"""
    if settings.get('mute'):
        return 0.0
    return settings.get('volume') / 100 * settings.get('vol_system' if kind == 'system' else 'vol_game') / 100


def apply():
    for name, wav in _wavs.items():
        wav.set_volume(int(round(128 * level('system' if name in SYSTEM else 'game'))))
    m = _music.get(now_playing)
    if m is not None:
        m.set_volume(int(round(128 * level('game') * MUSIC_GAIN[now_playing])))


def music(name):
    """배경음악을 name으로 바꾼다 (None이면 멈춘다). 같은 곡이면 그대로 둔다"""
    global now_playing
    if name == now_playing:
        return
    old = _music.get(now_playing)
    now_playing = name
    if old is not None:
        old.stop()
    m = _music.get(name)
    if m is not None:
        m.repeat_play()
        apply()


def play(name):
    now = time.time()
    if now - _last.get(name, 0) < 0.04:         # 같은 소리가 한 번에 겹쳐 커지지 않게
        return
    _last[name] = now
    played.append(name)
    del played[:-20]
    wav = _wavs.get(name)
    if wav is not None:
        wav.play()


def set_volume(v):
    """마스터 음량을 움직이면 음 소거도 풀린다 (윈도우와 같다)"""
    settings.set('volume', v)
    settings.set('mute', False)


def glyph():
    """작업 표시줄 스피커 기호"""
    v = settings.get('volume')
    if settings.get('mute'):
        return chr(0xE74F)
    return chr(0xE992 if v == 0 else 0xE993 if v < 34 else 0xE994 if v < 67 else 0xE995)

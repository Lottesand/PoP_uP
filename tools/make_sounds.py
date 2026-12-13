# 게임 · 시스템 효과음을 계산으로 만들어 game/assets/sounds에 저장한다:  python tools/make_sounds.py
# 윈도우 시스템 소리는 이 PC의 C:\Windows\Media에 있는 진짜 소리를 복사해 쓴다 (없으면 계산한 소리).
import math
import os
import shutil
import random
import struct
import wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'assets', 'sounds')
rnd = random.Random(7)


def tone(f0, f1, dur, vol=0.5, shape='sine', attack=0.005, decay=3.0, start=0.0):
    """(시작 초, 표본들): f0→f1로 미끄러지고 점점 작아지는 음"""
    n = int(RATE * dur)
    out, phase, low = [], 0.0, 0.0
    for i in range(n):
        k = i / n
        f = f0 + (f1 - f0) * k
        phase += f / RATE
        if shape == 'sine':
            v = math.sin(2 * math.pi * phase)
        elif shape == 'bell':
            v = 0.7 * math.sin(2 * math.pi * phase) + 0.3 * math.sin(6 * math.pi * phase) * math.exp(-8 * k)
        elif shape == 'square':
            v = 0.5 if phase % 1 < 0.5 else -0.5
        else:                                      # noise: f가 낮을수록 둔탁하다
            low += (rnd.uniform(-1, 1) - low) * min(1.0, f / 8000)
            v = low * 1.6
        env = min(1.0, i / RATE / attack) * math.exp(-decay * k) * min(1.0, (n - i) / (RATE * 0.01))
        out.append(v * env * vol)
    return start, out


def mix(*parts):
    n = max(int(s * RATE) + len(p) for s, p in parts)
    buf = [0.0] * n
    for s, p in parts:
        o = int(s * RATE)
        for i, v in enumerate(p):
            buf[o + i] += v
    return buf


def chord(freqs, gap, dur, vol, shape='bell', decay=4.0):
    return mix(*[tone(f, f, dur, vol, shape, 0.01, decay, i * gap) for i, f in enumerate(freqs)])


SOUNDS = {
    'startup': lambda: chord((262, 392, 523, 784), 0.16, 1.5, 0.22),
    'shutdown': lambda: chord((784, 523, 392, 262), 0.16, 1.2, 0.22),
    'notify': lambda: chord((784, 1175), 0.09, 0.6, 0.28),
    'error': lambda: chord((415, 311), 0.07, 0.5, 0.35),
    'ding': lambda: chord((988,), 0, 0.5, 0.35),
    'click': lambda: mix(tone(1800, 900, 0.03, 0.2)),
    'usb': lambda: chord((587, 880), 0.12, 0.4, 0.28),
    'poke': lambda: mix(tone(6000, 2500, 0.07, 0.4, 'noise'), tone(900, 500, 0.05, 0.15)),
    'hit': lambda: mix(tone(3000, 600, 0.14, 0.6, 'noise'), tone(320, 110, 0.13, 0.4)),
    'heavy': lambda: mix(tone(2000, 200, 0.3, 0.8, 'noise'), tone(180, 45, 0.3, 0.6)),
    'hurt': lambda: mix(tone(420, 130, 0.25, 0.35, 'square'), tone(2500, 500, 0.15, 0.35, 'noise')),
    'jump': lambda: mix(tone(260, 620, 0.13, 0.22, 'square')),
    'throw': lambda: mix(tone(2500, 7000, 0.16, 0.35, 'noise', 0.03)),
    'boom': lambda: mix(tone(1500, 80, 0.7, 0.9, 'noise', decay=4), tone(120, 30, 0.6, 0.6)),
    'bsod': lambda: mix(tone(110, 108, 1.1, 0.4, 'square', decay=1.0), tone(147, 146, 1.1, 0.25, 'square', decay=1.0)),
    'eat': lambda: mix(tone(500, 700, 0.07, 0.25), tone(700, 1000, 0.1, 0.25, start=0.08)),
    'grab': lambda: mix(tone(600, 1100, 0.07, 0.25)),
    'shoot': lambda: mix(tone(1400, 240, 0.13, 0.3, 'square'), tone(5000, 900, 0.1, 0.35, 'noise')),
    'crack': lambda: mix(tone(7000, 1500, 0.1, 0.55, 'noise'), tone(2400, 1200, 0.05, 0.15, 'square')),
    'hum': lambda: mix(tone(55, 48, 1.6, 0.5, 'square', 0.3, 1.2), tone(82, 70, 1.6, 0.3, decay=1.0),
                       tone(900, 200, 1.4, 0.2, 'noise', 0.4, 1.5)),
    'dash': lambda: mix(tone(1500, 5000, 0.2, 0.4, 'noise', 0.04)),
    # ---- 무기 · 압축 · 페인트
    'swap': lambda: mix(tone(900, 1300, 0.05, 0.2, 'square'), tone(1300, 1800, 0.05, 0.2, 'square', start=0.06)),
    'drop': lambda: mix(tone(700, 250, 0.12, 0.25, 'square')),
    'zip': lambda: mix(tone(800, 6000, 0.25, 0.3, 'noise', 0.02, 1.5), tone(300, 900, 0.25, 0.15, 'square', decay=1.5)),
    'unzip': lambda: mix(tone(6000, 800, 0.25, 0.3, 'noise', 0.02, 1.5), tone(900, 300, 0.25, 0.15, 'square', decay=1.5)),
    'splash': lambda: mix(tone(4000, 800, 0.35, 0.5, 'noise', 0.01, 5), tone(500, 200, 0.2, 0.15)),
    'pop': lambda: mix(tone(900, 1600, 0.06, 0.3), tone(6000, 2000, 0.08, 0.25, 'noise')),
    # ---- 속성 원거리 탄
    'fire': lambda: mix(tone(3000, 800, 0.25, 0.45, 'noise', 0.01), tone(220, 120, 0.2, 0.15, 'square')),
    'ice': lambda: mix(tone(1568, 1568, 0.35, 0.2, 'bell', 0.01, 4.0), tone(2093, 2093, 0.3, 0.2, 'bell', 0.01, 4.0, 0.04),
                       tone(9000, 6000, 0.06, 0.15, 'noise')),
    'leaf': lambda: mix(tone(6000, 3000, 0.18, 0.25, 'noise', 0.03), tone(700, 1100, 0.1, 0.12)),
    'zap': lambda: mix(tone(2000, 300, 0.15, 0.25, 'square'), tone(8000, 2000, 0.12, 0.3, 'noise')),
    # ---- 보스 등장 · 구간 클리어
    'roar': lambda: mix(tone(110, 70, 1.0, 0.5, 'square', 0.05, 1.8), tone(1200, 300, 1.0, 0.5, 'noise', 0.05, 1.8),
                        tone(165, 100, 1.0, 0.25, 'square', 0.05, 2.0)),
    'clear': lambda: chord((523, 659, 784, 1047), 0.1, 1.0, 0.22),
    # ---- 윈도우 시스템 소리 (C:\Windows\Media가 없을 때 쓰는 대용)
    'beep': lambda: chord((440, 330), 0.05, 0.4, 0.3),
    'logoff': lambda: chord((659, 523, 392), 0.14, 1.0, 0.22),
    'usb_out': lambda: chord((880, 587), 0.12, 0.4, 0.28),
    'recycle': lambda: mix(tone(5000, 1500, 0.5, 0.35, 'noise', 0.05, 2.5)),
}

# 게임 소리 이름 → 윈도우 기본 소리 구성표의 파일 (C:\Windows\Media)
WINDOWS = {
    'startup': 'Windows Logon.wav',                    # 로그인
    'shutdown': 'Windows Shutdown.wav',                # 시스템 종료
    'logoff': 'Windows Logoff Sound.wav',              # 로그아웃
    'notify': 'Windows Notify System Generic.wav',     # 알림 (토스트)
    'error': 'Windows Foreground.wav',                 # 오류 메시지 상자 (위험 경고)
    'beep': 'Windows Background.wav',                  # 기본 경고음 (음량 조절 확인음)
    'ding': 'Windows Ding.wav',
    'click': 'Windows Navigation Start.wav',           # 탐색 시작 (딸깍)
    'usb': 'Windows Hardware Insert.wav',              # 장치 연결
    'usb_out': 'Windows Hardware Remove.wav',          # 장치 분리
    'recycle': 'Windows Recycle.wav',                  # 휴지통 비우기
}
MEDIA = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'Media')


# ==================================================================== 배경음악 (끝과 처음이 이어지는 고리)
def note(m):
    """MIDI 번호 → 진동수"""
    return 440.0 * 2 ** ((m - 69) / 12)


def loop_mix(total, parts):
    """total초짜리 고리: 끝을 넘친 꼬리는 처음으로 감아 붙인다"""
    n = int(total * RATE)
    buf = [0.0] * n
    for s, p in parts:
        o = int(s * RATE)
        for i, v in enumerate(p):
            buf[(o + i) % n] += v
    return buf


def bgm_calm():
    """바탕 화면: 느린 Cmaj7 - Am7 - Fmaj7 - G6, 패드 + 종소리 아르페지오 + 베이스"""
    beat = 60 / 84
    chords = [(48, (60, 64, 67, 71)), (45, (57, 60, 64, 67)), (41, (57, 60, 64, 65)), (43, (55, 59, 62, 64))]
    parts = []
    for c, (root, tones) in enumerate(chords):
        t0 = c * 8 * beat
        for m in tones:
            parts.append(tone(note(m), note(m), 8 * beat, 0.035, 'sine', 0.6, 1.2, t0))
        for b in range(8):
            if b % 2 == 0:
                parts.append(tone(note(root), note(root), beat * 1.5, 0.16, 'sine', 0.01, 2.5, t0 + b * beat))
        for k in range(16):
            m = tones[(0, 1, 2, 3, 2, 1, 3, 2)[k % 8]] + 12
            parts.append(tone(note(m), note(m), beat * 1.2, 0.05, 'bell', 0.005, 5.0, t0 + k * beat / 2))
    return loop_mix(32 * beat, parts)


def bgm_boss():
    """보스전: 빠른 Am - F - G - E, 사각파 베이스 + 북 + 아르페지오"""
    beat = 60 / 150
    chords = [(45, (69, 72, 76)), (41, (65, 69, 72)), (43, (67, 71, 74)), (40, (64, 68, 71))]
    parts = []
    for c, (root, tones) in enumerate(chords):
        t0 = c * 8 * beat
        for k in range(16):                         # 8분음표 베이스 (옥타브 오르내림)
            m = root + (12 if k % 2 else 0)
            parts.append(tone(note(m), note(m), beat * 0.45, 0.11, 'square', 0.003, 4.0, t0 + k * beat / 2))
        for b in range(8):
            t = t0 + b * beat
            parts.append(tone(150, 45, 0.14, 0.5, 'sine', 0.002, 3.0, t))               # 큰북
            if b % 2:
                parts.append(tone(3500, 1200, 0.14, 0.22, 'noise', 0.002, 5.0, t))     # 작은북
            parts.append(tone(9000, 7000, 0.04, 0.06, 'noise', 0.001, 6.0, t + beat / 2))  # 하이햇
        for k in range(32):                         # 16분음표 아르페지오
            m = tones[(0, 1, 2, 1)[k % 4]] + (12 if (k // 8) % 2 else 0)
            parts.append(tone(note(m), note(m), beat * 0.22, 0.035, 'square', 0.002, 5.0, t0 + k * beat / 4))
    return loop_mix(32 * beat, parts)


MUSIC = {'bgm_calm': bgm_calm, 'bgm_boss': bgm_boss}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, make in list(SOUNDS.items()) + list(MUSIC.items()):
        data = [max(-1.0, min(1.0, v)) for v in make()]
        with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(struct.pack('<%dh' % len(data), *[int(v * 32000) for v in data]))
    copied = 0
    for name, file in WINDOWS.items():
        src = os.path.join(MEDIA, file)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(OUT, name + '.wav'))
            copied += 1
    print('윈도우 소리 %d/%d개 복사' % (copied, len(WINDOWS)))


if __name__ == '__main__':
    main()
    print('sounds ->', os.path.normpath(OUT))

# 게임 · 시스템 효과음을 계산으로 만들어 game/assets/sounds에 저장한다:  python tools/make_sounds.py
import math
import os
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
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, make in SOUNDS.items():
        data = [max(-1.0, min(1.0, v)) for v in make()]
        with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(struct.pack('<%dh' % len(data), *[int(v * 32000) for v in data]))


if __name__ == '__main__':
    main()
    print('sounds ->', os.path.normpath(OUT))

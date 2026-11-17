# 윈도우 설정 = 게임 설정. 값은 여기 한곳에 모으고, 바뀌면 바로 %APPDATA%/PoP_uP/settings.json에 저장한다.
# load()를 부르기 전(테스트)에는 기본값으로 움직이고 파일을 건드리지 않는다.
import json
import os

DEFAULTS = {
    # 시스템 > 디스플레이
    'resolution': [1920, 1080], 'fullscreen': False, 'brightness': 100,
    'night_light': False, 'night_strength': 48,
    # 시스템 > 소리
    'volume': 67, 'mute': False, 'vol_system': 100, 'vol_game': 100,
    # 시스템 > 알림 및 작업, 집중 지원, 전원
    'notify': True, 'notify_sound': True, 'focus_assist': False, 'screen_off': 0,
    # 개인 설정
    'accent': [0, 120, 215], 'dark_shell': True, 'dark_app': False, 'transparency': True, 'accent_shell': False,
    'bg_kind': 'picture', 'bg_color': [0, 99, 177],
    'start_tiles': True, 'start_apps': True, 'search_mode': 'box', 'taskview_button': True,
    # 시간 및 언어
    'clock24': False, 'clock_seconds': False,
    # 게임 · 접근성
    'shake': True, 'hitstop': True, 'show_fps': False, 'crosshair': 100,
}
CHOICES = {'search_mode': ('hidden', 'icon', 'box'), 'bg_kind': ('picture', 'color')}
LIMITS = {'brightness': (20, 100), 'night_strength': (0, 100), 'volume': (0, 100), 'vol_system': (0, 100),
          'vol_game': (0, 100), 'crosshair': (50, 250), 'screen_off': (0, 60)}
RESOLUTIONS = [(2560, 1440), (1920, 1080), (1760, 990), (1600, 900), (1440, 810), (1366, 768), (1280, 720), (1024, 576)]
ACCENTS = [(255, 185, 0), (247, 99, 12), (232, 17, 35), (234, 0, 94), (195, 0, 82), (154, 0, 137), (116, 77, 169),
           (0, 120, 215), (0, 99, 177), (0, 153, 188), (1, 133, 116), (16, 137, 62), (73, 130, 5), (104, 118, 138),
           (76, 74, 72), (81, 92, 107)]

values = {}
listeners = []                  # 값이 바뀔 때 부르는 함수 (이름)
path = None                     # None이면 저장하지 않는다


def reset():
    """모두 기본값으로 (listeners에는 알리지 않는다)"""
    values.clear()
    values.update({k: list(v) if isinstance(v, list) else v for k, v in DEFAULTS.items()})


reset()


def _valid(key, v):
    """저장 파일의 값이 쓸 수 있는 값인가 (손으로 고친 파일 때문에 게임이 죽지 않게)"""
    d = DEFAULTS[key]
    if key in CHOICES:
        return v in CHOICES[key]
    if key in LIMITS:
        return type(v) is int and LIMITS[key][0] <= v <= LIMITS[key][1]
    if key == 'resolution':
        return isinstance(v, list) and tuple(v) in RESOLUTIONS
    if isinstance(d, list):
        return isinstance(v, list) and len(v) == 3 and all(type(x) is int and 0 <= x <= 255 for x in v)
    return type(v) is type(d)


def load(file=None):
    global path
    path = file or os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'PoP_uP', 'settings.json')
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(data, dict):
        values.update({k: v for k, v in data.items() if k in DEFAULTS and _valid(k, v)})


def save():
    if path is None:
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(values, f, ensure_ascii=False, indent=1)
    except OSError:
        pass                    # 저장을 못 해도 게임은 계속한다


def get(key):
    return values[key]


def set(key, v, store=True):
    if key in LIMITS:
        v = int(min(LIMITS[key][1], max(LIMITS[key][0], v)))
    if values[key] == v:
        return
    values[key] = v
    for fn in listeners:
        fn(key)
    if store:
        save()


def toggle(key):
    set(key, not values[key])


# ------------------------------------------------------------ 자주 쓰는 색
def accent():
    return tuple(values['accent'])


def accent_light():
    return tuple(int(c + (255 - c) * 0.45) for c in values['accent'])


def shell_colors():
    """작업 표시줄 · 시작 메뉴 · 알림 창의 (바탕, 글자, 흐린 글자)"""
    a = 236 if values['transparency'] else 255
    if values['accent_shell']:
        return tuple(int(c * 0.45) for c in values['accent']) + (a,), (255, 255, 255), (205, 205, 205)
    if values['dark_shell']:
        return (31, 31, 31, a), (255, 255, 255), (170, 170, 170)
    return (242, 242, 242, a), (0, 0, 0), (95, 95, 95)

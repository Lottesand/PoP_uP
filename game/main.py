# PoP_uP 실행:  python main.py
import os
import subprocess
import sys
from pico2d import open_canvas, close_canvas, hide_lattice

import game_framework
import gfx
import display
import settings
import sound
import textbox
import boot_mode
from config import W, H

settings.load()
open_canvas(W, H, sync=True)
hide_lattice()
gfx.init()
textbox.init()
display.init()
sound.init()
game_framework.run(boot_mode)
sound.close()
close_canvas()
if game_framework.relaunch:
    # 시작 메뉴의 [다시 시작]: 게임을 처음부터 새로 켠다
    subprocess.Popen([sys.executable, os.path.abspath(__file__)], cwd=os.path.dirname(os.path.abspath(__file__)))

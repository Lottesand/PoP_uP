# 수업에서 쓰는 모드 스택 프레임워크
import time

running = None
stack = None
frame_time = 0.0
relaunch = False                # 끝난 뒤 게임을 새로 켤 것인가 (다시 시작)


def change_mode(mode):
    global stack
    if len(stack) > 0:
        stack[-1].finish()
        stack.pop()
    stack.append(mode)
    mode.init()


def push_mode(mode):
    global stack
    if len(stack) > 0:
        stack[-1].pause()
    stack.append(mode)
    mode.init()


def pop_mode():
    global stack
    if len(stack) > 0:
        stack[-1].finish()
        stack.pop()
    if len(stack) > 0:
        stack[-1].resume()


def quit(relaunch=False):
    global running
    running = False
    globals()['relaunch'] = relaunch


def run(start_mode):
    global running, stack, frame_time
    running = True
    stack = [start_mode]
    start_mode.init()

    current_time = time.time()
    while running:
        stack[-1].handle_events()
        stack[-1].update()
        stack[-1].draw()
        frame_time = time.time() - current_time
        current_time += frame_time

    while len(stack) > 0:
        stack[-1].finish()
        stack.pop()

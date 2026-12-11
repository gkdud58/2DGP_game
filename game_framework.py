import time

import cursor

running = False
stack = []

frame_time = 0.0          # 게임 안에서 한 프레임에 걸린 시간(초). 슬로우 모션이 반영된 값이다.
real_frame_time = 0.0     # 실제로 한 프레임에 걸린 시간(초)
MAX_FRAME_TIME = 0.05     # 렉이 걸려도 한 프레임에 이만큼까지만 진행한다

slow_left = 0.0           # 슬로우 모션이 앞으로 남은 시간 (실제 초)
slow_scale = 1.0          # 슬로우 모션 중의 시간 배율


def change_mode(mode):
    if stack:
        stack.pop().finish()
    stack.append(mode)
    mode.init()


def push_mode(mode):
    if stack:
        stack[-1].pause()
    stack.append(mode)
    mode.init()


def pop_mode():
    if stack:
        stack.pop().finish()
    if stack:
        stack[-1].resume()
    else:
        quit()


def quit():
    global running
    running = False


def slow_motion(duration, scale):
    """duration(실제 초) 동안 게임 시간을 scale 배로 늦춘다. 이미 더 오래 남았으면 그대로 둔다."""
    global slow_left, slow_scale
    if duration > slow_left:
        slow_left = duration
        slow_scale = scale


def run(start_mode):
    global running, stack, frame_time, real_frame_time, slow_left
    running = True
    stack = [start_mode]
    try:
        start_mode.init()
        frame_time = 0.0
        current_time = time.perf_counter()
        while running:
            stack[-1].handle_events()
            stack[-1].update()
            stack[-1].render()
            cursor.update(real_frame_time)               # 클릭하면 물방울 커서가 퍼진다
            now = time.perf_counter()
            real_frame_time = min(now - current_time, MAX_FRAME_TIME)
            current_time = now
            if slow_left > 0.0:
                frame_time = real_frame_time * slow_scale
                slow_left -= real_frame_time      # 슬로우 시간은 실제 시간으로 센다
            else:
                frame_time = real_frame_time

    finally:
        while stack:
            stack.pop().finish()
        running = False

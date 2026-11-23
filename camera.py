"""화면 좌표 변환.

월드 좌표: x는 배경 원본 픽셀, y는 바닥에서의 높이.
카메라는 주인공을 따라가며, 주인공은 화면 가운데에 온다.
"""
from pico2d import get_canvas_width, get_canvas_height

WORLD_VIEW_H = 520    # 월드(캐릭터 · 적)의 크기 기준 높이. 이 높이가 화면 세로에 꽉 찬다
GROUND_Y = 68.0       # 바닥 높이 (배경 원본 픽셀). 풀밭 라인 바로 아래에 발이 오도록 맞춤

x = 0.0               # 화면 가운데에 오는 월드 x
scale = 1.0           # 월드 1픽셀이 화면에서 차지하는 픽셀 수
canvas_w = 0
canvas_h = 0


def init():
    global scale, canvas_w, canvas_h
    canvas_w = get_canvas_width()
    canvas_h = get_canvas_height()
    scale = canvas_h / WORLD_VIEW_H


def follow(world_x):
    global x
    x = world_x


def to_screen_x(world_x):
    return canvas_w / 2 + (world_x - x) * scale


def to_screen_y(height):
    """바닥에서의 높이 -> 화면 y"""
    return (GROUND_Y + height) * scale

"""화면 좌표 변환.

월드 좌표: x는 배경 원본 픽셀, y는 바닥에서의 높이.
카메라는 주인공을 따라가며, 주인공은 화면 가운데에 온다.
"""
import random

from pico2d import get_canvas_width, get_canvas_height

import game_framework

WORLD_VIEW_H = 520    # 월드(캐릭터 · 적)의 크기 기준 높이. 이 높이가 화면 세로에 꽉 찬다
GROUND_Y = 68.0       # 바닥 높이 (배경 원본 픽셀). 풀밭 라인 바로 아래에 발이 오도록 맞춤

VIEW_WIDTH_M = 30.0   # 16:9 화면에서 카메라에 보이는 가로 길이 = 30m (거리 · 속도는 이 기준으로 미터로 정한다)
ASPECT = 16 / 9       # 기준 화면 비율

# 1m 가 월드 좌표(배경 원본 픽셀)로 몇 픽셀인가. 화면 비율과 상관없는 상수이다.
# 16:9 에서 보이는 월드 가로(520 * 16/9 = 924.4 픽셀)가 30m 가 되도록 정했다.
# 그래서 점프 높이 · 이동 속도처럼 미터로 정한 값은 어떤 모니터에서도 캐릭터 크기와의 비율이 같다.
# (16:9 가 아닌 모니터는 보이는 가로 길이만 달라진다: 21:9 는 약 40m, 4:3 은 약 22m)
PX_PER_M = WORLD_VIEW_H * ASPECT / VIEW_WIDTH_M

x = 0.0               # 화면 가운데에 오는 월드 x
locked = False        # True 면 주인공을 따라가지 않고 lock_x 에 고정된다 (보스방)
lock_x = 0.0
LOCK_SMOOTH = 5.0     # 고정 위치로 부드럽게 옮겨 가는 속도 (클수록 빠름)
scale = 1.0           # 월드 1픽셀이 화면에서 차지하는 픽셀 수
px_per_m = PX_PER_M   # 1m 가 월드 좌표로 몇 픽셀인가 (상수)
canvas_w = 0
canvas_h = 0
shake = 0.0           # 화면이 좌우로 흔들리는 세기 (월드 픽셀). 보스 등장 연출 등에서 쓴다
_base_x = 0.0         # 흔들림을 빼고 카메라가 있어야 할 자리
_last_x = 0.0


def init():
    global scale, canvas_w, canvas_h, shake
    shake = 0.0
    canvas_w = get_canvas_width()
    canvas_h = get_canvas_height()
    scale = canvas_h / WORLD_VIEW_H


def meters(m):
    """미터 -> 월드 픽셀"""
    return m * px_per_m


def view_width_m():
    """지금 화면에 보이는 가로 길이 (미터). 16:9 에서 30m."""
    return canvas_w / scale / px_per_m


def to_world(screen_x, screen_y):
    """화면 좌표 -> 월드 (x, 바닥에서의 높이). screen_y 는 pico2d 마우스 좌표(위가 0)."""
    world_x = x + (screen_x - canvas_w / 2) / scale
    height = (canvas_h - screen_y) / scale - GROUND_Y
    return world_x, height


def follow(world_x):
    """카메라를 갱신한다. 고정 중이면 주인공을 무시하고 고정 위치로 부드럽게 이동한다. shake 가 0 보다 크면 좌우로 흔들린다."""
    global x, _base_x, _last_x
    if x != _last_x:                    # 다른 곳에서 카메라를 직접 옮겼다 (이동 치트 등): 그 자리를 기준으로 삼는다
        _base_x = x
    if locked:
        _base_x += (lock_x - _base_x) * min(1.0, LOCK_SMOOTH * game_framework.real_frame_time)
    else:
        _base_x = world_x
    x = _base_x + (random.uniform(-shake, shake) if shake > 0.0 else 0.0)
    _last_x = x


def lock(center_x):
    """카메라를 center_x(월드 픽셀)에 고정한다. 배경 시차도 같이 멈춘다."""
    global locked, lock_x
    locked, lock_x = True, center_x


def unlock():
    global locked
    locked = False


def to_screen_x(world_x):
    return canvas_w / 2 + (world_x - x) * scale


def to_screen_y(height):
    """바닥에서의 높이 -> 화면 y"""
    return (GROUND_Y + height) * scale

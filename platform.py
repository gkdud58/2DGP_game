import math

from pico2d import load_image

import camera
import game_framework
import level

PLATFORM_SRC_H = 16       # 발판 그림 높이 (도트)
PLATFORM_CAP = 8          # 양쪽 끝 장식 폭 (도트). 가운데만 늘어난다
DOT = 2.0                 # 그림 도트 하나를 월드 픽셀 몇 개로 그리는가
PIT_TOP = 26.0            # 구멍 덮개의 윗면 높이 (바닥 기준 월드 픽셀). 배경의 풀밭 윗선에 맞춘다
PIT_TILE = 32             # 구멍 그림 폭 (도트)


class PitCover:
    """구멍이나 얕은 홈을 그린다: 배경의 바닥 위에 어둠을 덮는다. 깊이가 있으면(얕은 홈) 덮개가 조금 얕고 덜 어둡다."""
    image = None

    def __init__(self, x0, x1, depth=None):
        if PitCover.image is None:
            PitCover.image = load_image('Resources/field/pit.png')
        self.x0, self.x1, self.depth = x0, x1, depth

    def update(self):
        pass

    def draw(self):
        left = camera.to_screen_x(self.x0)
        right = camera.to_screen_x(self.x1)
        if right < 0 or left > camera.canvas_w:
            return
        top = camera.to_screen_y(PIT_TOP)
        tile = PIT_TILE * camera.scale * 1.5          # 도트 1.5 월드 픽셀
        image = PitCover.image
        image.opacify(0.78 if self.depth is not None else 1.0)
        x = left
        while x < right:
            width = min(tile, right - x)
            image.clip_draw_to_origin(0, 0, int(PIT_TILE * width / tile) or 1, 48, x, 0, width, top)
            x += tile
        image.opacify(1.0)


class Platform:
    """돌 발판. 위에서 떨어질 때만 착지하고, 아래에서는 통과한다. 서 있는 면(level.Surface)을 하나 만든다."""
    image = None

    def __init__(self, x0, x1, height):
        if Platform.image is None:
            Platform.image = load_image('Resources/field/platform.png')
        self.surface = level.add_surface(x0, x1, height, moving=False)

    def update(self):
        pass

    def draw(self):
        s = self.surface
        left, right = camera.to_screen_x(s.x0), camera.to_screen_x(s.x1)
        if right < 0 or left > camera.canvas_w:
            return
        scale = camera.scale
        cap = PLATFORM_CAP * DOT * scale
        h = PLATFORM_SRC_H * DOT * scale
        y0 = camera.to_screen_y(s.h) - h              # 면(윗선)에서 아래로 두께만큼
        image = Platform.image
        image.clip_draw_to_origin(0, 0, PLATFORM_CAP, PLATFORM_SRC_H, left, y0, cap, h)
        mid = right - left - 2 * cap
        if mid > 0:
            image.clip_draw_to_origin(PLATFORM_CAP, 0, 48 - 2 * PLATFORM_CAP, PLATFORM_SRC_H, left + cap, y0, mid, h)
        image.clip_draw_to_origin(48 - PLATFORM_CAP, 0, PLATFORM_CAP, PLATFORM_SRC_H, right - cap, y0, cap, h)


class MovingPlatform(Platform):
    """좌우로 왕복하는 발판. 위에 선 주인공은 같이 실려 간다 (면의 dx 를 주인공이 따라간다)."""

    def __init__(self, x0, x1, height, range_m, speed_mps, phase=0.0):
        super().__init__(x0, x1, height)
        self.surface.moving = True
        self.start0 = x0
        self.amplitude = camera.meters(range_m) / 2          # 가운데에서 한쪽 끝까지
        self.omega = speed_mps / (range_m / 2)               # 평균 속도가 speed_mps 쯤 되도록
        self.age = phase

    def update(self):
        self.age += game_framework.frame_time
        s = self.surface
        width = s.x1 - s.x0
        new_x0 = self.start0 + self.amplitude * (1 + math.sin(self.age * self.omega - math.pi / 2)) - self.amplitude
        s.dx = new_x0 - s.x0
        s.x0, s.x1 = new_x0, new_x0 + width

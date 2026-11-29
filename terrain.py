import math

from pico2d import load_image

import camera
import game_framework
import level

PLATFORM_SRC_H = 32       # 발판 그림 높이 (도트). 배경 바닥의 풀밭 띠를 잘라 만든 그림 (tools/make_field_assets.py)
PLATFORM_CAP = 16         # 양쪽 끝 폭 (도트)
PLATFORM_MID = 64         # 가운데 조각 폭 (도트). 길이에 맞게 반복해서 이어 붙인다
PLATFORM_SRC_W = PLATFORM_CAP * 2 + PLATFORM_MID
DOT = 520 / 380           # 도트 하나를 월드 픽셀 몇 개로 그리는가: 배경 그림(세로 380 을 520 에 맞춤)과 같은 크기로 보이게
GRASS_ROW = 8             # 그림에서 발이 닿는 줄. 성긴 풀 끝에서 8줄 아래, 빽빽한 풀의 윗면 (그만큼 그림을 위로 올려서 그린다)
PIT_TOP = 38.0            # 구멍 덮개의 윗면 높이 (바닥 기준 월드 픽셀). 배경의 풀밭 끝까지 덮는다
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
            image.clip_draw_to_origin(0, 1, max(1, int(PIT_TILE * width / tile) - 1), 46, x, 0, width + 1, top)   # 안쪽 칸만 써서 이음매의 가는 줄이 안 생기게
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
        dot = DOT * camera.scale
        cap, tile, h = PLATFORM_CAP * dot, PLATFORM_MID * dot, PLATFORM_SRC_H * dot
        y0 = camera.to_screen_y(s.h) + GRASS_ROW * dot - h      # 풀밭 줄이 면 높이에 오도록
        image = Platform.image
        image.clip_draw_to_origin(0, 0, PLATFORM_CAP, PLATFORM_SRC_H, left, y0, cap, h)
        x = left + cap
        stop = right - cap
        while x < stop - 0.5:                                    # 가운데 조각을 반복
            width = min(tile, stop - x)
            image.clip_draw_to_origin(PLATFORM_CAP, 0, max(1, int(round(PLATFORM_MID * width / tile))),
                                      PLATFORM_SRC_H, x, y0, width, h)
            x += tile
        image.clip_draw_to_origin(PLATFORM_SRC_W - PLATFORM_CAP, 0, PLATFORM_CAP, PLATFORM_SRC_H, right - cap, y0, cap, h)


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
        new_x0 = self.start0 + self.amplitude * math.sin(self.age * self.omega)
        s.dx = new_x0 - s.x0
        s.x0, s.x1 = new_x0, new_x0 + width

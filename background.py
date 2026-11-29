import math

from pico2d import load_image

import camera

# 뒤(멀리)에서 앞(가까이) 순서. Layer_0011이 가장 뒤, Layer_0000이 가장 앞.
# 값은 시차 비율: 0이면 고정, 1이면 월드와 같은 속도로 스크롤.
LAYERS = [
    ('Layer_0011_0.png', 0.00),
    ('Layer_0010_1.png', 0.05),
    ('Layer_0009_2.png', 0.10),
    ('Layer_0008_3.png', 0.18),
    ('Layer_0007_Lights.png', 0.18),
    ('Layer_0006_4.png', 0.28),
    ('Layer_0005_5.png', 0.38),
    ('Layer_0004_Lights.png', 0.38),
    ('Layer_0003_6.png', 0.50),
    ('Layer_0002_7.png', 0.65),
    ('Layer_0001_8.png', 0.80),
    ('Layer_0000_9.png', 1.00),
]

SRC_W = 928
SRC_H = 793
VISIBLE_H = 380   # 아래쪽에서부터 이 높이만 보여준다 (위쪽 하늘과 두꺼운 나뭇잎 덩어리는 잘라냄)


class Background:
    def __init__(self, skip_front=False):
        """skip_front=True 면 맨 앞 바닥 층(Layer_0000)은 그리지 않는다 (게임에서는 FrontGround 가 따로 그린다)."""
        layers = LAYERS[:-1] if skip_front else LAYERS
        self.images = [load_image('Resources/Background/' + name) for name, _ in layers]
        self.speeds = [speed for _, speed in layers]

    def update(self):
        pass

    def draw(self):
        bg_scale = camera.canvas_h / VISIBLE_H            # 배경 그림 자체의 확대 배율
        tile_w = round(SRC_W * bg_scale)                  # 정수 폭으로 맞춰 타일 사이 틈/겹침 방지
        for image, speed in zip(self.images, self.speeds):
            shift = int(camera.x * speed * camera.scale) % tile_w
            x = -shift
            while x < camera.canvas_w:
                image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H,
                                          x, 0, tile_w, camera.canvas_h)
                x += tile_w


FRONT_DROP = 10.0           # 맨 앞 바닥 층을 이만큼(월드 픽셀) 아래로 내려 그린다


class FrontGround:
    """배경 맨 앞의 바닥 층(Layer_0000). 모든 그림(캐릭터, 적, 체크포인트, 발판, 효과)보다 앞에 그린다.

    구멍 · 홈 자리는 그리지 않는다 (구멍 덮개가 어둡게 가리고 있어야 해서, 그 위로 바닥이 다시 보이면 안 된다).
    게임 세계의 가장 윗층(3)에 제일 먼저 추가해서 효과 등 다른 것보다 뒤, HUD 보다는 앞에 둘 필요 없이 HUD 가 그 뒤에 추가된다.
    """
    def __init__(self):
        name, self.speed = LAYERS[-1]
        self.image = load_image('Resources/Background/' + name)

    def update(self):
        pass

    def allowed_ranges(self):
        """화면 가로 중 바닥을 그려도 되는 구간들 (구멍을 뺀 나머지)."""
        import level
        holes = sorted((camera.to_screen_x(a), camera.to_screen_x(b)) for a, b, _ in level.pits)
        result, cursor = [], 0.0
        for a, b in holes:
            if b <= 0 or a >= camera.canvas_w:
                continue
            if a > cursor:
                result.append((cursor, a))
            cursor = max(cursor, b)
        if cursor < camera.canvas_w:
            result.append((cursor, float(camera.canvas_w)))
        return result

    def draw(self):
        bg_scale = camera.canvas_h / VISIBLE_H
        tile_w = round(SRC_W * bg_scale)
        shift = int(camera.x * self.speed * camera.scale) % tile_w
        for lo, hi in self.allowed_ranges():
            t0 = -shift + math.floor((lo + shift) / tile_w) * tile_w          # lo 를 덮는 첫 타일의 왼쪽
            while t0 < hi:
                a, b = max(lo, t0), min(hi, t0 + tile_w)
                if b - a >= 1.0:
                    src_x = int((a - t0) / tile_w * SRC_W)
                    src_w = max(1, int(round((b - a) / tile_w * SRC_W)))
                    self.image.clip_draw_to_origin(src_x, 0, src_w, VISIBLE_H, a, -FRONT_DROP * camera.scale, b - a, camera.canvas_h)
                t0 += tile_w

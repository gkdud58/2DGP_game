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


class FrontGround:
    """배경 맨 앞의 바닥 층(Layer_0000). 체크포인트 석등보다 앞에 그려서 석등 아랫부분이 바닥 풀 뒤에 가리게 한다.

    게임 세계의 같은 층(1) 안에서 체크포인트 다음, 구멍 덮개 · 주인공 · 적보다 먼저 그려지도록 추가한다.
    """
    def __init__(self):
        name, self.speed = LAYERS[-1]
        self.image = load_image('Resources/Background/' + name)

    def update(self):
        pass

    def draw(self):
        bg_scale = camera.canvas_h / VISIBLE_H
        tile_w = round(SRC_W * bg_scale)
        shift = int(camera.x * self.speed * camera.scale) % tile_w
        x = -shift
        while x < camera.canvas_w:
            self.image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H, x, 0, tile_w, camera.canvas_h)
            x += tile_w


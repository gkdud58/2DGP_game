from pico2d import load_image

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
VISIBLE_H = 520   # 아래쪽에서부터 이 높이만 보여준다 (위쪽 하늘은 잘라냄)


class Background:
    def __init__(self, canvas_w, canvas_h):
        self.canvas_w = canvas_w
        self.canvas_h = canvas_h
        self.scale = canvas_h / VISIBLE_H
        self.images = [load_image('Resources/Background/' + name) for name, _ in LAYERS]
        self.speeds = [speed for _, speed in LAYERS]
        self.camera_x = 0.0   # 월드 x (배경 원본 픽셀 단위)

    def update(self, camera_x):
        self.camera_x = camera_x

    def draw(self):
        tile_w = round(SRC_W * self.scale)   # 정수 폭으로 맞춰 타일 사이 틈/겹침 방지
        for image, speed in zip(self.images, self.speeds):
            shift = int(self.camera_x * speed * self.scale) % tile_w
            x = -shift
            while x < self.canvas_w:
                image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H,
                                          x, 0, tile_w, self.canvas_h)
                x += tile_w

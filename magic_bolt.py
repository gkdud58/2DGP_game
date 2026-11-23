import math

from pico2d import load_image

import camera
import game_framework
import game_world

BOLT_SPEED_MPS = 18.0     # 마법탄 속도 (초당 미터)
BOLT_RANGE_M = 10.0       # 사거리 (미터). 이만큼 날아가면 사라진다
BOLT_DAMAGE = 1
BOLT_SLOWMO = 0.0         # 적을 맞췄을 때 느려지는 시간 (실제 초). 0 이면 맞아도 멈칫하지 않는다
BOLT_HALF = 9.0           # 판정 반크기 (배경 원본 픽셀)
BOLT_FRAMES = 4
BOLT_FPS = 16.0
BOLT_DRAW_W = 56.0        # 그림 크기 (배경 원본 픽셀). 원본은 64x32
HEAD_RATIO = 50 / 64      # 그림에서 밝은 머리가 있는 가로 위치

HIT_TIME = 0.22           # 맞았을 때 터지는 작은 효과가 보이는 시간 (초)
HIT_SIZE = 56.0           # 그 크기 (배경 원본 픽셀)


class MagicHit:
    """마법탄이 맞았을 때 터지는 작은 효과 (그림만 있고 판정은 없다)."""
    image = None

    def __init__(self, x, y):
        if MagicHit.image is None:
            MagicHit.image = load_image('Resources/effect/explosion.png')
        self.x, self.y = x, y
        self.age = 0.0

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= HIT_TIME:
            game_world.remove_object(self)

    def draw(self):
        frame = min(int(self.age / HIT_TIME * 6), 5)
        size = HIT_SIZE * camera.scale
        MagicHit.image.clip_draw(frame * 128, 0, 128, 128,
                                 camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)


class MagicBolt:
    """마법 평타. 마우스 방향으로 날아가는 마법탄. 사거리 10m, 적에 닿으면 터진다."""
    image = None
    damage = BOLT_DAMAGE
    slowmo = BOLT_SLOWMO

    def __init__(self, x, y, dir_x, dir_y):
        if MagicBolt.image is None:
            MagicBolt.image = load_image('Resources/effect/magic_bolt.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.dir_x, self.dir_y = dir_x, dir_y     # 길이 1인 방향
        self.angle = math.atan2(dir_y, dir_x)
        self.travelled = 0.0
        self.max_distance = camera.meters(BOLT_RANGE_M)
        self.age = 0.0
        game_world.add_collision_pair('bolt:enemy', self, None)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        step = camera.meters(BOLT_SPEED_MPS) * dt
        self.x += self.dir_x * step
        self.y += self.dir_y * step
        self.travelled += step
        if self.y <= 0.0:                 # 땅에 닿았다
            self.y = 0.0
            self.pop(True)
        elif self.travelled >= self.max_distance:
            self.pop(False)               # 사거리 끝: 조용히 사라진다

    def pop(self, show_effect):
        if show_effect:
            game_world.add_object(MagicHit(self.x, self.y), 2)
        game_world.remove_object(self)

    def get_bb(self):
        return (self.x - BOLT_HALF, self.y - BOLT_HALF,
                self.x + BOLT_HALF, self.y + BOLT_HALF)

    def handle_collision(self, group, other):
        if group == 'bolt:enemy':
            self.pop(True)

    def draw(self):
        frame = int(self.age * BOLT_FPS) % BOLT_FRAMES
        w = BOLT_DRAW_W * camera.scale
        h = w / 2
        # 밝은 머리가 판정 위치에 오도록 그림 중심을 뒤로 민다
        back = BOLT_DRAW_W * (HEAD_RATIO - 0.5)
        cx = self.x - self.dir_x * back
        cy = self.y - self.dir_y * back
        MagicBolt.image.clip_composite_draw(frame * 64, 0, 64, 32, self.angle, '',
                                            camera.to_screen_x(cx), camera.to_screen_y(cy), w, h)

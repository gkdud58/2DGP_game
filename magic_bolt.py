import math
import random

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD

import camera
import game_framework
import game_world
import sound

BOLT_SPEED_MPS = 18.0     # 마법탄 속도 (초당 미터)
BOLT_RANGE_M = 14.0       # 사거리 (미터). 이만큼 날아가면 사라진다
BOLT_DAMAGE = 1
BOLT_SLOWMO = 0.0         # 적을 맞췄을 때 느려지는 시간 (실제 초). 0 이면 맞아도 멈칫하지 않는다
BOLT_HALF = 9.0           # 판정 반크기 (배경 원본 픽셀)
BOLT_FRAMES = 6           # blueflame.png 는 64x64 프레임 6장 (푸른 불꽃, 오른쪽을 향함)
BOLT_FPS = 18.0
BOLT_DRAW_W = 44.0        # 그림 크기 (배경 원본 픽셀, 정사각형). 푸른 화염(E)의 절반쯤으로 작게
HEAD_RATIO = 54 / 64      # 그림에서 불꽃 머리(앞쪽 끝)가 있는 가로 위치

SPARK_COUNT = 11          # 맞았을 때 튀는 스파크 개수
SPARK_LIFE = (0.16, 0.32) # 스파크 하나가 보이는 시간 범위 (초)
SPARK_SPEED_M = (4.0, 9.0)  # 튀어나가는 속도 범위 (m/s)
SPARK_LEN = 26.0          # 스파크 길이 (배경 원본 픽셀)
SPARK_GRAVITY_M = 14.0    # 스파크가 아래로 떨어지는 가속도 (m/s^2)


class MagicHit:
    """마법탄이 맞았을 때 사방으로 튀는 스파크 (그림만 있고 판정은 없다)."""
    image = None

    def __init__(self, x, y):
        if MagicHit.image is None:
            MagicHit.image = load_image('Resources/effect/spark.png')
            SDL_SetTextureBlendMode(MagicHit.image.texture, SDL_BLENDMODE_ADD)   # 겹치면 밝게 빛난다
        self.age = 0.0
        self.sparks = []                  # [x, y, vx, vy, 수명, 굵기]
        for _ in range(SPARK_COUNT):
            ang = random.uniform(0.0, math.tau)
            spd = camera.meters(random.uniform(*SPARK_SPEED_M))
            self.sparks.append([x, y, math.cos(ang) * spd, math.sin(ang) * spd,
                                random.uniform(*SPARK_LIFE), random.uniform(0.6, 1.0)])

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        g = camera.meters(SPARK_GRAVITY_M)
        for sp in self.sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[3] -= g * dt
            sp[2] *= 1.0 - min(1.0, 3.0 * dt)         # 공기저항으로 조금씩 느려진다
        if self.age >= SPARK_LIFE[1]:
            game_world.remove_object(self)

    def draw(self):
        for x, y, vx, vy, life, thick in self.sparks:
            if self.age >= life:
                continue
            fade = 1.0 - self.age / life              # 시간이 지날수록 짧고 흐려진다
            MagicHit.image.opacify(fade)
            length = SPARK_LEN * camera.scale * (0.4 + 0.6 * fade)
            MagicHit.image.clip_composite_draw(0, 0, 32, 8, math.atan2(vy, vx), '',
                                               camera.to_screen_x(x), camera.to_screen_y(y),
                                               length, length / 4 * thick)
        MagicHit.image.opacify(1.0)


class MagicBolt:
    """마법 평타. 마우스 방향으로 날아가는 마법탄. 사거리 10m, 적에 닿으면 터진다."""
    image = None
    damage = BOLT_DAMAGE
    slowmo = BOLT_SLOWMO

    def __init__(self, x, y, dir_x, dir_y):
        if MagicBolt.image is None:
            MagicBolt.image = load_image('Resources/effect/blueflame.png')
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
            sound.play('bolt_hit')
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
        h = w                             # 프레임이 정사각형
        # 밝은 머리가 판정 위치에 오도록 그림 중심을 뒤로 민다
        back = BOLT_DRAW_W * (HEAD_RATIO - 0.5)
        cx = self.x - self.dir_x * back
        cy = self.y - self.dir_y * back
        MagicBolt.image.clip_composite_draw(frame * 64, 0, 64, 64, self.angle, '',
                                            camera.to_screen_x(cx), camera.to_screen_y(cy), w, h)

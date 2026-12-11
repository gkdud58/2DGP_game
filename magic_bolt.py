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
BOLT_DAMAGE = 10          # 마법 평타 피해 (적 체력과 함께 10배로 키워서 숫자가 크게 보이게 했다)
BOLT_SLOWMO = 0.0         # 적을 맞췄을 때 느려지는 시간 (실제 초). 0 이면 맞아도 멈칫하지 않는다
BOLT_HALF = 9.0           # 판정 반크기 (배경 원본 픽셀)
BOLT_FRAMES = 6           # blueflame.png 는 64x64 프레임 6장 (푸른 불꽃, 오른쪽을 향함)
BOLT_FPS = 18.0
BOLT_DRAW_W = 44.0        # 그림 크기 (배경 원본 픽셀, 정사각형). 푸른 화염(E)의 절반쯤으로 작게
HEAD_RATIO = 54 / 64      # 그림에서 불꽃 머리(앞쪽 끝)가 있는 가로 위치

HIT_TIME = 0.40           # 맞았을 때 효과가 보이는 시간 (초)
RING_FRAMES = 4           # wave.png: 퍼져 나가는 푸른 고리 4장 (128x128)
RING_START, RING_END = 18.0, 64.0       # 고리 크기가 퍼지는 범위 (배경 원본 픽셀)
EMBER_COUNT = 7           # 흩날리는 푸른 불씨 개수
EMBER_RISE_M = (0.8, 2.6)  # 불씨가 떠오르는 속도 (m/s)
EMBER_SPREAD_M = 1.6      # 불씨가 옆으로 퍼지는 속도 (m/s)


class MagicHit:
    """마법탄이 맞았을 때의 효과: 푸른 불꽃이 퍼지는 고리와 위로 흩날리는 불씨 (그림만 있고 판정은 없다)."""
    ring = None
    glow = None

    def __init__(self, x, y):
        if MagicHit.ring is None:
            MagicHit.ring = load_image('Resources/effect/wave.png')
            MagicHit.glow = load_image('Resources/effect/soul_glow.png')
            SDL_SetTextureBlendMode(MagicHit.glow.texture, SDL_BLENDMODE_ADD)    # 빛이 더해져 밝게 빛난다
        self.x, self.y = x, y
        self.age = 0.0
        self.embers = []                  # [x, y, vx, vy, 수명, 크기]
        for _ in range(EMBER_COUNT):
            self.embers.append([x + random.uniform(-10, 10), y + random.uniform(-6, 6),
                                camera.meters(random.uniform(-EMBER_SPREAD_M, EMBER_SPREAD_M)),
                                camera.meters(random.uniform(*EMBER_RISE_M)),
                                random.uniform(0.22, HIT_TIME), random.uniform(10.0, 20.0)])

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        for e in self.embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            e[2] *= 1.0 - min(1.0, 2.5 * dt)
        if self.age >= HIT_TIME:
            game_world.remove_object(self)

    def draw(self):
        p = min(1.0, self.age / HIT_TIME)
        sx, sy = camera.to_screen_x(self.x), camera.to_screen_y(self.y)
        scale = camera.scale
        flash = max(0.0, 1.0 - p * 2.4)                         # 맞는 순간 번쩍이는 빛
        if flash > 0.0:
            MagicHit.glow.opacify(flash)
            MagicHit.glow.draw(sx, sy, 62 * scale * (0.6 + 0.4 * p * 2), 62 * scale * (0.6 + 0.4 * p * 2))
        frame = min(int(p * RING_FRAMES), RING_FRAMES - 1)
        size = (RING_START + (RING_END - RING_START) * p) * scale
        MagicHit.ring.opacify(1.0 - p * 0.7)
        MagicHit.ring.clip_draw(frame * 128, 0, 128, 128, sx, sy, size, size)
        MagicHit.ring.opacify(1.0)
        for x, y, vx, vy, life, ember_size in self.embers:
            if self.age >= life:
                continue
            fade = 1.0 - self.age / life
            MagicHit.glow.opacify(0.9 * fade)
            d = ember_size * scale * (0.5 + 0.5 * fade)
            MagicHit.glow.draw(camera.to_screen_x(x), camera.to_screen_y(y), d, d)
        MagicHit.glow.opacify(1.0)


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

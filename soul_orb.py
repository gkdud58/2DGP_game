import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD

import camera
import game_framework
import game_world
import sound

POP_TIME = 0.35           # 튀어 오르는 시간 (초)
POP_SPEED_MPS = 4.9       # 튀어 오르는 초기 속도 (m/s)
HOMING_START_MPS = 6.5    # 주인공에게 날아가기 시작할 때의 속도 (m/s)
HOMING_ACCEL_MPS2 = 58.0  # 날아가는 동안의 가속 (m/s^2)
ORB_HALF = 10.0           # 판정 반크기
ORB_SCALE = 0.30          # 그림 크기 배율 (1.0 = 원본 32픽셀). 처음엔 0.45
GLOW_SCALE = 2.6          # 후광 크기: 구슬 크기의 몇 배
GLOW_PULSE_HZ = 6.0       # 후광이 숨 쉬듯 밝아졌다 어두워지는 속도 (초당 횟수)
GLOW_PULSE = 0.25         # 그 변화 폭 (0.25 = 밝기가 75%~100% 사이를 오간다)
TRAIL_INTERVAL = 0.03     # 날아가며 잔광을 남기는 간격 (초)
TRAIL_COUNT = 6           # 남기는 잔광 개수


class SoulOrb:
    """적이 쓰러질 때 나오는 혼 구슬. 잠시 떠올랐다가 주인공에게 날아가 혼 게이지를 채운다."""
    image = None
    glow = None

    def __init__(self, x, y, target):
        if SoulOrb.image is None:
            SoulOrb.image = load_image('Resources/effect/soul_orb.png')
            SoulOrb.glow = load_image('Resources/effect/soul_glow.png')
            # 후광은 가산 합성: 뒤 배경에 빛이 더해져서 어두운 곳에서 실제로 빛나 보인다
            SDL_SetTextureBlendMode(SoulOrb.glow.texture, SDL_BLENDMODE_ADD)
        self.trail = []                   # 지나온 자리 [x, y, 남은 밝기 0~1]
        self.trail_timer = 0.0
        self.x, self.y = x, y             # y는 바닥에서의 높이
        self.target = target              # 쫓아갈 주인공
        self.vy = camera.meters(POP_SPEED_MPS)
        self.age = 0.0
        self.speed = camera.meters(HOMING_START_MPS)
        game_world.add_collision_pair('player:soul', None, self)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        self.update_trail(dt)
        if self.age < POP_TIME:
            self.vy -= camera.meters(POP_SPEED_MPS) / POP_TIME * dt      # 위로 튀었다가 점점 느려진다
            self.y += self.vy * dt
            return
        # 주인공 몸 중심을 향해 점점 빨라지며 날아간다
        tx, ty = self.target.x, self.target.y + self.target.BODY_HEIGHT / 2
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy) or 1.0
        self.speed += camera.meters(HOMING_ACCEL_MPS2) * dt
        step = min(self.speed * dt, dist)
        self.x += dx / dist * step
        self.y += dy / dist * step

    def update_trail(self, dt):
        for t in self.trail:
            t[2] -= dt / (TRAIL_INTERVAL * TRAIL_COUNT)           # 잔광이 서서히 사라진다
        self.trail = [t for t in self.trail if t[2] > 0.0]
        self.trail_timer += dt
        if self.trail_timer >= TRAIL_INTERVAL and self.age >= POP_TIME:   # 날아갈 때만 꼬리를 남긴다
            self.trail_timer = 0.0
            self.trail.append([self.x, self.y, 1.0])

    def get_bb(self):
        return self.x - ORB_HALF, self.y - ORB_HALF, self.x + ORB_HALF, self.y + ORB_HALF

    def handle_collision(self, group, other):
        if group == 'player:soul' and self.age >= POP_TIME:
            other.add_soul(1)
            sound.play('soul')
            game_world.remove_object(self)

    def draw(self):
        scale = camera.scale
        orb = 32 * scale * ORB_SCALE
        glow = orb * GLOW_SCALE
        for x, y, life in self.trail:                       # 꼬리 잔광: 작고 점점 흐려진다
            SoulOrb.glow.opacify(0.55 * life)
            size = glow * (0.5 + 0.5 * life)
            SoulOrb.glow.draw(camera.to_screen_x(x), camera.to_screen_y(y), size, size)
        pulse = 1.0 - GLOW_PULSE * (0.5 + 0.5 * math.sin(self.age * GLOW_PULSE_HZ * 2 * math.pi))
        SoulOrb.glow.opacify(pulse)                         # 큰 후광이 숨 쉬듯 깜빡인다
        SoulOrb.glow.draw(camera.to_screen_x(self.x), camera.to_screen_y(self.y), glow, glow)
        SoulOrb.glow.opacify(1.0)
        SoulOrb.image.draw(camera.to_screen_x(self.x), camera.to_screen_y(self.y), orb, orb)

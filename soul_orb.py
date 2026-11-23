import math

from pico2d import load_image

import camera
import game_framework
import game_world

POP_TIME = 0.35           # 튀어 오르는 시간 (초)
POP_SPEED = 150.0         # 튀어 오르는 초기 속도 (초당, 배경 원본 픽셀)
HOMING_START = 200.0      # 주인공에게 날아가기 시작할 때의 속도
HOMING_ACCEL = 1800.0     # 날아가는 동안의 가속 (초당 제곱)
ORB_HALF = 10.0           # 판정 반크기
ORB_SCALE = 0.45          # 그림 크기 배율 (1.0 = 원본 32픽셀)


class SoulOrb:
    """적이 쓰러질 때 나오는 혼 구슬. 잠시 떠올랐다가 주인공에게 날아가 혼 게이지를 채운다."""
    image = None

    def __init__(self, x, y, target):
        if SoulOrb.image is None:
            SoulOrb.image = load_image('Resources/effect/soul_orb.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이
        self.target = target              # 쫓아갈 주인공
        self.vy = POP_SPEED
        self.age = 0.0
        self.speed = HOMING_START
        game_world.add_collision_pair('player:soul', None, self)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        if self.age < POP_TIME:
            self.vy -= POP_SPEED / POP_TIME * dt      # 위로 튀었다가 점점 느려진다
            self.y += self.vy * dt
            return
        # 주인공 몸 중심을 향해 점점 빨라지며 날아간다
        tx, ty = self.target.x, self.target.y + self.target.BODY_HEIGHT / 2
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy) or 1.0
        self.speed += HOMING_ACCEL * dt
        step = min(self.speed * dt, dist)
        self.x += dx / dist * step
        self.y += dy / dist * step

    def get_bb(self):
        return self.x - ORB_HALF, self.y - ORB_HALF, self.x + ORB_HALF, self.y + ORB_HALF

    def handle_collision(self, group, other):
        if group == 'player:soul' and self.age >= POP_TIME:
            other.add_soul(1)
            game_world.remove_object(self)

    def draw(self):
        size = 32 * camera.scale * ORB_SCALE
        SoulOrb.image.draw(camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)

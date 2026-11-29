import math

from pico2d import load_image

import camera
import game_framework
import game_world

THORN_SIZE_M = 1.3        # 가시 덩굴 크기 (m)
THORN_DAMAGE = 1
SPIN_SPEED = 2.0          # 돌아가는 속도 (바퀴/초)


class Thorn:
    """좌우로 왕복하는 가시 덩굴 (움직이는 장애물). 닿으면 체력이 깎인다. 패링할 수 없고 점프나 대시로 피한다.

    x: 왕복 가운데 (월드 픽셀), range_m: 왕복 폭 (m), height: 중심 높이 (월드 픽셀)
    """
    image = None

    def __init__(self, x, range_m, speed_mps, height, phase=0.0):
        if Thorn.image is None:
            Thorn.image = load_image('Resources/field/thorn.png')
        self.center = x
        self.x = x
        self.y = height
        self.amplitude = camera.meters(range_m) / 2
        self.omega = speed_mps / (range_m / 2)
        self.age = phase
        self.half = camera.meters(THORN_SIZE_M) / 2 * 0.8      # 판정은 그림보다 조금 작게
        game_world.add_collision_pair('hazard:player', self, None)

    def update(self):
        self.age += game_framework.frame_time
        self.x = self.center + self.amplitude * math.sin(self.age * self.omega)

    def get_bb(self):
        return self.x - self.half, self.y - self.half, self.x + self.half, self.y + self.half

    def handle_collision(self, group, other):
        if group == 'hazard:player':
            other.take_hit(THORN_DAMAGE, self.x)

    def draw(self):
        size = camera.meters(THORN_SIZE_M) * camera.scale
        Thorn.image.composite_draw(self.age * SPIN_SPEED * math.tau, '',
                                   camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)

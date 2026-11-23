from pico2d import load_image

import camera
import game_framework
import game_world
from clone import Clone
from skill import Skill

FLAME_SPEED = 900.0       # 푸른 화염이 날아가는 속도 (초당, 배경 원본 픽셀)
FLAME_RANGE = 800.0       # 이 거리까지 날아가도 맞지 않으면 그 자리에서 터진다
FLAME_FPS = 14.0
FLAME_FRAMES = 6
FLAME_HALF_W = 22.0       # 화염 판정 반크기
FLAME_HALF_H = 14.0

EXPLOSION_DAMAGE = 4      # 폭발 피해 (병사 체력 3보다 크다)
EXPLOSION_TIME = 0.45     # 폭발이 유지되는 시간 (초)
EXPLOSION_HALF = 80.0     # 폭발 범위 반크기
EXPLOSION_FRAMES = 6
EXPLOSION_SLOWMO = 0.15   # 폭발에 맞은 적이 있을 때 느려지는 시간 (실제 초)


class Explosion:
    """푸른 화염이 터지면서 생기는 폭발. 범위 안의 적에게 큰 피해를 준다."""
    image = None
    damage = EXPLOSION_DAMAGE
    slowmo = EXPLOSION_SLOWMO

    def __init__(self, x, y):
        if Explosion.image is None:
            Explosion.image = load_image('Resources/effect/explosion.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.age = 0.0
        game_world.add_collision_pair('explosion:enemy', self, None)

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= EXPLOSION_TIME:
            game_world.remove_object(self)

    def get_bb(self):
        return (self.x - EXPLOSION_HALF, self.y - EXPLOSION_HALF,
                self.x + EXPLOSION_HALF, self.y + EXPLOSION_HALF)

    def handle_collision(self, group, other):
        pass

    def draw(self):
        frame = min(int(self.age / EXPLOSION_TIME * EXPLOSION_FRAMES), EXPLOSION_FRAMES - 1)
        size = EXPLOSION_HALF * 2 * 1.1 * camera.scale
        Explosion.image.clip_draw(frame * 128, 0, 128, 128,
                                  camera.to_screen_x(self.x), camera.to_screen_y(self.y),
                                  size, size)


class BlueFlame:
    """날아가는 푸른 화염. 적에게 닿거나 끝까지 날아가면 폭발한다."""
    image = None

    def __init__(self, x, y, direction):
        if BlueFlame.image is None:
            BlueFlame.image = load_image('Resources/effect/blueflame.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.dir = direction
        self.travelled = 0.0
        self.age = 0.0
        game_world.add_collision_pair('flame:enemy', self, None)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        step = FLAME_SPEED * dt
        self.x += self.dir * step
        self.travelled += step
        if self.travelled >= FLAME_RANGE:
            self.explode()

    def explode(self):
        game_world.add_object(Explosion(self.x, self.y), 2)
        game_world.remove_object(self)

    def get_bb(self):
        return (self.x - FLAME_HALF_W, self.y - FLAME_HALF_H,
                self.x + FLAME_HALF_W, self.y + FLAME_HALF_H)

    def handle_collision(self, group, other):
        if group == 'flame:enemy':
            self.explode()

    def draw(self):
        frame = int(self.age * FLAME_FPS) % FLAME_FRAMES
        size = 64 * 1.4 * camera.scale
        # 원본 그림은 오른쪽으로 날아간다
        BlueFlame.image.clip_composite_draw(frame * 64, 0, 64, 64, 0,
                                            'h' if self.dir < 0 else '',
                                            camera.to_screen_x(self.x), camera.to_screen_y(self.y),
                                            size, size)


class BlueFlameSkill(Skill):
    """R 푸른 화염: 혼 2칸을 써서 앞으로 쏜다. 분신이 있으면 분신 위치에서 쏘고 분신은 사라진다."""
    name = '푸른 화염'
    key = 'R'
    cooldown = 1.0
    soul_cost = 2

    def activate(self, owner):
        direction = owner.face_dir
        if Clone.current:
            clone = Clone.current
            x, y = clone.x, clone.y + owner.BODY_HEIGHT / 2
            clone.vanish()
        else:
            x, y = owner.x + direction * 40.0, owner.y + owner.BODY_HEIGHT / 2
        game_world.add_object(BlueFlame(x, y, direction), 2)

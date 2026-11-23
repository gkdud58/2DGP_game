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

CHARGE_TIME = 0.25        # 발사 준비 시간 (게임 시간 초). 슬로우가 걸려서 실제로는 0.3초 남짓이다
CHARGE_SLOWMO = 0.2       # 준비 동작 앞부분에 거는 슬로우 시간 (실제 초)
CHARGE_SLOWMO_SCALE = 0.5 # 그동안의 시간 속도 (살짝 느려진다)
CHARGE_SEQUENCE = (0, 0, 0, 1, 1, 2)    # 준비 동작의 몸통 프레임: 뒤로 젖혔다가 앞으로 내민다
CHARGE_RING_SIZE = 78.0   # 게이지 링 크기 (배경 원본 픽셀)
CHARGE_ORB_MIN = 12.0     # 모이는 구슬 크기: 시작 / 끝
CHARGE_ORB_MAX = 40.0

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


class BlueFlameCharge:
    """R 발사 준비. 링 게이지가 차오르고 푸른 구슬이 커지다가, 다 차면 푸른 화염을 쏜다.

    분신이 있으면 분신 위치에서 모이고, 쏠 때 분신이 사라진다.
    """
    ring = None
    orb = None

    def __init__(self, owner, clone):
        if BlueFlameCharge.ring is None:
            BlueFlameCharge.ring = load_image('Resources/effect/charge_ring.png')
            BlueFlameCharge.orb = load_image('Resources/effect/soul_orb.png')
        self.owner = owner
        self.clone = clone
        self.dir = owner.face_dir
        self.age = 0.0
        self.x, self.y = self.origin()

    def origin(self):
        """구슬이 모이는 위치(바닥에서의 높이는 몸 중심). 분신이 사라졌으면 마지막 위치를 쓴다."""
        mid = self.owner.BODY_HEIGHT / 2
        if self.clone is not None and Clone.current is self.clone:
            return self.clone.x, self.clone.y + mid
        if self.clone is not None:
            return self.x, self.y
        return self.owner.x + self.dir * 40.0, self.owner.y + mid

    def update(self):
        self.age += game_framework.frame_time
        self.x, self.y = self.origin()
        if self.age >= CHARGE_TIME:
            self.fire()

    def fire(self):
        game_world.add_object(BlueFlame(self.x, self.y, self.dir), 2)
        if self.clone is not None and Clone.current is self.clone:
            self.clone.vanish()
        game_world.remove_object(self)

    def draw(self):
        p = min(self.age / CHARGE_TIME, 1.0)
        sx, sy = camera.to_screen_x(self.x), camera.to_screen_y(self.y)
        frame = min(int(p * 10), 9)
        ring = CHARGE_RING_SIZE * camera.scale
        BlueFlameCharge.ring.clip_draw(frame * 96, 0, 96, 96, sx, sy, ring, ring)
        orb = (CHARGE_ORB_MIN + (CHARGE_ORB_MAX - CHARGE_ORB_MIN) * p) * camera.scale
        BlueFlameCharge.orb.opacify(0.4 + 0.6 * p)
        BlueFlameCharge.orb.draw(sx, sy, orb, orb)
        BlueFlameCharge.orb.opacify(1.0)


class BlueFlameSkill(Skill):
    """R 푸른 화염: 혼 2칸을 쓰고 짧게 힘을 모은 뒤 앞으로 쏜다. 분신이 있으면 분신 위치에서 쏘고 분신은 사라진다."""
    name = '푸른 화염'
    key = 'R'
    cooldown = 1.0
    soul_cost = 2

    def activate(self, owner):
        # 바로 쏘지 않고 짧게 힘을 모은 뒤 쏜다 (모으는 동안 게이지 링이 차오르고 시간이 살짝 느려진다)
        owner.start_cast(CHARGE_TIME, CHARGE_SEQUENCE)
        game_world.add_object(BlueFlameCharge(owner, Clone.current), 2)
        game_framework.slow_motion(CHARGE_SLOWMO, CHARGE_SLOWMO_SCALE)

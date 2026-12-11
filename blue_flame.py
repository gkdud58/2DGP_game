import math

from pico2d import load_image

import camera
import game_framework
import game_world
import sound
from clone import Clone
from skill import Skill

FLAME_SPEED_MPS = 29.0    # 푸른 화염이 날아가는 속도 (m/s)
FLAME_RANGE_M = 14.0      # 이 거리까지 날아가도 맞지 않으면 그 자리에서 터진다 (m). 화면 폭(30m)의 절반이라 화면 안에서 터진다
FLAME_FPS = 14.0
FLAME_FRAMES = 6
FLAME_HALF_W = 22.0       # 화염 판정 반크기
FLAME_HALF_H = 14.0

CHARGE_TIME = 0.45        # 발사 준비 시간 (게임 시간 초). 앞 0.2초는 슬로우가 걸려서 실제로는 0.55초 남짓이다
CHARGE_SLOWMO = 0.2       # 준비 동작 앞부분에 거는 슬로우 시간 (실제 초)
CHARGE_SLOWMO_SCALE = 0.5 # 그동안의 시간 속도 (살짝 느려진다)
CHARGE_SEQUENCE = (0, 0, 0, 1, 1, 2)    # 준비 동작의 몸통 프레임: 뒤로 젖혔다가 앞으로 내민다
CHARGE_ORB_MIN = 12.0     # 모이는 구슬 크기: 시작 / 끝
CHARGE_ORB_MAX = 40.0

EXPLOSION_DAMAGE = 40     # 폭발 피해 (병사 체력 30보다 크다)
EXPLOSION_TIME = 0.45     # 폭발이 유지되는 시간 (초)
EXPLOSION_HALF_M = 1.6    # 폭발 범위 반크기 (m). 처음엔 2.6 이었다
EXPLOSION_FRAMES = 6
EXPLOSION_SLOWMO = 0.0    # 폭발에 맞은 적이 있을 때 느려지는 시간 (실제 초). 0 이면 멈칫하지 않는다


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
        sound.play('blue_burst')          # 푸른 화염 폭발 소리 (보스 쓰러짐 등의 'explosion' 과 다르게)
        game_world.add_collision_pair('explosion:enemy', self, None)

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= EXPLOSION_TIME:
            game_world.remove_object(self)

    def get_bb(self):
        half = camera.meters(EXPLOSION_HALF_M)
        return (self.x - half, self.y - half, self.x + half, self.y + half)

    def handle_collision(self, group, other):
        pass

    def draw(self):
        frame = min(int(self.age / EXPLOSION_TIME * EXPLOSION_FRAMES), EXPLOSION_FRAMES - 1)
        size = camera.meters(EXPLOSION_HALF_M) * 2 * 1.1 * camera.scale
        Explosion.image.clip_draw(frame * 128, 0, 128, 128,
                                  camera.to_screen_x(self.x), camera.to_screen_y(self.y),
                                  size, size)


class BlueFlame:
    """날아가는 푸른 화염. 적에게 닿거나 끝까지 날아가거나 땅에 닿으면 폭발한다."""
    image = None

    def __init__(self, x, y, dir_x, dir_y):
        if BlueFlame.image is None:
            BlueFlame.image = load_image('Resources/effect/blueflame.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.dir_x, self.dir_y = dir_x, dir_y     # 길이 1인 방향
        self.angle = math.atan2(dir_y, dir_x)
        self.travelled = 0.0
        self.age = 0.0
        game_world.add_collision_pair('flame:enemy', self, None)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        step = camera.meters(FLAME_SPEED_MPS) * dt
        self.x += self.dir_x * step
        self.y += self.dir_y * step
        self.travelled += step
        if self.y <= 0.0:                 # 땅에 닿았다
            self.y = 0.0
            self.explode()
        elif self.travelled >= camera.meters(FLAME_RANGE_M):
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
        # 원본 그림은 오른쪽으로 날아가고 위아래가 대칭이라, 날아가는 각도만큼 돌리면 된다
        BlueFlame.image.clip_composite_draw(frame * 64, 0, 64, 64, self.angle, '',
                                            camera.to_screen_x(self.x), camera.to_screen_y(self.y),
                                            size, size)


class BlueFlameCharge:
    """푸른 화염 발사 준비. 주인공과 분신 각자의 머리 옆 불꽃에 푸른 구슬이 점점 커지다가, 다 모이면 둘이 함께
    푸른 화염을 쏜다. 목표는 R을 처음 누른 순간의 마우스 위치로 고정된다 (준비 중에 마우스를 옮겨도 바뀌지 않는다).
    분신은 소모되지 않는다."""
    orb = None

    def __init__(self, owner, clone, target):
        if BlueFlameCharge.orb is None:
            BlueFlameCharge.orb = load_image('Resources/effect/soul_orb.png')
        self.owner = owner
        self.clone = clone
        self.target = target              # 발사 키를 누른 순간 마우스가 가리킨 월드 위치 (x, 높이)
        self.age = 0.0

    def muzzles(self):
        """화염이 나갈 자리 목록 [(x, 높이, 방향 dx, 방향 dy)].
        주인공과 (아직 있는) 분신이 각자 머리 옆의 푸른 불꽃에서, 저장된 목표 지점을 향해 쏜다."""
        flames = [self.owner.flame_position()]
        if self.clone is not None and Clone.current is self.clone:
            flames.append(self.clone.flame_position())
        result = []
        for x, y in flames:
            dx, dy = self.owner.aim_from(x, y, self.target)
            result.append((x, y, dx, dy))
        return result

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= CHARGE_TIME:
            self.fire()

    def fire(self):
        sound.play('blue_shot')           # 푸른 화염 발사 소리 (보스의 불덩이 flame_fire 와 다르게)
        for x, y, dx, dy in self.muzzles():
            game_world.add_object(BlueFlame(x, y, dx, dy), 2)
        game_world.remove_object(self)

    def draw(self):
        p = min(self.age / CHARGE_TIME, 1.0)
        orb = (CHARGE_ORB_MIN + (CHARGE_ORB_MAX - CHARGE_ORB_MIN) * p) * camera.scale
        BlueFlameCharge.orb.opacify(0.4 + 0.6 * p)
        for x, y, _, _ in self.muzzles():
            BlueFlameCharge.orb.draw(camera.to_screen_x(x), camera.to_screen_y(y), orb, orb)
        BlueFlameCharge.orb.opacify(1.0)


class BlueFlameSkill(Skill):
    """E 푸른 화염: 혼 2칸을 쓰고 짧게 힘을 모은 뒤, 주인공과 분신이 함께 누른 순간의 마우스 위치를 향해 쏜다."""
    name = '푸른 화염'
    key = 'E'
    cooldown = 1.0
    soul_cost = 2

    def activate(self, owner):
        target = owner.mouse_world()              # 처음 누른 순간의 마우스 위치로 목표를 고정한다
        mouse_x, _ = target
        if mouse_x != owner.x:
            owner.face_dir = 1 if mouse_x > owner.x else -1     # 마우스 쪽을 바라본다
        # 바로 쏘지 않고 짧게 힘을 모은 뒤 쏜다 (모으는 동안 구슬이 커지고 시간이 살짝 느려진다)
        owner.start_cast(CHARGE_TIME, CHARGE_SEQUENCE)
        sound.play('flame_charge')
        game_world.add_object(BlueFlameCharge(owner, Clone.current, target), 2)
        game_framework.slow_motion(CHARGE_SLOWMO, CHARGE_SLOWMO_SCALE)

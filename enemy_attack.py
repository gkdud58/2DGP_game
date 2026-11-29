import math

from pico2d import load_image

import camera
import game_framework
import game_world
import sound

ORB_SPEED_MPS = 12.0      # 날아가는 속도 (m/s)
ORB_RANGE_M = 29.0        # 이 거리까지 가면 사라진다 (m)
ORB_HALF = 14.0           # 판정 반크기
ORB_FPS = 12.0
ORB_DAMAGE = 1


class EnemyOrb:
    """적이 쏘는 투사체(훈련용). 패링으로 막을 수 있고, 분신에 맞으면 분신이 대신 맞는다.

    그룹: 'parry:enemy_attack'(패링에 막힘), 'enemy_attack:clone'(분신에 맞음),
          'enemy_attack:player'(주인공에 맞음)
    """
    images = None
    damage = ORB_DAMAGE

    def __init__(self, x, y, direction):
        if EnemyOrb.images is None:
            EnemyOrb.images = [load_image(f'Resources/fireball/{i:02d}.png') for i in range(1, 7)]
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.dir = direction
        self.travelled = 0.0
        self.age = 0.0
        game_world.add_collision_pair('parry:enemy_attack', None, self)
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        step = camera.meters(ORB_SPEED_MPS) * dt
        self.x += self.dir * step
        self.travelled += step
        if self.travelled >= camera.meters(ORB_RANGE_M):
            game_world.remove_object(self)

    def get_bb(self):
        return (self.x - ORB_HALF, self.y - ORB_HALF,
                self.x + ORB_HALF, self.y + ORB_HALF)

    # ---- 맞았을 때 ----
    def on_parried(self):
        game_world.remove_object(self)

    def hit_target(self):
        game_world.remove_object(self)

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player':
            # 무적(대시 · 피격 직후)이거나 패링 중이면 False 가 돌아와서 맞지 않고, 계속 날아간다
            # (패링 중이면 곧 패링이 이 공격을 막는다)
            if other.take_hit(self.damage, self.x):
                game_world.remove_object(self)

    def draw(self):
        image = EnemyOrb.images[int(self.age * ORB_FPS) % len(EnemyOrb.images)]
        size = 64 * 0.9 * camera.scale
        # 원본 그림은 오른쪽으로 날아간다
        image.composite_draw(0, 'h' if self.dir < 0 else '',
                             camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)


ARROW_SPEED_MPS = 16.0    # 화살 속도 (m/s)
ARROW_RANGE_M = 20.0      # 사거리 (m). 넘으면 사라진다
ARROW_HALF = 6.0          # 판정 반크기
ARROW_LENGTH = 38.0       # 그림 길이 (월드 픽셀)


class EnemyArrow:
    """궁수가 쏘는 화살. 쏜 순간 목표가 있던 곳을 향해 곧게 날아간다.

    패링으로 막을 수 있고(혼 +1), 분신에 맞으면 분신이 대신 맞는다. 땅에 닿으면 사라진다.
    """
    image = None

    def __init__(self, x, y, dir_x, dir_y, damage=ORB_DAMAGE):
        if EnemyArrow.image is None:
            EnemyArrow.image = load_image('Resources/effect/arrow.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        length = math.hypot(dir_x, dir_y) or 1.0
        self.dir_x, self.dir_y = dir_x / length, dir_y / length
        self.dir = 1 if self.dir_x >= 0 else -1
        self.angle = math.atan2(self.dir_y, self.dir_x)
        self.damage = damage
        self.travelled = 0.0
        game_world.add_collision_pair('parry:enemy_attack', None, self)
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def update(self):
        step = camera.meters(ARROW_SPEED_MPS) * game_framework.frame_time
        self.x += self.dir_x * step
        self.y += self.dir_y * step
        self.travelled += step
        if self.travelled >= camera.meters(ARROW_RANGE_M) or self.y < -camera.meters(8.0):
            game_world.remove_object(self)

    def get_bb(self):
        return (self.x - ARROW_HALF, self.y - ARROW_HALF, self.x + ARROW_HALF, self.y + ARROW_HALF)

    def on_parried(self):
        game_world.remove_object(self)

    def hit_target(self):
        game_world.remove_object(self)

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player':
            if other.take_hit(self.damage, self.x):
                game_world.remove_object(self)

    def draw(self):
        w = ARROW_LENGTH * camera.scale
        EnemyArrow.image.clip_composite_draw(0, 0, 32, 8, self.angle, '',
                                             camera.to_screen_x(self.x), camera.to_screen_y(self.y), w, w / 4)


MELEE_HEIGHT = 56.0       # 근접 공격 판정 높이 (배경 원본 픽셀, 바닥에서). 병사 키와 같아서 높이 뛰면 피할 수 있다


class MeleeHit:
    """적의 근접 공격 판정(칼을 휘두르는 순간). 공격한 적의 앞에 잠깐만 생긴다.

    - 주인공에 닿으면 피해를 준다 (무적 · 패링 중이면 안 맞는다).
    - 패링되면 공격한 적이 휘청거리고 판정이 사라진다.
    - 분신에 닿으면 분신이 대신 맞고 사라진다.
    """
    damage = ORB_DAMAGE

    def __init__(self, attacker, reach_m, damage, lifetime, around=False):
        """around=True 면 앞쪽이 아니라 공격하는 적 몸 둘레(공중에서 덮치는 박쥐용)에 판정이 생긴다."""
        self.attacker = attacker
        self.around = around
        self.dir = attacker.facing
        self.reach = camera.meters(reach_m)
        self.damage = damage
        self.lifetime = lifetime
        self.age = 0.0
        self.x = attacker.x
        self.hit_done = False
        sound.play('swing')
        game_world.add_collision_pair('parry:enemy_attack', None, self)
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def update(self):
        self.age += game_framework.frame_time
        self.x = self.attacker.x                      # 공격하는 적을 따라다닌다
        if self.age >= self.lifetime or not self.attacker.is_alive():
            game_world.remove_object(self)

    def get_bb(self):
        if self.around:
            r = self.reach
            return self.x - r, self.attacker.y - 10.0, self.x + r, self.attacker.y + 46.0
        near = self.x + self.dir * camera.meters(0.2)
        far = self.x + self.dir * self.reach
        base = self.attacker.y                        # 발판 위에 서 있는 적이면 그 높이부터
        return min(near, far), base, max(near, far), base + MELEE_HEIGHT

    # ---- 막히거나 맞았을 때 ----
    def on_parried(self):
        self.attacker.get_parried()                   # 공격한 적이 휘청거린다
        game_world.remove_object(self)

    def hit_target(self):
        game_world.remove_object(self)                # 분신이 대신 맞았다

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player' and not self.hit_done:
            if other.take_hit(self.damage, self.x):
                self.hit_done = True
                game_world.remove_object(self)

    def draw(self):
        pass                                          # 칼 휘두르는 모습은 적의 공격 그림이 보여준다

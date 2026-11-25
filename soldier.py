from collections import deque

from pico2d import load_image

import camera
import game_framework
import game_world
import level
from clone import Clone
from enemy import FRAME, SPRITE_SCALE, FOOT_OFFSET, HALF_WIDTH, HEIGHT, HIT_GROUPS
from enemy_attack import MeleeHit
from soul_orb import SoulOrb

# ---- 능력치 (거리는 미터, 시간은 초) ----
MAX_HP = 3
WALK_SPEED_MPS = 2.6      # 쫓아오는 속도
DETECT_M = 14.0           # 이 거리 안에 분신이나 주인공이 있으면 쫓아온다
ATTACK_RANGE_M = 2.0      # 이 거리 안이면 칼을 휘두른다
STOP_M = 1.6              # 이 거리까지만 다가간다 (겹치지 않게)
SEPARATION_M = 1.5        # 다른 병사와 이보다 가까워지면 서로 밀어낸다

ATTACK_TIME = 0.60        # 베기 동작 전체 (6프레임)
HIT_START = 0.30          # 칼이 닿는 순간 (4번째 프레임부터). 그전에는 준비 동작이라 점프로 피하거나 패링할 수 있다
HIT_LIFE = 0.15           # 판정이 유지되는 시간
ATTACK_REACH_M = 2.4      # 칼이 닿는 거리
ATTACK_DAMAGE = 1
ATTACK_COOLDOWN = 1.2     # 한 번 벤 뒤 다음 공격까지

HURT_TIME = 0.30          # 맞았을 때 휘청거리는 시간
STUN_TIME = 0.90          # 패링당했을 때 멍해지는 시간
DEATH_TIME = 0.60         # 쓰러지는 동작
LINGER_TIME = 1.0         # 쓰러진 채로 남아 있다 사라지는 시간

IDLE_FRAMES, WALK_FRAMES, ATTACK_FRAMES, HURT_FRAMES, DEATH_FRAMES = 6, 8, 6, 4, 4
IDLE_FPS, WALK_FPS = 6.0, 10.0


class Soldier:
    """영혼 병사 (Soldier 1, 칼을 쓰는 근접 검사). 체력 3.

    쫓아가서 칼을 휘두른다. 분신이 감지 거리 안에 있으면 분신을 먼저 노린다(미끼).
    칼이 닿기 전 준비 동작(0.3초) 동안 패링하면 병사가 멍해지고 혼 +1.
    쓰러지면 혼 구슬을 떨어뜨린다.
    """
    images = None

    def __init__(self, x, player, facing=-1):
        if Soldier.images is None:
            base = 'Resources/Soldier_normal/Soldier_'
            Soldier.images = {name: load_image(base + file) for name, file in (
                ('IDLE', 'Idle.png'), ('WALK', 'Walk.png'), ('ATTACK', 'Attack01.png'),
                ('HURT', 'Hurt.png'), ('STUN', 'Hurt.png'), ('DEAD', 'Death.png'))}
        self.x = x
        self.player = player
        self.facing = facing              # 원본 그림은 오른쪽을 본다. -1 이면 뒤집어서 왼쪽을 본다.
        self.hp = MAX_HP
        self.state = 'IDLE'
        self.timer = 0.0
        self.cooldown = 0.0
        self.hit_spawned = False          # 이번 베기에서 판정을 이미 만들었는지
        self.hit_sources = deque(maxlen=20)       # 이미 맞은 공격들 (한 공격에 한 번만 맞기)

    # ---- 충돌 ----
    def is_alive(self):
        return self.state != 'DEAD'

    def get_bb(self):
        return self.x - HALF_WIDTH, 0.0, self.x + HALF_WIDTH, HEIGHT

    def handle_collision(self, group, other):
        if group in HIT_GROUPS:
            self.take_hit(other.damage, other, other.slowmo)

    def take_hit(self, damage, source, slowmo=0.0):
        if self.state == 'DEAD' or source in self.hit_sources:
            return False
        self.hit_sources.append(source)
        self.hp -= damage
        self.timer = 0.0
        if self.hp <= 0:
            self.state = 'DEAD'
            game_world.add_object(SoulOrb(self.x, 35.0, self.player), 2)     # 쓰러지면 혼 구슬
        else:
            self.state = 'HURT'           # 맞으면 하던 공격이 끊기고 휘청거린다
        if slowmo > 0.0:
            game_framework.slow_motion(slowmo, 0.1)
        return True

    def get_parried(self):
        """공격이 패링당했다: 멍해져서 한동안 아무것도 못 한다."""
        if self.state == 'DEAD':
            return
        self.state = 'STUN'
        self.timer = 0.0
        self.cooldown = ATTACK_COOLDOWN

    # ---- 행동 ----
    def pick_target(self):
        """쫓아갈 대상: 감지 거리 안의 분신이 먼저, 없으면 주인공. 없으면 None."""
        detect = camera.meters(DETECT_M)
        clone = Clone.current
        if clone is not None and abs(clone.x - self.x) <= detect:
            return clone
        if not self.player.dead and abs(self.player.x - self.x) <= detect:
            return self.player
        return None

    def separate(self):
        """겹친 병사끼리 서로 밀어낸다."""
        gap = camera.meters(SEPARATION_M)
        for other in game_world.world[1]:
            if other is self or not isinstance(other, Soldier) or not other.is_alive():
                continue
            d = self.x - other.x
            if abs(d) < gap:
                self.x += (1 if d >= 0 else -1) * (gap - abs(d)) * 0.5 * min(1.0, 8.0 * game_framework.frame_time)

    def update(self):
        dt = game_framework.frame_time
        self.timer += dt
        self.cooldown = max(0.0, self.cooldown - dt)

        if self.state == 'DEAD':
            if self.timer >= DEATH_TIME + LINGER_TIME:
                game_world.remove_object(self)
            return
        if self.state == 'HURT':
            if self.timer >= HURT_TIME:
                self.state, self.timer = 'IDLE', 0.0
            return
        if self.state == 'STUN':
            if self.timer >= STUN_TIME:
                self.state, self.timer = 'IDLE', 0.0
            return
        if self.state == 'ATTACK':
            if not self.hit_spawned and self.timer >= HIT_START:
                self.hit_spawned = True
                game_world.add_object(MeleeHit(self, ATTACK_REACH_M, ATTACK_DAMAGE, HIT_LIFE), 2)
            if self.timer >= ATTACK_TIME:
                self.state, self.timer = 'IDLE', 0.0
                self.cooldown = ATTACK_COOLDOWN
            return

        target = self.pick_target()
        if target is None:
            self.state = 'IDLE'
            return
        self.facing = 1 if target.x > self.x else -1
        dist = abs(target.x - self.x)
        if dist <= camera.meters(ATTACK_RANGE_M) and self.cooldown <= 0.0:
            self.state, self.timer, self.hit_spawned = 'ATTACK', 0.0, False
        elif dist > camera.meters(STOP_M):
            if self.state != 'WALK':
                self.state, self.timer = 'WALK', 0.0
            self.x += self.facing * camera.meters(WALK_SPEED_MPS) * dt
        else:
            self.state = 'IDLE'           # 가까이 왔지만 아직 공격 대기 중
        self.separate()
        self.x = level.clamp(self.x, HALF_WIDTH)

    # ---- 그리기 ----
    def draw(self):
        if self.state == 'IDLE':
            frame = int(self.timer * IDLE_FPS) % IDLE_FRAMES
        elif self.state == 'WALK':
            frame = int(self.timer * WALK_FPS) % WALK_FRAMES
        elif self.state == 'ATTACK':
            frame = min(int(self.timer / ATTACK_TIME * ATTACK_FRAMES), ATTACK_FRAMES - 1)
        elif self.state == 'DEAD':
            frame = min(int(self.timer / DEATH_TIME * DEATH_FRAMES), DEATH_FRAMES - 1)
        else:                                         # HURT / STUN
            duration = STUN_TIME if self.state == 'STUN' else HURT_TIME
            frame = min(int(self.timer / duration * HURT_FRAMES), HURT_FRAMES - 1)
        size = FRAME * SPRITE_SCALE * camera.scale
        screen_y = camera.to_screen_y((FRAME / 2 - FOOT_OFFSET) * SPRITE_SCALE)
        flip = 'h' if self.facing < 0 else ''
        Soldier.images[self.state].clip_composite_draw(
            frame * FRAME, 0, FRAME, FRAME, 0, flip,
            camera.to_screen_x(self.x), screen_y, size, size)

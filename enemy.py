from collections import deque

from pico2d import load_image

import camera
import damage_text
import game_framework
import game_world
from clone import Clone
from soul_orb import SoulOrb

FRAME = 100               # 병사 스프라이트 한 프레임 크기
SPRITE_SCALE = 3          # 병사는 몸이 작게 그려져 있어 3배로 키운다
FOOT_OFFSET = 40          # 프레임 아래쪽 빈 공간 (발이 프레임 바닥에서 떠 있는 높이)
HALF_WIDTH = 24.0         # 피격 판정 반너비 (배경 원본 픽셀)
HEIGHT = 70.0             # 피격 판정 높이

IDLE_FRAMES = 6
HURT_FRAMES = 4
DEATH_FRAMES = 4
IDLE_FPS = 6.0
HURT_TIME = 0.35
DEATH_TIME = 0.6
RESPAWN_TIME = 1.5        # 허수아비라서 쓰러져도 잠시 뒤 다시 일어난다
MAX_HP = 30

# 적이 피해를 받는 충돌 그룹 (스킬 클래스들이 이 이름으로 자신을 등록한다)
HIT_GROUPS = ('bolt:enemy', 'dash:enemy', 'explosion:enemy', 'wave:enemy')


def register_enemy(enemy):
    """적을 모든 공격 그룹의 '적' 쪽에 등록한다."""
    for group in HIT_GROUPS + ('flame:enemy',):
        game_world.add_collision_pair(group, None, enemy)


class Dummy:
    """공격하지 않는 허수아비. 병사 스프라이트를 쓴다."""
    images = None

    def __init__(self, x, player, facing=-1):
        if Dummy.images is None:
            Dummy.images = {
                'IDLE': load_image('Resources/Soldier_normal/Soldier_Idle.png'),
                'HURT': load_image('Resources/Soldier_normal/Soldier_Hurt.png'),
                'DEAD': load_image('Resources/Soldier_normal/Soldier_Death.png'),
            }
        self.x = x
        self.player = player
        self.facing = facing      # 원본은 오른쪽을 본다. -1이면 뒤집어서 왼쪽을 본다.
        self.hp = MAX_HP
        self.state = 'IDLE'
        self.timer = 0.0
        self.hit_sources = deque(maxlen=20)   # 이미 맞은 공격들 (한 공격에 한 번만 맞기)

    def is_alive(self):
        return self.state != 'DEAD'

    def get_bb(self):
        """피격 판정 상자 (왼쪽, 아래, 오른쪽, 위). 높이도 함께 따진다."""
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
        damage_text.spawn(self.x, 100.0, damage)
        self.state = 'DEAD' if self.hp <= 0 else 'HURT'
        if self.state == 'DEAD':          # 쓰러지면 혼 구슬이 나온다
            game_world.add_object(SoulOrb(self.x, 35.0, self.player), 2)
        if slowmo > 0.0:
            game_framework.slow_motion(slowmo, 0.1)
        return True

    def update(self):
        self.timer += game_framework.frame_time
        if self.state == 'IDLE':
            # 분신이 있으면 분신을, 없으면 주인공을 본다 (분신은 적의 시선을 끄는 미끼)
            target = Clone.current or self.player
            self.facing = 1 if target.x > self.x else -1
        elif self.state == 'HURT' and self.timer >= HURT_TIME:
            self.state = 'IDLE'
            self.timer = 0.0
        elif self.state == 'DEAD' and self.timer >= DEATH_TIME + RESPAWN_TIME:
            self.hp = MAX_HP
            self.state = 'IDLE'
            self.timer = 0.0

    def draw(self):
        if self.state == 'HURT':
            frame = min(int(self.timer / HURT_TIME * HURT_FRAMES), HURT_FRAMES - 1)
        elif self.state == 'DEAD':
            frame = min(int(self.timer / DEATH_TIME * DEATH_FRAMES), DEATH_FRAMES - 1)
        else:
            frame = int(self.timer * IDLE_FPS) % IDLE_FRAMES
        size = FRAME * SPRITE_SCALE * camera.scale
        # 발이 바닥에 오도록 프레임의 아래쪽 빈 공간만큼 내린다
        screen_y = camera.to_screen_y((FRAME / 2 - FOOT_OFFSET) * SPRITE_SCALE)
        flip = 'h' if self.facing < 0 else ''
        Dummy.images[self.state].clip_composite_draw(
            frame * FRAME, 0, FRAME, FRAME, 0, flip,
            camera.to_screen_x(self.x), screen_y, size, size)

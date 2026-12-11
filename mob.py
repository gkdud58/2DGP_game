"""잡몹 공통 기반 클래스.

영혼 병사 · 궁수 · 중갑병 · 흡혈귀가 이 클래스를 물려받는다.
공통으로 하는 일: 체력 · 피격 · 패링당함 · 사망(혼 구슬) · 목표 고르기(분신 우선) · 서로 밀어내기 · 그리기.
종류마다 다른 일(어떻게 다가가고 어떻게 공격하는가)은 think() 와 on_attack_start() 에서 정한다.
"""
from collections import deque

from pico2d import load_image
from sdl2 import SDL_SetTextureColorMod

import camera
import damage_text
import game_framework
import game_world
import level
import sound
from clone import Clone
from enemy import HIT_GROUPS
from soul_orb import SoulOrb


class Mob:
    # ---- 종류마다 덮어쓰는 값 ----
    SHEETS = {}               # 상태 이름 -> (파일 경로, 프레임 수). 'IDLE' 'WALK' 'ATTACK' 'HURT' 'DEAD' 는 꼭 있어야 한다
    FRAME_W = 100             # 스프라이트 한 프레임 크기 (도트)
    FRAME_H = 100
    SCALE = 2.7               # 도트 1개를 월드 픽셀 몇 개로 그리는가 (병사는 몸이 작게 그려져 있어 키운다)
    FOOT_OFFSET = 43          # 프레임 아래쪽 빈 공간 (도트). 발이 프레임 바닥에서 떠 있는 높이 (그림자를 지운 병사 그림 기준)
    HALF_WIDTH = 16.0         # 피격 판정 반너비 (월드 픽셀). 처음엔 24, 한때 22
    HEIGHT = 48.0             # 피격 판정 높이
    MAX_HP = 30               # 체력 (플레이어 마법 평타 피해 10 기준으로 3번 맞으면 쓰러진다)
    WALK_SPEED_MPS = 2.6
    DETECT_M = 14.0           # 이 거리 안에 분신이나 주인공이 있으면 눈치채고 움직이기 시작한다
    LEASH_M = 10000.0         # 한 번 눈치챈 뒤에는 거리와 상관없이 계속 쫓아간다 (사실상 무제한)
    SEPARATION_M = 1.5        # 다른 몹과 이보다 가까워지면 서로 밀어낸다
    HURT_TIME = 0.30
    STUN_TIME = 0.90          # 패링당했을 때 멍해지는 시간
    DEATH_TIME = 0.60
    LINGER_TIME = 1.0         # 쓰러진 채로 남아 있다 사라지는 시간
    IDLE_FPS = 6.0
    WALK_FPS = 10.0
    ATTACK_TIME = 0.6         # 공격 동작 전체 시간 (초)
    ATTACK_COOLDOWN = 1.2     # 한 번 공격한 뒤 다음 공격까지
    DROPS_SOUL = True
    HURT_TINT = False         # True 면 맞았을 때 몸이 빨갛게 물든다 (병사는 맞은 그림 자체가 붉어서 필요 없다)
    frozen = False            # True 면 움직이지 않는다 (연출 중)
    fade = 1.0                # 그릴 때의 불투명도 (연출에서 소멸할 때 줄어든다)

    images = None             # 종류마다 따로 (클래스 변수를 덮어쓴다)

    def __init__(self, x, player, facing=-1, y=0.0, bounds=None):
        cls = type(self)
        if cls.images is None:
            cls.images = {name: load_image(path) for name, (path, _) in cls.SHEETS.items()}
        self.x = x
        self.y = y                        # 발이 서 있는 높이 (발판 위에 서 있으면 0 보다 크다)
        self.bounds = bounds              # (왼쪽 x, 오른쪽 x): 발판 위에 서 있는 몹이 떨어지지 않게 이동 범위를 제한
        self.player = player
        self.facing = facing              # 원본 그림은 오른쪽을 본다. -1 이면 뒤집어서 왼쪽을 본다.
        self.hp = self.MAX_HP
        self.state = 'IDLE'
        self.timer = 0.0
        self.cooldown = 0.0
        self.hit_sources = deque(maxlen=20)       # 이미 맞은 공격들 (한 공격에 한 번만 맞기)
        self.aggro = False                # 한 번이라도 눈치챘는가
        self.stationary = False           # True 면 걸어 다니지 않고 제자리에서 지켜본다 (점프 구간의 적). 가까이 오면 공격은 한다

    # ---- 충돌 ----
    def is_alive(self):
        return self.state != 'DEAD'

    def get_bb(self):
        return self.x - self.HALF_WIDTH, self.y, self.x + self.HALF_WIDTH, self.y + self.HEIGHT

    def handle_collision(self, group, other):
        if group in HIT_GROUPS:
            self.take_hit(other.damage, other, other.slowmo, group)

    def blocks(self, group, source):
        """이 공격을 막아내는가 (중갑병이 덮어쓴다)."""
        return False

    def take_hit(self, damage, source, slowmo=0.0, group=None):
        if self.state == 'DEAD' or source in self.hit_sources:
            return False
        if self.blocks(group, source):
            self.on_blocked(source)
            damage_text.spawn(self.x, self.y + self.HEIGHT + 10.0, 0)           # 막혔다: 회색 0
            self.hit_sources.append(source)
            return False
        self.hit_sources.append(source)
        self.hp -= damage
        self.timer = 0.0
        damage_text.spawn(self.x, self.y + self.HEIGHT + 10.0, damage)      # 입힌 피해량 표시
        if self.hp <= 0:
            self.state = 'DEAD'
            sound.play('enemy_die')
            import save_data
            save_data.kills += 1                          # 처치 횟수 (클리어 화면의 결과)
            game_world.remove_collision_object(self)      # 쓰러진 몸은 맞지도 막지도 않는다 (판정이 바로 사라진다)
            self.on_death()
            if self.DROPS_SOUL:
                game_world.add_object(SoulOrb(self.x, self.y + 35.0, self.player), 2)    # 쓰러지면 혼 구슬
        else:
            self.state = 'HURT'           # 맞으면 하던 공격이 끊기고 휘청거린다
        if slowmo > 0.0:
            game_framework.slow_motion(slowmo, 0.1)
        return True

    def on_death(self):
        """쓰러졌을 때 할 일 (보스의 사슬 병사가 덮어쓴다)."""
        pass

    def on_blocked(self, source):
        sound.play('block')

    def get_parried(self):
        """공격이 패링당했다: 멍해져서 한동안 아무것도 못 한다."""
        if self.state == 'DEAD':
            return
        self.state = 'STUN'
        self.timer = 0.0
        self.cooldown = self.ATTACK_COOLDOWN

    # ---- 행동 ----
    def pick_target(self):
        """쫓아갈 대상: 감지 거리 안의 분신이 먼저, 없으면 주인공. 없으면 None."""
        if level.sealed and self.x < level.min_x():
            return None                   # 보스방 문이 닫혔다: 문 밖의 적은 안을 겨누지 못한다
        detect = camera.meters(self.LEASH_M if self.aggro else self.DETECT_M)
        clone = Clone.current
        if clone is not None and abs(clone.x - self.x) <= detect:
            self.aggro = True
            return clone
        if not self.player.dead and abs(self.player.x - self.x) <= detect:
            self.aggro = True
            return self.player
        return None

    def separate(self):
        """겹친 몹끼리 서로 밀어낸다."""
        gap = camera.meters(self.SEPARATION_M)
        for other in game_world.world[1]:
            if other is self or not isinstance(other, Mob) or not other.is_alive():
                continue
            d = self.x - other.x
            if abs(d) < gap:
                self.x += (1 if d >= 0 else -1) * (gap - abs(d)) * 0.5 * min(1.0, 8.0 * game_framework.frame_time)

    def set_state(self, state):
        if self.state != state:
            self.state, self.timer = state, 0.0

    def clamp_position(self):
        if level.sealed and self.x < level.min_x():       # 문 밖에 있던 적은 문을 넘지 못한다
            self.x = min(self.x, level.min_x() - self.HALF_WIDTH)
            return
        low, high = level.min_x() + self.HALF_WIDTH, level.max_x() - self.HALF_WIDTH
        if self.bounds is not None:
            low, high = max(low, self.bounds[0] + self.HALF_WIDTH), min(high, self.bounds[1] - self.HALF_WIDTH)
        self.x = max(low, min(high, self.x))

    def update(self):
        dt = game_framework.frame_time
        self.timer += dt
        if self.frozen:
            return
        self.cooldown = max(0.0, self.cooldown - dt)

        if self.state == 'DEAD':
            if self.timer >= self.DEATH_TIME + self.LINGER_TIME:
                game_world.remove_object(self)
            return
        if self.state in ('HURT', 'STUN'):
            if self.timer >= (self.STUN_TIME if self.state == 'STUN' else self.HURT_TIME):
                self.set_state('IDLE')
            return
        x_before = self.x
        self.think(dt)
        if self.stationary and self.state == 'WALK':
            self.x = x_before             # 걷지 않고 서 있기만 한다
            self.set_state('IDLE')
        self.separate()
        self.clamp_position()

    def think(self, dt):
        """IDLE / WALK / 공격 상태에서 무엇을 할지 (종류마다 덮어쓴다)."""
        raise NotImplementedError

    # ---- 그리기 ----
    def frame_index(self):
        name = self.state
        frames = self.SHEETS[name][1]
        if name == 'IDLE':
            return int(self.timer * self.IDLE_FPS) % frames
        if name == 'WALK':
            return int(self.timer * self.WALK_FPS) % frames
        if name == 'DEAD':
            return min(int(self.timer / self.DEATH_TIME * frames), frames - 1)
        duration = {'ATTACK': self.ATTACK_TIME, 'STUN': self.STUN_TIME}.get(name, self.HURT_TIME)
        return min(int(self.timer / duration * frames), frames - 1)

    def draw(self):
        w, h = self.FRAME_W * self.SCALE * camera.scale, self.FRAME_H * self.SCALE * camera.scale
        screen_y = camera.to_screen_y(self.y + (self.FRAME_H / 2 - self.FOOT_OFFSET) * self.SCALE)
        flip = 'h' if self.facing < 0 else ''
        image = type(self).images[self.state]
        image.opacify(self.fade)
        tinted = self.HURT_TINT and self.state == 'HURT'
        if tinted:
            left = max(0.0, 1.0 - self.timer / self.HURT_TIME)                    # 맞은 순간이 가장 붉고 점점 돌아온다
            lower = int(255 - 185 * left)
            SDL_SetTextureColorMod(image.texture, 255, lower, lower)
        image.clip_composite_draw(
            self.frame_index() * self.FRAME_W, 0, self.FRAME_W, self.FRAME_H, 0, flip,
            camera.to_screen_x(self.x), screen_y, w, h)
        if tinted:
            SDL_SetTextureColorMod(image.texture, 255, 255, 255)
        image.opacify(1.0)

import math

from pico2d import load_image
from sdl2 import (SDL_SetTextureScaleMode, SDL_ScaleModeLinear, SDL_KEYDOWN, SDL_KEYUP, SDL_MOUSEBUTTONDOWN,
                  SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT,
                  SDLK_a, SDLK_d, SDLK_SPACE, SDLK_q, SDLK_e, SDLK_r)
from transitions import Machine

import camera
import game_framework
import game_world
from blue_flame import BlueFlameSkill
from clone import CloneSkill
from parry import ParrySkill
from slash import Slash
from soul_slash import SoulSlashSkill

FRAME_W = 32
FRAME_H = 32
RUN_FRAMES = 9
SPRITE_SCALE = 2          # 스프라이트 1픽셀을 배경 원본 픽셀 2개 크기로 그린다
RUN_SPEED = 320.0         # 초당 이동 (배경 원본 픽셀)
JUMP_SPEED = 700.0        # 점프 시작 속도 (초당)
GRAVITY = 2400.0          # 중력 (초당 제곱)
RUN_FPS = 12.0            # 달리기 애니메이션 속도
ATTACK_COOLDOWN = 0.20    # 베기 재사용 대기 시간 (초)
JUMP_FRAME = 2            # 점프 전용 스프라이트가 없어서 달리기 3번째 프레임 고정
BODY_HALF_WIDTH = 20.0    # 피격 판정 반너비 (배경 원본 픽셀)
MAX_SOULS = 5             # 혼 구슬을 가질 수 있는 최대 개수
DASH_SPEED = 1800.0       # 혼 가르기 대시 속도 (초당, 배경 원본 픽셀)

# 평타 몸통 프레임(hitmotion.png). 자세마다 (이동 dx, 기울기 lean) - tools/make_skill_assets.py 의 HIT_POSES 와 같다
HIT_FRAME_W = 40          # 한 프레임 가로 (도트)
HIT_POSES = [(-1, -3), (1, 2), (3, 5), (1, 2)]
NEEDLE_LENGTH = 40.0      # 무기 길이 (배경 원본 픽셀). 베기 사거리(slash.ATTACK_REACH)도 이에 맞춘다
NEEDLE_ASPECT = 52 / 320  # 무기 그림의 세로/가로 비율
NEEDLE_PIVOT = 0.144      # 손으로 잡는 위치 (칼 전체 길이 중 손잡이 가운데까지의 비율)
NEEDLE_HAND_X = 8.0       # 손 위치: 몸 중심에서 앞쪽으로 (배경 원본 픽셀)
NEEDLE_HAND_Y = 26.0      # 손 위치: 바닥에서의 높이
NEEDLE_EASE = 16.0        # 무기 각도가 제자리로 돌아오는 속도
# 무기를 든 자세의 각도 (라디안, 바라보는 쪽 기준. 위가 +, 아래가 -)
POSE_HOLD = -0.45         # 대기: 칼끝이 앞쪽 아래를 향한다 (땅에 닿지 않을 정도)
POSE_JUMP = -0.35
POSE_DASH = 0.0           # 대시: 칼끝이 앞을 향한다


class Idle:
    def enter(self, c):
        c.frame = 0.0

    def do(self, c):
        pass

    def draw(self, c):
        c.draw_body(0)


class Run:
    def enter(self, c):
        c.frame = 0.0

    def do(self, c):
        dt = game_framework.frame_time
        c.frame = (c.frame + RUN_FPS * dt) % RUN_FRAMES
        c.x += c.dir * RUN_SPEED * dt

    def draw(self, c):
        c.draw_body(int(c.frame))


class Jump:
    def enter(self, c):
        pass

    def do(self, c):
        dt = game_framework.frame_time
        c.x += c.dir * RUN_SPEED * dt
        c.vy -= GRAVITY * dt
        c.y += c.vy * dt
        if c.y <= 0.0:
            c.y = 0.0
            c.vy = 0.0
            c.land()

    def draw(self, c):
        c.draw_body(JUMP_FRAME)


class Dash:
    """혼 가르기: 목표 지점까지 빠르게 날아간다. 이동 중에는 무적."""

    def enter(self, c):
        pass

    def do(self, c):
        dx = c.dash_target_x - c.x
        dy = c.dash_target_y - c.y
        dist = math.hypot(dx, dy)
        step = DASH_SPEED * game_framework.frame_time
        if dist <= step:
            c.x, c.y = c.dash_target_x, c.dash_target_y
            c.vy = 0.0                    # 공중에 도착하면 그 자리에서부터 떨어진다
            c.end_dash()
        else:
            c.x += dx / dist * step
            c.y += dy / dist * step

    def draw(self, c):
        c.draw_body(JUMP_FRAME)


class Character:
    BODY_HEIGHT = FRAME_H * SPRITE_SCALE   # 주인공 몸 높이

    def __init__(self):
        self.image = load_image('Resources/player/moveleftfixed_noshadow.png')
        self.hit_image = load_image('Resources/player/hitmotion.png')
        self.attack_progress = 0.0      # 평타 진행도 0~1 (Slash 가 갱신)
        self.needle_image = load_image('Resources/effect/needle.png')
        # 도트가 아니라 매끈한 그림이라 확대·회전할 때 부드럽게 보이도록 선형 보간을 쓴다
        SDL_SetTextureScaleMode(self.needle_image.texture, SDL_ScaleModeLinear)
        self.needle_angle = POSE_HOLD   # 지금 무기가 가리키는 각도. 평타 중에는 Slash 가 정한다
        self.x = 0.0              # 월드 x
        self.y = 0.0              # 바닥에서의 높이
        self.vy = 0.0
        self.frame = 0.0
        self.dir = 0              # 누르고 있는 이동 방향 (-1, 0, 1)
        self.face_dir = 1         # 바라보는 방향 (처음엔 오른쪽)
        self.pressed_keys = set()
        self.attacking = False    # 공격은 상태가 아니라 따로 돌아간다 (점프 중에도 가능)
        self.attack_cooldown = 0.0
        self.parrying = False     # 패링 중인지
        self.souls = 0            # 가지고 있는 혼 구슬
        self.skills = {'Q': CloneSkill(), 'E': SoulSlashSkill(), 'R': BlueFlameSkill(),
                       'PARRY': ParrySkill()}      # 'Q', 'E', 'R', 'PARRY' -> Skill
        self.dash_target_x = 0.0
        self.dash_target_y = 0.0

        self.states = {'IDLE': Idle(), 'RUN': Run(), 'JUMP': Jump(), 'DASH': Dash()}
        self.machine = Machine(
            model=self,
            states=['IDLE', 'RUN', 'JUMP', 'DASH'],
            transitions=[
                {'trigger': 'start_run', 'source': 'IDLE', 'dest': 'RUN'},
                {'trigger': 'stop_run', 'source': 'RUN', 'dest': 'IDLE'},
                {'trigger': 'jump', 'source': ['IDLE', 'RUN'], 'dest': 'JUMP'},
                {'trigger': 'land', 'source': 'JUMP', 'dest': 'RUN',
                 'conditions': 'is_moving'},
                {'trigger': 'land', 'source': 'JUMP', 'dest': 'IDLE'},
                {'trigger': 'dash', 'source': ['IDLE', 'RUN', 'JUMP'], 'dest': 'DASH'},
                {'trigger': 'end_dash', 'source': 'DASH', 'dest': 'JUMP',
                 'conditions': 'in_air'},
                {'trigger': 'end_dash', 'source': 'DASH', 'dest': 'RUN',
                 'conditions': 'is_moving'},
                {'trigger': 'end_dash', 'source': 'DASH', 'dest': 'IDLE'},
            ],
            initial='IDLE',
            auto_transitions=False,
        )

    # ---- 상태 기계 콜백 / 조건 ----
    def on_enter_IDLE(self):
        self.states['IDLE'].enter(self)

    def on_enter_RUN(self):
        self.states['RUN'].enter(self)

    def on_enter_JUMP(self):
        self.states['JUMP'].enter(self)

    def on_enter_DASH(self):
        self.states['DASH'].enter(self)

    def is_moving(self):
        return self.dir != 0

    def in_air(self):
        return self.y > 0.0

    @property
    def invincible(self):
        return self.state == 'DASH'       # 혼 가르기 이동 중에는 무적

    # ---- 동작 ----
    def start_jump(self):
        self.vy = JUMP_SPEED
        self.jump()

    def start_dash(self, target_x, target_y):
        self.dash_target_x, self.dash_target_y = target_x, target_y
        if target_x != self.x:
            self.face_dir = 1 if target_x > self.x else -1
        self.dash()

    def add_soul(self, n=1):
        self.souls = max(0, min(MAX_SOULS, self.souls + n))

    def attack(self, aim_x, aim_y):
        """aim_x, aim_y: 몸 중심에서 마우스까지의 화면 벡터. 그쪽으로 휘두른다."""
        if self.attack_cooldown > 0.0 or self.attacking:
            return
        if aim_x != 0.0:
            self.face_dir = 1 if aim_x > 0 else -1      # 마우스가 있는 쪽을 바라본다
        # 좌우 반전을 뺀 조준 각도 (-90도 ~ 90도). 위로 겨누면 +, 아래로 겨누면 -
        aim_angle = math.atan2(aim_y, abs(aim_x))
        self.attacking = True
        self.attack_cooldown = ATTACK_COOLDOWN
        game_world.add_object(Slash(self, aim_angle), 2)

    # ---- 입력 ----
    def use_skill(self, name):
        skill = self.skills.get(name)
        if skill:
            skill.use(self)

    def handle_event(self, event):
        if event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key in (SDLK_a, SDLK_d):
            if event.type == SDL_KEYDOWN:
                self.pressed_keys.add(event.key)
            else:
                self.pressed_keys.discard(event.key)
            self.refresh_move()
            return

        if self.state == 'DASH':
            return                    # 대시 중에는 이동 키만 기억하고 다른 입력은 받지 않는다

        if event.type == SDL_KEYDOWN:
            if event.key == SDLK_SPACE and self.state in ('IDLE', 'RUN'):
                self.start_jump()
            elif event.key == SDLK_q:
                self.use_skill('Q')
            elif event.key == SDLK_e:
                self.use_skill('E')
            elif event.key == SDLK_r:
                self.use_skill('R')
        elif event.type == SDL_MOUSEBUTTONDOWN:
            if event.button == SDL_BUTTON_LEFT:
                # pico2d 마우스 y는 위가 0이라 뒤집는다
                aim_x = event.x - camera.canvas_w / 2
                aim_y = (camera.canvas_h - event.y) - camera.to_screen_y(self.y + self.BODY_HEIGHT / 2)
                self.attack(aim_x, aim_y)
            elif event.button == SDL_BUTTON_RIGHT:
                self.use_skill('PARRY')

    def refresh_move(self):
        self.dir = int(SDLK_d in self.pressed_keys) - int(SDLK_a in self.pressed_keys)
        if self.dir != 0 and not self.attacking:
            self.face_dir = self.dir           # 마지막으로 움직인 방향을 계속 바라봄
        if self.state == 'IDLE' and self.dir != 0:
            self.start_run()
        elif self.state == 'RUN' and self.dir == 0:
            self.stop_run()

    # ---- 갱신 / 그리기 ----
    def update(self):
        dt = game_framework.frame_time
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        for skill in self.skills.values():
            skill.update()
        self.states[self.state].do(self)
        if not self.attacking:            # 휘두르고 난 무기는 들고 있는 자세로 부드럽게 돌아온다
            self.needle_angle += (self.pose_angle() - self.needle_angle) * min(1.0, NEEDLE_EASE * dt)

    def pose_angle(self):
        if self.state == 'DASH':
            return POSE_DASH
        if self.state == 'JUMP':
            return POSE_JUMP
        if self.state == 'RUN':
            return POSE_HOLD + 0.12 * math.sin(self.frame / RUN_FRAMES * 2 * math.pi * 2)
        return POSE_HOLD

    def get_bb(self):
        return (self.x - BODY_HALF_WIDTH, self.y,
                self.x + BODY_HALF_WIDTH, self.y + self.BODY_HEIGHT)

    def handle_collision(self, group, other):
        pass

    def draw_body(self, frame_index):
        size = FRAME_W * SPRITE_SCALE * camera.scale
        screen_x = camera.to_screen_x(self.x)
        screen_y = camera.to_screen_y(self.y + self.BODY_HEIGHT / 2)
        # 원본 스프라이트는 오른쪽을 보고 있다. 왼쪽일 때만 뒤집는다.
        flip = 'h' if self.face_dir < 0 else ''
        self.image.clip_composite_draw(frame_index * FRAME_W, 0, FRAME_W, FRAME_H,
                                       0, flip, screen_x, screen_y, size, size)

    def hit_frame(self):
        """지금 평타 진행도에 맞는 몸통 프레임 번호"""
        return min(int(self.attack_progress * len(HIT_POSES)), len(HIT_POSES) - 1)

    def hand_shift(self):
        """몸이 기울면 손도 같이 움직인다 (배경 원본 픽셀). 평타 중이 아니면 0."""
        if not self.attacking:
            return 0.0
        dx, lean = HIT_POSES[self.hit_frame()]
        hand_dots = NEEDLE_HAND_Y / SPRITE_SCALE            # 손의 바닥에서의 높이 (도트)
        return (dx + lean * hand_dots / 28) * SPRITE_SCALE

    def draw_hit_body(self):
        """평타 중에는 hitmotion 시트의 몸통 프레임을 그린다."""
        size_w = HIT_FRAME_W * SPRITE_SCALE * camera.scale
        size_h = FRAME_H * SPRITE_SCALE * camera.scale
        flip = 'h' if self.face_dir < 0 else ''
        self.hit_image.clip_composite_draw(self.hit_frame() * HIT_FRAME_W, 0, HIT_FRAME_W, FRAME_H,
                                           0, flip, camera.to_screen_x(self.x),
                                           camera.to_screen_y(self.y + self.BODY_HEIGHT / 2),
                                           size_w, size_h)

    def draw_needle(self):
        """손잡이를 손에 맞추고 칼끝이 needle_angle 을 향하도록 무기를 그린다."""
        length = NEEDLE_LENGTH
        angle = self.needle_angle
        hand_x = self.x + self.face_dir * (NEEDLE_HAND_X + self.hand_shift())
        hand_y = self.y + NEEDLE_HAND_Y
        reach = length * (0.5 - NEEDLE_PIVOT)                 # 손에서 무기 중심까지의 거리
        cx = hand_x + self.face_dir * math.cos(angle) * reach
        cy = hand_y + math.sin(angle) * reach
        # 원본 그림은 오른쪽을 향한다. 회전은 바라보는 방향에 맞춰 부호를 바꾼다.
        self.needle_image.composite_draw(angle * self.face_dir, 'h' if self.face_dir < 0 else '',
                                         camera.to_screen_x(cx), camera.to_screen_y(cy),
                                         length * camera.scale,
                                         length * NEEDLE_ASPECT * camera.scale)

    def draw(self):
        self.draw_needle()                # 무기는 몸보다 뒤에 그린다
        if self.attacking:
            self.draw_hit_body()
        else:
            self.states[self.state].draw(self)

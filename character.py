import math

from pico2d import load_image
from sdl2 import (SDL_KEYDOWN, SDL_KEYUP, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION,
                  SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT,
                  SDLK_a, SDLK_d, SDLK_q, SDLK_e, SDLK_SPACE)
from transitions import Machine

import camera
import game_framework
import game_world
import level
import sound
from blue_flame import BlueFlameSkill
from clone import CloneSkill
from magic_bolt import MagicBolt
from parry import ParrySkill
from soul_slash import SoulSlashSkill

FRAME_W = 32
FRAME_H = 32
RUN_FRAMES = 9            # 걷기 한 바퀴(두 걸음)에 해당하는 프레임 수
IDLE_FRAMES = 6           # 대기 모션 프레임 수 (idle_side.png, 옆모습)
IDLE_FPS = 6.0            # 대기 모션 재생 속도 (한 번 숨 쉬는 데 1초)
SPRITE_SCALE = 1.8        # 스프라이트 1픽셀을 배경 원본 픽셀 1.8개 크기로 그린다 (처음엔 2, 한때 1.6)
FOOT_PAD_DOTS = 1.5       # 스프라이트 발 아래 빈 줄 (도트). 그만큼 내려 그려서 발이 바닥에 닿아 보이게 한다

# ---- 이동: 달리는 걸음 (화면 가로 30m 기준으로 미터를 픽셀로 바꾼다) ----
RUN_STEPS_PER_MIN = 160.0                       # 분당 걸음 수
STEP_LENGTH_M = 1.9                             # 한 걸음의 길이 (미터)
RUN_SPEED_MPS = RUN_STEPS_PER_MIN / 60.0 * STEP_LENGTH_M        # 약 5.1 m/s: 화면 가로(30m)를 약 6초에 건넌다
# 달리기 애니메이션: 9프레임이 두 걸음(왼발+오른발)이므로 걸음 속도에 맞춰 재생한다 (약 12fps)
RUN_FPS = RUN_FRAMES * (RUN_STEPS_PER_MIN / 60.0) / 2.0

JUMP_SPEED_MPS = 14.4     # 점프 시작 속도 (m/s)  -> 최고 높이 3.6m, 체공 1.0초 (뛰면서 약 5m 이동)
GRAVITY_MPS2 = 28.8       # 중력 (m/s^2). 작을수록 오래 떠 있는다 (높이 = 속도^2 / 2 중력 이 3.6m 로 같도록 속도와 같이 줄였다)
ATTACK_COOLDOWN = 0.25    # 마법 평타 재사용 대기 시간 (초)
CAST_TIME = 0.15          # 마법을 쏘는 동작이 걸리는 시간 (초)
# 머리 옆에 떠 있는 푸른 불꽃(물방울): 몸 그림과 따로 그려서 따로 움직인다.
# 위치는 몸 중심에서 (앞쪽, 위쪽)으로 몇 도트인가. 마법과 R 이 이 불꽃에서 나간다.
# 값은 tools/make_skill_assets.py 의 split_flame() 이 시트에서 프레임마다 재서 출력한 것이다.
FLAME_W = 6               # 불꽃 그림 크기 (도트, flame_drop.png)
FLAME_H = 10
FLAME_WALK = (8.0, 7.0)                              # 걷기 / 점프 / 대시
FLAME_IDLE = [(8.0, 7.0), (8.0, 8.0), (8.0, 8.0),
              (8.0, 7.0), (8.0, 6.0), (8.0, 6.0)]    # 대기: 숨 쉴 때 위아래로 흔들린다
FLAME_CAST = [(5.0, 7.0), (10.0, 7.0), (14.0, 7.0), (10.0, 7.0)]    # R 충전: 몸이 기울며 앞으로 나간다
# 마법 평타를 쏠 때 물방울이 흔들리는 정도 (몸은 흔들리지 않는다)
FLAME_SPRING_K = 330.0      # 물방울이 머리를 따라오는 탄성 (클수록 빨리 따라온다)
FLAME_SPRING_C = 15.0       # 감쇠 (작을수록 오래 출렁인다). 점프할 때 위아래로 출렁이게 한다
FLAME_RECOIL = 10.0       # 쏜 반대쪽으로 밀렸다 돌아오는 거리 (배경 원본 픽셀)
FLAME_SHAKE = 6.0         # 위아래로 떨리는 폭
FLAME_SHAKE_CYCLES = 2.5  # 시전 동안 떨리는 횟수
FLAME_FLARE = 0.4         # 쏘는 순간 커지는 정도 (0.4 = 최대 1.4배)
JUMP_FRAME = 2            # 점프 전용 스프라이트가 없어서 달리기 3번째 프레임 고정
BODY_HALF_WIDTH = 18.0    # 피격 판정 반너비 (배경 원본 픽셀)
MAX_SOULS = 5             # 혼 구슬을 가질 수 있는 최대 개수
MAX_HP = 5                # 체력(하트) 개수 (처음엔 3)
FALL_DAMAGE = 1           # 구멍에 빠졌을 때 깎이는 체력
FALL_INVINCIBLE = 1.0     # 구멍에서 돌아온 뒤 무적 시간 (초)
TAKEOFF_TIME = 0.09        # 점프 직전 몸을 웅크렸다 펴는 시간 (초)
LAND_TIME = 0.11           # 착지할 때 몸이 눌렸다 펴지는 시간 (초)
DASH_MIN_TIME = 0.13       # 공중 대시가 걸리는 최소 시간 (초). 부드럽게 보이도록 처음보다 조금 길게
DASH_GHOST_LIFE = 0.20     # 대시 잔상이 남는 시간 (초)
COYOTE_TIME = 0.12         # 발판 끝을 넘은 뒤에도 이 시간 안에는 Space 가 일반 점프로 먹힌다 (초)
SAFE_MARGIN_M = 1.0       # 발판 가장자리에서 이만큼 안쪽에 서 있어야 '안전한 자리'로 기록한다
HIT_INVINCIBLE_TIME = 1.0   # 맞은 뒤 무적 시간 (초, 깜빡인다)
KNOCKBACK_MPS = 7.0       # 맞았을 때 밀려나는 속도 (m/s)
KNOCKBACK_TIME = 0.18     # 밀려나는 시간 (초)
BLINK_HZ = 7.0            # 무적 동안 깜빡이는 속도 (초당 횟수)
DASH_SPEED_MPS = 58.0      # 공중 대시 속도 (m/s). 6m 를 0.1초에 간다

# 마법을 쏠 때의 몸통 프레임(hitmotion.png): 뒤로 젖혔다가 앞으로 내민다
CAST_FRAME_W = 40         # 한 프레임 가로 (도트)


class Idle:
    def enter(self, c):
        c.frame = 0.0

    def do(self, c):
        c.frame = (c.frame + IDLE_FPS * game_framework.frame_time) % IDLE_FRAMES
        c.stand()

    def draw(self, c):
        c.draw_body(int(c.frame), c.idle_image)


class Walk:
    def enter(self, c):
        c.frame = 0.0

    def do(self, c):
        dt = game_framework.frame_time
        c.frame = (c.frame + RUN_FPS * dt) % RUN_FRAMES
        if c.dir != 0 and not c.attacking:
            c.face_dir = c.dir               # 걷는 방향을 바라본다 (분신으로 돌아간 뒤 뒤로 걷는 것을 막는다)
        c.x += c.dir * camera.meters(RUN_SPEED_MPS) * dt
        c.stand()

    def draw(self, c):
        c.draw_body(int(c.frame))


class Jump:
    def enter(self, c):
        pass

    def do(self, c):
        dt = game_framework.frame_time
        if c.dir != 0 and not c.attacking:
            c.face_dir = c.dir               # 공중에서도 누르고 있는 방향을 바라본다
        c.x += c.dir * camera.meters(RUN_SPEED_MPS) * dt
        c.vy -= camera.meters(GRAVITY_MPS2) * dt
        before = c.y
        c.y += c.vy * dt
        if c.vy <= 0.0:                      # 내려오는 중에만 착지한다 (발판은 아래에서 뛰어오를 땐 통과)
            surface = level.floor_below(c.x, before)
            if surface is not None and c.y <= surface.h:
                c.y = surface.h
                c.vy = 0.0
                c.air_dash_used = False      # 착지하면 공중 대시를 다시 쓸 수 있다
                c.jumped = False
                c.surface = surface
                c.land_timer = LAND_TIME          # 착지: 몸이 잠깐 눌린다
                c.land()

    def draw(self, c):
        c.draw_body(JUMP_FRAME)


class Dash:
    """혼 가르기: 목표 지점까지 빠르게 날아간다. 이동 중에는 무적."""

    def enter(self, c):
        c.dash_from = (c.x, c.y)
        dist = math.hypot(c.dash_target_x - c.x, c.dash_target_y - c.y)
        c.dash_time = 0.0
        c.dash_duration = max(DASH_MIN_TIME, dist / camera.meters(DASH_SPEED_MPS * 0.8))

    def do(self, c):
        dt = game_framework.frame_time
        c.dash_time += dt
        p = min(1.0, c.dash_time / c.dash_duration)
        e = 1.0 - (1.0 - p) ** 3          # 처음엔 빠르게 튀어 나가고 끝에서 부드럽게 멈춘다 (뚝뚝 끊기는 느낌을 줄인다)
        c.ghosts.append([c.x, c.y, c.face_dir, 0.0])
        c.x = c.dash_from[0] + (c.dash_target_x - c.dash_from[0]) * e
        c.y = c.dash_from[1] + (c.dash_target_y - c.dash_from[1]) * e
        if p >= 1.0:
            c.x, c.y = c.dash_target_x, c.dash_target_y
            c.vy = 0.0                    # 공중에 도착하면 그 자리에서부터 떨어진다
            c.end_dash()

    def draw(self, c):
        c.draw_body(JUMP_FRAME)


class Character:
    BODY_HEIGHT = FRAME_H * SPRITE_SCALE   # 주인공 몸 높이

    def __init__(self):
        self.image = load_image('Resources/player/body_walk.png')
        self.idle_image = load_image('Resources/player/body_idle.png')
        self.cast_image = load_image('Resources/player/body_cast.png')
        self.flame_image = load_image('Resources/player/flame_drop.png')      # 머리 옆 푸른 불꽃(몸과 따로)
        self.x = 0.0              # 월드 x
        self.y = 0.0              # 바닥에서의 높이
        self.vy = 0.0
        self.frame = 0.0
        self.dir = 0              # 누르고 있는 이동 방향 (-1, 0, 1)
        self.face_dir = 1         # 바라보는 방향 (처음엔 오른쪽)
        self.pressed_keys = set()
        self.attacking = False    # 마법을 쏘는 중인지. 상태가 아니라 따로 돌아간다 (점프 중에도 가능)
        self.attack_time = 0.0
        self.attack_progress = 0.0
        self.attack_cooldown = 0.0
        self.cast_duration = CAST_TIME             # 지금 시전 동작이 걸리는 시간
        self.cast_sequence = None   # 시전 동작의 몸통 프레임 순서. None 이면 몸은 가만히 있고 불꽃만 움직인다
        self.cast_dir = (1.0, 0.0)  # 지금 시전의 발사 방향 (불꽃 반동에 쓴다)
        self.parrying = False     # 패링 중인지
        self.hp = MAX_HP          # 체력(하트)
        self.victory = False      # 보스를 쓰러뜨려 게임을 끝냈으면 True: 엔딩 화면에서는 더 이상 맞지 않는다
        self.dead = False         # 체력이 0이 되면 True: 조작할 수 없고 패배 화면이 나온다
        self.killed_by_boss = False   # 보스의 공격에 쓰러졌는가 (보스에게 쓰러지면 사슬 연출이 나온다)
        self.frozen = False       # True 면 조작할 수 없다 (승리 연출 중)
        self.fade = 1.0           # 그릴 때의 불투명도 (승리 연출에서 천천히 소멸한다)
        self.hurt_timer = 0.0     # 맞은 뒤 무적 시간이 남은 만큼 (초)
        self.knock_time = 0.0     # 넉백이 남은 시간
        self.knock_dir = 0
        self.surface = None       # 지금 서 있는 면 (level.Surface)
        self.safe = (0.0, 0.0)    # 마지막으로 안정적으로 서 있던 자리 (x, 높이). 구멍에 빠지면 여기로 돌아온다
        self.jumped = False       # 점프해서 떠 있는 중인가 (발판 끝을 넘어 떨어지는 중이면 False). 공중 대시는 점프한 뒤에만 쓴다
        self.coyote = 0.0         # 발판 끝을 넘은 뒤 일반 점프가 가능한 남은 시간
        self.flame_pos = None     # 물방울이 실제로 그려지는 위치 [x, y] (머리 위치를 용수철처럼 따라온다)
        self.flame_vel = [0.0, 0.0]
        self.pose_sx = 1.0        # 몸을 늘이고 누르는 정도 (가로, 세로 배율). 점프 · 착지 · 대시 때 달라진다
        self.pose_sy = 1.0
        self.takeoff_timer = 0.0  # 점프 직후 웅크림이 남은 시간
        self.land_timer = 0.0     # 착지 직후 눌림이 남은 시간
        self.ghosts = []          # 대시 잔상 [x, y, 바라보는 방향, 지난 시간]
        self.air_dash_used = False   # 이번 점프에서 공중 대시를 이미 썼는지 (착지하면 다시 쓸 수 있다)
        self.souls = 0            # 가지고 있는 혼 구슬
        # 이름 -> 스킬. 키 배치: Q 분신, E 푸른 화염, 우클릭 패링, 공중에서 Space 한 번 더 = 대시 (이동 A/D, 점프 Space, 평타 좌클릭)
        self.skills = {'CLONE': CloneSkill(), 'DASH': SoulSlashSkill(), 'FLAME': BlueFlameSkill(),
                       'PARRY': ParrySkill()}
        self.dash_target_x = 0.0
        self.dash_target_y = 0.0
        # 마우스의 화면 위치 (pico2d 기준: 위가 0). 처음엔 주인공 오른쪽 앞을 가리킨다
        self.mouse_screen = (camera.canvas_w / 2 + 300, camera.canvas_h - camera.to_screen_y(32))

        self.states = {'IDLE': Idle(), 'RUN': Walk(), 'JUMP': Jump(), 'DASH': Dash()}
        self.machine = Machine(
            model=self,
            states=['IDLE', 'RUN', 'JUMP', 'DASH'],
            transitions=[
                {'trigger': 'start_run', 'source': 'IDLE', 'dest': 'RUN'},
                {'trigger': 'stop_run', 'source': 'RUN', 'dest': 'IDLE'},
                {'trigger': 'jump', 'source': ['IDLE', 'RUN'], 'dest': 'JUMP'},
                {'trigger': 'fall', 'source': ['IDLE', 'RUN'], 'dest': 'JUMP'},   # 발판 끝을 넘어 걸어 나갔다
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
        surface = level.floor_below(self.x, self.y)
        return surface is None or self.y - surface.h > level.LAND_EPS

    def stand(self):
        """걷거나 서 있는 동안 발밑을 살핀다: 발판 끝을 넘으면 떨어지고, 움직이는 발판에는 실려 간다."""
        surface = level.floor_below(self.x, self.y)
        if surface is None or self.y - surface.h > level.LAND_EPS:
            self.vy = 0.0
            self.jumped = False               # 걸어서 떨어지는 것이지 점프가 아니다 (이때 Space 는 대시가 아니다)
            self.coyote = COYOTE_TIME
            self.fall()
            return
        self.y = surface.h
        self.x += surface.dx
        self.surface = surface

    def remember_safe_spot(self):
        """가장자리에서 떨어진 안정된 자리를 기록한다 (움직이는 발판은 제외)."""
        s = self.surface
        if self.state in ('IDLE', 'RUN') and s is not None and not s.moving:
            margin = min(camera.meters(SAFE_MARGIN_M), s.width() / 2)
            if s.x0 + margin <= self.x <= s.x1 - margin:
                self.safe = (self.x, s.h)

    def fall_respawn(self):
        """구멍에 빠졌다: 마지막 안전한 자리로 돌아오고 체력이 깎인다. 돌아온 뒤 잠시 무적."""
        self.x, self.y = self.safe
        self.vy = 0.0
        self.knock_time = 0.0
        self.air_dash_used = False
        self.hp = max(0, self.hp - FALL_DAMAGE)
        sound.play('hurt')
        self.hurt_timer = FALL_INVINCIBLE
        if self.state == 'JUMP':
            self.land()
        if self.hp <= 0:
            self.die()

    @property
    def invincible(self):
        return self.state == 'DASH' or self.hurt_timer > 0.0     # 대시 중이거나 맞은 직후에는 무적

    # ---- 동작 ----
    def start_jump(self):
        self.vy = camera.meters(JUMP_SPEED_MPS)      # vy 는 월드 픽셀/초
        sound.play('jump')
        self.air_dash_used = False
        self.jumped = True
        self.takeoff_timer = TAKEOFF_TIME
        self.jump()

    def coyote_jump(self):
        """발판 끝을 막 넘은 직후의 점프: 이미 떨어지는 상태라 상태 전환 없이 위로 솟구친다."""
        self.vy = camera.meters(JUMP_SPEED_MPS)
        sound.play('jump')
        self.air_dash_used = False
        self.jumped = True
        self.takeoff_timer = TAKEOFF_TIME
        self.coyote = 0.0

    def start_dash(self, target_x, target_y):
        # 벽 너머로는 갈 수 없으니 목표를 벽 안으로 당겨 둔다 (그렇지 않으면 벽에 막혀 목표에 영영 닿지 못하고 대시가 끝나지 않는다)
        target_x = level.clamp(target_x, BODY_HALF_WIDTH)
        self.dash_target_x, self.dash_target_y = target_x, target_y
        if target_x != self.x:
            self.face_dir = 1 if target_x > self.x else -1
        self.dash()

    def take_hit(self, damage, from_x, by_boss=False):
        """적의 공격을 받는다. 피해를 입었으면 True. 무적 · 패링 중이거나 이미 쓰러졌으면 False.

        from_x: 공격이 온 곳의 x (그 반대쪽으로 밀려난다)
        """
        if self.dead or self.victory or self.invincible or self.parrying:
            return False
        self.hp = max(0, self.hp - damage)
        sound.play('hurt')
        self.hurt_timer = HIT_INVINCIBLE_TIME
        self.knock_time = KNOCKBACK_TIME
        self.knock_dir = 1 if self.x >= from_x else -1
        if self.hp <= 0:
            self.killed_by_boss = by_boss
            self.die()
        return True

    def die(self):
        self.dead = True
        self.attacking = False
        self.pressed_keys.clear()         # 눌러 둔 이동 키도 놓은 것으로 한다
        self.refresh_move()

    def add_soul(self, n=1):
        self.souls = max(0, min(MAX_SOULS, self.souls + n))

    def start_cast(self, duration, sequence=None):
        """시전 동작을 시작한다. 동안 평타를 쓸 수 없다.
        sequence 가 있으면 그 순서로 몸통 프레임(body_cast)을 보여주고, 없으면 몸은 그대로 두고 불꽃만 흔든다."""
        self.attacking = True
        self.attack_time = 0.0
        self.attack_progress = 0.0
        self.cast_duration = duration
        self.cast_sequence = sequence

    def flame_position(self):
        """머리 옆 푸른 불꽃(물방울)의 월드 위치 (x, 바닥에서의 높이). 지금 보이는 프레임을 따라 움직인다."""
        if self.attacking and self.cast_sequence is not None and self.state != 'DASH':
            forward, up = FLAME_CAST[self.cast_frame_index()]
        elif self.state == 'IDLE':
            forward, up = FLAME_IDLE[int(self.frame) % len(FLAME_IDLE)]
        else:
            forward, up = FLAME_WALK
        return (self.x + self.face_dir * forward * SPRITE_SCALE,
                self.y + (self.BODY_HEIGHT / 2 + up * SPRITE_SCALE) * self.pose_sy)

    def attack(self, target):
        """마법 평타. target: 마우스가 가리키는 월드 위치. 머리 옆 불꽃에서 그쪽으로 마법탄을 쏜다."""
        if self.attack_cooldown > 0.0 or self.attacking:
            return
        if target[0] != self.x:
            self.face_dir = 1 if target[0] > self.x else -1      # 마우스가 있는 쪽을 바라본다
        self.start_cast(CAST_TIME)
        self.attack_cooldown = ATTACK_COOLDOWN
        x, y = self.flame_position()
        dir_x, dir_y = self.aim_from(x, y, target)
        self.cast_dir = (dir_x, dir_y)
        sound.play('bolt_cast')
        game_world.add_object(MagicBolt(x, y, dir_x, dir_y), 2)

    # ---- 입력 ----
    def use_skill(self, name):
        skill = self.skills.get(name)
        if skill:
            skill.use(self)

    def mouse_world(self):
        """마우스가 가리키는 월드 위치 (x, 바닥에서의 높이)"""
        return camera.to_world(*self.mouse_screen)

    def aim_from(self, x, height, target=None):
        """(x, height) 위치에서 target(월드 위치)을 향하는 길이 1의 방향 (dx, dy).
        target 이 없으면 지금 마우스가 가리키는 곳을 향한다. 분신이나 투사체 위치에서도 쓴다."""
        mx, my = target if target is not None else self.mouse_world()
        dx, dy = mx - x, my - height
        length = math.hypot(dx, dy)
        if length < 1.0:
            return float(self.face_dir), 0.0
        return dx / length, dy / length

    def handle_event(self, event):
        if self.dead or self.frozen:
            return                    # 쓰러지면(연출 중에도) 조작할 수 없다
        if event.type == SDL_MOUSEMOTION:
            self.mouse_screen = (event.x, event.y)       # 마우스 위치는 늘 기억해 둔다
            return
        if event.type == SDL_MOUSEBUTTONDOWN:
            self.mouse_screen = (event.x, event.y)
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
            if event.key == SDLK_SPACE:
                if self.state in ('IDLE', 'RUN'):
                    self.start_jump()
                elif self.state == 'JUMP':
                    if self.jumped:
                        self.use_skill('DASH')    # 점프 중 Space 를 한 번 더 누르면 공중 대시
                    elif self.coyote > 0.0:
                        self.coyote_jump()        # 발판 끝을 막 넘었다면 일반 점프
            elif event.key == SDLK_q:
                self.use_skill('CLONE')
            elif event.key == SDLK_e:
                self.use_skill('FLAME')
        elif event.type == SDL_MOUSEBUTTONDOWN:
            if event.button == SDL_BUTTON_LEFT:
                self.attack(camera.to_world(event.x, event.y))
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
        if self.attacking:
            self.attack_time += dt
            self.attack_progress = min(self.attack_time / self.cast_duration, 1.0)
            if self.attack_time >= self.cast_duration:
                self.attacking = False
                if self.dir != 0:
                    self.face_dir = self.dir
        for skill in self.skills.values():
            skill.update()
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.coyote = max(0.0, self.coyote - dt)
        if self.knock_time > 0.0:                 # 맞으면 뒤로 밀려난다 (점점 느려짐)
            self.x += self.knock_dir * camera.meters(KNOCKBACK_MPS) * (self.knock_time / KNOCKBACK_TIME) * dt
            self.knock_time = max(0.0, self.knock_time - dt)
        prev_x = self.x
        self.states[self.state].do(self)
        self.x = level.trench_limit(prev_x, self.x, self.y, BODY_HALF_WIDTH)     # 얕은 홈의 벽
        self.x = level.clamp(self.x, BODY_HALF_WIDTH)      # 월드 끝 벽
        self.remember_safe_spot()
        self.update_pose(dt)
        self.update_flame_spring(dt)
        if self.state != 'DASH' and self.y < -camera.meters(level.FALL_DEPTH_M):
            self.fall_respawn()                            # 구멍 아래로 떨어졌다

    def update_flame_spring(self, dt):
        """물방울이 머리 위치를 용수철처럼 따라오게 한다: 점프로 솟구치거나 착지할 때 뒤처졌다가 튕기며 출렁인다."""
        tx, ty = self.flame_position()
        if self.flame_pos is None or math.hypot(tx - self.flame_pos[0], ty - self.flame_pos[1]) > camera.meters(2.5):
            self.flame_pos = [tx, ty]                      # 대시나 순간이동으로 멀어지면 바로 붙는다
            self.flame_vel = [0.0, 0.0]
            return
        for axis, target in ((0, tx), (1, ty)):
            accel = FLAME_SPRING_K * (target - self.flame_pos[axis]) - FLAME_SPRING_C * self.flame_vel[axis]
            self.flame_vel[axis] += accel * dt
            self.flame_pos[axis] += self.flame_vel[axis] * dt

    def update_pose(self, dt):
        """몸을 늘이고 누르는 자세(squash & stretch): 점프 전 웅크림, 오를 때 길게, 내려올 때 조금 길게, 착지할 때 눌림, 대시할 때 옆으로 길게."""
        self.takeoff_timer = max(0.0, self.takeoff_timer - dt)
        self.land_timer = max(0.0, self.land_timer - dt)
        tx, ty = 1.0, 1.0
        if self.state == 'DASH':
            tx, ty = 1.5, 0.80
        elif self.state == 'JUMP':
            if self.takeoff_timer > 0.0:
                k = self.takeoff_timer / TAKEOFF_TIME
                tx, ty = 1.0 + 0.14 * k, 1.0 - 0.20 * k          # 박차기 전 웅크림
            elif self.vy > 0.0:
                k = min(1.0, self.vy / camera.meters(JUMP_SPEED_MPS))
                tx, ty = 1.0 - 0.09 * k, 1.0 + 0.13 * k          # 솟구칠 땐 길게
            else:
                k = min(1.0, -self.vy / camera.meters(24.0))
                tx, ty = 1.0 - 0.05 * k, 1.0 + 0.08 * k          # 떨어질 땐 조금 길게
        elif self.land_timer > 0.0:
            k = self.land_timer / LAND_TIME
            tx, ty = 1.0 + 0.16 * k, 1.0 - 0.22 * k              # 착지: 눌렸다 펴진다
        blend = min(1.0, 28.0 * dt)
        self.pose_sx += (tx - self.pose_sx) * blend
        self.pose_sy += (ty - self.pose_sy) * blend
        for g in self.ghosts:
            g[3] += dt
        self.ghosts = [g for g in self.ghosts if g[3] < DASH_GHOST_LIFE]

    def get_bb(self):
        return (self.x - BODY_HALF_WIDTH, self.y,
                self.x + BODY_HALF_WIDTH, self.y + self.BODY_HEIGHT)

    def handle_collision(self, group, other):
        pass

    def draw_body(self, frame_index, image=None, x=None, y=None, face=None, sx=None, sy=None):
        """몸을 그린다. 발 위치는 그대로 두고 자세 배율(sx, sy)만큼 늘이거나 누른다."""
        sx = self.pose_sx if sx is None else sx
        sy = self.pose_sy if sy is None else sy
        x = self.x if x is None else x
        y = self.y if y is None else y
        face = self.face_dir if face is None else face
        size = FRAME_W * SPRITE_SCALE * camera.scale
        screen_x = camera.to_screen_x(x)
        screen_y = camera.to_screen_y(y + self.BODY_HEIGHT / 2 * sy - FOOT_PAD_DOTS * SPRITE_SCALE)
        # 원본 스프라이트는 오른쪽을 보고 있다. 왼쪽일 때만 뒤집는다.
        flip = 'h' if face < 0 else ''
        (image or self.image).clip_composite_draw(frame_index * FRAME_W, 0, FRAME_W, FRAME_H,
                                                  0, flip, screen_x, screen_y, size * sx, size * sy)

    def cast_frame_index(self):
        """지금 시전 진행도에 맞는 hitmotion 프레임 번호"""
        seq = self.cast_sequence
        return seq[min(int(self.attack_progress * len(seq)), len(seq) - 1)]

    def draw_cast_body(self):
        """마법을 쏘는 동안에는 hitmotion 시트의 몸통 프레임을 그린다."""
        index = self.cast_frame_index()
        size_w = CAST_FRAME_W * SPRITE_SCALE * camera.scale * self.pose_sx
        size_h = FRAME_H * SPRITE_SCALE * camera.scale * self.pose_sy
        flip = 'h' if self.face_dir < 0 else ''
        self.cast_image.clip_composite_draw(index * CAST_FRAME_W, 0, CAST_FRAME_W, FRAME_H,
                                            0, flip, camera.to_screen_x(self.x),
                                            camera.to_screen_y(self.y + self.BODY_HEIGHT / 2 * self.pose_sy - FOOT_PAD_DOTS * SPRITE_SCALE),
                                            size_w, size_h)

    def flame_wobble(self):
        """마법 평타를 쏘는 동안 물방울의 흔들림: (x 이동, 높이 이동, 크기 배율). 쏘지 않을 땐 (0, 0, 1)."""
        if not self.attacking or self.cast_sequence is not None:
            return 0.0, 0.0, 1.0
        p = self.attack_progress
        recoil = FLAME_RECOIL * math.sin(math.pi * p)                        # 쏜 반대쪽으로 밀렸다 돌아온다
        shake = FLAME_SHAKE * (1.0 - p) * math.sin(p * FLAME_SHAKE_CYCLES * 2 * math.pi)   # 파르르 떨리며 가라앉는다
        flare = 1.0 + FLAME_FLARE * math.sin(math.pi * p)                    # 쏘는 순간 커졌다 줄어든다
        return -self.cast_dir[0] * recoil, -self.cast_dir[1] * recoil + shake, flare

    def draw_flame(self):
        """머리 옆 푸른 불꽃(물방울)을 몸과 따로 그린다."""
        x, y = self.flame_pos if self.flame_pos is not None else self.flame_position()
        wobble_x, wobble_y, flare = self.flame_wobble()
        w = FLAME_W * SPRITE_SCALE * camera.scale * flare
        h = FLAME_H * SPRITE_SCALE * camera.scale * flare
        # 원본 그림은 몸과 같이 오른쪽을 볼 때의 모양이다. 왼쪽일 때만 뒤집는다.
        self.flame_image.composite_draw(0, 'h' if self.face_dir < 0 else '',
                                        camera.to_screen_x(x + wobble_x), camera.to_screen_y(y + wobble_y - FOOT_PAD_DOTS * SPRITE_SCALE), w, h)

    def draw_ghosts(self):
        """대시 잔상: 지나온 자리에 점점 옅어지는 모습을 남겨 움직임이 끊겨 보이지 않게 이어 준다."""
        for x, y, face, age in self.ghosts:
            alpha = 0.5 * (1.0 - age / DASH_GHOST_LIFE)
            self.image.opacify(alpha)
            self.draw_body(JUMP_FRAME, None, x, y, face, 1.45, 0.82)
        self.image.opacify(1.0)

    def draw(self):
        self.draw_ghosts()
        if self.dead:
            alpha = 0.4                                   # 쓰러지면 흐려진다
        elif self.hurt_timer > 0.0 and int(self.hurt_timer * BLINK_HZ * 2) % 2 == 0:
            return                                        # 맞은 직후 무적 동안은 깜빡인다
        else:
            alpha = 1.0
        alpha *= self.fade
        images = (self.image, self.idle_image, self.cast_image, self.flame_image)
        for image in images:
            image.opacify(alpha)
        if self.attacking and self.cast_sequence is not None and self.state != 'DASH':
            self.draw_cast_body()
        else:
            self.states[self.state].draw(self)
        self.draw_flame()
        for image in images:
            image.opacify(1.0)

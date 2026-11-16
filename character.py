import math

from pico2d import load_image
from transitions import Machine

FRAME_W = 32
FRAME_H = 32
RUN_FRAMES = 9
SPRITE_SCALE = 2          # 스프라이트 1픽셀을 배경 원본 픽셀 2개 크기로 그린다
RUN_SPEED = 320.0         # 초당 이동 (배경 원본 픽셀)
JUMP_SPEED = 700.0        # 점프 시작 속도 (초당)
GRAVITY = 2400.0          # 중력 (초당 제곱)
GROUND_Y = 68.0           # 바닥 높이 (배경 원본 픽셀). 풀밭 라인 바로 아래에 발이 오도록 맞춤
RUN_FPS = 12.0            # 달리기 애니메이션 속도
ATTACK_TIME = 0.05        # 베기 한 번에 걸리는 시간 (초)
ATTACK_COOLDOWN = 0.20    # 베기 재사용 대기 시간 (초)
ATTACK_REACH = 70.0       # 베기 사거리 (배경 원본 픽셀). 판정 상자는 이 거리의 절반만큼 앞에 놓인다
ATTACK_DAMAGE = 1
BODY_HEIGHT = FRAME_H * SPRITE_SCALE   # 주인공 몸 높이
SLASH_ARC_START = 1.2     # 휘두르기 시작 각도 (라디안, 위쪽)
SLASH_ARC_END = -0.9      # 휘두르기 끝 각도 (아래쪽)
SLASH_RADIUS = 46.0       # 몸 중심에서 칼날 효과까지 거리 (배경 원본 픽셀)
SLASH_TRAIL = 3           # 잔상 개수
SLASH_FRAMES = 4
SLASH_SIZE = 64
JUMP_FRAME = 2            # 점프 전용 스프라이트가 없어서 달리기 3번째 프레임 고정


class Character:
    states = ['IDLE', 'RUN', 'JUMP']

    def __init__(self):
        self.image = load_image('Resources/player/moveleftfixed_noshadow.png')
        self.slash_image = load_image('Resources/effect/slash.png')
        self.x = 0.0              # 월드 x
        self.y = 0.0              # 바닥에서의 높이
        self.vy = 0.0
        self.dir = 1              # 바라보는 방향 (처음엔 오른쪽)
        self.move = 0             # 현재 누르고 있는 이동 방향 (-1, 0, 1)
        self.left_down = False
        self.right_down = False
        self.anim_time = 0.0
        self.aim_angle = 0.0      # 공격 조준 각도 (라디안)
        self.attacking = False    # 공격은 상태가 아니라 따로 돌아간다 (점프 중에도 가능)
        self.attack_time = 0.0
        self.cooldown = 0.0
        self.attack_id = 0        # 공격 번호 (한 번 휘두를 때 같은 적을 한 번만 맞추기 위함)

        self.machine = Machine(model=self, states=Character.states,
                               initial='IDLE', auto_transitions=False)
        self.machine.add_transition('start_run', 'IDLE', 'RUN')
        self.machine.add_transition('stop_run', 'RUN', 'IDLE')
        self.machine.add_transition('jump', ['IDLE', 'RUN'], 'JUMP',
                                    after='on_jump')
        self.machine.add_transition('land', 'JUMP', 'RUN',
                                    conditions='is_moving')
        self.machine.add_transition('land', 'JUMP', 'IDLE')
        self.machine.on_enter_RUN('reset_anim')

    # ---- 조건 / 콜백 ----
    def is_moving(self):
        return self.move != 0

    def attack(self, aim_x=0.0, aim_y=0.0):
        """aim_x, aim_y: 몸 중심에서 마우스까지의 화면 벡터. 그쪽으로 휘두른다."""
        if self.cooldown > 0.0:
            return
        if aim_x != 0.0:
            self.dir = 1 if aim_x > 0 else -1       # 마우스가 있는 쪽을 바라본다
        # 좌우 반전을 뺀 조준 각도 (-90도 ~ 90도). 위로 겨누면 +, 아래로 겨누면 -
        self.aim_angle = math.atan2(aim_y, abs(aim_x))
        self.attacking = True
        self.attack_id += 1
        self.attack_time = 0.0
        self.cooldown = ATTACK_COOLDOWN

    def on_jump(self):
        self.vy = JUMP_SPEED

    def reset_anim(self):
        self.anim_time = 0.0

    # ---- 입력 ----
    def key_down(self, key):
        if key == 'left':
            self.left_down = True
        elif key == 'right':
            self.right_down = True
        elif key == 'jump' and self.state in ('IDLE', 'RUN'):
            self.jump()
        self._refresh_move()

    def key_up(self, key):
        if key == 'left':
            self.left_down = False
        elif key == 'right':
            self.right_down = False
        self._refresh_move()

    def _refresh_move(self):
        self.move = int(self.right_down) - int(self.left_down)
        if self.move != 0:
            if not self.attacking:
                self.dir = self.move  # 마지막으로 움직인 방향을 계속 바라봄
        if self.state == 'IDLE' and self.move != 0:
            self.start_run()
        elif self.state == 'RUN' and self.move == 0:
            self.stop_run()
        # 공격 중에는 방향을 바꾸지 않는다 (끝난 뒤 반영)

    # ---- 갱신 / 그리기 ----
    def update(self, dt):
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.attacking:
            self.attack_time += dt
            if self.attack_time >= ATTACK_TIME:
                self.attacking = False
                if self.move != 0:
                    self.dir = self.move
        self.x += self.move * RUN_SPEED * dt
        if self.state == 'JUMP':
            self.vy -= GRAVITY * dt
            self.y += self.vy * dt
            if self.y <= 0.0:
                self.y = 0.0
                self.vy = 0.0
                self.land()
        elif self.state == 'RUN':
            self.anim_time += dt

    def attack_range(self):
        """지금 베기 판정이 켜져 있으면 월드 판정 상자 (왼쪽, 아래, 오른쪽, 위), 아니면 None."""
        if not self.attacking or not 0.15 <= self.attack_progress() <= 0.6:
            return None
        # 마우스 방향으로 몸 중심에서 ATTACK_REACH/2 떨어진 곳에 한 변이 ATTACK_REACH인 상자
        half = ATTACK_REACH / 2
        cx = self.x + self.dir * math.cos(self.aim_angle) * half
        cy = self.y + BODY_HEIGHT / 2 + math.sin(self.aim_angle) * half
        return cx - half, cy - half, cx + half, cy + half

    def attack_progress(self):
        return min(self.attack_time / ATTACK_TIME, 1.0)

    def frame_index(self):
        if self.state == 'RUN':
            return int(self.anim_time * RUN_FPS) % RUN_FRAMES
        if self.state == 'JUMP':
            return JUMP_FRAME
        return 0                  # 대기: 달리기 첫 프레임

    def draw(self, screen_x, view_scale):
        size = FRAME_W * SPRITE_SCALE * view_scale
        screen_y = (GROUND_Y + self.y + FRAME_H * SPRITE_SCALE / 2) * view_scale
        # 원본 스프라이트는 오른쪽을 보고 있다. 왼쪽일 때만 뒤집는다.
        flip = 'h' if self.dir < 0 else ''
        self.image.clip_composite_draw(self.frame_index() * FRAME_W, 0,
                                       FRAME_W, FRAME_H, 0, flip,
                                       screen_x, screen_y, size, size)
        if self.attacking:
            self.draw_slash(screen_x, screen_y, size, view_scale)

    def center_screen_y(self, view_scale):
        """몸 중심의 화면 y 좌표 (마우스 조준 계산용)."""
        return (GROUND_Y + self.y + BODY_HEIGHT / 2) * view_scale

    def draw_slash(self, screen_x, screen_y, size, view_scale):
        # 마우스 방향을 중심으로 위에서 아래로 칼을 휘두르는 호를 그린다
        t = self.attack_progress()
        if t < 0.1 or t > 0.8:
            return
        sweep = (t - 0.1) / 0.7
        slash_size = size * 1.3
        for i in range(SLASH_TRAIL, -1, -1):             # 잔상 -> 본체 순서
            s = max(0.0, sweep - i * 0.12)
            angle = self.aim_angle + SLASH_ARC_START + (SLASH_ARC_END - SLASH_ARC_START) * s
            x = screen_x + self.dir * math.cos(angle) * SLASH_RADIUS * view_scale
            y = screen_y + math.sin(angle) * SLASH_RADIUS * view_scale
            self.slash_image.opacify(1.0 if i == 0 else 0.5 / (i + 1))
            self.slash_image.clip_composite_draw(
                SLASH_SIZE, 0, SLASH_SIZE, SLASH_SIZE,
                angle * self.dir, 'h' if self.dir < 0 else '',
                x, y, slash_size, slash_size)
        self.slash_image.opacify(1.0)

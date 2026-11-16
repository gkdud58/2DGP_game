from pico2d import load_image
from transitions import Machine

FRAME_W = 32
FRAME_H = 32
RUN_FRAMES = 9
SPRITE_SCALE = 2          # 스프라이트 1픽셀을 배경 원본 픽셀 2개 크기로 그린다
RUN_SPEED = 320.0         # 초당 이동 (배경 원본 픽셀)
JUMP_SPEED = 900.0        # 점프 시작 속도 (초당)
GRAVITY = 2400.0          # 중력 (초당 제곱)
GROUND_Y = 50.0           # 바닥 높이 (배경 원본 픽셀, 숲 바닥 안쪽)
RUN_FPS = 12.0            # 달리기 애니메이션 속도
ATTACK_TIME = 0.30        # 베기 한 번에 걸리는 시간 (초)
ATTACK_COOLDOWN = 0.45    # 베기 재사용 대기 시간 (초)
ATTACK_LUNGE = 28.0       # 베는 순간 앞으로 내딛는 거리 (배경 원본 픽셀)
ATTACK_TILT = 0.25        # 베는 순간 몸이 앞으로 기우는 각도 (라디안)
ATTACK_REACH = 110.0      # 베기 사거리 (배경 원본 픽셀)
ATTACK_DAMAGE = 1
SLASH_FRAMES = 4
SLASH_SIZE = 64
JUMP_FRAME = 2            # 점프 전용 스프라이트가 없어서 달리기 3번째 프레임 고정


class Character:
    states = ['IDLE', 'RUN', 'JUMP', 'ATTACK']

    def __init__(self):
        self.image = load_image('Resources/player/moveleftfixed.png')
        self.slash_image = load_image('Resources/effect/slash.png')
        self.x = 0.0              # 월드 x
        self.y = 0.0              # 바닥에서의 높이
        self.vy = 0.0
        self.dir = 1              # 바라보는 방향 (처음엔 오른쪽)
        self.move = 0             # 현재 누르고 있는 이동 방향 (-1, 0, 1)
        self.left_down = False
        self.right_down = False
        self.anim_time = 0.0
        self.attack_time = 0.0
        self.cooldown = 0.0
        self.attack_id = 0        # 공격 번호 (한 번 휘두를 때 같은 적을 한 번만 맞추기 위함)

        self.machine = Machine(model=self, states=Character.states,
                               initial='IDLE', auto_transitions=False)
        self.machine.add_transition('start_run', 'IDLE', 'RUN')
        self.machine.add_transition('stop_run', 'RUN', 'IDLE')
        self.machine.add_transition('jump', ['IDLE', 'RUN'], 'JUMP',
                                    after='on_jump')
        self.machine.add_transition('attack', ['IDLE', 'RUN'], 'ATTACK',
                                    conditions='can_attack', after='on_attack')
        self.machine.add_transition('attack_end', 'ATTACK', 'RUN',
                                    conditions='is_moving')
        self.machine.add_transition('attack_end', 'ATTACK', 'IDLE')
        self.machine.add_transition('land', 'JUMP', 'RUN',
                                    conditions='is_moving')
        self.machine.add_transition('land', 'JUMP', 'IDLE')
        self.machine.on_enter_RUN('reset_anim')

    # ---- 조건 / 콜백 ----
    def is_moving(self):
        return self.move != 0

    def can_attack(self):
        return self.cooldown <= 0.0

    def on_attack(self):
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
        elif key == 'attack' and self.state in ('IDLE', 'RUN'):
            self.attack()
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
            if self.state != 'ATTACK':
                self.dir = self.move  # 마지막으로 움직인 방향을 계속 바라봄
        if self.state == 'IDLE' and self.move != 0:
            self.start_run()
        elif self.state == 'RUN' and self.move == 0:
            self.stop_run()
        # 공격 중에는 방향을 바꾸지 않는다 (끝난 뒤 반영)

    # ---- 갱신 / 그리기 ----
    def update(self, dt):
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.state == 'ATTACK':
            # 공격 중에는 제자리에서 베기만 한다
            self.attack_time += dt
            if self.attack_time >= ATTACK_TIME:
                if self.move != 0:
                    self.dir = self.move
                self.attack_end()
            return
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
        """지금 베기 판정이 켜져 있으면 월드 x 범위 (왼쪽, 오른쪽), 아니면 None."""
        if self.state != 'ATTACK' or not 0.15 <= self.attack_progress() <= 0.6:
            return None
        a, b = self.x, self.x + self.dir * ATTACK_REACH
        return min(a, b), max(a, b)

    def attack_progress(self):
        return min(self.attack_time / ATTACK_TIME, 1.0)

    def frame_index(self):
        if self.state == 'RUN':
            return int(self.anim_time * RUN_FPS) % RUN_FRAMES
        if self.state == 'JUMP':
            return JUMP_FRAME
        if self.state == 'ATTACK':
            return 2              # 달리기 중 한쪽 발이 앞으로 나간 프레임
        return 0                  # 대기: 달리기 첫 프레임

    def draw(self, screen_x, view_scale):
        size = FRAME_W * SPRITE_SCALE * view_scale
        screen_y = (GROUND_Y + self.y + FRAME_H * SPRITE_SCALE / 2) * view_scale
        # 원본 스프라이트는 오른쪽을 보고 있다. 왼쪽일 때만 뒤집는다.
        flip = 'h' if self.dir < 0 else ''
        angle = 0.0
        if self.state == 'ATTACK':
            t = self.attack_progress()
            # 앞 40%는 크게 내딛고(휘두름), 이후 천천히 원위치
            swing = t / 0.4 if t < 0.4 else 1.0 - (t - 0.4) / 0.6
            screen_x += self.dir * ATTACK_LUNGE * swing * view_scale
            angle = -self.dir * ATTACK_TILT * swing
        self.image.clip_composite_draw(self.frame_index() * FRAME_W, 0,
                                       FRAME_W, FRAME_H, angle, flip,
                                       screen_x, screen_y, size, size)
        if self.state == 'ATTACK':
            self.draw_slash(screen_x, screen_y, size, flip)

    def draw_slash(self, screen_x, screen_y, size, flip):
        t = self.attack_progress()
        if t < 0.15:
            return                # 휘두르기 시작 직후에 효과가 나타난다
        index = min(int((t - 0.15) / 0.85 * SLASH_FRAMES), SLASH_FRAMES - 1)
        slash_size = size * 1.6
        x = screen_x + self.dir * size * 0.75
        self.slash_image.clip_composite_draw(index * SLASH_SIZE, 0,
                                             SLASH_SIZE, SLASH_SIZE, 0, flip,
                                             x, screen_y, slash_size, slash_size)

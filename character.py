from pico2d import load_image
from transitions import Machine

FRAME_W = 32
FRAME_H = 32
RUN_FRAMES = 9
SPRITE_SCALE = 3          # 스프라이트 1픽셀을 배경 원본 픽셀 3개 크기로 그린다
RUN_SPEED = 320.0         # 초당 이동 (배경 원본 픽셀)
JUMP_SPEED = 900.0        # 점프 시작 속도 (초당)
GRAVITY = 2400.0          # 중력 (초당 제곱)
GROUND_Y = 30.0           # 바닥 높이 (배경 원본 픽셀, 숲 바닥 안쪽)
RUN_FPS = 12.0            # 달리기 애니메이션 속도
JUMP_FRAME = 2            # 점프 전용 스프라이트가 없어서 달리기 3번째 프레임 고정


class Character:
    states = ['IDLE', 'RUN', 'JUMP']

    def __init__(self):
        self.image = load_image('Resources/player/moveleftfixed.png')
        self.x = 0.0              # 월드 x
        self.y = 0.0              # 바닥에서의 높이
        self.vy = 0.0
        self.dir = 1              # 바라보는 방향 (처음엔 오른쪽)
        self.move = 0             # 현재 누르고 있는 이동 방향 (-1, 0, 1)
        self.left_down = False
        self.right_down = False
        self.anim_time = 0.0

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
        elif key == 'jump' and self.state != 'JUMP':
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
            self.dir = self.move      # 마지막으로 움직인 방향을 계속 바라봄
        if self.state == 'IDLE' and self.move != 0:
            self.start_run()
        elif self.state == 'RUN' and self.move == 0:
            self.stop_run()

    # ---- 갱신 / 그리기 ----
    def update(self, dt):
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

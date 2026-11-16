from pico2d import load_image

from character import GROUND_Y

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
MAX_HP = 3


class Dummy:
    """공격하지 않는 허수아비. 병사 스프라이트를 쓴다."""

    def __init__(self, x, facing=-1):
        self.idle_image = load_image('Resources/Soldier_normal/Soldier_Idle.png')
        self.hurt_image = load_image('Resources/Soldier_normal/Soldier_Hurt.png')
        self.death_image = load_image('Resources/Soldier_normal/Soldier_Death.png')
        self.x = x
        self.facing = facing      # 원본은 오른쪽을 본다. -1이면 뒤집어서 왼쪽을 본다.
        self.hp = MAX_HP
        self.state = 'IDLE'
        self.timer = 0.0
        self.hit_id = -1          # 마지막으로 맞은 공격 번호 (한 번 휘두를 때 한 번만 맞기)

    def is_alive(self):
        return self.state != 'DEAD'

    def hit_box(self):
        """피격 판정 상자 (왼쪽, 아래, 오른쪽, 위). 높이도 함께 따진다."""
        return self.x - HALF_WIDTH, 0.0, self.x + HALF_WIDTH, HEIGHT

    def take_hit(self, damage, attack_id):
        if self.state == 'DEAD' or attack_id == self.hit_id:
            return False
        self.hit_id = attack_id
        self.hp -= damage
        self.timer = 0.0
        self.state = 'DEAD' if self.hp <= 0 else 'HURT'
        return True

    def update(self, dt, player_x):
        self.timer += dt
        if self.state == 'IDLE':
            self.facing = 1 if player_x > self.x else -1   # 주인공 쪽을 본다
        elif self.state == 'HURT' and self.timer >= HURT_TIME:
            self.state = 'IDLE'
            self.timer = 0.0
        elif self.state == 'DEAD' and self.timer >= DEATH_TIME + RESPAWN_TIME:
            self.hp = MAX_HP
            self.state = 'IDLE'
            self.timer = 0.0

    def draw(self, screen_x, view_scale):
        if self.state == 'HURT':
            image = self.hurt_image
            frame = min(int(self.timer / HURT_TIME * HURT_FRAMES), HURT_FRAMES - 1)
        elif self.state == 'DEAD':
            image = self.death_image
            frame = min(int(self.timer / DEATH_TIME * DEATH_FRAMES), DEATH_FRAMES - 1)
        else:
            image = self.idle_image
            frame = int(self.timer * IDLE_FPS) % IDLE_FRAMES
        size = FRAME * SPRITE_SCALE * view_scale
        # 발이 바닥(GROUND_Y)에 오도록 프레임의 아래쪽 빈 공간만큼 내린다
        screen_y = (GROUND_Y + (FRAME / 2 - FOOT_OFFSET) * SPRITE_SCALE) * view_scale
        flip = 'h' if self.facing < 0 else ''
        image.clip_composite_draw(frame * FRAME, 0, FRAME, FRAME, 0, flip,
                                  screen_x, screen_y, size, size)

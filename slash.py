import math

from pico2d import load_image

import camera
import game_framework
import game_world

ATTACK_TIME = 0.05        # 베기 한 번에 걸리는 시간 (초)
ATTACK_REACH = 44.0       # 베기 사거리 (배경 원본 픽셀). 칼끝까지의 거리(손 8 + 칼 약 34)에 맞췄다.
                          # 판정 상자는 이 거리의 절반만큼 앞에 놓인다
ATTACK_DAMAGE = 1
ATTACK_SLOWMO = 0.12      # 적을 맞췄을 때 느려지는 시간 (실제 초)
SLASH_ARC_START = 1.2     # 휘두르기 시작 각도 (라디안, 위쪽)
SLASH_ARC_END = -0.9      # 휘두르기 끝 각도 (아래쪽)
SLASH_RADIUS = 26.0       # 몸 중심에서 칼날 효과까지 거리 (배경 원본 픽셀). 칼끝이 지나는 길에 붙도록 맞춤
SLASH_TRAIL = 3           # 잔상 개수
SLASH_SIZE = 64


class Slash:
    """평타(좌클릭). 마우스 방향으로 위에서 아래로 휘두르는 호와 판정 상자."""
    image = None
    damage = ATTACK_DAMAGE
    slowmo = ATTACK_SLOWMO

    def __init__(self, owner, aim_angle):
        if Slash.image is None:
            Slash.image = load_image('Resources/effect/slash.png')
        self.owner = owner
        self.dir = owner.face_dir
        self.aim_angle = aim_angle        # 좌우 반전을 뺀 조준 각도 (위로 겨누면 +)
        self.age = 0.0
        game_world.add_collision_pair('slash:enemy', self, None)

    def arc_angle(self, sweep):
        """휘두르는 진행도(0~1)에 따른 칼의 각도. 위에서 아래로 내려온다."""
        return self.aim_angle + SLASH_ARC_START + (SLASH_ARC_END - SLASH_ARC_START) * sweep

    def update(self):
        self.age += game_framework.frame_time
        progress = min(self.age / ATTACK_TIME, 1.0)
        self.owner.attack_progress = progress      # 주인공의 몸통 프레임이 이 값을 따른다
        # 주인공이 든 칼이 호를 따라 움직이게 한다 (그림은 Character.draw_needle 이 그린다)
        self.owner.needle_angle = self.arc_angle(min(max((progress - 0.1) / 0.7, 0.0), 1.0))
        if self.age >= ATTACK_TIME:
            self.owner.attacking = False
            if self.owner.dir != 0:
                self.owner.face_dir = self.owner.dir
            game_world.remove_object(self)

    def get_bb(self):
        # 마우스 방향으로 몸 중심에서 ATTACK_REACH/2 떨어진 곳에 한 변이 ATTACK_REACH인 상자
        half = ATTACK_REACH / 2
        cx = self.owner.x + self.dir * math.cos(self.aim_angle) * half
        cy = self.owner.y + self.owner.BODY_HEIGHT / 2 + math.sin(self.aim_angle) * half
        return cx - half, cy - half, cx + half, cy + half

    def handle_collision(self, group, other):
        pass

    def draw(self):
        progress = min(self.age / ATTACK_TIME, 1.0)
        if progress < 0.1 or progress > 0.8:
            return
        sweep = (progress - 0.1) / 0.7
        screen_x = camera.to_screen_x(self.owner.x)
        screen_y = camera.to_screen_y(self.owner.y + self.owner.BODY_HEIGHT / 2)
        slash_size = self.owner.BODY_HEIGHT * camera.scale * 0.85
        flip = 'h' if self.dir < 0 else ''
        for i in range(SLASH_TRAIL, -1, -1):                      # 잔상 -> 본체 순서
            s = max(0.0, sweep - i * 0.12)
            angle = self.arc_angle(s)
            x = screen_x + self.dir * math.cos(angle) * SLASH_RADIUS * camera.scale
            y = screen_y + math.sin(angle) * SLASH_RADIUS * camera.scale
            Slash.image.opacify(1.0 if i == 0 else 0.5 / (i + 1))
            Slash.image.clip_composite_draw(SLASH_SIZE, 0, SLASH_SIZE, SLASH_SIZE,
                                            angle * self.dir, flip,
                                            x, y, slash_size, slash_size)
        Slash.image.opacify(1.0)

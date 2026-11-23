from pico2d import load_image

import camera
import game_framework
import game_world
from skill import Skill

CLONE_DURATION = 6.0      # 분신이 유지되는 시간 (초)
CLONE_ALPHA = 0.55        # 분신의 투명도
CLONE_BLINK_TIME = 1.5    # 사라지기 전에 깜빡이기 시작하는 남은 시간 (초)
CLONE_HALF_WIDTH = 20.0   # 분신 판정 반너비 (배경 원본 픽셀)
FLAME_OFFSET = (7.36, 6.39)   # 분신 불꽃 위치: 몸 중심에서 (앞쪽, 위쪽) 도트 (걷기 첫 프레임과 같다)


class Clone:
    """Q로 설치하는 분신. 적의 시선을 끄는 미끼이고, 혼 가르기(E)의 목적지이며, 맞으면 사라진다."""
    current = None            # 지금 설치되어 있는 분신 (없으면 None). 적이 목표를 고를 때 쓴다.
    image = None

    def __init__(self, owner):
        if Clone.image is None:
            Clone.image = load_image('Resources/effect/clone_sheet.png')
        self.owner = owner
        self.x = owner.x
        self.y = owner.y
        self.face_dir = owner.face_dir
        self.age = 0.0
        game_world.add_collision_pair('enemy_attack:clone', None, self)

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= CLONE_DURATION:
            self.vanish()

    def flame_position(self):
        """분신 머리 옆 불꽃의 월드 위치 (x, 바닥에서의 높이). 분신은 걷기 시트의 첫 프레임으로 서 있다."""
        forward, up = FLAME_OFFSET
        return (self.x + self.face_dir * forward * 2.0,
                self.y + self.owner.BODY_HEIGHT / 2 + up * 2.0)

    def get_bb(self):
        return (self.x - CLONE_HALF_WIDTH, self.y,
                self.x + CLONE_HALF_WIDTH, self.y + self.owner.BODY_HEIGHT)

    def handle_collision(self, group, other):
        if group == 'enemy_attack:clone':
            other.hit_target()        # 적의 공격은 분신에 막힌다
            self.vanish()

    def vanish(self):
        game_world.remove_object(self)
        if Clone.current is self:
            Clone.current = None

    def draw(self):
        remain = CLONE_DURATION - self.age
        alpha = CLONE_ALPHA
        if remain < CLONE_BLINK_TIME:                     # 곧 사라진다: 깜빡임
            alpha *= 0.4 + 0.6 * abs(((self.age * 8) % 2) - 1)
        size = 64 * camera.scale
        flip = 'h' if self.face_dir < 0 else ''
        Clone.image.opacify(alpha)
        Clone.image.clip_composite_draw(0, 0, 32, 32, 0, flip,
                                        camera.to_screen_x(self.x),
                                        camera.to_screen_y(self.y + 32), size, size)
        Clone.image.opacify(1.0)


class CloneSkill(Skill):
    """Q 분신 설치: 현재 위치에 분신을 둔다. 새로 두면 이전 분신은 사라진다."""
    name = '분신'
    key = 'Q'
    cooldown = 0.5

    def activate(self, owner):
        if Clone.current:
            Clone.current.vanish()
        clone = Clone(owner)
        Clone.current = clone
        game_world.add_object(clone, 1)

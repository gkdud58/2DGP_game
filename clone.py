from pico2d import load_image

import camera
import game_framework
import game_world
import sound
from dash_trail import SoulSlashTrail
from skill import Skill

CLONE_DURATION = 3.5      # 분신이 유지되는 시간 (초). 이 시간이 지나면 사라진다 (처음엔 6초였다)
CLONE_ALPHA = 0.55        # 분신의 투명도
CLONE_BLINK_TIME = 1.5    # 사라지기 전에 깜빡이기 시작하는 남은 시간 (초)
CLONE_HALF_WIDTH = 16.0   # 분신 판정 반너비 (배경 원본 픽셀)
FLAME_OFFSET = (8.0, 7.0)   # 분신 불꽃 위치: 몸 중심에서 (앞쪽, 위쪽) 도트 (걷기 첫 프레임과 같다)


class Clone:
    """E로 설치하는 분신. 적의 시선을 끄는 미끼이고, 한 번 더 E를 누르면 돌아갈 목적지이며, 맞으면 사라진다."""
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

    @property
    def BODY_HEIGHT(self):
        """분신의 키 (주인공과 같다). 적의 투사체가 몸 가운데를 겨눌 때 쓴다."""
        return self.owner.BODY_HEIGHT

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= CLONE_DURATION:
            self.vanish()

    def flame_position(self):
        """분신 머리 옆 불꽃의 월드 위치 (x, 바닥에서의 높이). 분신은 걷기 시트의 첫 프레임으로 서 있다."""
        forward, up = FLAME_OFFSET
        k = self.owner.BODY_HEIGHT / 32.0               # 도트 하나가 월드 픽셀 몇 개인가
        return (self.x + self.face_dir * forward * k,
                self.y + self.owner.BODY_HEIGHT / 2 + up * k)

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
        size = self.owner.BODY_HEIGHT * camera.scale
        flip = 'h' if self.face_dir < 0 else ''
        Clone.image.opacify(alpha)
        Clone.image.clip_composite_draw(0, 0, 32, 32, 0, flip,
                                        camera.to_screen_x(self.x),
                                        camera.to_screen_y(self.y + self.owner.BODY_HEIGHT / 2 - 1.5 * self.owner.BODY_HEIGHT / 32.0),
                                        size, size)
        Clone.image.opacify(1.0)


class CloneSkill(Skill):
    """Q 분신: 분신이 없으면 현재 위치에 설치하고, 분신이 있을 때 한 번 더 누르면 분신 위치로 돌아간다.

    돌아갈 때는 대시처럼 날아간다(이동 중 무적, 경로의 적에게 피해 2). 도착하면 분신은 사라진다.
    """
    name = '분신'
    key = 'Q'
    cooldown = 0.0            # 원래 0.5초였던 재사용 대기를 없앴다 (분신이 사라지면 바로 다시 놓을 수 있다)

    def can_use(self, owner):
        return super().can_use(owner) and owner.state != 'DASH'

    def activate(self, owner):
        clone = Clone.current
        if clone is not None:                 # 분신이 있다: 분신에게 돌아간다
            sound.play('dash')
            owner.start_dash(clone.x, clone.y)
            game_world.add_object(SoulSlashTrail(owner, clone), 2)
            return
        clone = Clone(owner)                  # 분신이 없다: 현재 위치에 설치한다
        sound.play('clone_place')
        Clone.current = clone
        game_world.add_object(clone, 1)

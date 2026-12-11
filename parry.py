from pico2d import load_image

import camera
import game_framework
import game_world
import sound
from clone import Clone
from skill import Skill

PARRY_TIME = 0.25         # 패링이 유지되는 시간 (초)
PARRY_COOLDOWN = 0.6      # 재사용 대기 시간 (초)
PARRY_HALF_WIDTH_M = 1.8   # 패링 판정 반너비 (m, 몸보다 넓다)
PARRY_SLOWMO = 0.10       # 패링 성공 때 느려지는 시간 (실제 초)
PARRY_SLOWMO_SCALE = 0.2

WAVE_TIME = 0.35          # 반격 파동이 퍼지는 시간 (초)
WAVE_DAMAGE = 20
WAVE_START_M = 1.3        # 파동 반크기: 시작 (m)
WAVE_END_M = 3.6          # 파동 반크기: 끝 (m)
WAVE_FRAMES = 4


class CounterWave:
    """패링에 성공했을 때 터지는 반격 파동. 주인공 위치와 (분신이 있으면) 분신 위치에서 퍼진다."""
    image = None
    damage = WAVE_DAMAGE
    slowmo = 0.0

    def __init__(self, x, y):
        if CounterWave.image is None:
            CounterWave.image = load_image('Resources/effect/wave.png')
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.age = 0.0
        game_world.add_collision_pair('wave:enemy', self, None)

    def half(self):
        return camera.meters(WAVE_START_M + (WAVE_END_M - WAVE_START_M) * min(self.age / WAVE_TIME, 1.0))

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= WAVE_TIME:
            game_world.remove_object(self)

    def get_bb(self):
        h = self.half()
        return self.x - h, self.y - h, self.x + h, self.y + h

    def handle_collision(self, group, other):
        pass

    def draw(self):
        frame = min(int(self.age / WAVE_TIME * WAVE_FRAMES), WAVE_FRAMES - 1)
        size = self.half() * 2 * 1.9 * camera.scale
        CounterWave.image.clip_draw(frame * 128, 0, 128, 128,
                                    camera.to_screen_x(self.x), camera.to_screen_y(self.y),
                                    size, size)


class Parry:
    """우클릭 패링. 짧은 시간 동안 주인공 둘레에 방패가 생겨 적의 공격을 막는다."""
    images = None

    def __init__(self, owner):
        if Parry.images is None:
            Parry.images = [load_image(f'Resources/shield_bubble/{i:02d}.png') for i in range(1, 13)]
        self.owner = owner
        self.age = 0.0
        self.success = False
        owner.parrying = True
        game_world.add_collision_pair('parry:enemy_attack', self, None)

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= PARRY_TIME:
            self.owner.parrying = False
            game_world.remove_object(self)

    def get_bb(self):
        o = self.owner
        half = camera.meters(PARRY_HALF_WIDTH_M)
        return (o.x - half, o.y - 5.0, o.x + half, o.y + o.BODY_HEIGHT + 10.0)

    def handle_collision(self, group, other):
        if group != 'parry:enemy_attack':
            return
        other.on_parried()                # 공격이 막힌다
        sound.play('parry')
        self.success = True
        self.owner.add_soul(1)            # 혼 +1
        center = self.owner.BODY_HEIGHT / 2
        game_world.add_object(CounterWave(self.owner.x, self.owner.y + center), 2)
        if Clone.current:                 # 분신이 있으면 분신 위치에서도 파동이 터진다
            clone = Clone.current
            game_world.add_object(CounterWave(clone.x, clone.y + center), 2)
        game_framework.slow_motion(PARRY_SLOWMO, PARRY_SLOWMO_SCALE)

    def draw(self):
        frame = min(int(self.age / PARRY_TIME * len(Parry.images)), len(Parry.images) - 1)
        size = 170 * camera.scale
        o = self.owner
        Parry.images[frame].opacify(1.0)
        Parry.images[frame].draw(camera.to_screen_x(o.x),
                                 camera.to_screen_y(o.y + o.BODY_HEIGHT / 2), size, size)
        Parry.images[frame].opacify(1.0)


class ParrySkill(Skill):
    """우클릭 패링: 0.25초 안에 들어온 공격을 쳐내면 혼 +1, 분신이 있으면 그 위치에서도 반격 파동."""
    name = '패링'
    key = 'RMB'
    cooldown = PARRY_COOLDOWN

    def can_use(self, owner):
        return super().can_use(owner) and not owner.parrying

    def activate(self, owner):
        game_world.add_object(Parry(owner), 2)

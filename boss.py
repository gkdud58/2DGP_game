"""보스방: 네크로맨서(체력 18)와 사슬, 사슬 병사 소환, 번개, 문, 승리 처리.

흐름
1. 주인공이 보스방 입구를 2m 넘으면 문이 닫히고(왼쪽 벽), 카메라가 방 가운데에 고정된다. 보스는 등장하는 동안 무적.
2. 사슬 3개가 보스를 보호한다(무적). 보스가 포탈에서 사슬 병사를 소환하고, 병사를 처치할 때마다 사슬이 1개씩 끊어진다.
3. 사슬이 모두 끊어지면 보스가 4초 기절한다. 이때만 피해를 입는다. 기절이 끝나면 사슬이 다시 생긴다.
4. 체력 9 이하의 2페이즈: 사슬이 재생성되고, 불덩이가 2연발이 되며, 소환이 빨라지고, 번개가 떨어진다.
5. 보스를 쓰러뜨리면 문이 열리고 엔딩 문구가 나온다.
"""
import math
import random
from collections import deque

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_SetTextureColorMod, SDL_BLENDMODE_ADD

import bgm
import camera
import cutscene
import damage_text
import game_framework
import game_world
import hint_mode
import level
import sound
from clone import Clone
from enemy import HIT_GROUPS, register_enemy
from enemy_attack import ORB_HALF
from magic_bolt import MagicHit
from bat import Bat
from soul_orb import SoulOrb

M = camera.meters

# ---- 방 ----
ROOM_MIN_M, ROOM_MAX_M = 472.0, 502.0
CENTER_M = 487.0
TRIGGER_M = 474.0         # 입구를 이만큼 넘으면 문이 닫히고 시작
BOSS_INTRO_PAGES = [         # 등장 연출이 끝난 직후 한 번 보여 주는 안내 (E 로 넘기고 닫는다)
    {'art': 'boss_bats', 'lines': [('네크로맨서가 말 안 듣는 박쥐 때문에', 'gold'), ('요즘 고생한다고 합니다', 'gold')]},
    {'art': 'boss_goal', 'lines': [('보스의 실드를 부수고', 'gold'), ('보스를 처치하세요!', 'gold')]},
]
# ---- 발악 (체력이 0 이 된 뒤): 20초 동안 박쥐 없이 여러 패턴으로 몰아붙이다가 스스로 쓰러진다 ----
DESPERATE_TIME = 20.0     # 발악이 이어지는 시간 (초)
DESPERATE_START = 1.2     # 포효가 끝나고 첫 패턴이 나오기까지
DESPERATE_GAP = 0.9       # 패턴과 패턴 사이에 숨 쉴 틈
DESPERATE_LEAD = 0.75           # 발악 불덩이: 빨간 예고 선이 뜬 뒤 쏘기까지 (초)
DESPERATE_THUNDER_WARN = 1.3    # 발악 번개: 바닥에 표시가 뜬 뒤 떨어지기까지 (보통 번개는 0.9초) - 더 여유 있게 피할 수 있다
DESPERATE_LAST_START = 1.8    # 끝나기 이만큼 전부터는 새 패턴을 시작하지 않는다
DOOR_FADE = 0.6           # 문이 닫히는 시간 (초)

# ---- 보스 ----
MAX_HP = 450              # 처음 기획은 18 이었으나 늘렸다 (18 -> 30 -> 45 -> 450: 피해량도 10배로 올려 숫자만 커졌다)
PHASE2_HP = MAX_HP // 3   # 체력이 1/3 이 되면 곧바로 2페이즈 (기절 중이어도)
SHEET = 'Resources/boss/Necromancer_creativekind-Sheet.png'
FRAME_W, FRAME_H = 160, 128
ROWS = {'IDLE': (0, 8), 'MOVE': (1, 8), 'CAST': (2, 13), 'CAST2': (3, 13), 'SUMMON': (4, 17), 'HURT': (5, 5), 'DEAD': (6, 9)}
SHEET_ROWS = 7
SCALE = 2.4               # 그림 확대 (도트 1개 = 월드 픽셀 2.4개). 처음엔 2.2, 한때 1.9
FOOT_OFFSET = 13          # 프레임 아래쪽 빈 공간 (도트)
HALF_WIDTH = 50.0
HEIGHT = 142.0
BODY_CENTER = 76.0        # 보호막이 붙는 몸 중심 높이 (보스 발 기준)
HOVER_M = 3.0             # 공중에 떠 있는 높이 (m, 보스 발 기준). 여기서 위아래로 천천히 출렁인다
HOVER_BOB_M = 0.45
RISE_MPS = 3.5            # 다시 떠오르는 속도 (m/s)
FALL_MPS2 = 32.0          # 기절하면 땅으로 떨어지는 가속 (m/s^2)

INTRO_GLARE = 1.5         # 등장 연출 1단계: 문이 닫히고 보스가 몸을 떨며 노려보는 시간 (대기 동작)
INTRO_CAST = 2.8          # 2단계: 지팡이를 높이 들고 포효하는 시간 (시전 CAST 줄 13칸을 재생)
INTRO_HOLD = 1.5          # 3단계: 폭발 뒤 분노가 가라앉으며 버티는 시간
INTRO_TIME = INTRO_GLARE + INTRO_CAST + INTRO_HOLD      # 등장 연출 전체 (5.8초)
INTRO_BURST_AT = INTRO_GLARE + INTRO_CAST * 8 / 13      # 붉은 폭발이 터지는 순간 (시전 줄 13칸 중 9번째 프레임)
STUN_TIME = 4.0
DYING_TIME = 3.0          # 쓰러진 뒤 사라질 때까지 전체 시간 = 승리 연출의 첫 장면
DYING_STUN = 0.8          # 그중 처음: 그 자리에서 맞고 넉백(기절) 상태로 휘청거리는 시간. 그 뒤 DEAD 줄(점점 흩어짐)을 재생한다
WIN_DELAY = 1.2           # 쓰러진 뒤 엔딩 문구가 나올 때까지
MOVE_SPEED_MPS = 3.0
MOVE_MIN_M, MOVE_MAX_M = 485.0, 499.0
KEEP_AWAY_M = 7.0         # 주인공이 이만큼 가까워지면 멀어지려 한다

CAST_TIME = {'CAST': 0.95, 'CAST2': 0.95}
FIRE_AT = 0.55            # 시전 시작 후 불덩이가 나가는 순간 (초)
FIRE_ROW = {1: 'CAST', 2: 'CAST2'}
FIRE_COOLDOWN = {1: 1.8, 2: 1.2}
SECOND_SHOT_DELAY = 0.4   # 2페이즈 두 번째 불덩이
SUMMON_TIME = 1.5
SUMMON_AT = 0.7           # 포탈이 열리는 순간
SUMMON_COOLDOWN = {1: 5.5, 2: 3.2}
BATS_PER_WAVE = 4         # 한 번 소환할 때 나오는 박쥐 수
KEYS_PER_WAVE = 1         # 소환 한 번(한 턴)에 보호막을 풀 수 있는 보라색 박쥐가 몇 마리 섞이는가. 세 턴 = 12마리 중 3마리
THUNDER_COOLDOWN = 4.5    # 2페이즈에서만
CHAINS = 3
FIREBALL_LOW, FIREBALL_HIGH = 0.0, 45.0      # 불덩이가 나가는 높이: 보스 몸 가운데에서의 차이 (월드 픽셀)

# ---- 포탈 / 번개 ----
PORTAL_OFFSET_M = 10.0    # 방 가운데에서 좌우로
PORTAL_TIME = 1.1
THUNDER_WARN = 0.9
THUNDER_TIME = 0.5
THUNDER_HIT = (0.1, 0.32)  # 번개가 해를 입히는 시간대 (시작 후 초)
THUNDER_HALF = 40.0
THUNDER_DAMAGE = 1
THUNDER_RINGS = 3          # 주인공 양옆으로 퍼져 나가는 번개의 겹 수
THUNDER_SPACING_M = 3.0    # 번개 사이 간격 (m)
THUNDER_RING_DELAY = 0.22  # 한 겹 바깥으로 갈 때마다 늦어지는 시간 (초)
THUNDER_CAST_AT = 0.45    # 번개를 부르는 시전 시작 후 시간


FIREBALL_SPEED_M = 10.0   # 불덩이 속도 (m/s)
FIREBALL_TURN = {1: 1.6, 2: 2.4}     # 방향을 트는 빠르기 (rad/s). 클수록 잘 쫓아온다
FIREBALL_LIFE = 5.0       # 이 시간이 지나면 사라진다 (초)


SHIELD_SIZE = 205.0       # 붉은 보호막 지름 (월드 픽셀)
ARC_SPIN = 0.9            # 보호막 조각이 도는 속도 (rad/s)
ARC_BREAK_TIME = 0.5      # 조각이 깨져 흩어지는 시간 (초)


class Fireball:
    """보스의 불덩이. 목표(분신이 있으면 분신, 없으면 주인공)를 향해 위아래 좌우 모두 방향을 틀며 쫓아간다.

    한꺼번에 꺾지는 못하고 천천히 돌기 때문에 움직이거나 점프로 피할 수 있다.
    패링할 수 있고, 분신에 맞으면 분신이 대신 맞는다. 땅에 닿으면 사라진다.
    """
    images = None
    damage = 1
    speed_k = 1.0                                       # 속도 배율 (발악 패턴에서 달라진다)

    def __init__(self, x, y, target, turn_rate):
        if Fireball.images is None:
            Fireball.images = [load_image(f'Resources/fireball/{i:02d}.png') for i in range(1, 7)]      # 붉은 마법
        self.x, self.y = x, y
        self.turn_rate = turn_rate
        self.age = 0.0
        self.angle = self.angle_to(target)                # 처음엔 목표 쪽을 똑바로 향한다
        self.dir = 1 if math.cos(self.angle) >= 0 else -1
        game_world.add_collision_pair('parry:enemy_attack', None, self)
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def aim_point(self, target):
        """목표의 몸 가운데 (x, 높이)"""
        return target.x, target.y + target.BODY_HEIGHT / 2

    def angle_to(self, target):
        tx, ty = self.aim_point(target)
        return math.atan2(ty - self.y, tx - self.x)

    def current_target(self):
        clone = Clone.current
        return clone if clone is not None else self.player_ref

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        target = self.current_target()
        if target is not None:
            want = self.angle_to(target)
            diff = (want - self.angle + math.pi) % math.tau - math.pi        # -pi ~ pi
            step = self.turn_rate * dt
            self.angle += max(-step, min(step, diff))                          # 조금씩만 돈다
        speed = camera.meters(FIREBALL_SPEED_M * self.speed_k) * dt
        self.x += math.cos(self.angle) * speed
        self.y += math.sin(self.angle) * speed
        self.dir = 1 if math.cos(self.angle) >= 0 else -1
        if self.age >= FIREBALL_LIFE or self.y <= 4.0:
            game_world.remove_object(self)

    player_ref = None

    def get_bb(self):
        return self.x - ORB_HALF, self.y - ORB_HALF, self.x + ORB_HALF, self.y + ORB_HALF

    def on_parried(self):
        game_world.remove_object(self)

    def hit_target(self):
        game_world.remove_object(self)

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player':
            if other.take_hit(self.damage, self.x, by_boss=True):
                game_world.remove_object(self)

    def draw(self):
        image = Fireball.images[int(self.age * 12) % len(Fireball.images)]
        size = 64 * 0.9 * camera.scale
        # 원본 그림은 오른쪽으로 날아간다: 날아가는 각도만큼 돌려서 그린다
        image.composite_draw(self.angle, '', camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)


class ChainBat(Bat):
    """보스가 포탈에서 불러내는 박쥐 (Bat 리소스). 공중을 날아다닌다. 쓰러뜨려도 보호막은 깨지지 않는다."""

    def __init__(self, x, player, boss, facing=-1, y=None, bounds=None):
        super().__init__(x, player, facing, y, bounds)
        self.boss = boss
        self.has_key = False

    def on_death(self):
        self.boss.minion_gone(self)                   # 목록에서만 빠진다


RAM_SLOWMO = 0.7           # 보라색 박쥐가 박치기하러 날아갈 때 화면 전체가 느려지는 시간 (실제 초)
RAM_SLOW_SCALE = 0.4      # 그동안의 시간 속도 (0.4 = 40%)


class BatRam:
    """보라색 박쥐가 쓰러질 때 보스에게 박치기하러 날아가는 모습. 닿는 순간 보호막 조각이 하나 깨진다."""
    START_SPEED_M = 6.0
    ACCEL_MPS2 = 90.0
    ARRIVE_PX = 55.0
    MAX_TIME = 1.5

    def __init__(self, boss, bat):
        self.boss = boss
        self.bat = bat
        self.x, self.y = bat.x, bat.y + bat.HEIGHT / 2
        self.speed = camera.meters(self.START_SPEED_M)
        self.age = 0.0
        self.facing = bat.facing
        self.trail = []                                  # 지나온 자리 [x, y, 밝기]
        sound.play('swing')
        game_framework.slow_motion(RAM_SLOWMO, RAM_SLOW_SCALE)      # 박치기하는 순간을 살짝 느리게 보여 준다

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        tx, ty = self.boss.x, self.boss.y + BODY_CENTER
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy) or 1.0
        self.speed += camera.meters(self.ACCEL_MPS2) * dt
        step = min(self.speed * dt, dist)
        self.x += dx / dist * step
        self.y += dy / dist * step
        self.facing = 1 if dx >= 0 else -1
        self.trail.append([self.x, self.y, 1.0])
        for t in self.trail:
            t[2] -= dt * 4.0
        self.trail = [t for t in self.trail if t[2] > 0.0]
        if dist <= self.ARRIVE_PX or self.age >= self.MAX_TIME:
            self.boss.chain_soldier_died(self.bat)      # 부딪히는 순간 보호막 조각이 깨진다
            for k in range(3):                           # 부딪힌 자리에 파편
                a = random.uniform(0, math.tau)
                game_world.add_object(MagicHit(self.x + math.cos(a) * 30, self.y + math.sin(a) * 30), 2)
            game_world.remove_object(self)

    def draw(self):
        image = type(self.bat).images['ATTACK']
        size = Bat.FRAME_W * Bat.SCALE * camera.scale
        flip = 'h' if self.facing < 0 else ''
        frame = 3 + int(self.age * 18) % 5                  # 날개를 접고 덮치는 프레임들
        for x, y, life in self.trail:                       # 꼬리 잔상
            image.opacify(0.35 * life)
            image.clip_composite_draw(frame * Bat.FRAME_W, 0, Bat.FRAME_W, Bat.FRAME_H, 0, flip,
                                      camera.to_screen_x(x), camera.to_screen_y(y), size, size)
        image.opacify(1.0)
        image.clip_composite_draw(frame * Bat.FRAME_W, 0, Bat.FRAME_W, Bat.FRAME_H, 0, flip,
                                  camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)


class KeyBat(ChainBat):
    """보호막을 풀 수 있는 박쥐: 보라색 박쥐. 이 박쥐를 쓰러뜨리면 보호막 조각이 하나 깨진다."""
    _base = 'Resources/Bat_purple/'
    SHEETS = {'IDLE': (_base + 'fly.png', 11), 'WALK': (_base + 'fly.png', 11),
              'ATTACK': (_base + 'attack.png', 11), 'HURT': (_base + 'hurt.png', 3),
              'STUN': (_base + 'hurt.png', 3), 'DEAD': (_base + 'death.png', 4)}
    images = None

    def __init__(self, x, player, boss, facing=-1, y=None, bounds=None):
        super().__init__(x, player, boss, facing, y, bounds)
        self.has_key = True

    def on_death(self):
        """쓰러지면 그 자리에서 보스에게 박치기하러 날아간다 (닿으면 보호막 조각이 깨진다)."""
        self.boss.minion_gone(self)
        game_world.add_object(BatRam(self.boss, self), 2)
        game_world.remove_object(self)                # 쓰러진 몸은 사라지고 날아가는 모습으로 이어진다


class SummonPortal:
    """사슬 병사가 나오는 포탈. 열리는 동안 돌다가, 끝에 병사를 내보내고 닫힌다."""
    frames = None

    def __init__(self, x, on_open):
        if SummonPortal.frames is None:
            SummonPortal.frames = [load_image(f'Resources/portal/{i:02d}.png') for i in range(1, 9)]
        self.x = x
        self.on_open = on_open
        self.age = 0.0
        self.opened = False
        sound.play('portal')

    def update(self):
        self.age += game_framework.frame_time
        if not self.opened and self.age >= PORTAL_TIME * 0.7:
            self.opened = True
            self.on_open(self.x)
        if self.age >= PORTAL_TIME:
            game_world.remove_object(self)

    def draw(self):
        p = self.age / PORTAL_TIME
        grow = min(1.0, p / 0.3, (1.0 - p) / 0.25 + 0.0)       # 열릴 때 커지고 닫힐 때 줄어든다
        size = 64 * 1.9 * camera.scale * max(0.05, grow)
        frame = SummonPortal.frames[int(self.age * 12) % len(SummonPortal.frames)]
        frame.draw(camera.to_screen_x(self.x), camera.to_screen_y(60.0), size * 0.8, size)


class ThunderStrike:
    """2페이즈 번개. 먼저 바닥에 표시가 나타나고(피할 시간), 곧 번개가 떨어진다. 패링할 수 없고 이동이나 대시로 피한다."""
    frames = None
    mark = None
    damage = THUNDER_DAMAGE

    def __init__(self, x, delay=0.0, warn=THUNDER_WARN):
        self.warn = warn                     # 바닥에 표시가 뜬 뒤 번개가 떨어지기까지의 시간 (발악 패턴은 조금 더 길다)
        if ThunderStrike.frames is None:
            ThunderStrike.frames = [load_image(f'Resources/thunder/{i:02d}.png') for i in range(1, 10)]
            ThunderStrike.mark = load_image('Resources/boss/thunder_mark.png')
            SDL_SetTextureBlendMode(ThunderStrike.mark.texture, SDL_BLENDMODE_ADD)
        self.x = x
        self.age = -delay                    # 음수면 아직 나타나지 않고 기다린다 (바깥으로 퍼져 나가는 번개용)
        self.struck = False
        self.hit_done = False
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def striking(self):
        t = self.age - self.warn
        return THUNDER_HIT[0] <= t <= THUNDER_HIT[1]

    def update(self):
        self.age += game_framework.frame_time
        if not self.struck and self.age >= self.warn:
            self.struck = True
            sound.play('thunder')
        if self.age >= self.warn + THUNDER_TIME:
            game_world.remove_object(self)

    def get_bb(self):
        if not self.striking():
            return 0.0, -9999.0, 0.0, -9999.0                    # 아직 맞지 않는다
        return self.x - THUNDER_HALF, 0.0, self.x + THUNDER_HALF, 520.0

    def hit_target(self):
        pass                                                      # 분신이 대신 맞아도 번개는 계속 친다

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player' and not self.hit_done:
            if other.take_hit(self.damage, self.x, by_boss=True):
                self.hit_done = True

    def draw(self):
        sx = camera.to_screen_x(self.x)
        if self.age < 0.0:
            return
        if self.age < self.warn:                                 # 예고: 바닥의 표시가 점점 진해진다
            p = self.age / self.warn
            ThunderStrike.mark.opacify(0.3 + 0.7 * p)
            w = (70 + 30 * math.sin(self.age * 18)) * camera.scale
            ThunderStrike.mark.draw(sx, camera.to_screen_y(8.0), w, w * 0.25)
            ThunderStrike.mark.opacify(1.0)
            return
        t = self.age - self.warn
        frame = ThunderStrike.frames[min(int(t / THUNDER_TIME * len(ThunderStrike.frames)), len(ThunderStrike.frames) - 1)]
        top = camera.to_screen_y(520.0)
        bottom = camera.to_screen_y(0.0)
        frame.draw(sx, (top + bottom) / 2, 150 * camera.scale, top - bottom)


class Telegraph:
    """공격 예고: 불덩이가 나갈 길을 빨간 선으로 먼저 보여 주고(lead 초), 선이 다 진해지면 on_done 을 불러 실제로 쏜다.

    lines: [(x1, y1, x2, y2), ...] 월드 좌표의 선들.
    """

    def __init__(self, lines, lead, on_done):
        self.lines, self.lead, self.on_done = lines, lead, on_done
        self.age = 0.0

    def update(self):
        self.age += game_framework.frame_time
        if self.age >= self.lead:
            game_world.remove_object(self)
            self.on_done()

    def draw(self):
        k = min(1.0, self.age / self.lead)
        blink = 0.8 + 0.2 * math.sin(self.age * 26.0)               # 깜빡이며 점점 진해진다
        red = cutscene.img('red')
        for x1, y1, x2, y2 in self.lines:
            sx1, sy1 = camera.to_screen_x(x1), camera.to_screen_y(y1)
            sx2, sy2 = camera.to_screen_x(x2), camera.to_screen_y(y2)
            length = math.hypot(sx2 - sx1, sy2 - sy1)
            angle = math.atan2(sy2 - sy1, sx2 - sx1)
            cx, cy = (sx1 + sx2) / 2, (sy1 + sy2) / 2
            red.opacify(0.22 * k * blink)                                                         # 바깥의 은은한 번짐
            red.composite_draw(angle, '', cx, cy, length, (10.0 + 10.0 * k) * camera.scale)
            red.opacify(min(1.0, (0.45 + 0.55 * k) * blink))                                       # 또렷한 선 (점점 굵고 진해진다)
            red.composite_draw(angle, '', cx, cy, length, (3.0 + 4.0 * k) * camera.scale)
        red.opacify(1.0)


class Necromancer:
    """보스 네크로맨서. 사슬이 있는 동안 무적이고, 기절했을 때만 피해를 입는다."""
    image = None
    shield = None
    chain_image = None
    arc_images = None
    ground_shadow = None

    def __init__(self, room, player):
        if Necromancer.image is None:
            Necromancer.image = load_image(SHEET)
            Necromancer.shield = load_image('Resources/boss/shield_red.png')
            Necromancer.chain_image = load_image('Resources/boss/chain.png')        # 사슬 병사 머리 위 표시용
            Necromancer.arc_images = [load_image('Resources/boss/shield_arc.png'), load_image('Resources/boss/shield_arc_1.png'),
                                      load_image('Resources/boss/shield_arc_2.png')]       # 온전함 -> 금이 감 -> 많이 부서짐
            Necromancer.ground_shadow = load_image('Resources/boss/ground_shadow.png')
        self.room = room
        self.player = player
        self.x = M(495.0)
        self.y = M(HOVER_M)                  # 보스 발의 높이: 평소엔 공중에 떠 있고, 기절하면 땅으로 떨어진다
        self.vy = 0.0
        self.vx = 0.0
        self.last_x = self.x
        self.facing = -1
        self.hp = MAX_HP
        self.phase = 1
        self.state = 'SLEEP'                 # SLEEP(방에 들어오기 전) INTRO IDLE MOVE CAST SUMMON STUN DYING DEAD
        self.timer = 0.0
        self.age = 0.0
        self.chains = CHAINS
        self.prev_chains = CHAINS
        self.shards = []                     # 깨지는 중인 보호막 조각 [번호, 지난 시간]
        self.minions = []
        self.wave = 0                        # 지금까지 소환한 횟수 (열쇠 박쥐를 정하는 데 쓴다)
        self.spawn_plan = []                 # 이번 소환에서 앞으로 나올 박쥐들이 열쇠를 쥐었는지
        self.hit_sources = deque(maxlen=30)
        self.flash = 0.0                     # 맞았을 때 흰색으로 번쩍이는 남은 시간
        self.fire_cd = 2.0
        self.summon_cd = 0.8
        self.thunder_cd = 3.0
        self.idle_time = 1.0
        self.dest = self.x
        self.shots = []                      # 예약된 불덩이 [남은 시간, 높이]
        self.fire_done = False
        self.summon_done = False
        self.summon_side = 0
        self.thunder_done = False
        self.casting_thunder = False

    # ---- 충돌 ----
    def is_alive(self):
        return self.state not in ('DYING', 'DEAD')

    def vulnerable(self):
        return self.state == 'STUN'

    def get_bb(self):
        return self.x - HALF_WIDTH, self.y, self.x + HALF_WIDTH, self.y + HEIGHT

    def handle_collision(self, group, other):
        if group in HIT_GROUPS:
            self.take_hit(other.damage, other, other.slowmo, group)

    def take_hit(self, damage, source, slowmo=0.0, group=None):
        if not self.is_alive() or source in self.hit_sources:
            return False
        self.hit_sources.append(source)
        if not self.vulnerable():
            sound.play('block')              # 사슬 보호 중: 통하지 않는다
            damage_text.spawn(self.x, self.y + HEIGHT + 10.0, 0)           # 막혔다: 회색 0
            return False
        if self.state == 'DESPERATE':
            return False                     # 발악 중에는 피해가 들어가지 않는다 (시간이 지나면 스스로 쓰러진다)
        self.hp = max(0, self.hp - damage)
        self.flash = 0.12
        damage_text.spawn(self.x, self.y + HEIGHT + 10.0, damage)          # 입힌 피해량 표시
        if self.hp <= 0:
            self.begin_desperation()          # 체력이 다 떨어졌다: 바로 죽지 않고 마지막 발악
        elif self.hp <= PHASE2_HP and self.phase == 1:
            self.enter_phase2()              # 기절 시간이 남아 있어도 바로 끊고 2페이즈
        return True

    def enter_phase2(self):
        """2페이즈: 기절을 즉시 끝내고 사슬을 다시 만들어 보호막 상태로 돌아간다 (포효하며 소환 준비)."""
        self.phase = 2
        self.chains = CHAINS
        self.wave = 0
        self.clear_minions()
        self.shots.clear()
        self.start_summon(spawn=False)
        self.summon_cd = 1.0
        self.fire_cd = max(self.fire_cd, 1.5)

    # ---- 시작과 끝 ----
    def begin_intro(self):
        """등장 연출: 문이 닫히면 주인공은 움직일 수 없고, 보스가 지팡이를 높이 들고 포효한다 (시전 줄의 붉은 폭발 + 화면 떨림)."""
        self.state, self.timer = 'INTRO', 0.0
        self.facing = -1 if self.player.x < self.x else 1
        p = self.player
        p.frozen = True
        p.pressed_keys.clear()
        p.refresh_move()
        p.face_dir = 1 if self.x > p.x else -1                   # 주인공도 보스를 바라본다
        sound.play('boss_roar')

    def intro_burst(self):
        """등장 연출의 폭발 세기 (0~1): 폭발이 터지는 순간이 가장 세다."""
        return max(0.0, 1.0 - abs(self.timer - INTRO_BURST_AT) / 0.75)

    def end_intro(self):
        camera.shake = 0.0
        self.player.frozen = False                                # 연출이 끝나면 다시 움직일 수 있다
        self.state, self.timer = 'IDLE', 0.0
        hint_mode.show_pages_once('boss_intro', BOSS_INTRO_PAGES)   # 박쥐 이야기 -> E -> 실드를 부수고 처치하라 (처음 한 번)

    # ---- 발악 ----
    def begin_desperation(self):
        """체력이 0 이 되면 바로 죽지 않고 마지막 발악을 한다: 박쥐 없이 여러 패턴으로 20초 동안 몰아붙이고, 시간이 지나면 스스로 쓰러진다."""
        self.state, self.timer = 'DESPERATE', 0.0
        self.chains = 0
        self.clear_minions()
        self.shots.clear()
        self.pat = None
        self.pat_events = []
        self.pat_t = 0.0
        self.pat_len = 0.0
        self.last_pat = None
        self.next_pat_at = DESPERATE_START
        self.cast_anim = 0.0
        sound.play('boss_roar')
        game_framework.slow_motion(0.5, 0.25)                    # 쓰러뜨린 순간을 잠깐 느리게
        cutscene.clear_attacks()

    def spawn_ball(self, angle, turn=0.0, speed_k=1.0, x=None, y=None):
        """발악 패턴용 불덩이: 방향(angle)을 정해서 쏜다. turn 이 0 이면 곧게 날아간다."""
        ball = Fireball(self.x if x is None else x, self.y + BODY_CENTER if y is None else y, self.player, turn)
        ball.angle = angle
        ball.dir = 1 if math.cos(angle) >= 0 else -1
        ball.speed_k = speed_k
        ball.player_ref = self.player
        game_world.add_object(ball, 2)
        return ball

    def cast_pose(self):
        self.cast_anim = CAST_TIME['CAST']                       # 시전 동작을 한 번 보여 준다
        sound.play('flame_fire')

    def room_x_range(self):
        return M(ROOM_MIN_M + 1.0), M(ROOM_MAX_M - 1.0)

    def warn(self, lines, fire, lead=DESPERATE_LEAD):
        """lines 를 빨간 선으로 미리 보여 준 뒤(lead 초) fire 를 실행한다 (발악 패턴은 모두 이렇게 예고하고 쏜다)."""
        game_world.add_object(Telegraph(lines, lead, fire), 2)

    def ray(self, x, y, angle, length=M(45.0)):
        return x, y, x + math.cos(angle) * length, y + math.sin(angle) * length

    # 패턴: (전체 길이, [(시작 후 시각, 할 일), ...]) 를 돌려준다. 쫓아오는 불덩이는 쓰지 않는다 (모두 곧게 날아간다).
    def pattern_fan(self):
        """조준 부채꼴: 주인공 쪽으로 불덩이 5개가 퍼져 나갈 길을 빨간 선으로 보여 준 뒤 쏜다 (세 번)."""
        def volley():
            t = self.target()
            x0, y0 = self.x, self.y + BODY_CENTER
            base = math.atan2(t.y + t.BODY_HEIGHT / 2 - y0, t.x - x0)         # 이 순간의 위치로 조준을 고정한다
            angles = [base + math.radians(i * 15) for i in range(-2, 3)]

            def fire():
                self.cast_pose()
                for a in angles:
                    self.spawn_ball(a, turn=0.0)
            self.warn([self.ray(x0, y0, a) for a in angles], fire)
        return 3.3, [(k * 1.0, volley) for k in range(3)]

    def pattern_rapid(self):
        """조준 연사: 주인공이 있는 곳을 겨눈 선이 뜨고, 잠시 뒤 그 길로 곧게 쏜다 (선이 뜬 뒤에는 조준이 바뀌지 않는다)."""
        def shot():
            t = self.target()
            x0, y0 = self.x, self.y + BODY_CENTER
            a = math.atan2(t.y + t.BODY_HEIGHT / 2 - y0, t.x - x0)

            def fire():
                self.cast_pose()
                self.spawn_ball(a, turn=0.0, speed_k=1.15)
            self.warn([self.ray(x0, y0, a)], fire, lead=0.65)
        return 4.3, [(k * 0.55, shot) for k in range(7)]

    def pattern_thunder_rain(self):
        """번개 비: 방 전체에 번개가 계속 떨어진다 (바닥의 표시를 보고 피한다)."""
        lo, hi = self.room_x_range()

        def strike(k):
            def run():
                x = self.player.x + random.uniform(-M(1.5), M(1.5)) if k % 3 == 0 else random.uniform(lo, hi)
                game_world.add_object(ThunderStrike(max(lo, min(hi, x)), warn=DESPERATE_THUNDER_WARN), 2)
            return run
        return 4.8, [(k * 0.36, strike(k)) for k in range(12)]

    def pattern_thunder_wall(self):
        """번개 벽: 방을 가로지르는 번개가 두 번 떨어진다. 빈틈(약 7m)으로 들어가서 피한다."""
        lo, hi = self.room_x_range()

        def wall():
            self.cast_pose()
            gap = random.uniform(lo + M(4), hi - M(4))
            x = lo
            while x <= hi:
                if abs(x - gap) > M(3.5):
                    game_world.add_object(ThunderStrike(x, warn=DESPERATE_THUNDER_WARN), 2)
                x += M(THUNDER_SPACING_M)
        return 3.8, [(0.0, wall), (2.1, wall)]

    def pattern_rain(self):
        """불덩이 비: 하늘에서 떨어질 자리에 빨간 세로선이 먼저 뜨고, 곧이어 불덩이가 곧게 떨어진다."""
        lo, hi = self.room_x_range()

        def drop():
            x = random.uniform(lo, hi)

            def fire():
                self.spawn_ball(-math.pi / 2, turn=0.0, speed_k=1.1, x=x, y=M(11.0))
            self.warn([(x, M(11.0), x, 0.0)], fire, lead=0.7)
        return 4.4, [(0.3 + k * 0.24, drop) for k in range(14)]

    def pattern_burst(self):
        """원형 폭발: 14갈래 빨간 선이 사방으로 뜨고, 그 길로 불덩이가 퍼져 나간다 (세 번, 조금씩 어긋나게)."""
        def ring(k):
            def run():
                x0, y0 = self.x, self.y + BODY_CENTER
                angles = [i * math.tau / 14 + k * math.tau / 28 for i in range(14)]

                def fire():
                    self.cast_pose()
                    for a in angles:
                        self.spawn_ball(a, turn=0.0, speed_k=0.85)
                self.warn([self.ray(x0, y0, a, M(30.0)) for a in angles], fire)
            return run
        return 3.4, [(k * 1.0, ring(k)) for k in range(3)]

    def pattern_ground_wave(self):
        """가로 파도: 그 순간 주인공의 높이에 빨간 가로선이 뜨고, 양쪽 끝에서 번갈아 그 높이로 불덩이가 쓸고 온다."""
        lo, hi = self.room_x_range()

        def wave(side):
            def run():
                t = self.target()
                y = t.y + t.BODY_HEIGHT / 2                                   # 주인공의 몸 가운데 높이에 맞춘다
                x0, x1 = (lo, hi) if side < 0 else (hi, lo)

                def fire():
                    self.cast_pose()
                    self.spawn_ball(0.0 if side < 0 else math.pi, turn=0.0, speed_k=1.25, x=x0, y=y)
                self.warn([(lo - M(1.0), y, hi + M(1.0), y)], fire, lead=0.8)
            return run
        return 5.3, [(k * 1.0, wave(-1 if k % 2 == 0 else 1)) for k in range(5)]

    def start_pattern(self):
        names = ('fan', 'rapid', 'thunder_rain', 'thunder_wall', 'rain', 'burst', 'ground_wave')
        choices = [n for n in names if n != self.last_pat]
        self.last_pat = random.choice(choices)
        self.pat = self.last_pat
        self.pat_len, events = getattr(self, 'pattern_' + self.pat)()
        self.pat_events = sorted(events, key=lambda e: e[0])
        self.pat_t = 0.0

    def update_desperate(self, dt):
        t = self.timer
        camera.shake = 4.0 * max(0.0, 1.0 - t / 1.0)             # 포효할 때 잠깐 흔들린다
        self.cast_anim = max(0.0, self.cast_anim - dt)
        center = M(CENTER_M)                                    # 방 가운데로 이동해서 버틴다
        self.x += max(-M(6.0) * dt, min(M(6.0) * dt, center - self.x))
        self.facing = 1 if self.player.x > self.x else -1
        if t >= DESPERATE_TIME:
            self.end_desperation()
            return
        if self.pat is None:
            if t >= self.next_pat_at and DESPERATE_TIME - t > DESPERATE_LAST_START:
                self.start_pattern()
            return
        self.pat_t += dt
        while self.pat_events and self.pat_events[0][0] <= self.pat_t:
            self.pat_events.pop(0)[1]()
        if self.pat_t >= self.pat_len:
            self.pat = None
            self.next_pat_at = t + DESPERATE_GAP

    def end_desperation(self):
        """20초를 버텼다: 보스가 스스로 쓰러진다 (승리 연출로 이어진다)."""
        camera.shake = 0.0
        cutscene.clear_attacks()
        self.begin_dying()

    def begin_dying(self):
        self.state, self.timer = 'DYING', 0.0
        self.clear_minions()
        self.shots.clear()
        self.room.begin_victory(self)                  # 승리 연출 시작 (보스방 -> 숲 -> 보스방)
        sound.play('explosion')
        game_world.remove_collision_object(self)

    # ---- 사슬과 병사 ----
    def clear_minions(self):
        for m in self.minions:
            if m.state != 'DEAD':
                game_world.remove_collision_object(m)
                game_world.remove_object(m)
        self.minions = []

    def minion_gone(self, bat):
        if bat in self.minions:
            self.minions.remove(bat)

    def chain_soldier_died(self, soldier):
        if soldier in self.minions:
            self.minions.remove(soldier)
        if self.chains > 0 and self.state not in ('STUN', 'DYING', 'DEAD'):
            self.chains -= 1
            sound.play('chain_break')
            game_world.add_object(MagicHit(self.x + (self.chains - 1) * 60.0, self.y + BODY_CENTER + 40.0), 2)
            if self.chains == 0:
                self.begin_stun()

    def begin_stun(self):
        self.clear_minions()
        self.shots.clear()
        self.state, self.timer = 'STUN', 0.0
        sound.play('boss_roar')

    def plan_wave(self):
        """이번 소환(한 턴)의 박쥐 네 마리를 정한다. 그중 KEYS_PER_WAVE 마리가 보라색(보호막을 풀 수 있는) 박쥐이다."""
        self.wave += 1
        plan = [i < KEYS_PER_WAVE for i in range(BATS_PER_WAVE)]
        random.shuffle(plan)
        self.spawn_plan = plan

    def spawn_minion(self, x):
        """포탈이 열렸다: 이 포탈에서 박쥐 두 마리가 나온다 (양쪽 포탈 합쳐 네 마리)."""
        side_bounds = (M(ROOM_MIN_M), M(ROOM_MAX_M))
        for i in range(BATS_PER_WAVE // 2):
            has_key = self.spawn_plan.pop() if self.spawn_plan else False
            bx = x + (i - 0.5) * M(1.2)
            cls = KeyBat if has_key else ChainBat
            bat = cls(bx, self.player, self, facing=-1 if bx > self.player.x else 1, bounds=side_bounds)
            game_world.add_object(bat, 1)
            register_enemy(bat)
            self.minions.append(bat)

    # ---- 행동 선택 ----
    def target(self):
        return Clone.current or self.player           # 분신을 먼저 노린다

    def choose_action(self):
        need_minions = self.chains > 0 and len(self.minions) == 0         # 박쥐를 모두 처치하면 다음 소환
        if need_minions and self.summon_cd <= 0.0:
            self.start_summon(spawn=True)
        elif self.fire_cd <= 0.0:
            self.start_cast()
        elif self.phase == 2 and self.thunder_cd <= 0.0:
            self.start_thunder()
        else:
            self.start_move()

    def start_summon(self, spawn):
        self.state, self.timer = 'SUMMON', 0.0
        self.summon_done = not spawn
        sound.play('boss_roar')

    def start_cast(self):
        self.state, self.timer = 'CAST', 0.0
        self.fire_done = False
        self.casting_thunder = False
        self.facing = 1 if self.target().x > self.x else -1

    def thunder_targets(self):
        """번개가 떨어질 자리: (x, 기다릴 시간). 주인공 위치에서 시작해 양옆으로 차례차례 퍼져 나간다."""
        px = self.player.x
        lo, hi = M(ROOM_MIN_M + 1.0), M(ROOM_MAX_M - 1.0)
        targets = [(max(lo, min(hi, px)), 0.0)]
        for ring in range(1, THUNDER_RINGS + 1):
            for side in (-1, 1):
                x = px + side * ring * M(THUNDER_SPACING_M)
                if lo <= x <= hi:
                    targets.append((x, ring * THUNDER_RING_DELAY))
        return targets

    def start_thunder(self):
        self.state, self.timer = 'CAST', 0.0
        self.fire_done = True                         # 불덩이는 쏘지 않는다
        self.casting_thunder = True
        self.thunder_done = False
        self.facing = 1 if self.player.x > self.x else -1
        self.thunder_cd = THUNDER_COOLDOWN

    def start_move(self):
        self.state, self.timer = 'MOVE', 0.0
        if abs(self.player.x - self.x) < M(KEEP_AWAY_M):          # 가까이 오면 반대쪽으로 물러난다
            self.dest = M(MOVE_MAX_M if self.player.x < self.x else MOVE_MIN_M)
        else:
            self.dest = M(random.uniform(MOVE_MIN_M, MOVE_MAX_M))
        self.idle_time = random.uniform(0.5, 1.0)

    def shoot(self, height):
        target = self.target()
        direction = 1 if target.x > self.x else -1
        self.facing = direction
        ball = Fireball(self.x + direction * 70.0, self.y + BODY_CENTER + height, target, FIREBALL_TURN[self.phase])
        ball.player_ref = self.player
        game_world.add_object(ball, 2)
        sound.play('flame_fire')

    # ---- 갱신 ----
    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        self.timer += dt
        self.flash = max(0.0, self.flash - dt)
        self.update_arcs()
        self.update_height(dt)
        if self.state == 'SLEEP' or self.state == 'DEAD':
            return
        if self.state == 'DYING':
            if self.timer >= DYING_TIME:
                self.state = 'DEAD'
                self.room.on_boss_dead()
                game_world.remove_object(self)
            return
        if self.state == 'DESPERATE':
            self.update_desperate(dt)
            return
        if self.state == 'INTRO':
            camera.shake = 1.0 + 5.0 * self.intro_burst()             # 계속 으르렁 떨리다가 폭발할 때 크게 흔들린다
            if self.timer >= INTRO_TIME:
                self.end_intro()
            return
        if self.state == 'STUN':
            if self.timer >= STUN_TIME:
                self.chains = CHAINS                          # 기절이 끝나면 사슬이 다시 생긴다
                self.wave = 0                                 # 다시 처음 소환부터 (열쇠 박쥐가 나오는 소환부터)
                self.summon_cd = 1.5
                self.state, self.timer = 'IDLE', 0.0
            return

        self.fire_cd -= dt
        self.summon_cd -= dt
        self.thunder_cd -= dt
        for shot in self.shots:
            shot[0] -= dt
        for shot in [s for s in self.shots if s[0] <= 0.0]:
            self.shots.remove(shot)
            self.shoot(shot[1])

        if self.state == 'CAST':
            if not self.fire_done and self.timer >= FIRE_AT:
                self.fire_done = True
                self.shoot(FIREBALL_LOW)
                if self.phase == 2:
                    self.shots.append([SECOND_SHOT_DELAY, FIREBALL_HIGH])     # 2연발
                self.fire_cd = FIRE_COOLDOWN[self.phase]
            if self.casting_thunder and not self.thunder_done and self.timer >= THUNDER_CAST_AT:
                self.thunder_done = True
                for x, delay in self.thunder_targets():
                    game_world.add_object(ThunderStrike(x, delay), 2)
            if self.timer >= CAST_TIME[FIRE_ROW[self.phase]]:
                self.state, self.timer = 'IDLE', 0.0
                self.idle_time = 0.5
        elif self.state == 'SUMMON':
            if not self.summon_done and self.timer >= SUMMON_AT:
                self.summon_done = True
                self.summon_cd = SUMMON_COOLDOWN[self.phase]
                self.plan_wave()
                for side in (-1, 1):                                         # 양쪽 포탈에서 두 마리씩, 모두 네 마리
                    self.open_portal(side)
            if self.timer >= SUMMON_TIME:
                self.state, self.timer = 'IDLE', 0.0
                self.idle_time = 0.6
        elif self.state == 'MOVE':
            direction = 1 if self.dest > self.x else -1
            step = M(MOVE_SPEED_MPS) * dt
            if abs(self.dest - self.x) <= step:
                self.x = self.dest
                self.state, self.timer = 'IDLE', 0.0
            else:
                self.x += direction * step
                self.facing = 1 if self.target().x > self.x else -1
            if self.timer >= 3.0:
                self.state, self.timer = 'IDLE', 0.0
        elif self.state == 'IDLE':
            self.facing = 1 if self.target().x > self.x else -1
            if self.timer >= self.idle_time:
                self.choose_action()
        self.x = max(M(ROOM_MIN_M) + HALF_WIDTH, min(M(ROOM_MAX_M) - HALF_WIDTH, self.x))

    def pick_side(self):
        """포탈을 열 쪽: 주인공에서 먼 쪽 (등 뒤를 노린다)."""
        return -1 if self.player.x > M(CENTER_M) else 1

    def open_portal(self, side):
        x = M(CENTER_M + side * PORTAL_OFFSET_M)
        game_world.add_object(SummonPortal(x, self.spawn_minion), 2)

    # ---- 그리기 ----
    def frame_for(self):
        """(행 이름, 프레임 번호)"""
        s = self.state
        if s in ('SLEEP', 'IDLE'):
            return 'IDLE', int(self.age * 8) % ROWS['IDLE'][1]
        if s == 'MOVE':
            return 'MOVE', int(self.age * 10) % ROWS['MOVE'][1]
        if s == 'CAST':
            row = FIRE_ROW[self.phase]
            frames = ROWS[row][1]
            return row, min(int(self.timer / CAST_TIME[row] * frames), frames - 1)
        if s == 'INTRO':                                   # 등장: 노려보다가(대기) -> 지팡이를 높이 들고 붉은 폭발(시전 줄) -> 가라앉는다(대기)
            if INTRO_GLARE <= self.timer < INTRO_GLARE + INTRO_CAST:
                frames = ROWS['CAST'][1]
                return 'CAST', min(int((self.timer - INTRO_GLARE) / INTRO_CAST * frames), frames - 1)
            return 'IDLE', int(self.age * 8) % ROWS['IDLE'][1]
        if s == 'SUMMON':
            frames = ROWS['SUMMON'][1]
            return 'SUMMON', min(int(self.timer / SUMMON_TIME * frames), frames - 1)
        if s == 'DESPERATE':                               # 불덩이 · 번개를 부를 때만 시전 동작, 그 밖에는 대기 동작
            if self.cast_anim > 0.0:
                frames = ROWS['CAST'][1]
                return 'CAST', min(int((1.0 - self.cast_anim / CAST_TIME['CAST']) * frames), frames - 1)
            return 'IDLE', int(self.age * 8) % ROWS['IDLE'][1]
        if s == 'STUN':
            return 'HURT', 0 if self.flash <= 0.0 else 1
        if s == 'DYING' and self.timer < DYING_STUN:         # 쓰러지는 순간: 그 자리에서 넉백 상태 (기절 때와 같은 맞은 모습)
            return 'HURT', 0 if self.flash <= 0.0 else 1
        if s in ('DYING', 'DEAD'):
            frames = ROWS['DEAD'][1]
            return 'DEAD', min(int(max(0.0, self.timer - DYING_STUN) / (DYING_TIME - DYING_STUN) * frames), frames - 1)
        return 'IDLE', 0

    def update_height(self, dt):
        """높이: 평소에는 공중에 떠서 천천히 출렁이고, 기절하거나 쓰러지면 땅으로 떨어진다."""
        if self.state in ('STUN', 'DYING', 'DEAD'):                  # 기절하면 그 자리(같은 x)에서 땅으로 떨어진다
            self.vy -= M(FALL_MPS2) * dt
            self.y += self.vy * dt
            if self.y <= 0.0:
                if self.vy < -M(6.0) and self.state == 'STUN':
                    sound.play('explosion')                  # 쿵 하고 떨어졌다
                self.y, self.vy = 0.0, 0.0
        else:
            goal = M(HOVER_M) + math.sin(self.age * 1.6) * M(HOVER_BOB_M)
            self.vy = max(-M(RISE_MPS), min(M(RISE_MPS), (goal - self.y) * 3.0))
            self.y += self.vy * dt
        self.vx = (self.x - self.last_x) / dt if dt > 0 else 0.0
        self.last_x = self.x

    def update_arcs(self):
        """보호막 조각이 깨진 것을 알아채서 깨지는 연출을 시작한다 (사슬이 줄어든 만큼)."""
        if self.chains < self.prev_chains:
            for slot in range(self.chains, self.prev_chains):
                self.shards.append([slot, 0.0])
                game_world.add_object(MagicHit(self.x + math.cos(self.arc_angle(slot)) * SHIELD_SIZE / 2,
                                               self.y + BODY_CENTER + math.sin(self.arc_angle(slot)) * SHIELD_SIZE / 2), 2)
        self.prev_chains = self.chains
        for shard in self.shards:
            shard[1] += game_framework.frame_time
        self.shards = [sh for sh in self.shards if sh[1] < ARC_BREAK_TIME]

    def arc_angle(self, slot):
        """보호막 조각 하나가 지금 가리키는 방향(라디안, 위가 90도). 천천히 같이 돌고 있다."""
        return math.pi / 2 + self.age * ARC_SPIN + slot * math.tau / 3

    def arc_stage(self):
        """보호막이 얼마나 부서졌는가: 0 온전, 1 금이 감(조각 하나 깨짐), 2 많이 부서짐(조각 둘 깨짐)."""
        return max(0, min(2, CHAINS - self.chains))

    def draw_arc(self, slot, scale_k=1.0, alpha=1.0, extra=0.0, stage=None):
        image = Necromancer.arc_images[self.arc_stage() if stage is None else stage]
        size = SHIELD_SIZE * camera.scale * scale_k
        image.opacify(alpha)
        image.composite_draw(self.arc_angle(slot) - math.pi / 2, '', camera.to_screen_x(self.x),
                             camera.to_screen_y(self.y + BODY_CENTER + extra), size, size)
        image.opacify(1.0)

    def draw_chains(self):
        """보호막 조각: 사슬이 남은 개수만큼 호가 남아 있고, 깨진 조각은 커지며 흩어진다."""
        if self.state in ('DYING', 'DEAD', 'SLEEP'):
            return
        stage = self.arc_stage()
        pulse = 0.85 + 0.15 * math.sin(self.age * 5.0)
        if stage > 0:                                                    # 부서질수록 깜빡이며 불안정해 보인다
            pulse *= 0.7 + 0.3 * (0.5 + 0.5 * math.sin(self.age * (14.0 + 8.0 * stage)))
        for slot in range(self.chains):
            self.draw_arc(slot, 1.0, pulse)
        for slot, t in self.shards:                                      # 깨지는 조각 (깨지기 직전 단계의 그림으로)
            p = t / ARC_BREAK_TIME
            self.draw_arc(slot, 1.0 + 0.5 * p, 1.0 - p, extra=30.0 * p, stage=max(0, stage - 1))

    def draw(self):
        if self.state == 'DEAD':
            return
        row, frame = self.frame_for()
        r, count = ROWS[row]
        src_y = (SHEET_ROWS - 1 - r) * FRAME_H
        w, h = FRAME_W * SCALE * camera.scale, FRAME_H * SCALE * camera.scale
        sy = camera.to_screen_y(self.y + (FRAME_H / 2 - FOOT_OFFSET) * SCALE)
        flip = 'h' if self.facing < 0 else ''
        if self.state == 'STUN' or (self.state == 'DYING' and self.timer < DYING_STUN):
            wobble = 4.0 * math.sin(self.age * 30)                              # 기절: 어지럽게 흔들린다
            Necromancer.image.opacify(0.7 + 0.3 * math.sin(self.age * 20))
        else:
            wobble = 0.0
        sx = camera.to_screen_x(self.x + wobble)
        if self.y > 3.0:                                                         # 공중에 뜬 보스 아래의 바닥 그림자
            shade = max(0.0, 1.0 - self.y / M(7.0))
            Necromancer.ground_shadow.opacify(0.25 + 0.55 * shade)
            width = (150.0 - 50.0 * min(1.0, self.y / M(6.0))) * camera.scale
            Necromancer.ground_shadow.draw(camera.to_screen_x(self.x), camera.to_screen_y(3.0), width, width * 0.25)
            Necromancer.ground_shadow.opacify(1.0)
        tilt = -max(-1.0, min(1.0, self.vx / M(4.0))) * 0.16 if self.state not in ('STUN', 'DYING') else 0.0   # 움직이는 쪽으로 몸을 기울인다
        angry = self.state in ('INTRO', 'DESPERATE')
        if angry:                                                                # 화난 보스: 몸이 붉게 달아올랐다 식기를 반복한다
            heat = (0.30 + 0.70 * self.intro_burst() if self.state == 'INTRO' else 0.55) + 0.20 * math.sin(self.age * 14.0)
            low = int(255 - 150 * max(0.0, min(1.0, heat)))
            SDL_SetTextureColorMod(Necromancer.image.texture, 255, low, low)
        Necromancer.image.clip_composite_draw(frame * FRAME_W, src_y, FRAME_W, FRAME_H, tilt, flip, sx, sy, w, h)
        if angry:
            SDL_SetTextureColorMod(Necromancer.image.texture, 255, 255, 255)
        Necromancer.image.opacify(1.0)
        if self.chains > 0 and self.state not in ('DYING', 'DEAD', 'SLEEP'):   # 사슬이 있는 동안 붉은 보호막
            alpha = (0.15 + 0.06 * math.sin(self.age * 4)) * (1.0 - 0.3 * self.arc_stage())     # 얇은 막. 부서질수록 더 옅어진다
            flare = self.intro_burst() if self.state == 'INTRO' else 0.0                          # 등장 폭발 때 보호막이 번쩍 부푼다
            Necromancer.shield.opacify(min(1.0, alpha + 0.35 * flare))
            f = int(self.age * 6) % 3
            size = SHIELD_SIZE * camera.scale * (1.0 + 0.3 * flare)
            Necromancer.shield.clip_draw(f * 64, 0, 64, 64, sx, camera.to_screen_y(self.y + BODY_CENTER), size, size)
            Necromancer.shield.opacify(1.0)
        self.draw_chains()


class BossRoom:
    """보스방 진행을 맡는다: 입구 감지 -> 문 닫기와 카메라 고정 -> 전투 -> 승리."""
    door = None

    def __init__(self, player):
        if BossRoom.door is None:
            BossRoom.door = load_image('Resources/boss/door.png')
            SDL_SetTextureBlendMode(BossRoom.door.texture, SDL_BLENDMODE_ADD)
        self.player = player
        self.state = 'WAIT'                  # WAIT -> FIGHT -> WON
        self.age = 0.0
        self.door_progress = 0.0             # 0 열림 ~ 1 닫힘
        self.won = False
        self.win_timer = -1.0
        self.scene = None                    # 승리 연출 (있는 동안 문 · 카메라는 연출이 끝난 뒤에 푼다)
        self.boss = Necromancer(self, player)
        game_world.add_object(self.boss, 1)
        register_enemy(self.boss)

    def active(self):
        return self.state == 'FIGHT'

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        if self.state == 'WAIT':
            if not self.player.dead and self.player.x >= M(TRIGGER_M):
                self.begin_fight()
        elif self.state == 'FIGHT':
            self.door_progress = min(1.0, self.door_progress + dt / DOOR_FADE)
        elif self.state == 'WON':
            self.door_progress = max(0.0, self.door_progress - dt / DOOR_FADE)
            if self.win_timer >= 0.0:
                self.win_timer += dt
                if self.win_timer >= WIN_DELAY and not self.won:
                    self.won = True
                    sound.play('victory')
                    level.checkpoint_x = None            # 엔딩 뒤 R 은 처음부터 다시 시작

    def begin_fight(self):
        self.state = 'FIGHT'
        level.lock_walls(ROOM_MIN_M, ROOM_MAX_M)
        camera.lock(M(CENTER_M))
        self.boss.begin_intro()

    def begin_victory(self, boss):
        """보스가 쓰러지기 시작했다: 승리 연출을 시작한다 (보스가 흩어짐 -> 사슬이 끊김 -> 주인공 소멸 -> 엔딩 문구)."""
        self.scene = cutscene.VictoryScene(self, boss, BODY_CENTER, self.player)
        game_world.add_object(self.scene, 0)           # 배경 바로 위, 주인공 · 보스 뒤: 사슬이 주인공 앞을 가리지 않는다

    def begin_boss_kill(self):
        """주인공이 보스의 공격에 쓰러졌다: 사슬이 박히는 연출 (약 1.5초)."""
        if self.state == 'FIGHT' and self.boss.is_alive():
            scene = cutscene.BossKillScene(self.boss, BODY_CENTER, self.player)
            game_world.add_object(scene, 0)         # 배경 바로 위, 주인공 · 보스 뒤
            return scene
        return None

    def on_boss_dead(self):
        self.state = 'WON'
        self.player.victory = True                   # 엔딩 화면에서는 더 이상 맞지 않는다
        if self.scene is None:                       # 연출 없이 끝난 경우(개발용 치트): 바로 문을 열고 엔딩으로
            self.open_room()
            self.win_timer = 0.0

    def open_room(self):
        level.lock_walls(-4.0, ROOM_MAX_M, sealed=False)      # 문이 열린다
        camera.unlock()

    def finish_victory(self):
        """승리 연출이 끝났다: 문을 열고 곧 엔딩 문구가 나온다."""
        self.open_room()
        self.win_timer = WIN_DELAY

    def draw(self):
        if self.door_progress <= 0.0:
            return
        x = camera.to_screen_x(M(ROOM_MIN_M))
        alpha = self.door_progress * (0.75 + 0.25 * math.sin(self.age * 5))
        BossRoom.door.opacify(alpha)
        h = camera.canvas_h
        tile = 64 * 1.6 * camera.scale
        y = 0.0
        while y < h:
            BossRoom.door.draw(x + 14 * camera.scale, y + tile / 2, 32 * 1.6 * camera.scale, tile)
            y += tile
        BossRoom.door.opacify(1.0)

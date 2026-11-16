from pico2d import load_image, get_time

from character import FEET_Y
from effects import frames
from enemy import Soldier
from world import screen_x, screen_y, overlap

CELL_W, CELL_H = 160, 128
SHEET_ROWS = 7
SCALE = 2.5
FEET_OFFSET = 51        # 프레임 중심에서 발까지의 거리 (스프라이트 픽셀)

MAX_HP = 20
PHASE2_HP = MAX_HP // 2
MAX_MINIONS = 2         # 이 수 이상 살아 있으면 소환 대신 불덩이를 던진다

# 상태 -> (시트의 행, 프레임 수, 프레임당 시간, 반복 여부)
ANIMS = {
    'IDLE': (0, 8, 0.12, True),
    'SUMMON': (2, 13, 0.09, False),
    'CAST': (4, 17, 0.07, False),
    'DEATH': (6, 9, 0.14, False),
}
FLASH_ROW, FLASH_FRAME = 5, 1      # 맞았을 때 잠깐 보이는 하얀 실루엣
SUMMON_FRAME = 8        # 소환 모션에서 병사가 나타나는 프레임
CAST_FRAME = 11         # 시전 모션에서 불덩이가 날아가는 프레임

# 페이즈별 행동 순서와 행동 사이 휴식 시간
PATTERNS = {1: ['SUMMON', 'CAST', 'CAST'], 2: ['CAST', 'SUMMON', 'CAST', 'CAST']}
GAP = {1: 1.8, 2: 1.0}
FIREBALL_SPEED = {1: 7, 2: 10}


class Fireball:
    # 보스가 던지는 불덩이. 손 높이에서 출발해 가슴 높이로 내려오며 직선으로 날아간다
    CHEST_Y = FEET_Y + 35

    def __init__(self, game, wx, wy, direction, speed):
        self.game = game
        self.wx, self.wy = wx, wy
        self.dir = direction
        self.speed = speed
        self.frames = frames('frames/2_explosions_and_fire/fireball/standard/' + ('e' if direction == 1 else 'w'))
        self.start = get_time()
        self.dead = False

    def hitbox(self):
        return (self.wx - 22, self.wy - 20, self.wx + 22, self.wy + 20)

    def update(self):
        self.wx += self.dir * self.speed
        self.wy = max(Fireball.CHEST_Y, self.wy - self.speed * 0.5)
        boy = self.game.boy
        if overlap(self.hitbox(), boy.hurtbox()) and boy.take_hit(self.wx):
            self.dead = True
        elif abs(self.wx - boy.scroll_x) > 1400:
            self.dead = True

    def draw(self, boy):
        index = int((get_time() - self.start) / 0.06) % len(self.frames)
        size = 64 * 1.7 * boy.scale
        self.frames[index].draw(screen_x(boy, self.wx), screen_y(boy, self.wy), size, size)


class Necromancer:
    def __init__(self, game, wx):
        self.game = game
        self.wx = wx
        self.image = load_image('Necromancer_creativekind-Sheet.png')
        self.facing = -1        # 스프라이트는 왼쪽을 향해 시전하는 모습이 기본이다
        self.hp = MAX_HP
        self.state = 'DORMANT'  # 플레이어가 보스 방에 들어올 때까지 잠들어 있다
        self.anim_start = get_time()
        self.next_action = 0
        self.pattern_index = 0
        self.acted = False
        self.pending = []       # 예약된 추가 불덩이 발사 시각
        self.phase = 1
        self.flash_until = 0
        self.last_tag = None
        self.finished = False

    @property
    def active(self):
        return self.state not in ('DORMANT', 'DEATH')

    @property
    def alive(self):
        return self.state != 'DEATH'

    def wake(self):
        self.state = 'IDLE'
        self.anim_start = get_time()
        self.next_action = get_time() + 1.5

    def hurtbox(self):
        return (self.wx - 38, FEET_Y, self.wx + 38, FEET_Y + 130)

    def set_state(self, state):
        self.state = state
        self.anim_start = get_time()
        self.acted = False

    def anim_index(self):
        _row, count, frame_time, loop = ANIMS[self.state]
        index = int((get_time() - self.anim_start) / frame_time)
        return index % count if loop else index

    def take_damage(self, damage, from_x, tag):
        if not self.active or tag == self.last_tag:
            return False
        self.last_tag = tag
        self.hp -= damage
        self.flash_until = get_time() + 0.1     # 보스는 맞아도 행동이 끊기지 않고 깜빡이기만 한다
        self.game.add_effect('frames/1_combat/impact/standard/t1', self.wx, FEET_Y + 80,
                             scale=2.0, frame_time=0.04)
        if self.hp <= 0:
            self.set_state('DEATH')
            self.pending.clear()
            self.game.clear_minions()
        elif self.phase == 1 and self.hp <= PHASE2_HP:
            self.phase = 2
            self.game.add_effect('frames/3_magic/magic/standard/t1', self.wx, FEET_Y + 70,
                                 scale=3.0, frame_time=0.06)
        return True

    def update(self):
        now = get_time()
        if self.state == 'DORMANT':
            return

        if self.state == 'DEATH':
            if self.anim_index() >= ANIMS['DEATH'][1] and not self.finished:
                self.finished = True
                self.game.add_effect('frames/2_explosions_and_fire/explosion/standard/t1', self.wx, FEET_Y + 70,
                                     scale=4.0, frame_time=0.06)
            return

        self.fire_pending(now)

        if self.state == 'IDLE':
            if now >= self.next_action:
                self.start_action()
            return

        index = self.anim_index()
        if self.state == 'SUMMON' and index >= SUMMON_FRAME and not self.acted:
            self.acted = True
            self.summon()
        elif self.state == 'CAST' and index >= CAST_FRAME and not self.acted:
            self.acted = True
            self.cast()
        if index >= ANIMS[self.state][1]:
            self.set_state('IDLE')
            self.next_action = now + GAP[self.phase]

    def start_action(self):
        pattern = PATTERNS[self.phase]
        action = pattern[self.pattern_index % len(pattern)]
        self.pattern_index += 1
        if action == 'SUMMON' and self.game.minion_count() >= MAX_MINIONS:
            action = 'CAST'
        target_x = self.game.nearest_target_x(self.wx)
        self.facing = 1 if target_x > self.wx else -1
        self.set_state(action)

    def summon(self):
        # 보스 양옆에 포탈이 열리고 병사가 나온다
        for side in (-1, 1):
            x = self.wx + side * 170
            self.game.add_effect('frames/3_magic/portal/standard/t1', x, FEET_Y + 35,
                                 scale=1.2, frame_time=0.07)
            self.game.add_minion(Soldier(self.game, x, alerted=True))

    def cast(self):
        self.launch_fireball()
        if self.phase == 2:
            self.pending.append(get_time() + 0.35)

    def fire_pending(self, now):
        for t in list(self.pending):
            if now >= t:
                self.pending.remove(t)
                self.launch_fireball()

    def launch_fireball(self):
        direction = 1 if self.game.nearest_target_x(self.wx) > self.wx else -1
        self.facing = direction
        self.game.projectiles.append(
            Fireball(self.game, self.wx + direction * 70, FEET_Y + 95, direction, FIREBALL_SPEED[self.phase]))

    def draw(self, boy):
        if self.state == 'DORMANT':
            row, count, frame_time, loop = ANIMS['IDLE']
            index = 0
        else:
            row, count, frame_time, loop = ANIMS[self.state]
            index = min(self.anim_index(), count - 1)
        if get_time() < self.flash_until:
            row, index = FLASH_ROW, FLASH_FRAME
        flip = 'h' if self.facing == 1 else ''
        bottom = (SHEET_ROWS - 1 - row) * CELL_H
        self.image.clip_composite_draw(
            index * CELL_W, bottom, CELL_W, CELL_H, 0, flip,
            screen_x(boy, self.wx), screen_y(boy, FEET_Y + FEET_OFFSET * SCALE),
            CELL_W * SCALE * boy.scale, CELL_H * SCALE * boy.scale)

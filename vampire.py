import camera
import game_world
from enemy_attack import MeleeHit
from mob import Mob

PROWL_M = 8.0             # 이 거리 안에서 돌진 준비를 시작한다
WINDUP = 0.36             # 웅크리는 예고 시간 (초). 이때 멈춰서 몸을 낮춘다
CHARGE_M = 7.0            # 돌진 거리 (m)
CHARGE_TIME = 0.25        # 돌진에 걸리는 시간 (초) -> 24m/s
BITE_REACH_M = 1.6
DAMAGE = 1
RECOVER = 0.55            # 돌진이 끝난 뒤 숨 고르는 시간 (이때 무방비)
ATTACK_TIME = WINDUP + CHARGE_TIME + RECOVER


class Vampire(Mob):
    """흡혈귀 (vampire). 체력 3. 웅크려서 예고한 뒤 6m 를 돌진해 문다.

    - 돌진하는 방향은 웅크리기 시작할 때 정한다. 점프나 공중 대시로 피할 수 있다.
    - 분신을 향해 돌진하면 분신이 사라진다 (미끼로 낭비하게 만들 수 있다).
    - 돌진이 끝난 직후가 반격할 기회이다.
    """
    _base = 'Resources/vampire/enemies-vampire_'
    SHEETS = {'IDLE': (_base + 'idle.png', 6), 'WALK': (_base + 'movement.png', 8),
              'ATTACK': (_base + 'attack.png', 16), 'HURT': (_base + 'idle.png', 6),
              'STUN': (_base + 'idle.png', 6), 'DEAD': (_base + 'death.png', 14)}
    FRAME_W = FRAME_H = 32
    SCALE = 3.05              # 병사(2.7)와 같은 키로 보이도록 (흡혈귀 몸 16.3도트 x 3.05)
    HURT_TINT = True          # 맞으면 붉게 물든다 (병사와 같은 맞는 느낌)
    FOOT_OFFSET = 3
    HALF_WIDTH = 16.0         # 병사와 같은 판정
    HEIGHT = 48.0
    MAX_HP = 30
    WALK_SPEED_MPS = 3.8
    DETECT_M = 14.0
    ATTACK_TIME = ATTACK_TIME
    ATTACK_COOLDOWN = 0.8
    DEATH_TIME = 0.9
    images = None

    def __init__(self, x, player, facing=-1, y=0.0, bounds=None):
        super().__init__(x, player, facing, y, bounds)
        self.hit_spawned = False

    def frame_index(self):
        if self.state != 'ATTACK':
            return super().frame_index()
        # 16프레임: 웅크리기(앞 9) -> 돌진(다음 3) -> 일어서기(나머지)
        t = self.timer
        if t < WINDUP:
            return min(int(t / WINDUP * 9), 8)
        if t < WINDUP + CHARGE_TIME:
            return 9 + min(int((t - WINDUP) / CHARGE_TIME * 3), 2)
        return 12 + min(int((t - WINDUP - CHARGE_TIME) / RECOVER * 4), 3)

    def think(self, dt):
        if self.state == 'ATTACK':
            if WINDUP <= self.timer < WINDUP + CHARGE_TIME:
                if not self.hit_spawned:
                    self.hit_spawned = True
                    game_world.add_object(MeleeHit(self, BITE_REACH_M, DAMAGE, CHARGE_TIME), 2)
                self.x += self.facing * camera.meters(CHARGE_M) / CHARGE_TIME * dt
            if self.timer >= ATTACK_TIME:
                self.set_state('IDLE')
                self.cooldown = self.ATTACK_COOLDOWN
            return

        target = self.pick_target()
        if target is None:
            self.set_state('IDLE')
            return
        self.facing = 1 if target.x > self.x else -1
        dist = abs(target.x - self.x)
        if dist <= camera.meters(PROWL_M) and self.cooldown <= 0.0:
            self.set_state('ATTACK')
            self.hit_spawned = False
        elif dist > camera.meters(PROWL_M) * 0.6:
            self.set_state('WALK')
            self.x += self.facing * camera.meters(self.WALK_SPEED_MPS) * dt
        else:
            self.set_state('IDLE')

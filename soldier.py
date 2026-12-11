import camera
import game_framework
import game_world
from enemy_attack import MeleeHit
from mob import Mob

# ---- 능력치 (거리는 미터, 시간은 초) ----
ATTACK_RANGE_M = 2.0      # 이 거리 안이면 칼을 휘두른다
STOP_M = 1.6              # 이 거리까지만 다가간다 (겹치지 않게)
HIT_START = 0.22          # 칼이 닿는 순간 (4번째 프레임부터). 그전에는 준비 동작이라 점프로 피하거나 패링할 수 있다
HIT_LIFE = 0.15           # 판정이 유지되는 시간
ATTACK_REACH_M = 2.6      # 칼이 닿는 거리
ATTACK_DAMAGE = 1


class Soldier(Mob):
    """영혼 병사 (Soldier 1, 칼을 쓰는 근접 검사). 체력 3.

    쫓아가서 칼을 휘두른다. 분신이 감지 거리 안에 있으면 분신을 먼저 노린다(미끼).
    칼이 닿기 전 준비 동작(0.3초) 동안 패링하면 병사가 멍해지고 혼 +1.
    쓰러지면 혼 구슬을 떨어뜨린다.
    """
    _base = 'Resources/Soldier_clean/Soldier_'      # 발 밑 그림자를 지운 그림
    SHEETS = {'IDLE': (_base + 'Idle.png', 6), 'WALK': (_base + 'Walk.png', 8),
              'ATTACK': (_base + 'Attack01.png', 6), 'HURT': (_base + 'Hurt.png', 4),
              'STUN': (_base + 'Hurt.png', 4), 'DEAD': (_base + 'Death.png', 4)}
    MAX_HP = 30
    WALK_SPEED_MPS = 3.4
    DETECT_M = 16.0
    ATTACK_TIME = 0.60
    ATTACK_COOLDOWN = 0.75
    images = None

    def __init__(self, x, player, facing=-1, y=0.0, bounds=None):
        super().__init__(x, player, facing, y, bounds)
        self.hit_spawned = False          # 이번 베기에서 판정을 이미 만들었는지

    def think(self, dt):
        if self.state == 'ATTACK':
            if not self.hit_spawned and self.timer >= HIT_START:
                self.hit_spawned = True
                game_world.add_object(MeleeHit(self, ATTACK_REACH_M, ATTACK_DAMAGE, HIT_LIFE), 2)
            if self.timer >= self.ATTACK_TIME:
                self.set_state('IDLE')
                self.cooldown = self.ATTACK_COOLDOWN
            return

        target = self.pick_target()
        if target is None:
            self.set_state('IDLE')
            return
        self.facing = 1 if target.x > self.x else -1
        dist = abs(target.x - self.x)
        if dist <= camera.meters(ATTACK_RANGE_M) and self.cooldown <= 0.0:
            self.set_state('ATTACK')
            self.hit_spawned = False
        elif dist > camera.meters(STOP_M):
            self.set_state('WALK')
            self.x += self.facing * camera.meters(self.WALK_SPEED_MPS) * dt
        else:
            self.set_state('IDLE')        # 가까이 왔지만 아직 공격 대기 중

import camera
import game_world
from enemy_attack import MeleeHit
from mob import Mob

ATTACK_RANGE_M = 2.6      # 이 거리 안이면 휘두른다
STOP_M = 2.2              # 이 거리까지만 다가간다
HIT_START = 0.60          # 낫이 닿는 순간 (7번째 프레임). 그 전의 멈칫하는 동작이 패링 기회
HIT_LIFE = 0.18
REACH_M = 3.0
DAMAGE = 1
RECOIL_PX = 10.0          # 정면 공격을 막아낼 때 뒤로 밀리는 거리 (월드 픽셀)


class HeavySoldier(Mob):
    """중갑병 (skeleton). 체력 5. 정면에서 오는 마법탄은 튕겨 내고, 옆이나 뒤에서 맞아야 피해를 입는다.

    - 막는 것: 정면에서 날아오는 마법 평타(bolt).
    - 통하는 것: 측면 · 후방 공격, 푸른 화염의 폭발, 반격 파동, 공중 대시. 분신으로 시선을 끈 뒤 뒤를 잡는 게 정석이다.
    - 크게 휘두르기 전에 멈칫하므로(0.7초) 패링하기 좋다. 패링하면 멍해진다.
    """
    _base = 'Resources/skeleton/enemies-skeleton1_'
    SHEETS = {'IDLE': (_base + 'idle.png', 6), 'WALK': (_base + 'movement.png', 10),
              'ATTACK': (_base + 'attack.png', 9), 'HURT': (_base + 'idle.png', 6),
              'STUN': (_base + 'idle.png', 6), 'DEAD': (_base + 'death.png', 17)}
    FRAME_W = FRAME_H = 32
    SCALE = 3.3               # 병사(2.7)와 같은 키로 보이도록 (해골 몸 15.3도트 x 3.3)
    FOOT_OFFSET = 3
    HALF_WIDTH = 16.0         # 병사와 같은 판정
    HEIGHT = 48.0
    MAX_HP = 50
    HURT_TINT = True          # 맞으면 붉게 물든다 (병사와 같은 맞는 느낌)
    WALK_SPEED_MPS = 2.3
    ATTACK_TIME = 1.10
    ATTACK_COOLDOWN = 1.0
    DEATH_TIME = 1.0
    images = None

    def __init__(self, x, player, facing=-1, y=0.0, bounds=None):
        super().__init__(x, player, facing, y, bounds)
        self.hit_spawned = False

    def blocks(self, group, source):
        """정면에서 날아온 마법탄이면 막는다. facing 쪽이 앞이고, 탄이 그쪽에서 이쪽으로 오면 정면이다."""
        if group != 'bolt:enemy':
            return False
        return getattr(source, 'dir_x', 0.0) * self.facing < 0.0

    def on_blocked(self, source):
        self.x -= self.facing * RECOIL_PX             # 튕겨 내며 살짝 밀린다

    def think(self, dt):
        if self.state == 'ATTACK':
            if not self.hit_spawned and self.timer >= HIT_START:
                self.hit_spawned = True
                game_world.add_object(MeleeHit(self, REACH_M, DAMAGE, HIT_LIFE), 2)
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
            self.set_state('IDLE')

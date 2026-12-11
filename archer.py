import camera
import game_world
import sound
from enemy_attack import EnemyArrow
from mob import Mob

KEEP_MIN_M = 8.0          # 목표와 이보다 가까우면 뒤로 물러난다
KEEP_MAX_M = 12.0         # 이보다 멀면 다가간다. 그 사이에서 멈춰 서서 쏜다
RELEASE_TIME = 0.55       # 시위를 당기기 시작해서 화살이 나가기까지 (7번째 프레임). 그 전에 패링하면 쏘지 못한다
AIM_HEIGHT = 34.0         # 화살이 나가는 높이 (발에서, 월드 픽셀)
TARGET_HEIGHT = 30.0      # 목표의 가슴 높이 (발에서)


class Archer(Mob):
    """궁수 (Soldier 3, 활을 쏘는 원거리 병사). 체력 2.

    8~12m 거리를 유지하며 화살을 쏜다. 화살은 패링할 수 있고, 시위를 당기는 동안 가까이 가서 칠 수도 있다.
    shoot_interval 을 늘리면 천천히 쏜다 (패링 연습용 첫 방은 3초).
    """
    _base = 'Resources/Soldier_clean/Soldier_'
    SHEETS = {'IDLE': (_base + 'Idle.png', 6), 'WALK': (_base + 'Walk.png', 8),
              'ATTACK': (_base + 'Attack03.png', 9), 'HURT': (_base + 'Hurt.png', 4),
              'STUN': (_base + 'Hurt.png', 4), 'DEAD': (_base + 'Death.png', 4)}
    MAX_HP = 20
    WALK_SPEED_MPS = 2.2
    DETECT_M = 18.0
    ATTACK_TIME = 0.90
    ATTACK_COOLDOWN = 1.3
    images = None

    def __init__(self, x, player, facing=-1, y=0.0, bounds=None, shoot_interval=1.3):
        super().__init__(x, player, facing, y, bounds)
        self.shoot_interval = shoot_interval
        self.cooldown = 0.6               # 처음 눈에 띄고 바로 쏘지 않는다
        self.released = False
        self.aim = (1.0, 0.0)             # 시위를 당기기 시작할 때 정한 방향

    def get_parried(self):
        super().get_parried()
        self.cooldown = self.shoot_interval

    def think(self, dt):
        if self.state == 'ATTACK':
            if not self.released and self.timer >= RELEASE_TIME:
                self.released = True
                sound.play('arrow')
                game_world.add_object(EnemyArrow(self.x + self.facing * 31.0, self.y + AIM_HEIGHT, *self.aim), 2)
            if self.timer >= self.ATTACK_TIME:
                self.set_state('IDLE')
                self.cooldown = self.shoot_interval
            return

        target = self.pick_target()
        if target is None:
            self.set_state('IDLE')
            return
        self.facing = 1 if target.x > self.x else -1
        dist = abs(target.x - self.x)
        speed = camera.meters(self.WALK_SPEED_MPS) * dt
        if self.stationary:
            far = dist > camera.meters(self.DETECT_M)       # 제자리에서 사거리 안이면 쏜다
            if not far and self.cooldown <= 0.0:
                self.set_state('ATTACK')
                self.released = False
                ty = getattr(target, 'y', 0.0) + TARGET_HEIGHT
                self.aim = (target.x - (self.x + self.facing * 31.0), ty - (self.y + AIM_HEIGHT))
            else:
                self.set_state('IDLE')
        elif dist < camera.meters(KEEP_MIN_M):
            self.set_state('WALK')
            self.x -= self.facing * speed             # 뒤로 물러난다
        elif dist > camera.meters(KEEP_MAX_M):
            self.set_state('WALK')
            self.x += self.facing * speed
        elif self.cooldown <= 0.0:
            self.set_state('ATTACK')
            self.released = False
            ty = getattr(target, 'y', 0.0) + TARGET_HEIGHT
            self.aim = (target.x - (self.x + self.facing * 31.0), ty - (self.y + AIM_HEIGHT))
        else:
            self.set_state('IDLE')

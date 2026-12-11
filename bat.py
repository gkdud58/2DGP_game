import math
import random

from pico2d import load_image

import camera
import game_framework
import level
import sound
from clone import Clone
from enemy_attack import MeleeHit
from mob import Mob

# ---- 능력치 (거리는 미터, 시간은 초) ----
HOVER_HEIGHT_M = (2.0, 4.6)    # 날아다니는 높이 범위 (발 기준)
ORBIT_M = 6.5                  # 목표 둘레에서 좌우로 왔다 갔다 하는 폭
FLY_SPEED_MPS = 6.0            # 떠다니는 최고 속도
WINDUP = 0.45                  # 덮치기 전에 몸을 움츠리는 시간 (패링 · 피하기 기회)
DIVE_TIME = 0.50
DIVE_SPEED_MPS = 15.0
RECOVER = 0.50
ATTACK_TOTAL = WINDUP + DIVE_TIME + RECOVER
DIVE_RANGE_M = 14.0            # 이 거리 안에서만 덮친다
BITE_REACH_M = 1.0
DAMAGE = 1


class Bat(Mob):
    """박쥐 (Bat 리소스). 체력 2. 공중을 날아다니며 목표 둘레를 맴돌다가, 몸을 움츠린 뒤 목표를 향해 덮친다.

    - 분신이 있으면 분신을 먼저 노린다. 감지 거리 제한 없이 늘 목표를 쫓는다.
    - 덮치기 전 움츠리는 동안 마법이나 패링으로 막을 수 있다. 덮치는 몸에 맞으면 피해를 입는다.
    - 쓰러지면 땅으로 떨어진다.
    """
    _base = 'Resources/Bat/'
    SHEETS = {'IDLE': (_base + 'fly.png', 11), 'WALK': (_base + 'fly.png', 11),
              'ATTACK': (_base + 'attack.png', 11), 'HURT': (_base + 'hurt.png', 3),
              'STUN': (_base + 'hurt.png', 3), 'DEAD': (_base + 'death.png', 4)}
    FRAME_W = FRAME_H = 87
    SCALE = 1.1
    HALF_WIDTH = 26.0
    HEIGHT = 32.0
    MAX_HP = 20
    WALK_SPEED_MPS = FLY_SPEED_MPS
    LEASH_M = 10000.0
    DETECT_M = 10000.0
    HURT_TIME = 0.30
    STUN_TIME = 1.0
    DEATH_TIME = 0.5
    LINGER_TIME = 0.8
    IDLE_FPS = WALK_FPS = 14.0
    ATTACK_TIME = ATTACK_TOTAL
    ATTACK_COOLDOWN = 2.4
    images = None

    def __init__(self, x, player, facing=-1, y=None, bounds=None):
        super().__init__(x, player, facing, camera.meters(2.6) if y is None else y, bounds)
        self.vx = self.vy = 0.0
        self.phase = random.uniform(0.0, math.tau)
        self.age = random.uniform(0.0, 5.0)
        self.cooldown = random.uniform(1.0, 2.2)
        self.dive_dir = (1.0, 0.0)
        self.bite_spawned = False
        self.fall_speed = 0.0

    def pick_target(self):
        """분신이 있으면 분신, 없으면 주인공 (거리 제한 없음). 주인공이 쓰러졌으면 None."""
        if Clone.current is not None:
            return Clone.current
        return None if self.player.dead else self.player

    def target_center(self, target):
        return target.x, target.y + target.BODY_HEIGHT / 2

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        if self.state == 'DEAD':                      # 쓰러진 박쥐는 땅으로 떨어진다
            self.fall_speed += camera.meters(30.0) * dt
            self.y = max(0.0, self.y - self.fall_speed * dt)
        super().update()
        if self.state != 'DEAD':
            low, high = camera.meters(HOVER_HEIGHT_M[0] - 1.2), camera.meters(HOVER_HEIGHT_M[1] + 2.0)
            self.y = max(low, min(high, self.y))      # 땅에 박거나 천장을 넘지 않는다

    def steer(self, goal_x, goal_y, dt, speed_mps):
        """목표 지점을 향해 부드럽게 가속한다."""
        want_x = max(-1.0, min(1.0, (goal_x - self.x) / camera.meters(3.0))) * camera.meters(speed_mps)
        want_y = max(-1.0, min(1.0, (goal_y - self.y) / camera.meters(2.0))) * camera.meters(speed_mps)
        k = min(1.0, 3.0 * dt)
        self.vx += (want_x - self.vx) * k
        self.vy += (want_y - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt

    def think(self, dt):
        target = self.pick_target()
        if target is None:
            self.steer(self.x, camera.meters(3.0), dt, FLY_SPEED_MPS * 0.5)
            self.set_state('IDLE')
            return
        tx, ty = self.target_center(target)
        self.facing = 1 if tx > self.x else -1

        if self.state == 'ATTACK':
            t = self.timer
            if t < WINDUP:                            # 몸을 움츠리며 제자리에서 겨눈다
                self.steer(self.x, self.y, dt, 0.5)
                self.dive_dir = self.aim(tx, ty)
            elif t < WINDUP + DIVE_TIME:              # 겨눈 방향으로 곧장 덮친다
                if not self.bite_spawned:
                    self.bite_spawned = True
                    sound.play('swing')
                    game_world_add(MeleeHit(self, BITE_REACH_M, DAMAGE, DIVE_TIME, around=True))
                speed = camera.meters(DIVE_SPEED_MPS) * dt
                self.x += self.dive_dir[0] * speed
                self.y += self.dive_dir[1] * speed
                self.vx, self.vy = self.dive_dir[0] * camera.meters(DIVE_SPEED_MPS), self.dive_dir[1] * camera.meters(DIVE_SPEED_MPS)
            else:                                     # 덮친 뒤 숨을 고르며 다시 떠오른다
                self.steer(self.x, camera.meters(3.2), dt, FLY_SPEED_MPS)
            if t >= ATTACK_TOTAL:
                self.set_state('IDLE')
                self.cooldown = self.ATTACK_COOLDOWN + random.uniform(0.0, 1.2)
            return

        # 떠다니기: 목표 둘레를 좌우로 맴돌며 위아래로 출렁인다
        self.set_state('WALK')
        goal_x = tx + math.sin(self.age * 0.9 + self.phase) * camera.meters(ORBIT_M)
        lo, hi = HOVER_HEIGHT_M
        goal_y = camera.meters(lo + (hi - lo) * (0.5 + 0.5 * math.sin(self.age * 1.7 + self.phase * 1.3)))
        self.steer(goal_x, goal_y, dt, FLY_SPEED_MPS)
        dist = abs(tx - self.x)
        if self.cooldown <= 0.0 and dist <= camera.meters(DIVE_RANGE_M):
            self.set_state('ATTACK')
            self.bite_spawned = False

    def aim(self, tx, ty):
        dx, dy = tx - self.x, ty - self.y
        length = math.hypot(dx, dy) or 1.0
        return dx / length, dy / length

    def blocks(self, group, source):
        return False

    # ---- 그리기: 박쥐는 발이 아니라 몸 가운데를 기준으로 그린다 ----
    def draw(self):
        size = self.FRAME_W * self.SCALE * camera.scale
        flip = 'h' if self.facing < 0 else ''                     # 원본은 오른쪽을 본다
        bob = math.sin(self.age * 6.0) * 2.0 if self.state in ('IDLE', 'WALK') else 0.0
        image = type(self).images[self.state]
        image.opacify(self.fade)
        image.clip_composite_draw(
            self.frame_index() * self.FRAME_W, 0, self.FRAME_W, self.FRAME_H, 0, flip,
            camera.to_screen_x(self.x), camera.to_screen_y(self.y + self.HEIGHT / 2 + bob), size, size)
        image.opacify(1.0)


def game_world_add(obj):
    import game_world
    game_world.add_object(obj, 2)

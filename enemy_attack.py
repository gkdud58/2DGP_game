from pico2d import load_image

import camera
import game_framework
import game_world

ORB_SPEED_MPS = 12.0      # 날아가는 속도 (m/s)
ORB_RANGE_M = 29.0        # 이 거리까지 가면 사라진다 (m)
ORB_HALF = 14.0           # 판정 반크기
ORB_FPS = 12.0
ORB_DAMAGE = 1


class EnemyOrb:
    """적이 쏘는 투사체(훈련용). 패링으로 막을 수 있고, 분신에 맞으면 분신이 대신 맞는다.

    그룹: 'parry:enemy_attack'(패링에 막힘), 'enemy_attack:clone'(분신에 맞음),
          'enemy_attack:player'(주인공에 맞음)
    """
    images = None
    damage = ORB_DAMAGE

    def __init__(self, x, y, direction):
        if EnemyOrb.images is None:
            EnemyOrb.images = [load_image(f'Resources/fireball/{i:02d}.png') for i in range(1, 7)]
        self.x, self.y = x, y             # y는 바닥에서의 높이(중심)
        self.dir = direction
        self.travelled = 0.0
        self.age = 0.0
        game_world.add_collision_pair('parry:enemy_attack', None, self)
        game_world.add_collision_pair('enemy_attack:clone', self, None)
        game_world.add_collision_pair('enemy_attack:player', self, None)

    def update(self):
        dt = game_framework.frame_time
        self.age += dt
        step = camera.meters(ORB_SPEED_MPS) * dt
        self.x += self.dir * step
        self.travelled += step
        if self.travelled >= camera.meters(ORB_RANGE_M):
            game_world.remove_object(self)

    def get_bb(self):
        return (self.x - ORB_HALF, self.y - ORB_HALF,
                self.x + ORB_HALF, self.y + ORB_HALF)

    # ---- 맞았을 때 ----
    def on_parried(self):
        game_world.remove_object(self)

    def hit_target(self):
        game_world.remove_object(self)

    def handle_collision(self, group, other):
        if group == 'enemy_attack:player':
            if other.invincible or other.parrying:
                return                    # 혼 가르기 중이거나 패링 중이면 맞지 않는다
            # TODO: 주인공 체력 시스템이 생기면 여기서 other 에게 ORB_DAMAGE 를 준다
            game_world.remove_object(self)

    def draw(self):
        image = EnemyOrb.images[int(self.age * ORB_FPS) % len(EnemyOrb.images)]
        size = 64 * 0.9 * camera.scale
        # 원본 그림은 오른쪽으로 날아간다
        image.composite_draw(0, 'h' if self.dir < 0 else '',
                             camera.to_screen_x(self.x), camera.to_screen_y(self.y), size, size)

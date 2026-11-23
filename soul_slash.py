from pico2d import load_image

import camera
import game_framework
import game_world
from clone import Clone
from skill import Skill

DASH_DAMAGE = 2           # 지나간 길에 있는 적에게 주는 피해
TRAIL_HALF_WIDTH = 28.0   # 대시 판정 반너비 (배경 원본 픽셀)
GHOST_INTERVAL = 0.02     # 잔상을 남기는 간격 (초)
GHOST_LIFE = 0.30         # 잔상이 사라지는 데 걸리는 시간 (초)
GHOST_ALPHA = 0.5
DASH_FRAME = 2            # 대시 중 보여주는 프레임 (점프 프레임과 같다)


class SoulSlashTrail:
    """혼 가르기가 지나간 길. 대시하는 동안 판정을 이어 붙이고, 잔상을 남긴다."""
    image = None
    damage = DASH_DAMAGE
    slowmo = 0.0

    def __init__(self, owner, clone):
        if SoulSlashTrail.image is None:
            SoulSlashTrail.image = load_image('Resources/effect/clone_sheet.png')
        self.owner = owner
        self.clone = clone
        self.prev_x, self.prev_y = owner.x, owner.y
        self.bb = (owner.x, owner.y, owner.x, owner.y)
        self.ghosts = []              # [x, y, 바라보는 방향, 나이]
        self.ghost_timer = 0.0
        self.active = True
        game_world.add_collision_pair('dash:enemy', self, None)

    def update(self):
        dt = game_framework.frame_time
        if self.active:
            x, y = self.owner.x, self.owner.y
            # 이전 위치에서 지금 위치까지 쓸고 지나간 상자 (빠르게 움직여도 적을 건너뛰지 않는다)
            self.bb = (min(self.prev_x, x) - TRAIL_HALF_WIDTH, min(self.prev_y, y),
                       max(self.prev_x, x) + TRAIL_HALF_WIDTH,
                       max(self.prev_y, y) + self.owner.BODY_HEIGHT)
            self.prev_x, self.prev_y = x, y

            self.ghost_timer += dt
            if self.ghost_timer >= GHOST_INTERVAL:
                self.ghost_timer = 0.0
                self.ghosts.append([x, y, self.owner.face_dir, 0.0])

            if self.owner.state != 'DASH':        # 도착했다: 분신은 소모된다
                self.active = False
                game_world.remove_collision_object(self)
                self.clone.vanish()

        for ghost in self.ghosts:
            ghost[3] += dt
        self.ghosts = [g for g in self.ghosts if g[3] < GHOST_LIFE]
        if not self.active and not self.ghosts:
            game_world.remove_object(self)

    def get_bb(self):
        return self.bb

    def handle_collision(self, group, other):
        pass

    def draw(self):
        size = 64 * camera.scale
        for x, y, face_dir, age in self.ghosts:
            SoulSlashTrail.image.opacify(GHOST_ALPHA * (1.0 - age / GHOST_LIFE))
            SoulSlashTrail.image.clip_composite_draw(
                DASH_FRAME * 32, 0, 32, 32, 0, 'h' if face_dir < 0 else '',
                camera.to_screen_x(x), camera.to_screen_y(y + 32), size, size)
        SoulSlashTrail.image.opacify(1.0)


class SoulSlashSkill(Skill):
    """E 혼 가르기: 분신 위치로 빠르게 날아간다. 이동 중 무적, 경로의 적에게 피해 2. 분신은 사라진다."""
    name = '혼 가르기'
    key = 'E'
    cooldown = 0.8

    def can_use(self, owner):
        return (super().can_use(owner) and Clone.current is not None
                and owner.state != 'DASH')

    def activate(self, owner):
        clone = Clone.current
        owner.start_dash(clone.x, clone.y)
        game_world.add_object(SoulSlashTrail(owner, clone), 2)

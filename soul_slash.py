import camera
import game_world
from dash_trail import SoulSlashTrail
from skill import Skill

PLAIN_DASH_M = 6.0        # 대시 거리 (미터)


class SoulSlashSkill(Skill):
    """Shift 대시(혼 가르기): A/D 방향(안 누르면 바라보는 쪽)으로 6m 날아간다.

    이동 중 무적이고, 지나간 길의 적에게 피해 2를 준다. 분신과는 상관없이 항상 같은 대시다.
    (분신으로 돌아가는 것은 E 를 한 번 더 누른다 - clone.py)
    """
    name = '혼 가르기'
    key = 'Shift'
    cooldown = 0.8

    def can_use(self, owner):
        return super().can_use(owner) and owner.state != 'DASH'

    def activate(self, owner):
        direction = owner.dir if owner.dir != 0 else owner.face_dir
        target_x = owner.x + direction * camera.meters(PLAIN_DASH_M)
        target_y = owner.y                    # 높이는 그대로 (공중에서 쓰면 공중에서 옆으로 날아간다)
        owner.start_dash(target_x, target_y)
        game_world.add_object(SoulSlashTrail(owner, None), 2)

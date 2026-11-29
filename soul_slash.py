import camera
import sound
import game_world
from dash_trail import SoulSlashTrail
from skill import Skill

PLAIN_DASH_M = 6.0        # 대시 거리 (미터)


class SoulSlashSkill(Skill):
    """공중 대시: 점프 중 Space 를 한 번 더 누르면 A/D 방향(안 누르면 바라보는 쪽)으로 6m 날아간다.

    이동 중 무적이고, 지나간 길의 적에게 피해 2를 준다. 한 번 점프에 한 번만 쓸 수 있다(착지하면 초기화).
    분신과는 상관없이 항상 같은 대시다. (분신으로 돌아가는 것은 Q 를 한 번 더 누른다 - clone.py)
    """
    name = '공중 대시'
    key = 'Air'
    cooldown = 0.0            # 쿨타임 대신 "점프당 한 번" 으로 제한한다

    def can_use(self, owner):
        return (super().can_use(owner) and owner.state == 'JUMP' and owner.jumped
                and not owner.air_dash_used)

    def activate(self, owner):
        direction = owner.dir if owner.dir != 0 else owner.face_dir
        target_x = owner.x + direction * camera.meters(PLAIN_DASH_M)
        target_y = owner.y                    # 높이는 그대로 (공중에서 쓰면 공중에서 옆으로 날아간다)
        owner.air_dash_used = True
        sound.play('dash')
        owner.start_dash(target_x, target_y)
        game_world.add_object(SoulSlashTrail(owner, None), 2)

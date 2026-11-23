import game_framework


class Skill:
    """모든 스킬의 부모 클래스.

    스킬 객체는 '언제 쓸 수 있는가(쿨타임, 혼 소모)'만 관리하고,
    실제로 화면에 나오는 것(분신, 투사체, 파동)은 별도의 게임 오브젝트 클래스가 맡는다.
    자식 클래스는 activate()만 구현하면 된다.
    """
    name = ''
    key = ''              # HUD에 표시할 입력
    cooldown = 0.0        # 재사용 대기 시간 (초)
    soul_cost = 0         # 소모하는 혼 구슬 개수

    def __init__(self):
        self.timer = 0.0  # 남은 재사용 대기 시간

    def update(self):
        self.timer = max(0.0, self.timer - game_framework.frame_time)

    def cooldown_ratio(self):
        """남은 대기 시간 비율 (1 = 방금 씀, 0 = 사용 가능). HUD용."""
        return self.timer / self.cooldown if self.cooldown > 0.0 else 0.0

    def can_use(self, owner):
        return self.timer <= 0.0 and owner.souls >= self.soul_cost

    def use(self, owner):
        if not self.can_use(owner):
            return False
        owner.souls -= self.soul_cost
        self.timer = self.cooldown
        self.activate(owner)
        return True

    def activate(self, owner):
        raise NotImplementedError

"""플레이어가 적에게 입힌 피해량을 맞은 자리에 숫자로 띄운다 (위로 떠오르며 사라진다).

피해가 클수록 숫자가 크고 붉어진다: 10 흰색 · 20 노란색 · 30 이상 주황색(큼). 막혀서 피해가 없으면 회색 0.
"""
import random

import camera
import fonts
import game_framework
import game_world

LIFE = 0.55               # 숫자가 보이는 시간 (초)
RISE_PX = 28.0            # 이 시간 동안 떠오르는 높이 (월드 픽셀)


class DamageText:
    def __init__(self, x, y, amount):
        self.x = x + random.uniform(-10.0, 10.0)
        self.y = y
        self.text = str(int(amount)) if float(amount).is_integer() else f'{amount:.1f}'
        if amount <= 0:                                               # 막혔다
            self.color, self.size = (150, 158, 180), 0.024
        elif amount >= 30:
            self.color, self.size = (255, 150, 70), 0.0375
        elif amount >= 20:
            self.color, self.size = (255, 224, 110), 0.030
        else:
            self.color, self.size = (240, 244, 255), 0.024
        self.age = 0.0

    def update(self):
        self.age += game_framework.real_frame_time
        if self.age >= LIFE:
            game_world.remove_object(self)

    def draw(self):
        k = self.age / LIFE
        rise = RISE_PX * (1.0 - (1.0 - k) ** 2)                       # 처음에 빠르게 솟았다가 느려진다
        fade = 1.0 if k < 0.45 else max(0.0, 1.0 - (k - 0.45) / 0.55)
        font, size = fonts.get(camera.canvas_h * self.size)
        x = camera.to_screen_x(self.x) - fonts.measure(font, self.text) / 2
        y = camera.to_screen_y(self.y + rise)
        o = max(1, size // 10)
        dark = tuple(int(c * fade) for c in (6, 8, 20))
        for dx, dy in ((-o, 0), (o, 0), (0, -o), (0, o), (o, o), (-o, -o)):    # 테두리 (어두운 배경 위에서도 또렷하게)
            font.draw(x + dx, y + dy, self.text, dark)
        font.draw(x, y, self.text, tuple(int(c * fade) for c in self.color))


def spawn(x, y, amount):
    """월드 좌표 (x, 바닥에서의 높이 y) 에 피해량 숫자를 띄운다. amount 가 0 이면 막혔다는 뜻의 회색 0."""
    game_world.add_object(DamageText(x, y, amount), 2)

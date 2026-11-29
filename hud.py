from pico2d import load_image, load_font

import camera
import game_framework
from character import MAX_SOULS, MAX_HP

VESSEL_SRC = 128.0        # 그릇 그림 크기 (px)
VESSEL_BOTTOM = 14.0      # 그림에서 그릇 안쪽 아래 끝 (px, 아래가 0)
VESSEL_TOP = 114.0        # 그림에서 그릇 안쪽 위 끝
VESSEL_FILL_SPEED = 1.6   # 채워지고 줄어드는 속도 (그릇 전체 대비 초당 비율)


def hud_metrics():
    """화면 왼쪽 위 HUD 배치: 그릇 크기, 그릇 중심 좌표."""
    size = camera.canvas_h * 0.13
    return size, camera.canvas_w * 0.02 + size / 2, camera.canvas_h - camera.canvas_h * 0.025 - size / 2


class SoulGauge:
    """화면 왼쪽 위의 혼 게이지. 물병(그릇)에 푸른 혼이 차오르는 모양이고, 가진 혼 구슬 수에 맞춰 부드럽게 오르내린다."""
    back = fill = front = None

    def __init__(self, owner):
        if SoulGauge.back is None:
            SoulGauge.back = load_image('Resources/ui/vessel_back.png')
            SoulGauge.fill = load_image('Resources/ui/vessel_fill.png')
            SoulGauge.front = load_image('Resources/ui/vessel_front.png')
        self.owner = owner
        self.level = owner.souls / MAX_SOULS          # 지금 그려지는 높이 (0~1)

    def update(self):
        goal = self.owner.souls / MAX_SOULS
        step = VESSEL_FILL_SPEED * game_framework.frame_time
        self.level += max(-step, min(step, goal - self.level))

    def draw(self):
        size, cx, cy = hud_metrics()
        k = size / VESSEL_SRC
        SoulGauge.back.draw(cx, cy, size, size)
        level_px = VESSEL_BOTTOM + (VESSEL_TOP - VESSEL_BOTTOM) * self.level
        if self.level > 0.0:
            bottom = cy - size / 2
            SoulGauge.fill.clip_draw(0, 0, int(VESSEL_SRC), max(1, int(level_px)),
                                     cx, bottom + level_px * k / 2, size, level_px * k)
        SoulGauge.front.draw(cx, cy, size, size)


class HeartBar:
    """혼 게이지 그릇 오른쪽의 체력 하트. 남은 체력만큼 붉은 하트가 켜진다."""
    full = None
    empty = None

    def __init__(self, owner):
        if HeartBar.full is None:
            HeartBar.full = load_image('Resources/ui/heart.png')
            HeartBar.empty = load_image('Resources/ui/heart_empty.png')
        self.owner = owner

    def update(self):
        pass

    def draw(self):
        vessel, vx, vy = hud_metrics()
        size = vessel * 0.42
        gap = size * 1.05
        x0 = vx + vessel / 2 + size * 0.2 + size / 2
        y = vy + vessel * 0.12                         # 그릇 윗부분 높이에 맞춘다
        for i in range(MAX_HP):
            image = HeartBar.full if i < self.owner.hp else HeartBar.empty
            image.draw(x0 + i * gap, y, size * 15 / 16, size * 13 / 16)


class GameOverBanner:
    """체력이 0이 되면 화면을 어둡게 하고 패배 문구와 재시작 안내를 보여준다."""
    shade = None
    font_big = None
    font_small = None
    font_ko = None

    def __init__(self, owner):
        if GameOverBanner.shade is None:
            GameOverBanner.shade = load_image('Resources/ui/dark.png')
            GameOverBanner.font_big = load_font('Resources/font/ENCR10B.TTF', max(20, int(camera.canvas_h * 0.09)))
        self.owner = owner

    def update(self):
        pass

    def draw(self):
        if not self.owner.dead:
            return
        w, h = camera.canvas_w, camera.canvas_h
        GameOverBanner.shade.draw(w / 2, h / 2, w, h)
        GameOverBanner.font_big.draw(w / 2 - h * 0.09 * 0.6 * 3, h * 0.5, 'Press R', (230, 235, 255))

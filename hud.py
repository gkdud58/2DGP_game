from pico2d import load_image

import camera
import fonts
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

    def __init__(self, owner):
        if GameOverBanner.shade is None:
            GameOverBanner.shade = load_image('Resources/ui/dark.png')
            GameOverBanner.font_big, _ = fonts.get(camera.canvas_h * 0.07)
        self.owner = owner

    def update(self):
        pass

    def draw(self):
        if not self.owner.dead:
            return
        w, h = camera.canvas_w, camera.canvas_h
        GameOverBanner.shade.draw(w / 2, h / 2, w, h)
        font, size = fonts.get(h * 0.07)
        font.draw(w / 2 - fonts.text_width('Press R', size) / 2, h * 0.5, 'Press R', (230, 235, 255))


def boss_max_hp():
    from boss import MAX_HP as BOSS_MAX_HP        # boss.py 가 hud.py 를 불러오므로 쓸 때 불러온다 (순환 방지)
    return float(BOSS_MAX_HP)


class BossBar:
    """보스 체력바 (화면 아래 가운데). 이름 옆에 남은 사슬 개수가 붙는다. 보스전이 시작된 뒤에만 보인다."""
    pixels = None

    def __init__(self, room):
        if BossBar.pixels is None:
            BossBar.pixels = {name: load_image(f'Resources/ui/{name}.png') for name in ('dark', 'red', 'gray', 'blue')}
        self.room = room

    def update(self):
        pass

    def draw(self):
        room = self.room
        if room.state != 'FIGHT':
            return
        boss = room.boss
        w, h = camera.canvas_w, camera.canvas_h
        bar_w, bar_h = w * 0.42, h * 0.022
        cx, cy = w / 2, h * 0.065
        BossBar.pixels['dark'].draw(cx, cy, bar_w + 6, bar_h + 6)
        ratio = max(0.0, boss.hp / boss_max_hp())
        if ratio > 0.0:
            BossBar.pixels['red'].draw(cx - bar_w / 2 + bar_w * ratio / 2, cy, bar_w * ratio, bar_h)
        if not boss.vulnerable() and boss.is_alive():
            BossBar.pixels['gray'].draw(cx, cy, bar_w, bar_h * 0.35)      # 사슬 보호 중: 막대 위에 회색 줄
        font, _ = fonts.get(h * 0.026)
        font.draw(cx - bar_w / 2, cy + bar_h + h * 0.022, 'NECROMANCER', (235, 205, 215))
        pip = h * 0.02
        for i in range(3):                                               # 사슬 개수
            image = BossBar.pixels['red'] if i < boss.chains else BossBar.pixels['dark']
            image.draw(cx + bar_w / 2 - (2 - i) * pip * 1.5 - pip / 2, cy + bar_h + h * 0.024, pip, pip)


class EndingBanner:
    """보스를 쓰러뜨려 게임을 끝냈을 때 나오는 엔딩 문구와 [로비로 돌아가기] 버튼."""
    shade = None
    LINE1 = '“그림자는 마지막 혼을 놓아주고 사라졌다.”'
    # 둘째 줄: (글자, 강조 여부). 강조한 낱말은 파란색으로 보인다
    LINE2 = (('주인공은 그렇게 ', False), ('네크로맨서', True), ('의 지배에 벗어나 ', False),
             ('안식', True), ('을 되찾았습니다.', False))

    def __init__(self, room):
        import ui
        if EndingBanner.shade is None:
            EndingBanner.shade = load_image('Resources/ui/dark.png')
        ui.load_images()
        self.room = room
        self.age = 0.0
        self.buttons = [ui.Button('to_lobby', camera.canvas_w / 2, camera.canvas_h * 0.30, camera.canvas_h * 0.42, self.go_lobby)]

    @staticmethod
    def go_lobby():
        import pause_mode
        pause_mode.to_lobby()                   # 게임 장면을 끝내고 타이틀(로비)로

    def update(self):
        if self.room.won:
            self.age += game_framework.real_frame_time

    def draw_line2(self, y, fade):
        """강조할 낱말만 색을 바꿔 한 줄로 이어서 그린다."""
        w, h = camera.canvas_w, camera.canvas_h
        font, size = fonts.get(min(h * 0.036, w * 0.026))
        widths = [fonts.measure(font, text) for text, _ in self.LINE2]
        x = w / 2 - sum(widths) / 2
        for (text, strong), width in zip(self.LINE2, widths):
            color = (84, 140, 255) if strong else (226, 235, 250)
            color = tuple(int(c * fade) for c in color)
            font.draw(x + max(1, size // 14), y - max(1, size // 14), text, (4, 8, 18))
            font.draw(x, y, text, color)
            x += width

    def draw(self):
        if not self.room.won:
            return
        w, h = camera.canvas_w, camera.canvas_h
        fade = min(1.0, self.age / 1.2)
        EndingBanner.shade.opacify(fade)
        EndingBanner.shade.draw(w / 2, h / 2, w, h)
        EndingBanner.shade.opacify(1.0)
        # 첫째 줄: 크고 굵은 문장, 흰빛이 도는 하늘색
        font, size = fonts.get(min(h * 0.064, w * 0.043))
        x = w / 2 - fonts.measure(font, self.LINE1) / 2
        y = h * 0.60
        shade = tuple(int(c * fade) for c in (236, 243, 255))
        font.draw(x + max(2, size // 14), y - max(2, size // 14), self.LINE1, (4, 8, 18))
        font.draw(x, y, self.LINE1, shade)
        self.draw_line2(h * 0.48, fade)
        if fade >= 1.0:
            for button in self.buttons:
                button.draw()

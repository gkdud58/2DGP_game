import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD

import camera
import fonts
import game_framework
from character import MAX_SOULS, MAX_HP

VESSEL_SRC = 256.0        # 구슬 그림 크기 (px). tools/make_hud_assets.py 로 만든 부드러운 그림
VESSEL_BOTTOM = 36.0      # 그림에서 유리 안쪽 아래 끝 (px, 아래가 0)
VESSEL_TOP = 220.0        # 그림에서 유리 안쪽 위 끝
VESSEL_RADIUS = 92.0      # 유리 안쪽 반지름 (그림 px). 액체 윗면의 가로 폭을 구할 때 쓴다
VESSEL_FILL_SPEED = 1.6   # 채워지고 줄어드는 속도 (그릇 전체 대비 초당 비율)


def hud_metrics():
    """화면 왼쪽 위 HUD 배치: 구슬 크기, 구슬 중심 좌표."""
    size = camera.canvas_h * 0.15
    return size, camera.canvas_w * 0.02 + size / 2, camera.canvas_h - camera.canvas_h * 0.02 - size / 2


class SoulGauge:
    """화면 왼쪽 위의 혼 게이지: 은빛 테두리의 유리 구슬에 푸른 혼이 차오른다.

    가진 혼 구슬 수에 맞춰 액체 높이가 부드럽게 오르내리고, 윗면은 살짝 일렁이며, 가득 차면 구슬이 은은하게 빛난다.
    """
    images = None

    def __init__(self, owner):
        if SoulGauge.images is None:
            SoulGauge.images = {name: load_image(f'Resources/ui/hud/{name}.png')
                                for name in ('orb_back', 'orb_fill', 'orb_front', 'orb_shine', 'liquid_line')}
            glow = load_image('Resources/effect/soul_glow.png')
            SDL_SetTextureBlendMode(glow.texture, SDL_BLENDMODE_ADD)
            SoulGauge.images['glow'] = glow
        self.owner = owner
        self.level = owner.souls / MAX_SOULS          # 지금 그려지는 높이 (0~1)
        self.age = 0.0

    def update(self):
        self.age += game_framework.real_frame_time
        goal = self.owner.souls / MAX_SOULS
        step = VESSEL_FILL_SPEED * game_framework.frame_time
        self.level += max(-step, min(step, goal - self.level))

    def draw(self):
        img = SoulGauge.images
        size, cx, cy = hud_metrics()
        k = size / VESSEL_SRC
        if self.owner.souls >= MAX_SOULS:                       # 가득 차면 은은히 빛난다
            pulse = 0.55 + 0.25 * math.sin(self.age * 3.0)
            img['glow'].opacify(pulse)
            img['glow'].draw(cx, cy, size * 1.45, size * 1.45)
            img['glow'].opacify(1.0)
        img['orb_back'].draw(cx, cy, size, size)
        level_px = VESSEL_BOTTOM + (VESSEL_TOP - VESSEL_BOTTOM) * self.level
        if self.level > 0.0:
            bottom = cy - size / 2
            img['orb_fill'].clip_draw(0, 0, int(VESSEL_SRC), max(1, int(level_px)),
                                      cx, bottom + level_px * k / 2, size, level_px * k)
            # 액체 윗면: 그 높이에서의 구슬 안쪽 폭만큼 밝은 선을 얹고, 살짝 일렁이게 한다
            dy = level_px - VESSEL_SRC / 2
            if abs(dy) < VESSEL_RADIUS - 2:
                chord = 2.0 * math.sqrt(VESSEL_RADIUS ** 2 - dy ** 2) * k
                bob = math.sin(self.age * 2.6) * 1.2 * k
                img['liquid_line'].draw(cx, bottom + level_px * k + bob, chord * (0.97 + 0.03 * math.sin(self.age * 3.1)), 14 * k)
        img['orb_shine'].draw(cx, cy, size, size)
        img['orb_front'].draw(cx, cy, size, size)


class HeartBar:
    """구슬 오른쪽의 체력 하트: 윤기 나는 붉은 하트가 남은 체력만큼 켜진다. 체력이 1이면 마지막 하트가 두근거린다."""
    full = None
    empty = None

    def __init__(self, owner):
        if HeartBar.full is None:
            HeartBar.full = load_image('Resources/ui/hud/heart_full.png')
            HeartBar.empty = load_image('Resources/ui/hud/heart_empty.png')
        self.owner = owner
        self.age = 0.0
        self.shown = owner.hp                  # 화면에 그려지는 하트 수 (잃은 하트는 잠깐 커지며 사라진다)
        self.pop = 0.0

    def update(self):
        self.age += game_framework.real_frame_time
        if self.owner.hp < self.shown:
            self.pop = 0.35                    # 체력을 잃었다: 사라지는 하트를 잠깐 보여 준다
            self.shown = self.owner.hp
        elif self.owner.hp > self.shown:
            self.shown = self.owner.hp
        self.pop = max(0.0, self.pop - game_framework.real_frame_time)

    def draw(self):
        vessel, vx, vy = hud_metrics()
        w = vessel * 0.38
        h = w * 116 / 128
        gap = w * 1.04
        x0 = vx + vessel / 2 + w * 0.15 + w / 2
        y = vy + vessel * 0.06
        hp = self.owner.hp
        for i in range(MAX_HP):
            alive = i < hp
            image = HeartBar.full if alive else HeartBar.empty
            scale = 1.0
            if alive and hp == 1 and i == 0:                       # 마지막 하트가 두근거린다
                scale = 1.0 + 0.10 * max(0.0, math.sin(self.age * 7.0)) ** 2
            if not alive and i == hp and self.pop > 0.0:            # 방금 잃은 하트: 붉은 하트가 커지며 사라진다
                p = self.pop / 0.35
                HeartBar.full.opacify(p)
                HeartBar.full.draw(x0 + i * gap, y, w * (1.0 + 0.5 * (1 - p)), h * (1.0 + 0.5 * (1 - p)))
                HeartBar.full.opacify(1.0)
            image.draw(x0 + i * gap, y, w * scale, h * scale)


def draw_segments(segments, y, size_frac, fade, normal=(236, 243, 255)):
    """여러 조각으로 나뉜 한 줄을 가운데 맞춤으로 그린다. 조각마다 색을 따로 줄 수 있다.

    segments: [(글자, 색 또는 None), ...]  (None 이면 기본 색)
    """
    w, h = camera.canvas_w, camera.canvas_h
    font, size = fonts.get(min(h * size_frac, w * size_frac * 0.72))
    widths = [fonts.measure(font, text) for text, _ in segments]
    x = w / 2 - sum(widths) / 2
    for (text, color), width in zip(segments, widths):
        color = tuple(int(c * fade) for c in (color or normal))
        font.draw(x + max(2, size // 14), y - max(2, size // 14), text, (4, 8, 18))
        font.draw(x, y, text, color)
        x += width


class GameOverBanner:
    """체력이 0이 되면 나오는 패배 화면: 문구와 [마지막 체크포인트] [로비로 돌아가기] 버튼.

    [마지막 체크포인트] 는 R 키로도 누를 수 있다.
    """
    shade = None
    RED = (255, 0, 0)
    LINE1 = (('\u201c그림자는 당신을 다시 ', None), ('지배', RED), ('하였습니다.\u201d', None))
    LINE2 = (('게임 ', None), ('재시작', RED), ('...', None))

    def __init__(self, owner):
        import ui
        if GameOverBanner.shade is None:
            GameOverBanner.shade = load_image('Resources/ui/dark.png')
        ui.load_images()
        self.owner = owner
        self.age = 0.0
        self.buttons = []                 # play_mode 가 init 에서 채운다 (다시 시작 / 로비 동작을 알고 있어야 해서)
        self.ui = ui

    def set_actions(self, on_checkpoint, on_lobby):
        w, h = camera.canvas_w, camera.canvas_h
        bw = h * 0.50
        self.buttons = [self.ui.Button('to_checkpoint', w / 2, h * 0.355, bw, on_checkpoint),
                        self.ui.Button('to_lobby', w / 2, h * 0.225, bw, on_lobby)]

    def update(self):
        if self.owner.dead:
            self.age += game_framework.real_frame_time

    def draw(self):
        if not self.owner.dead:
            return
        w, h = camera.canvas_w, camera.canvas_h
        fade = min(1.0, self.age / 0.8)
        GameOverBanner.shade.opacify(min(1.0, fade * 1.2))
        GameOverBanner.shade.draw(w / 2, h / 2, w, h)
        GameOverBanner.shade.opacify(1.0)
        draw_segments(self.LINE1, h * 0.62, 0.064, fade)
        draw_segments(self.LINE2, h * 0.50, 0.040, fade)
        if fade >= 1.0:
            for button in self.buttons:
                button.draw()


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
        blue = (84, 140, 255)
        draw_segments([(text, blue if strong else None) for text, strong in self.LINE2], y, 0.036, fade, (226, 235, 250))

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

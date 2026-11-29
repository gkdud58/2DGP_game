import os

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


class Notice:
    """화면 위쪽 가운데에 잠깐 뜨는 안내 문구 (구간 이름 · 조작 힌트 · 체크포인트).

    Notice.show('문구') 로 띄운다. 한글은 시스템에 한글 글꼴이 있을 때만 보인다 (영어 문구는 늘 보인다).
    """
    current = None            # 지금 떠 있는 Notice 객체 (한 개만 쓴다)
    font = None
    font_ko = None

    def __init__(self):
        if Notice.font is None:
            Notice.font = load_font('Resources/font/ENCR10B.TTF', max(14, int(camera.canvas_h * 0.045)))
            for path in ('C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/malgunbd.ttf'):
                if os.path.exists(path):
                    Notice.font_ko = load_font(path, max(14, int(camera.canvas_h * 0.04)))
                    break
        self.lines = []           # [문구, 남은 시간, 전체 시간]
        Notice.current = self

    @staticmethod
    def show(text, seconds=3.0):
        if Notice.current is not None and text:
            Notice.current.lines = [[text, seconds, seconds]]

    def update(self):
        for line in self.lines:
            line[1] -= game_framework.frame_time
        self.lines = [line for line in self.lines if line[1] > 0.0]

    def draw(self):
        for text, left, total in self.lines:
            ascii_only = all(ord(c) < 128 for c in text)
            font = Notice.font if ascii_only else Notice.font_ko
            if font is None:
                continue
            fade = min(1.0, left / 0.6, (total - left) / 0.3 + 0.2)       # 나타날 때와 사라질 때 부드럽게
            point = camera.canvas_h * (0.045 if ascii_only else 0.04)
            width = len(text) * point * (0.6 if ascii_only else 0.95)
            shade = int(255 * max(0.0, min(1.0, fade)))
            x = max(camera.canvas_w * 0.19, camera.canvas_w / 2 - width / 2)      # 왼쪽 위 물병과 하트를 가리지 않게
            font.draw(x, camera.canvas_h * 0.86, text,
                      (shade, shade, min(255, shade + 10)))


def boss_max_hp():
    from boss import MAX_HP as BOSS_MAX_HP        # boss.py 가 hud.py 를 불러오므로 쓸 때 불러온다 (순환 방지)
    return float(BOSS_MAX_HP)


class BossBar:
    """보스 체력바 (화면 아래 가운데). 이름 옆에 남은 사슬 개수가 붙는다. 보스전이 시작된 뒤에만 보인다."""
    pixels = None
    font = None

    def __init__(self, room):
        if BossBar.pixels is None:
            BossBar.pixels = {name: load_image(f'Resources/ui/{name}.png') for name in ('dark', 'red', 'gray', 'blue')}
            BossBar.font = load_font('Resources/font/ENCR10B.TTF', max(14, int(camera.canvas_h * 0.035)))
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
        BossBar.font.draw(cx - bar_w / 2, cy + bar_h + h * 0.012, 'NECROMANCER', (235, 205, 215))
        pip = h * 0.02
        for i in range(3):                                               # 사슬 개수
            image = BossBar.pixels['red'] if i < boss.chains else BossBar.pixels['dark']
            image.draw(cx + bar_w / 2 - (2 - i) * pip * 1.5 - pip / 2, cy + bar_h + h * 0.024, pip, pip)


class EndingBanner:
    """보스를 쓰러뜨리면 나오는 엔딩 문구."""
    shade = None
    font_big = None
    font_small = None
    font_ko = None

    def __init__(self, room):
        if EndingBanner.shade is None:
            EndingBanner.shade = load_image('Resources/ui/dark.png')
            EndingBanner.font_big = load_font('Resources/font/ENCR10B.TTF', max(20, int(camera.canvas_h * 0.09)))
            EndingBanner.font_small = load_font('Resources/font/ENCR10B.TTF', max(12, int(camera.canvas_h * 0.035)))
            for path in ('C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/malgunbd.ttf'):
                if os.path.exists(path):
                    EndingBanner.font_ko = load_font(path, max(14, int(camera.canvas_h * 0.045)))
                    break
        self.room = room
        self.age = 0.0

    def update(self):
        if self.room.won:
            self.age += game_framework.real_frame_time

    def draw(self):
        if not self.room.won:
            return
        w, h = camera.canvas_w, camera.canvas_h
        fade = min(1.0, self.age / 1.2)
        EndingBanner.shade.opacify(fade)
        EndingBanner.shade.draw(w / 2, h / 2, w, h)
        EndingBanner.shade.opacify(1.0)
        shade = int(255 * fade)
        EndingBanner.font_big.draw(w / 2 - h * 0.09 * 0.6 * 3.5, h * 0.58, 'VICTORY', (shade, shade, int(shade * 0.85)))
        if EndingBanner.font_ko is not None:
            EndingBanner.font_ko.draw(w / 2 - h * 0.045 * 6.0, h * 0.47, '그림자는 숲의 끝에 닿았다',
                                      (int(190 * fade), int(205 * fade), int(240 * fade)))
        EndingBanner.font_small.draw(w / 2 - h * 0.035 * 0.6 * 10.5, h * 0.37, 'Press R to play again',
                                     (int(140 * fade), int(200 * fade), int(255 * fade)))

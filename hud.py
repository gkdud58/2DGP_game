import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD

import camera
import fonts
import game_framework
from character import MAX_SOULS, MAX_HP

HP_DIR = 'Resources/ui/hud_px/'    # 도트 그림 (tools/make_hud_pixel_assets.py)
VESSEL_SRC = 48.0         # 구슬 그림 크기 (도트)
VESSEL_BOTTOM = 8.0       # 그림에서 유리 안쪽 아래 끝 (도트, 아래가 0)
VESSEL_TOP = 40.0         # 그림에서 유리 안쪽 위 끝
VESSEL_RADIUS = 15.5      # 유리 안쪽 반지름 (도트). 액체 윗면의 가로 폭을 구할 때 쓴다
VESSEL_FILL_SPEED = 1.6   # 채워지고 줄어드는 속도 (그릇 전체 대비 초당 비율)


def dot_size(frac_of_height, dots):
    """그림 한 변이 dots 도트일 때, 화면 높이의 frac_of_height 쯤 되도록 하는 정수 배율 (도트가 번지지 않게 정수로)."""
    return max(2, int(camera.canvas_h * frac_of_height / dots + 0.5))


HUD_SIZE = 0.20           # 구슬 크기: 화면 높이에 대한 비율 (처음엔 0.15). 큰 화면에서도 잘 보이도록 키웠다
HEART_SIZE = 0.06         # 하트 한 개 가로: 화면 높이에 대한 비율 (처음엔 0.045)
PLATE_DOTS = 6            # 받침 모서리 크기 (도트)
PLATE_PAD = 4             # 받침 안쪽 여백 (도트)


def hud_metrics():
    """화면 왼쪽 위 HUD 배치: (한 도트의 화면 픽셀, 구슬 크기, 구슬 중심 x, y). 받침의 안쪽 여백만큼 들어가 있다."""
    dot = dot_size(HUD_SIZE, VESSEL_SRC)
    size = dot * VESSEL_SRC
    pad = PLATE_PAD * dot_size(HEART_SIZE, 16)
    margin = camera.canvas_h * 0.012
    return dot, size, margin + pad + size / 2, camera.canvas_h - margin - pad - size / 2


def heart_layout():
    """하트 배치: (한 도트의 화면 픽셀, 하트 가로, 세로, 하트 사이 간격, 첫 하트 중심 x, 하트 중심 y)."""
    vdot, vessel, vx, vy = hud_metrics()
    dot = dot_size(HEART_SIZE, 16)
    w, h = 16 * dot, 14 * dot
    gap = w + dot * 2
    x0 = vx + vessel / 2 + dot * 3 + w / 2
    return dot, w, h, gap, x0, vy + vessel * 0.05


def plate_rect():
    """구슬과 하트를 감싸는 받침의 (왼쪽, 아래, 오른쪽, 위) 화면 좌표."""
    vdot, vessel, vx, vy = hud_metrics()
    dot, w, h, gap, x0, hy = heart_layout()
    pad = PLATE_PAD * dot
    margin = camera.canvas_h * 0.012
    right = x0 + (MAX_HP - 1) * gap + w / 2 + pad
    return margin, vy - vessel / 2 - pad, right, camera.canvas_h - margin


class HudPlate:
    """왼쪽 위 HUD(혼 그릇과 체력) 뒤에 까는 어두운 반투명 받침. 어두운 숲 배경에서도 또렷하게 읽히게 한다."""
    image = None

    def __init__(self):
        if HudPlate.image is None:
            HudPlate.image = load_image(HP_DIR + 'hud_plate.png')

    def update(self):
        pass

    def draw(self):
        left, bottom, right, top = plate_rect()
        dot = dot_size(HEART_SIZE, 16)
        c = PLATE_DOTS
        c_px = c * dot
        mid_w, mid_h = right - left - 2 * c_px, top - bottom - 2 * c_px
        xs = ((0, c, left, c_px), (c, c, left + c_px, mid_w), (2 * c, c, right - c_px, c_px))     # (원본 x, 폭, 화면 x, 화면 폭)
        ys = ((0, c, top - c_px, c_px), (c, c, bottom + c_px, mid_h), (2 * c, c, bottom, c_px))   # 원본 위쪽부터 (원본 y 는 아래에서 센다)
        img = HudPlate.image
        for sy, sh, dy, dh in ys:
            for sx, sw, dx, dw in xs:
                if dw > 0 and dh > 0:
                    img.clip_draw(sx, 18 - sy - sh, sw, sh, dx + dw / 2, dy + dh / 2, dw, dh)


class SoulGauge:
    """화면 왼쪽 위의 혼 게이지: 은빛 테두리와 푸른 보석이 달린 도트 유리 구슬에 푸른 혼이 차오른다.

    가진 혼 구슬 수에 맞춰 액체 높이가 부드럽게 오르내리고, 가득 차면 구슬이 은은하게 빛난다.
    """
    images = None

    def __init__(self, owner):
        if SoulGauge.images is None:
            SoulGauge.images = {name: load_image(f'{HP_DIR}{name}.png')
                                for name in ('vessel_back', 'vessel_fill', 'vessel_front', 'vessel_shine', 'vessel_line')}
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
        dot, size, cx, cy = hud_metrics()
        if self.owner.souls >= MAX_SOULS:                       # 가득 차면 은은히 빛난다
            pulse = 0.5 + 0.25 * math.sin(self.age * 3.0)
            img['glow'].opacify(pulse)
            img['glow'].draw(cx, cy, size * 1.5, size * 1.5)
            img['glow'].opacify(1.0)
        img['vessel_back'].draw(cx, cy, size, size)
        # 액체는 도트 단위로 잘라서 (한 줄씩) 높이를 맞춘다
        level_rows = int(round(VESSEL_BOTTOM + (VESSEL_TOP - VESSEL_BOTTOM) * self.level))
        if self.level > 0.0 and level_rows > 0:
            bottom = cy - size / 2
            img['vessel_fill'].clip_draw(0, 0, int(VESSEL_SRC), level_rows, cx, bottom + level_rows * dot / 2, size, level_rows * dot)
            dy = level_rows - VESSEL_SRC / 2
            if abs(dy) < VESSEL_RADIUS - 1:                     # 액체 윗면의 밝은 한 줄 (그 높이의 안쪽 폭만큼)
                chord = max(2, int(2.0 * math.sqrt(VESSEL_RADIUS ** 2 - dy ** 2)))
                img['vessel_line'].draw(cx, bottom + level_rows * dot - dot / 2, chord * dot, dot)
        img['vessel_shine'].draw(cx, cy, size, size)
        img['vessel_front'].draw(cx, cy, size, size)


class HeartBar:
    """구슬 오른쪽의 체력 하트(도트): 남은 체력만큼 붉은 하트가 켜진다. 체력을 잃으면 그 하트가 커지며 사라지고,
    체력이 1이면 마지막 하트가 두근거린다."""
    full = None
    empty = None

    def __init__(self, owner):
        if HeartBar.full is None:
            HeartBar.full = load_image(HP_DIR + 'heart_full.png')
            HeartBar.empty = load_image(HP_DIR + 'heart_empty.png')
        self.owner = owner
        self.age = 0.0
        self.shown = owner.hp                  # 화면에 그려지는 하트 수
        self.pop = 0.0

    def update(self):
        self.age += game_framework.real_frame_time
        if self.owner.hp < self.shown:
            self.pop = 0.35                    # 체력을 잃었다: 사라지는 하트를 잠깐 보여 준다
        self.shown = self.owner.hp
        self.pop = max(0.0, self.pop - game_framework.real_frame_time)

    def draw(self):
        dot, w, h, gap, x0, y = heart_layout()
        hp = self.owner.hp
        for i in range(MAX_HP):
            alive = i < hp
            image = HeartBar.full if alive else HeartBar.empty
            scale = 1.0
            if alive and hp == 1 and i == 0:                       # 마지막 하트가 두근거린다 (도트가 번지지 않게 한 칸씩 커진다)
                scale = 1.0 + (1.0 / 16) * (1 if math.sin(self.age * 7.0) > 0.55 else 0)
            if not alive and i == hp and self.pop > 0.0:            # 방금 잃은 하트: 붉은 하트가 커지며 사라진다
                p = self.pop / 0.35
                HeartBar.full.opacify(p)
                HeartBar.full.draw(x0 + i * gap, y, w * (1.0 + 0.4 * (1 - p)), h * (1.0 + 0.4 * (1 - p)))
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
    """보스 체력바: 화면 위쪽 가운데의 도트 강철 틀. 붉은 체력이 깎이면 방금 깎인 만큼이 흰색으로 남았다가 뒤늦게 줄어든다.

    이름 아래에 남은 보호막 조각(마름모)이 붙는다. 보스전이 시작된 뒤에만 보인다.
    """
    images = None
    LAG_HOLD = 0.55            # 깎인 뒤 흰 막대가 그대로 머무는 시간 (초)
    LAG_SPEED = 0.45           # 그다음 흰 막대가 줄어드는 속도 (체력바 전체 대비 초당 비율)

    def __init__(self, room):
        if BossBar.images is None:
            BossBar.images = {name: load_image(f'{HP_DIR}{name}.png') for name in (
                'boss_frame_left', 'boss_frame_right', 'boss_frame_mid', 'boss_fill', 'boss_lag', 'boss_slot', 'pip_on', 'pip_off')}
        self.room = room
        self.lag = 1.0         # 흰 막대가 가리키는 체력 비율
        self.hold = 0.0
        self.last_ratio = 1.0

    def ratio(self):
        return max(0.0, self.room.boss.hp / boss_max_hp())

    def update(self):
        dt = game_framework.real_frame_time
        ratio = self.ratio()
        if ratio < self.last_ratio - 1e-6:             # 체력이 깎였다: 흰 막대는 이전 값에 머문다
            self.hold = self.LAG_HOLD
        self.last_ratio = ratio
        if self.hold > 0.0:
            self.hold -= dt
        elif self.lag > ratio:
            self.lag = max(ratio, self.lag - self.LAG_SPEED * dt)
        if self.lag < ratio:                           # 체력이 늘었으면 바로 따라간다
            self.lag = ratio

    def draw(self):
        room = self.room
        if room.state != 'FIGHT':
            return
        boss = room.boss
        img = BossBar.images
        w, h = camera.canvas_w, camera.canvas_h
        dot = max(2, int(round(h / 240.0)))                   # 한 도트의 화면 픽셀 (정수)
        tiles = max(4, int((w * 0.28 / dot - 32) // 8))      # 가운데 조각 개수 (틀 길이는 32 + 8 * 조각 도트)
        total = 32 + 8 * tiles
        x_left = max(w / 2 - total * dot / 2, plate_rect()[2] + dot * 3)     # 화면이 좁으면 왼쪽 위 HUD 받침과 겹치지 않게 오른쪽으로 민다
        top = h - h * 0.03                                     # 화면 위쪽
        y_bottom = top - 14 * dot
        slot_x0, slot_x1 = 12, total - 12                      # 체력이 들어가는 칸의 가로 범위 (도트)
        slot_w = slot_x1 - slot_x0

        def put(image, x_dots, w_dots, y_dots, h_dots):
            image.draw(x_left + (x_dots + w_dots / 2) * dot, y_bottom + (y_dots + h_dots / 2) * dot, w_dots * dot, h_dots * dot)

        put(img['boss_slot'], slot_x0, slot_w, 4, 6)           # 칸의 어두운 바닥 (y 는 아래에서부터 센 도트)
        lag_w = int(round(slot_w * self.lag))
        fill_w = int(round(slot_w * self.ratio()))
        if lag_w > fill_w:
            put(img['boss_lag'], slot_x0 + fill_w, lag_w - fill_w, 4, 6)     # 방금 깎인 부분: 흰색
        if fill_w > 0:
            put(img['boss_fill'], slot_x0, fill_w, 4, 6)
        put(img['boss_frame_left'], 0, 16, 0, 14)
        put(img['boss_frame_right'], total - 16, 16, 0, 14)
        for k in range(tiles):
            put(img['boss_frame_mid'], 16 + 8 * k, 8, 0, 14)
        font, size = fonts.get(h * 0.024)                      # 이름과 보호막 조각 표시
        name = 'NECROMANCER'
        font.draw(w / 2 - fonts.measure(font, name) / 2 + 2, y_bottom - size * 0.9 - 2, name, (6, 4, 12))
        font.draw(w / 2 - fonts.measure(font, name) / 2, y_bottom - size * 0.9, name, (240, 214, 222))
        pip = 7 * dot
        for i in range(3):
            image = img['pip_on'] if i < boss.chains else img['pip_off']
            image.draw(x_left + total * dot - 16 * dot - (2 - i) * (pip + dot) - pip / 2, y_bottom - size * 0.9 + size * 0.2, pip, pip)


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

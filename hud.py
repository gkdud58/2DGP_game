import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_SetTextureColorMod, SDL_BLENDMODE_ADD

import camera
import fonts
import game_framework
from character import MAX_SOULS, MAX_HP

HP_DIR = 'Resources/ui/hud_px/'    # 도트 그림 (tools/make_hud_pixel_assets.py)
VESSEL_SRC = 64.0         # 구슬 그림 크기 (도트)
VESSEL_BOTTOM = 12.0      # 그림에서 유리 안쪽 아래 끝 (도트, 아래가 0)
VESSEL_TOP = 53.0         # 그림에서 유리 안쪽 위 끝
VESSEL_RADIUS = 21.0      # 유리 안쪽 반지름 (도트)
VESSEL_FILL_SPEED = 1.6   # 채워지고 줄어드는 속도 (그릇 전체 대비 초당 비율)
BG_DOT_DIV = 380.0        # 배경 그림은 세로 380도트를 화면 높이에 맞춘다: 한 도트 = 화면 높이 / 380 픽셀. HUD도 같은 도트 크기로 그린다

# 액체가 찰랑거리는 정도 (도트 단위)
HEART_SCALE = 0.7         # 하트 크기 배율 (1.0 이 배경 도트 크기 그대로)
WAVE_A1 = 0.4             # 천천히 크게 일렁이는 물결 높이
WAVE_A2 = 0.2             # 빠르게 잔물결치는 높이
SLOSH_GAIN = 1.2          # 주인공이 달리거나 멈출 때 액체가 한쪽으로 쏠리는 정도
BOB_GAIN = 0.15           # 점프 · 착지할 때 액체가 위아래로 출렁이는 정도
SLOSH_K, SLOSH_C = 38.0, 3.6   # 쏠린 액체가 제자리로 돌아오는 탄성과 감쇠 (작은 감쇠 = 오래 찰랑)


def bg_dot():
    """배경 그림과 같은 한 도트의 화면 픽셀 수 (소수)."""
    return camera.canvas_h / BG_DOT_DIV


def hud_metrics():
    """화면 왼쪽 위 HUD 배치: (한 도트의 화면 픽셀, 구슬 크기, 구슬 중심 x, y)."""
    dot = bg_dot()
    size = dot * VESSEL_SRC
    return dot, size, camera.canvas_w * 0.02 + size / 2, camera.canvas_h - camera.canvas_h * 0.02 - size / 2


class SoulGauge:
    """화면 왼쪽 위의 혼 게이지: 은빛 테두리와 푸른 보석이 달린 도트 유리 구슬에 푸른 혼이 차오른다.

    가진 혼 구슬 수에 맞춰 액체 높이가 부드럽게 오르내리고, 가득 차면 구슬이 은은하게 빛난다.
    액체 윗면은 늘 찰랑거리고, 주인공이 달리다 멈추거나 점프 · 착지할 때와 혼을 얻을 때 더 크게 출렁인다.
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
        self.slosh = 0.0                              # 액체가 한쪽으로 쏠린 정도 (도트). 부호가 방향
        self.slosh_v = 0.0
        self.bob = 0.0                                # 액체 전체가 위아래로 출렁이는 정도 (도트)
        self.bob_v = 0.0
        self.splash = 0.0                             # 혼을 얻거나 잃을 때 잠깐 커지는 잔물결
        self.last_x = owner.x
        self.last_vx = 0.0
        self.last_vy = owner.vy
        self.last_souls = owner.souls

    def update(self):
        dt = max(1e-4, game_framework.frame_time)
        self.age += game_framework.real_frame_time
        goal = self.owner.souls / MAX_SOULS
        step = VESSEL_FILL_SPEED * game_framework.frame_time
        self.level += max(-step, min(step, goal - self.level))
        # 주인공의 움직임이 바뀌는 순간 액체가 반대쪽으로 쏠린다 (달리기 시작 · 멈춤, 대시, 점프, 착지)
        m = max(1.0, camera.meters(1.0))
        vx = (self.owner.x - self.last_x) / dt / m                       # 가로 속도 (m/s)
        dv = self.last_vx - vx
        if abs(dv) > 1.5:                                                # 속도가 확 바뀐 순간(출발 · 멈춤 · 대시)에만 쏠린다
            self.slosh_v += dv * SLOSH_GAIN
        self.last_vx = vx
        self.last_x = self.owner.x
        dvy = (self.owner.vy - self.last_vy) / m                         # 세로 속도 변화 (m/s). 점프 · 착지 때 크다
        if abs(dvy) > 5.0:
            self.bob_v += -dvy * BOB_GAIN
        self.last_vy = self.owner.vy
        if self.owner.souls != self.last_souls:
            self.splash = 2.4
            self.last_souls = self.owner.souls
        for attr, vel in (('slosh', 'slosh_v'), ('bob', 'bob_v')):          # 용수철처럼 제자리로 돌아온다
            x, v = getattr(self, attr), getattr(self, vel)
            v += (-SLOSH_K * x - SLOSH_C * v) * dt
            x += v * dt
            setattr(self, attr, max(-4.0, min(4.0, x)))
            setattr(self, vel, v)
        self.splash = max(0.0, self.splash - dt * 2.2)

    def draw(self):
        img = SoulGauge.images
        dot, size, cx, cy = hud_metrics()
        if self.owner.souls >= MAX_SOULS:                       # 가득 차면 은은히 빛난다
            pulse = 0.5 + 0.25 * math.sin(self.age * 3.0)
            img['glow'].opacify(pulse)
            img['glow'].draw(cx, cy, size * 1.5, size * 1.5)
            img['glow'].opacify(1.0)
        img['vessel_back'].draw(cx, cy, size, size)
        level_rows = VESSEL_BOTTOM + (VESSEL_TOP - VESSEL_BOTTOM) * self.level + self.bob
        if self.level > 0.0:
            left = cx - size / 2
            bottom = cy - size / 2
            t = self.age
            center = VESSEL_SRC / 2 - 0.5
            amp1, amp2 = WAVE_A1 + self.splash * 0.6, WAVE_A2 + self.splash * 0.4
            for col in range(int(VESSEL_SRC)):
                # 열마다 높이가 달라서 윗면이 물결친다: 큰 물결 + 잔물결 + 한쪽으로 쏠림
                wave = amp1 * math.sin(col * 0.27 + t * 2.6) + amp2 * math.sin(col * 0.61 - t * 4.1)
                tilt = self.slosh * (col - center) / center
                rows = int(round(level_rows + wave + tilt))
                if rows < 1:
                    continue
                rows = min(rows, int(VESSEL_SRC))
                x = left + (col + 0.5) * dot
                img['vessel_fill'].clip_draw(col, 0, 1, rows, x, bottom + rows * dot / 2, dot + 0.6, rows * dot)
                dy = rows - VESSEL_SRC / 2
                half = math.sqrt(max(0.0, VESSEL_RADIUS ** 2 - (col - center) ** 2))
                if abs(dy) < half - 0.5:                         # 액체 윗면의 밝은 점 (유리 안쪽에 있을 때만)
                    img['vessel_line'].draw(x, bottom + rows * dot - dot / 2, dot + 0.6, dot)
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
        vdot, vessel, vx, vy = hud_metrics()
        dot = bg_dot()
        dot *= HEART_SCALE
        w, h = 26 * dot, 23 * dot
        gap = w + dot * 6                      # 하트 사이 간격
        x0 = vx + vessel / 2 + dot * 5 + w / 2
        y = vy + vessel * 0.05
        hp = self.owner.hp
        for i in range(MAX_HP):
            alive = i < hp
            image = HeartBar.full if alive else HeartBar.empty
            scale = 1.0
            if alive and hp == 1 and i == 0:                       # 마지막 하트가 두근거린다
                scale = 1.0 + 0.08 * max(0.0, math.sin(self.age * 7.0)) ** 2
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


class BossIntroLine:
    """보스 등장 연출에서 보스가 하는 말: 보스 머리 위의 말풍선. 포효하는 동안 서서히 나타났다가, 전투가 시작된 직후 사라진다."""
    LINE = (('어리석구나.', None),)
    FADE_IN, FADE_OUT = 0.4, 0.5
    images = None

    def __init__(self, room):
        if BossIntroLine.images is None:
            BossIntroLine.images = {n: load_image(f'Resources/ui/speech_{n}.png') for n in ('l', 'm', 'r', 'tail')}
        from boss import INTRO_BURST_AT, INTRO_TIME           # boss.py 가 hud.py 를 불러오므로 쓸 때 불러온다
        self.show_at = INTRO_BURST_AT - 0.5                   # 붉은 폭발이 터지기 직전부터 나타난다
        self.hold_until = INTRO_TIME - self.FADE_OUT - 0.1    # 등장 연출이 끝나기 전에 사라진다 (곧바로 안내 창이 뜨므로)
        self.room = room
        self.age = -1.0                  # 등장 연출이 시작되기 전에는 음수

    def update(self):
        if self.age < 0.0 and self.room.boss.state == 'INTRO':
            self.age = 0.0
        if self.age >= 0.0:
            self.age += game_framework.real_frame_time

    def draw(self):
        if self.age < self.show_at:
            return
        fade = min(1.0, (self.age - self.show_at) / self.FADE_IN)
        if self.age > self.hold_until:
            fade = min(fade, 1.0 - (self.age - self.hold_until) / self.FADE_OUT)
        if fade <= 0.0:
            return
        w, h = camera.canvas_w, camera.canvas_h
        font, size = fonts.get(h * 0.017)                    # 처음 크기의 절반
        widths = [fonts.measure(font, text) for text, _ in self.LINE]
        text_w = sum(widths)
        unit = size * 2.0 / 24.0                              # 말풍선 그림 한 칸의 화면 크기 (높이 24칸 = 글자 크기의 2배)
        bw, bh = text_w + size * 1.6, size * 2.0              # 말풍선 가로 · 세로
        boss = self.room.boss
        tx = camera.to_screen_x(boss.x)                       # 꼬리가 가리킬 보스 머리 위
        ty = camera.to_screen_y(boss.y + 190.0)
        cx = max(bw / 2 + 12, min(w - bw / 2 - 12, tx))       # 말풍선이 화면 밖으로 나가지 않게
        cy = ty + 9 * unit + bh / 2
        imgs = BossIntroLine.images
        for im in imgs.values():
            im.opacify(fade)
        cap = 10 * unit
        imgs['l'].draw(cx - bw / 2 + cap / 2, cy, cap, bh)
        imgs['r'].draw(cx + bw / 2 - cap / 2, cy, cap, bh)
        imgs['m'].draw(cx, cy, bw - 2 * cap, bh)
        tail_x = max(cx - bw / 2 + cap + 7 * unit, min(cx + bw / 2 - cap - 7 * unit, tx))
        imgs['tail'].draw(tail_x, cy - bh / 2 - 3.5 * unit, 14 * unit, 9 * unit)
        for im in imgs.values():
            im.opacify(1.0)
        x = cx - text_w / 2
        for (text, color), width in zip(self.LINE, widths):
            col = tuple(int(c * fade) for c in (color or (236, 243, 255)))
            font.draw(x, cy - size * 0.05, text, col)
            x += width


class GameOverBanner:
    """체력이 0이 되면 나오는 패배 화면. 재시작을 빨리 할 수 있게 오래 끌지 않는다.

    - 보스에게 쓰러졌을 때: 사슬이 박히는 연출(BossKillScene, 약 1.5초) 뒤에 문구와 버튼이 나온다.
    - 그 밖(잡몹 · 낙사 · 가시 등)에 쓰러졌을 때: 글자 없이 곧바로 [마지막 체크포인트] [게임 종료] 버튼만 나온다.
    [마지막 체크포인트] 는 R 키로도 누를 수 있다 (연출 중에도).
    """
    shade = None
    always_show = True                # 연출 중 HUD 를 숨겨도 이 화면은 그린다
    RED = (255, 0, 0)
    LINE1 = (('“그림자는 당신을 다시 ', None), ('지배', RED), ('하였습니다.”', None))
    LINE2 = (('게임 ', None), ('재시작', RED), ('...', None))
    BOSS_DELAY = 2.4                  # 보스에게 쓰러졌을 때 사슬 연출(약 2.2초)이 다 보인 뒤에 나온다
    BOSS_FADE = 0.6
    PLAIN_DELAY = 0.15
    PLAIN_FADE = 0.3

    def __init__(self, owner):
        import ui
        if GameOverBanner.shade is None:
            GameOverBanner.shade = load_image('Resources/ui/dark.png')
        ui.load_images()
        self.owner = owner
        self.age = 0.0
        self.buttons = []                 # play_mode 가 init 에서 채운다 (다시 시작 / 종료 동작을 알고 있어야 해서)
        self.ui = ui

    def set_actions(self, on_checkpoint, on_quit):
        w, h = camera.canvas_w, camera.canvas_h
        bw = h * 0.36
        self.buttons = [self.ui.Button('to_checkpoint', w / 2, h * 0.34, bw, on_checkpoint),
                        self.ui.Button('quit', w / 2, h * 0.235, bw, on_quit)]

    def boss_mode(self):
        return self.owner.killed_by_boss

    def fade(self):
        """0 ~ 1: 화면이 얼마나 나타났는가."""
        delay, length = (self.BOSS_DELAY, self.BOSS_FADE) if self.boss_mode() else (self.PLAIN_DELAY, self.PLAIN_FADE)
        return max(0.0, min(1.0, (self.age - delay) / length))

    def ready(self):
        """버튼을 누를 수 있는가."""
        return self.owner.dead and self.fade() >= 1.0

    def update(self):
        if self.owner.dead:
            self.age += game_framework.real_frame_time

    def draw(self):
        if not self.owner.dead:
            return
        w, h = camera.canvas_w, camera.canvas_h
        fade = self.fade()
        if fade <= 0.0:
            return
        boss = self.boss_mode()
        GameOverBanner.shade.opacify(min(1.0, fade * 1.2) if boss else fade * 0.6)       # 잡몹에게는 뒤의 장면이 비치게 살짝만 어둡게
        GameOverBanner.shade.draw(w / 2, h / 2, w, h)
        GameOverBanner.shade.opacify(1.0)
        if boss:
            draw_segments(self.LINE1, h * 0.62, 0.064, fade)
            draw_segments(self.LINE2, h * 0.50, 0.040, fade)
        ys = (0.34, 0.235) if boss else (0.50, 0.39)
        if fade >= 1.0:
            for button, y in zip(self.buttons, ys):
                button.cy = h * y
                button.draw()


def boss_max_hp():
    from boss import MAX_HP as BOSS_MAX_HP        # boss.py 가 hud.py 를 불러오므로 쓸 때 불러온다 (순환 방지)
    return float(BOSS_MAX_HP)


BOSS_TINT = {'boss_fill': (170, 120, 125), 'boss_lag': (170, 170, 170),
             'boss_frame_left': (150, 150, 155), 'boss_frame_right': (150, 150, 155), 'boss_frame_mid': (150, 150, 155)}


class BossBar:
    """보스 체력바: 화면 위쪽 가운데의 도트 강철 틀. 붉은 체력이 깎이면 방금 깎인 만큼이 흰색으로 남았다가 뒤늦게 줄어든다.

    이름 아래에 남은 보호막 조각(마름모)이 붙는다. 보스전이 시작된 뒤에만 보인다.
    """
    images = None
    LAG_HOLD = 0.25            # 깎인 뒤 흰 막대가 그대로 머무는 시간 (초)
    LAG_SPEED = 1.2          # 그다음 흰 막대가 줄어드는 속도 (체력바 전체 대비 초당 비율)

    def __init__(self, room):
        if BossBar.images is None:
            BossBar.images = {name: load_image(f'{HP_DIR}{name}.png') for name in (
                'boss_frame_left', 'boss_frame_right', 'boss_frame_mid', 'boss_fill', 'boss_lag', 'boss_slot', 'pip_on', 'pip_off')}
        for name, tint in BOSS_TINT.items():                # 너무 쨍하지 않게 색을 어둡게 눌러 준다
            SDL_SetTextureColorMod(BossBar.images[name].texture, *tint)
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
        dot = bg_dot()                                         # 한 도트의 화면 픽셀 (배경과 같은 크기)
        cap, tile, frame_h = 26, 12, 22
        tiles = max(4, int((w * 0.5 / dot - 2 * cap) // tile))      # 가운데 조각 개수
        total = 2 * cap + tile * tiles
        x_left = w / 2 - total * dot / 2
        y_bottom = h * 0.05                                  # 화면 아래쪽 (이름은 그 아래)
        slot_x0, slot_x1 = cap - 6, total - (cap - 6)          # 체력이 들어가는 칸의 가로 범위 (도트)
        slot_w = slot_x1 - slot_x0
        THIN = 0.65                                            # 체력바를 세로로 얇게 (1.0 이 원래 두께)
        slot_y, slot_h = 6, 10                                 # 칸의 세로 위치(아래에서부터)와 높이 (도트)

        def put(image, x_dots, w_dots, y_dots, h_dots):
            image.draw(x_left + (x_dots + w_dots / 2) * dot, y_bottom + (y_dots + h_dots / 2) * dot * THIN, w_dots * dot + 0.6, h_dots * dot * THIN)

        put(img['boss_slot'], slot_x0, slot_w, slot_y, slot_h)  # 칸의 어두운 바닥
        lag_w = slot_w * self.lag
        fill_w = slot_w * self.ratio()
        if lag_w > fill_w:
            put(img['boss_lag'], slot_x0 + fill_w, lag_w - fill_w, slot_y, slot_h)     # 방금 깎인 부분: 흰색
        if fill_w > 0:
            put(img['boss_fill'], slot_x0, fill_w, slot_y, slot_h)
        put(img['boss_frame_left'], 0, cap, 0, frame_h)
        put(img['boss_frame_right'], total - cap, cap, 0, frame_h)
        for k in range(tiles):
            put(img['boss_frame_mid'], cap + tile * k, tile, 0, frame_h)
        font, size = fonts.get(h * 0.024)                      # 이름과 보호막 조각 표시
        name = 'NECROMANCER'
        font.draw(w / 2 - fonts.measure(font, name) / 2 + 2, y_bottom - size * 0.9 - 2, name, (6, 4, 12))
        font.draw(w / 2 - fonts.measure(font, name) / 2, y_bottom - size * 0.9, name, (240, 214, 222))
        pip = 9 * dot
        for i in range(3):
            image = img['pip_on'] if i < boss.chains else img['pip_off']
            image.draw(x_left + total * dot - cap * dot - (2 - i) * (pip + dot) - pip / 2, y_bottom - size * 0.9 + size * 0.2, pip, pip)


class EndingBanner:
    """보스를 쓰러뜨려 게임을 끝냈을 때 나오는 엔딩 문구와 [로비로 돌아가기] 버튼."""
    shade = None
    always_show = True                # 승리 연출 중 HUD 를 숨겨도 엔딩 화면은 그린다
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
        self.buttons = [ui.Button('to_lobby', camera.canvas_w / 2, camera.canvas_h * 0.30, camera.canvas_h * 0.30, self.go_lobby)]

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

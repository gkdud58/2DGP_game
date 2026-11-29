"""타이틀 화면.

게임 배경 그대로에 바람이 부는 것처럼 이파리 층이 살짝 좌우로 흔들리고, 이파리가 날린다.
[게임 시작] [설정] [정보] 버튼이 있고, 마우스를 올리면 눌린 모양으로 바뀌며 소리가 난다.
- 설정: 배경음악 / 효과음 음량 (슬라이더). settings.json 에 저장된다.
- 정보: 조작법과 만든 이야기.
"""
import math
import os
import random

from pico2d import get_events, load_image, load_font, clear_canvas, update_canvas
from sdl2 import (SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP,
                  SDLK_ESCAPE, SDL_BUTTON_LEFT)

import bgm
import camera
import game_framework
import settings
import sound
from background import Background, SRC_W, VISIBLE_H

# ---- 바람에 흔들리는 정도: 배경 층의 시차 값 -> 흔들림 폭 (화면 높이 720 기준 픽셀) ----
SWAY_BY_SPEED = {0.00: 0.0, 0.05: 1.0, 0.10: 1.5, 0.18: 2.5, 0.28: 3.5, 0.38: 4.5, 0.50: 5.5, 0.65: 5.0, 0.80: 3.0, 1.00: 0.0}
SWAY_SPEED = 0.9          # 흔들리는 빠르기 (rad/s)
LEAF_COUNT = 38
FADE_TIME = 0.5           # 게임 시작 때 어두워지는 시간 (초)

BUTTON_RATIO = 320 / 72   # 버튼 그림 가로세로 비
KO_FONT_PATHS = ('C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/malgunbd.ttf')

# 글자: (한글, 영어). 한글 글꼴이 없는 컴퓨터에서는 영어가 나온다.
TEXT = {
    'start': ('게임 시작', 'START'), 'settings': ('설정', 'SETTINGS'), 'info': ('정보', 'INFO'),
    'back': ('뒤로', 'BACK'), 'bgm': ('배경음악', 'MUSIC'), 'sfx': ('효과음', 'SOUND'),
    'subtitle': ('그림자는 숲의 끝으로', 'Into the end of the forest'),
}
INFO_LINES = (
    (('조작', 'CONTROLS'), True),
    (('A · D  이동      Space  점프 (공중에서 한 번 더 = 대시)', 'A D move    Space jump (again in air = dash)'), False),
    (('좌클릭  마법 공격        우클릭  패링', 'Left click magic    Right click parry'), False),
    (('Q  분신 놓기 (다시 누르면 돌아가기)', 'Q clone (press again to return)'), False),
    (('E  푸른 화염 (혼 2개)      R  재시작', 'E blue flame (2 souls)    R restart'), False),
    (('', ''), False),
    (('게임', 'GAME'), True),
    (('혼을 모아 숲의 끝 네크로맨서를 쓰러뜨리세요', 'Collect souls and defeat the Necromancer'), False),
    (('', ''), False),
    (('음악  Nordic Exploration - Forgotten Forest', 'Music  Nordic Exploration - Forgotten Forest'), False),
    (('Shadow  |  Python + pico2d', 'Shadow  |  Python + pico2d'), False),
)


class Fonts:
    en = None
    ko = None

    @staticmethod
    def load(h):
        Fonts.en = {}
        Fonts.ko = {}
        Fonts.paths = [p for p in KO_FONT_PATHS if os.path.exists(p)]
        Fonts.size = lambda frac: max(10, int(h * frac))

    @staticmethod
    def get(frac, korean):
        """frac: 화면 높이에 대한 글자 크기 비율"""
        size = Fonts.size(frac)
        if korean and Fonts.paths:
            if size not in Fonts.ko:
                Fonts.ko[size] = load_font(Fonts.paths[0], size)
            return Fonts.ko[size], size
        if size not in Fonts.en:
            Fonts.en[size] = load_font('Resources/font/ENCR10B.TTF', size)
        return Fonts.en[size], size


def label(key):
    ko, en = TEXT[key]
    return (ko, True) if Fonts.paths else (en, False)


def text_width(text, size):
    return sum(size * (0.58 if ord(c) < 128 else 1.0) for c in text)


def draw_text(text, korean, cx, cy, frac, color, shadow=True):
    """글자를 (cx, cy) 가운데에 그린다."""
    font, size = Fonts.get(frac, korean)
    x = cx - text_width(text, size) / 2
    if shadow:
        font.draw(x + max(1, size // 14), cy - max(1, size // 14), text, (4, 8, 18))
    font.draw(x, cy, text, color)


class Leaf:
    """바람에 날려 오른쪽으로 흘러가는 이파리 하나."""

    def reset(self, first=False):
        w, h = camera.canvas_w, camera.canvas_h
        k = h / 720.0
        self.x = random.uniform(-0.1 * w, 1.0 * w) if first else random.uniform(-0.15 * w, 0.0)
        self.y = random.uniform(0.15 * h, 1.05 * h)
        self.vx = random.uniform(50, 120) * k
        self.vy = random.uniform(-12, -34) * k
        self.size = random.uniform(10, 20) * k
        self.kind = random.randrange(3)
        self.angle = random.uniform(0, math.tau)
        self.spin = random.uniform(-2.5, 2.5)
        self.phase = random.uniform(0, math.tau)
        self.freq = random.uniform(1.2, 2.4)
        self.wobble = random.uniform(10, 28) * k
        return self

    def update(self, dt, wind):
        self.x += self.vx * wind * dt
        self.y += self.vy * dt
        self.angle += self.spin * wind * dt
        if self.x > camera.canvas_w * 1.05 or self.y < camera.canvas_h * 0.08:
            self.reset()

    def draw(self, image, t):
        y = self.y + math.sin(t * self.freq + self.phase) * self.wobble
        image.clip_composite_draw(self.kind * 16, 0, 16, 16, self.angle, '', self.x, y, self.size, self.size)


class Button:
    """마우스를 올리면 눌린 모양 그림으로 바뀌고 소리가 나는 버튼."""
    normal = None
    pressed = None

    def __init__(self, key, cx, cy, w, action):
        self.key = key
        self.cx, self.cy = cx, cy
        self.w = w
        self.h = w / BUTTON_RATIO
        self.action = action
        self.hovered = False

    def contains(self, x, y):
        return abs(x - self.cx) <= self.w / 2 and abs(y - self.cy) <= self.h / 2

    def set_hover(self, hovered):
        if hovered and not self.hovered:
            sound.play('hover')           # 올리는 순간 한 번만
        self.hovered = hovered

    def draw(self):
        image = Button.pressed if self.hovered else Button.normal
        image.draw(self.cx, self.cy, self.w, self.h)
        text, korean = label(self.key)
        drop = self.h * 0.05 if self.hovered else 0.0           # 눌린 모양: 글자도 조금 내려간다
        color = (255, 255, 255) if self.hovered else (205, 220, 245)
        draw_text(text, korean, self.cx, self.cy - self.h * 0.04 - drop, 0.040, color)


class Slider:
    """음량 슬라이더. 클릭하거나 끌어서 0~1 값을 바꾼다."""

    def __init__(self, key, cx, cy, width, get, set_):
        self.key = key
        self.x0 = cx - width / 2
        self.x1 = cx + width / 2
        self.cy = cy
        self.get, self.set = get, set_
        self.dragging = False

    def hit(self, x, y):
        return self.x0 - 14 <= x <= self.x1 + 14 and abs(y - self.cy) <= 22

    def move_to(self, x):
        self.set(max(0.0, min(1.0, (x - self.x0) / (self.x1 - self.x0))))

    def draw(self, pixels, k):
        value = self.get()
        h = 8 * k
        pixels['gray'].draw((self.x0 + self.x1) / 2, self.cy, self.x1 - self.x0, h)
        if value > 0:
            pixels['blue'].draw(self.x0 + (self.x1 - self.x0) * value / 2, self.cy, (self.x1 - self.x0) * value, h)
        knob_x = self.x0 + (self.x1 - self.x0) * value
        pixels['blue'].draw(knob_x, self.cy, 14 * k, 30 * k)
        pixels['dark'].draw(knob_x, self.cy, 8 * k, 22 * k)


# ---------------------------------------------------------------- 모드 상태
background = None
leaves = []
leaf_image = None
pixels = {}
panel_image = None
buttons = {}              # 화면 이름 -> 버튼 목록
sliders = []
screen = 'MAIN'           # MAIN SETTINGS INFO
age = 0.0
fade = 0.0
starting = False


def go(name):
    global screen
    screen = name


def start_game():
    global starting
    starting = True


def init():
    global background, leaves, leaf_image, pixels, panel_image, buttons, sliders, screen, age, fade, starting
    camera.init()
    camera.x = 0.0
    settings.load()
    bgm.play()                            # 곡은 게임 안에서도 이어진다
    bgm.apply_settings()
    Fonts.load(camera.canvas_h)
    Button.normal = load_image('Resources/title/button.png')
    Button.pressed = load_image('Resources/title/button_hover.png')
    panel_image = load_image('Resources/title/panel.png')
    leaf_image = load_image('Resources/title/leaf.png')
    pixels = {name: load_image(f'Resources/ui/{name}.png') for name in ('dark', 'gray', 'blue')}
    background = Background()
    leaves = [Leaf().reset(first=True) for _ in range(LEAF_COUNT)]

    w, h = camera.canvas_w, camera.canvas_h
    bw = h * 0.50
    buttons = {
        'MAIN': [Button('start', w / 2, h * 0.47, bw, start_game),
                 Button('settings', w / 2, h * 0.345, bw, lambda: go('SETTINGS')),
                 Button('info', w / 2, h * 0.22, bw, lambda: go('INFO'))],
    }
    pw = h * 0.96
    ph = pw / 1.5
    back_y = h / 2 - ph * 0.36
    buttons['SETTINGS'] = [Button('back', w / 2, back_y, bw * 0.6, lambda: go('MAIN'))]
    buttons['INFO'] = [Button('back', w / 2, back_y, bw * 0.6, lambda: go('MAIN'))]

    def set_bgm(v):
        settings.bgm_level = v
        bgm.apply_settings()

    def set_sfx(v):
        settings.sfx_level = v

    track = pw * 0.42
    sliders = [Slider('bgm', w / 2 + pw * 0.10, h / 2 + ph * 0.08, track, lambda: settings.bgm_level, set_bgm),
               Slider('sfx', w / 2 + pw * 0.10, h / 2 - ph * 0.12, track, lambda: settings.sfx_level, set_sfx)]
    screen, age, fade, starting = 'MAIN', 0.0, 0.0, False


def finish():
    settings.save()


def pause():
    pass


def resume():
    pass


def mouse_pos(event):
    return event.x, camera.canvas_h - 1 - event.y


def handle_events():
    global screen
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if starting:
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            if screen == 'MAIN':
                game_framework.quit()
            else:
                sound.play('click')
                go('MAIN')
        elif event.type == SDL_MOUSEMOTION:
            x, y = mouse_pos(event)
            for button in buttons[screen]:
                button.set_hover(button.contains(x, y))
            for slider in sliders:
                if slider.dragging:
                    slider.move_to(x)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            x, y = mouse_pos(event)
            for button in buttons[screen]:
                if button.contains(x, y):
                    sound.play('click')
                    button.hovered = False
                    button.action()
                    break
            else:
                if screen == 'SETTINGS':
                    for slider in sliders:
                        if slider.hit(x, y):
                            slider.dragging = True
                            slider.move_to(x)
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            for slider in sliders:
                if slider.dragging:
                    slider.dragging = False
                    settings.save()
                    sound.play('click')              # 바꾼 효과음 음량을 들어 볼 수 있다


def update():
    global age, fade
    dt = game_framework.real_frame_time
    age += dt
    wind = 1.0 + 0.6 * math.sin(age * 0.5)           # 바람이 세졌다 약해졌다 한다
    for leaf in leaves:
        leaf.update(dt, wind)
    if starting:
        fade += dt / FADE_TIME
        if fade >= 1.0:
            import play_mode                          # 필요한 순간에 불러온다 (게임 쪽 준비가 무겁다)
            game_framework.change_mode(play_mode)


def draw_background():
    """게임 배경 그대로, 층마다 바람에 살짝 좌우로 흔들린다."""
    h, w = camera.canvas_h, camera.canvas_w
    bg_scale = h / VISIBLE_H
    tile_w = round(SRC_W * bg_scale)
    gust = 0.65 + 0.35 * math.sin(age * 0.37)
    for i, (image, speed) in enumerate(zip(background.images, background.speeds)):
        amp = SWAY_BY_SPEED.get(round(speed, 2), 0.0) * (h / 720.0) * gust
        sway = amp * math.sin(age * SWAY_SPEED + i * 0.9)
        x = -(int(sway) % tile_w)
        while x < w:
            image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H, x, 0, tile_w, h)
            x += tile_w


def draw_title():
    w, h = camera.canvas_w, camera.canvas_h
    bob = math.sin(age * 1.3) * h * 0.006
    draw_text('SHADOW', False, w / 2, h * 0.72 + bob, 0.17, (214, 228, 255))
    text, korean = label('subtitle')
    draw_text(text, korean, w / 2, h * 0.62 + bob, 0.042, (170, 195, 235))


def draw_panel(title_key):
    w, h = camera.canvas_w, camera.canvas_h
    pw = h * 0.96
    ph = pw / 1.5
    pixels['dark'].opacify(0.45)
    pixels['dark'].draw(w / 2, h / 2, w, h)
    pixels['dark'].opacify(1.0)
    panel_image.draw(w / 2, h / 2, pw, ph)
    text, korean = label(title_key)
    draw_text(text, korean, w / 2, h / 2 + ph * 0.36, 0.055, (225, 235, 255))
    return pw, ph


def draw_settings():
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = draw_panel('settings')
    k = h / 720.0
    for slider in sliders:
        slider.draw(pixels, k)
        text, korean = label(slider.key)
        draw_text(text, korean, w / 2 - pw * 0.30, slider.cy - h * 0.012, 0.036, (205, 220, 245), shadow=False)
        percent = f'{round(slider.get() * 100)}%'
        draw_text(percent, False, slider.x1 + pw * 0.075, slider.cy - h * 0.012, 0.034, (170, 200, 245), shadow=False)


def draw_info():
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = draw_panel('info')
    y = h / 2 + ph * 0.27
    step = h * 0.036
    for (ko, en), heading in INFO_LINES:
        text, korean = (ko, True) if Fonts.paths else (en, False)
        if text:
            color = (150, 200, 255) if heading else (215, 225, 245)
            draw_text(text, korean, w / 2, y, 0.029 if not heading else 0.032, color, shadow=False)
            y -= step
        else:
            y -= step * 0.5                           # 빈 줄은 반만


def render():
    clear_canvas()
    draw_background()
    pixels['dark'].opacify(0.18)                      # 글씨가 잘 보이도록 살짝 어둡게
    pixels['dark'].draw(camera.canvas_w / 2, camera.canvas_h / 2, camera.canvas_w, camera.canvas_h)
    pixels['dark'].opacify(1.0)
    for leaf in leaves:
        leaf.draw(leaf_image, age)
    if screen == 'MAIN':
        draw_title()
    elif screen == 'SETTINGS':
        draw_settings()
    elif screen == 'INFO':
        draw_info()
    for button in buttons[screen]:
        button.draw()
    if starting:                                       # 게임 시작: 화면이 어두워진다
        pixels['dark'].opacify(min(1.0, fade))
        for _ in range(2):
            pixels['dark'].draw(camera.canvas_w / 2, camera.canvas_h / 2, camera.canvas_w, camera.canvas_h)
        pixels['dark'].opacify(1.0)
    update_canvas()

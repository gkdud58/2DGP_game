"""메뉴 화면(타이틀 · 일시정지)이 같이 쓰는 부품: 글자, 버튼, 슬라이더, 창, 설정 창.

버튼은 마우스를 올리면 눌린 모양 그림으로 바뀌고 소리가 난다.
글자는 윈도우 한글 글꼴(맑은 고딕)이 있으면 한글, 없으면 영어로 나온다.
"""
import os

from pico2d import load_image, load_font
from sdl2 import SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT

import bgm
import camera
import settings
import sound

BUTTON_RATIO = 320 / 72   # 버튼 그림 가로세로 비
KO_FONT_PATHS = ('C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/malgunbd.ttf')
KO_PATH = next((p for p in KO_FONT_PATHS if os.path.exists(p)), None)     # 없으면 None -> 영어

# 글자: (한글, 영어)
TEXT = {
    'start': ('게임 시작', 'START'), 'settings': ('설정', 'SETTINGS'), 'info': ('정보', 'INFO'),
    'back': ('뒤로', 'BACK'), 'bgm': ('배경음악', 'MUSIC'), 'sfx': ('효과음', 'SOUND'),
    'resume': ('게임 재개', 'RESUME'), 'lobby': ('로비로 이동', 'MAIN MENU'), 'quit': ('게임 종료', 'QUIT'),
    'paused': ('일시정지', 'PAUSED'),
}

_fonts = {}
images = {}


def load_images():
    """버튼 · 창 · 색 조각 그림을 한 번만 불러온다."""
    if images:
        return
    images['button'] = load_image('Resources/title/button.png')
    images['button_hover'] = load_image('Resources/title/button_hover.png')
    images['panel'] = load_image('Resources/title/panel.png')
    for name in ('dark', 'gray', 'blue'):
        images[name] = load_image(f'Resources/ui/{name}.png')


def label(key):
    ko, en = TEXT[key]
    return (ko, True) if KO_PATH else (en, False)


def font_for(frac, korean):
    """frac: 화면 높이에 대한 글자 크기 비율. (글꼴, 픽셀 크기)"""
    size = max(10, int(camera.canvas_h * frac))
    path = KO_PATH if (korean and KO_PATH) else 'Resources/font/ENCR10B.TTF'
    if (path, size) not in _fonts:
        _fonts[(path, size)] = load_font(path, size)
    return _fonts[(path, size)], size


def text_width(text, size):
    return sum(size * (0.58 if ord(c) < 128 else 1.0) for c in text)


def draw_text(text, korean, cx, cy, frac, color, shadow=True):
    """글자를 (cx, cy) 가운데에 그린다."""
    font, size = font_for(frac, korean)
    x = cx - text_width(text, size) / 2
    if shadow:
        font.draw(x + max(1, size // 14), cy - max(1, size // 14), text, (4, 8, 18))
    font.draw(x, cy, text, color)


def dim(opacity):
    """화면 전체를 어둡게 한다."""
    images['dark'].opacify(opacity)
    images['dark'].draw(camera.canvas_w / 2, camera.canvas_h / 2, camera.canvas_w, camera.canvas_h)
    images['dark'].opacify(1.0)


class Button:
    """마우스를 올리면 눌린 모양 그림으로 바뀌고 소리가 나는 버튼. 그림의 크기에 딱 맞게 그린다."""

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
        image = images['button_hover'] if self.hovered else images['button']
        image.draw(self.cx, self.cy, self.w, self.h)
        text, korean = label(self.key)
        drop = self.h * 0.05 if self.hovered else 0.0           # 눌린 모양: 글자도 조금 내려간다
        color = (255, 255, 255) if self.hovered else (205, 220, 245)
        draw_text(text, korean, self.cx, self.cy - self.h * 0.04 - drop, 0.040, color)


MOUSE_EVENTS = (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP)


def mouse_xy(event):
    """마우스 이벤트의 위치 (아래가 0 인 좌표). 키보드 같은 다른 이벤트에는 위치가 없어서 None."""
    if event.type not in MOUSE_EVENTS:
        return None
    return event.x, camera.canvas_h - 1 - event.y


def handle_buttons(event, buttons):
    """버튼 목록에 마우스 이벤트를 넣는다. 버튼이 눌렸으면 True."""
    pos = mouse_xy(event)
    if pos is None:
        return False                  # 키를 뗐을 때처럼 위치가 없는 이벤트는 무시한다
    x, y = pos
    if event.type == SDL_MOUSEMOTION:
        for button in buttons:
            button.set_hover(button.contains(x, y))
    elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
        for button in buttons:
            if button.contains(x, y):
                sound.play('click')
                button.hovered = False
                button.action()
                return True
    return False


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

    def draw(self, k):
        value = self.get()
        h = 8 * k
        images['gray'].draw((self.x0 + self.x1) / 2, self.cy, self.x1 - self.x0, h)
        if value > 0:
            images['blue'].draw(self.x0 + (self.x1 - self.x0) * value / 2, self.cy, (self.x1 - self.x0) * value, h)
        knob_x = self.x0 + (self.x1 - self.x0) * value
        images['blue'].draw(knob_x, self.cy, 14 * k, 30 * k)
        images['dark'].draw(knob_x, self.cy, 8 * k, 22 * k)


def panel_size():
    pw = camera.canvas_h * 0.96
    return pw, pw / 1.5


def draw_panel(title_key):
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = panel_size()
    images['panel'].draw(w / 2, h / 2, pw, ph)
    text, korean = label(title_key)
    draw_text(text, korean, w / 2, h / 2 + ph * 0.36, 0.055, (225, 235, 255))
    return pw, ph


def back_button(on_back):
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = panel_size()
    return Button('back', w / 2, h / 2 - ph * 0.36, h * 0.30, on_back)


class SettingsPanel:
    """배경음악 · 효과음 음량 설정 창 (타이틀과 일시정지 메뉴가 같이 쓴다)."""

    def __init__(self, on_back):
        w, h = camera.canvas_w, camera.canvas_h
        pw, ph = panel_size()
        self.buttons = [back_button(on_back)]

        def set_bgm(v):
            settings.bgm_level = v
            bgm.apply_settings()

        def set_sfx(v):
            settings.sfx_level = v

        track = pw * 0.42
        self.sliders = [Slider('bgm', w / 2 + pw * 0.10, h / 2 + ph * 0.08, track, lambda: settings.bgm_level, set_bgm),
                        Slider('sfx', w / 2 + pw * 0.10, h / 2 - ph * 0.12, track, lambda: settings.sfx_level, set_sfx)]

    def handle_event(self, event):
        pos = mouse_xy(event)
        if pos is None:
            return
        x, y = pos
        if event.type == SDL_MOUSEMOTION:
            for slider in self.sliders:
                if slider.dragging:
                    slider.move_to(x)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            if handle_buttons(event, self.buttons):
                return
            for slider in self.sliders:
                if slider.hit(x, y):
                    slider.dragging = True
                    slider.move_to(x)
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            for slider in self.sliders:
                if slider.dragging:
                    slider.dragging = False
                    settings.save()
                    sound.play('click')              # 바꾼 효과음 음량을 들어 볼 수 있다
        if event.type == SDL_MOUSEMOTION:
            handle_buttons(event, self.buttons)

    def draw(self):
        w, h = camera.canvas_w, camera.canvas_h
        pw, ph = draw_panel('settings')
        k = h / 720.0
        for slider in self.sliders:
            slider.draw(k)
            text, korean = label(slider.key)
            draw_text(text, korean, w / 2 - pw * 0.30, slider.cy - h * 0.012, 0.036, (205, 220, 245), shadow=False)
            draw_text(f'{round(slider.get() * 100)}%', False, slider.x1 + pw * 0.075, slider.cy - h * 0.012,
                      0.034, (170, 200, 245), shadow=False)
        for button in self.buttons:
            button.draw()


INFO_LINES = (
    (('조작', 'CONTROLS'), True),
    (('A · D  이동      Space  점프 (공중에서 한 번 더 = 대시)', 'A D move    Space jump (again in air = dash)'), False),
    (('좌클릭  마법 공격        우클릭  패링', 'Left click magic    Right click parry'), False),
    (('Q  분신 놓기 (다시 누르면 돌아가기)', 'Q clone (press again to return)'), False),
    (('E  푸른 화염 (혼 2개)      R  재시작      ESC  메뉴', 'E blue flame (2 souls)    R restart    ESC menu'), False),
    (('', ''), False),
    (('게임', 'GAME'), True),
    (('혼을 모아 숲의 끝 네크로맨서를 쓰러뜨리세요', 'Collect souls and defeat the Necromancer'), False),
    (('', ''), False),
    (('음악  Nordic Exploration - Forgotten Forest', 'Music  Nordic Exploration - Forgotten Forest'), False),
    (('Shadow  |  Python + pico2d', 'Shadow  |  Python + pico2d'), False),
)


class InfoPanel:
    """조작법과 게임 설명 창 (타이틀과 일시정지 메뉴가 같이 쓴다)."""

    def __init__(self, on_back):
        self.buttons = [back_button(on_back)]

    def handle_event(self, event):
        handle_buttons(event, self.buttons)

    def draw(self):
        w, h = camera.canvas_w, camera.canvas_h
        pw, ph = draw_panel('info')
        y = h / 2 + ph * 0.27
        step = h * 0.036
        for (ko, en), heading in INFO_LINES:
            text, korean = (ko, True) if KO_PATH else (en, False)
            if text:
                color = (150, 200, 255) if heading else (215, 225, 245)
                draw_text(text, korean, w / 2, y, 0.029 if not heading else 0.032, color, shadow=False)
                y -= step
            else:
                y -= step * 0.5                           # 빈 줄은 반만
        for button in self.buttons:
            button.draw()

"""메뉴 화면(타이틀 · 일시정지)이 같이 쓰는 부품: 글자, 버튼, 슬라이더, 창, 설정 창.

버튼은 마우스를 올리면 눌린 모양 그림으로 바뀌고 소리가 난다.
글자는 윈도우 한글 글꼴(맑은 고딕)이 있으면 한글, 없으면 영어로 나온다.
"""
from pico2d import load_image
from sdl2 import SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT

import bgm
import camera
import fonts
import settings
import sound

BUTTON_RATIO = 320 / 72   # 버튼 그림 가로세로 비
KO_PATH = fonts.PATH      # 게임에 넣은 도트 한글 글꼴이라 어느 컴퓨터에서나 한글이 나온다

# 글자: (한글, 영어)
TEXT = {
    'start': ('게임 시작', 'START'), 'settings': ('설정', 'SETTINGS'), 'info': ('정보', 'INFO'),
    'back': ('뒤로', 'BACK'), 'bgm': ('배경음악', 'MUSIC'), 'sfx': ('효과음', 'SOUND'),
    'to_lobby': ('로비로 돌아가기', 'BACK TO MENU'), 'to_checkpoint': ('마지막 체크포인트  (R)', 'LAST CHECKPOINT (R)'), 'resume': ('게임 재개', 'RESUME'), 'lobby': ('로비로 이동', 'MAIN MENU'), 'quit': ('게임 종료', 'QUIT'),
    'paused': ('일시정지', 'PAUSED'),
}

images = {}
BUTTON_KEYS = ('start', 'settings', 'info', 'back', 'to_lobby', 'to_checkpoint', 'resume', 'lobby', 'quit')    # 버튼에 쓰이는 문구들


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


def font_for(frac, korean=True):
    """frac: 화면 높이에 대한 글자 크기 비율. (글꼴, 픽셀 크기)"""
    return fonts.get(camera.canvas_h * frac)


def text_width(text, size):
    return fonts.text_width(text, size)


def draw_text(text, korean, cx, cy, frac, color, shadow=True):
    """글자를 (cx, cy) 가운데에 그린다."""
    font, size = font_for(frac, korean)
    x = cx - text_width(text, size) / 2
    if shadow:
        font.draw(x + max(1, size // 14), cy - max(1, size // 14), text, (4, 8, 18))
    font.draw(x, cy, text, color)


BUTTON_W_FRAC = 0.333     # 모든 버튼의 가로 (화면 높이 대비). 버튼은 어디서나 이 크기로 통일한다
UI_BUTTON_K = 0.8         # 버튼 크기 배율 (1 이 처음 크기, 모든 버튼에 적용)
UI_TEXT_K = 0.7           # 버튼 · 설정 창 · 정보 창 글씨 크기 배율 (1 이 처음 크기)


def _t(text, korean, cx, cy, frac, color, shadow=True):
    """버튼 · 창 글씨용: 글씨 크기에 UI_TEXT_K 를 곱해서 그린다."""
    draw_text(text, korean, cx, cy, frac * UI_TEXT_K, color, shadow)


def _tl(text, korean, x, cy, frac, color, shadow=True):
    draw_text_left(text, korean, x, cy, frac * UI_TEXT_K, color, shadow)


def dim(opacity):
    """화면 전체를 어둡게 한다."""
    images['dark'].opacify(opacity)
    images['dark'].draw(camera.canvas_w / 2, camera.canvas_h / 2, camera.canvas_w, camera.canvas_h)
    images['dark'].opacify(1.0)


_text_frac_cache = {}


def button_text_frac():
    """모든 버튼이 같이 쓰는 글씨 크기: 버튼에 쓰이는 문구 중 가장 긴 것이 버튼 안에 들어가는 크기에 맞춘다."""
    h = camera.canvas_h
    if h not in _text_frac_cache:
        width = h * BUTTON_W_FRAC * UI_BUTTON_K * 0.80                    # 글씨가 차지해도 되는 가로
        frac = 0.032
        for _ in range(8):
            fits = True
            for key in BUTTON_KEYS:
                text, korean = label(key)
                font, size = font_for(frac * UI_TEXT_K, korean)
                if fonts.measure(font, text) > width:
                    fits = False
                    break
            if fits:
                break
            frac *= 0.88
        _text_frac_cache[h] = frac
    return _text_frac_cache[h]


class Button:
    """마우스를 올리면 눌린 모양 그림으로 바뀌고 소리가 나는 버튼. 그림의 크기에 딱 맞게 그린다."""

    def __init__(self, key, cx, cy, w, action):
        self.key = key
        self.cx, self.cy = cx, cy
        self.w = camera.canvas_h * BUTTON_W_FRAC * UI_BUTTON_K      # 모든 버튼은 같은 크기 (호출할 때 넘기는 w 는 쓰지 않는다)
        self.h = self.w / BUTTON_RATIO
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
        frac = button_text_frac()                               # 모든 버튼의 글씨 크기는 같다
        _t(text, korean, self.cx, self.cy - self.h * 0.04 - drop, frac, color)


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
    _t(text, korean, w / 2, h / 2 + ph * 0.36, 0.045, (225, 235, 255))
    return pw, ph


def back_button(on_back):
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = panel_size()
    return Button('back', w / 2, h / 2 - ph * 0.36, h * 0.20, on_back)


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
            _t(text, korean, w / 2 - pw * 0.30, slider.cy - h * 0.012, 0.029, (205, 220, 245), shadow=False)
            _t(f'{round(slider.get() * 100)}%', False, slider.x1 + pw * 0.075, slider.cy - h * 0.012,
                      0.027, (170, 200, 245), shadow=False)
        for button in self.buttons:
            button.draw()


# 정보 창 내용: 조작 (키, 설명)
CONTROLS = (
    ('A  /  D', '이동'),
    ('Space', '점프  (공중에서 한 번 더 누르면 대시)'),
    ('좌클릭', '마법 공격  (마우스 방향)'),
    ('우클릭', '패링  (적의 공격을 막고 혼을 얻는다)'),
    ('Q', '분신 놓기  (다시 누르면 돌아간다)'),
    ('E', '푸른 화염  (혼 구슬 2개)'),
    ('R', '다시 시작  (쓰러졌을 때)'),
    ('ESC', '메뉴'),
)
GOAL = ('적을 쓰러뜨려 혼을 모으고,', '숲의 끝에 있는 네크로맨서를 쓰러뜨리세요.')
CREDITS = ('음악  Nordic Exploration - Forgotten Forest', '글꼴  Galmuri11  |  Python + pico2d')


def draw_text_left(text, korean, x, cy, frac, color, shadow=True):
    """글자를 x 에서부터 왼쪽 맞춤으로 그린다."""
    font, size = font_for(frac, korean)
    if shadow:
        font.draw(x + max(1, size // 14), cy - max(1, size // 14), text, (4, 8, 18))
    font.draw(x, cy, text, color)


class InfoPanel:
    """조작법과 게임 설명 창 (타이틀과 일시정지 메뉴가 같이 쓴다).

    위에서부터 [조작] 키와 설명을 두 줄 칸으로 나란히, [목표], 맨 아래에 만든 이야기를 작게 보여 준다.
    """

    def __init__(self, on_back):
        w, h = camera.canvas_w, camera.canvas_h
        self.buttons = [Button('back', w / 2, h * 0.12, h * 0.20, on_back)]

    def handle_event(self, event):
        handle_buttons(event, self.buttons)

    def heading(self, text, y):
        w, h = camera.canvas_w, camera.canvas_h
        pw = h * 0.96
        _t(text, True, w / 2, y, 0.028, (150, 200, 255), shadow=False)
        line = h * 0.0035
        for side in (-1, 1):                                   # 제목 양옆의 가는 줄
            width = pw * 0.30
            images['gray'].draw(w / 2 + side * (pw * 0.075 + fonts.text_width(text, fonts.get(h * 0.028 * UI_TEXT_K)[1]) / 2 + width / 2),
                                y + h * 0.012, width, max(1, line))

    def draw(self):
        w, h = camera.canvas_w, camera.canvas_h
        pw = h * 0.96
        images['panel'].draw(w / 2, h / 2, pw, h * 0.88)
        _t(label('info')[0], True, w / 2, h * 0.885, 0.045, (225, 235, 255))
        key_x = w / 2 - pw * 0.40
        desc_x = w / 2 - pw * 0.17
        self.heading('조작', h * 0.805)
        y = h * 0.745
        for keys, desc in CONTROLS:
            _tl(keys, True, key_x, y, 0.025, (255, 222, 140), shadow=False)
            _tl(desc, True, desc_x, y, 0.024, (222, 232, 248), shadow=False)
            y -= h * 0.043
        self.heading('목표', h * 0.385)
        y = h * 0.335
        for line in GOAL:
            _t(line, True, w / 2, y, 0.024, (222, 232, 248), shadow=False)
            y -= h * 0.040
        y = h * 0.245
        for line in CREDITS:
            _t(line, True, w / 2, y, 0.022, (130, 150, 185), shadow=False)
            y -= h * 0.042
        for button in self.buttons:
            button.draw()

"""타이틀 화면.

게임 배경 그대로에, 빛줄기만 천천히 오른쪽에서 왼쪽으로 흘러간다.
[게임 시작] [설정] [정보] 버튼이 있고, 마우스를 올리면 눌린 모양으로 바뀌며 소리가 난다.
- 설정: 배경음악 / 효과음 음량 (슬라이더). settings.json 에 저장된다.
- 정보: 조작법과 만든 이야기.
"""
import math

from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE

import bgm
import camera
import fonts
import game_framework
import settings
import sound
import ui
from background import Background, LAYERS, SRC_W, VISIBLE_H

# ---- 빛줄기(Lights 층)만 천천히 오른쪽에서 왼쪽으로 흘러간다. 나머지 배경은 그대로 ----
LIGHT_SPEED = 14.0        # 흐르는 속도 (화면 높이 720 기준 픽셀/초)
FADE_TIME = 0.5           # 게임 시작 때 어두워지는 시간 (초)

# ---------------------------------------------------------------- 모드 상태
background = None
main_buttons = []
info_panel = None
settings_panel = None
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
    import hint_mode
    hint_mode.seen.clear()                            # 새 게임: 안내를 처음부터 다시 보여 준다


def init():
    global background, main_buttons, info_panel, settings_panel, screen, age, fade, starting
    camera.init()
    camera.x = 0.0
    settings.load()
    bgm.play()                            # 곡은 게임 안에서도 이어진다
    bgm.apply_settings()
    ui.load_images()
    background = Background()
    w, h = camera.canvas_w, camera.canvas_h
    bw = h * 0.333                        # 버튼 가로 (처음의 2/3)
    main_buttons = [ui.Button('start', w / 2, h * 0.47, bw, start_game),
                    ui.Button('settings', w / 2, h * 0.365, bw, lambda: go('SETTINGS')),
                    ui.Button('info', w / 2, h * 0.26, bw, lambda: go('INFO')),
                    ui.Button('quit', w / 2, h * 0.155, bw, game_framework.quit)]
    info_panel = ui.InfoPanel(lambda: go('MAIN'))
    settings_panel = ui.SettingsPanel(lambda: go('MAIN'))
    screen, age, fade, starting = 'MAIN', 0.0, 0.0, False


def finish():
    settings.save()


def pause():
    pass


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if starting:
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            continue                          # 타이틀에서는 ESC 를 눌러도 아무 일도 일어나지 않는다
        elif screen == 'MAIN':
            ui.handle_buttons(event, main_buttons)
        elif screen == 'SETTINGS':
            settings_panel.handle_event(event)
        elif screen == 'INFO':
            info_panel.handle_event(event)


def update():
    global age, fade
    age += game_framework.real_frame_time
    if starting:
        fade += game_framework.real_frame_time / FADE_TIME
        if fade >= 1.0:
            import play_mode                          # 필요한 순간에 불러온다 (게임 쪽 준비가 무겁다)
            game_framework.change_mode(play_mode)


def draw_background():
    """게임 배경 그대로. 빛줄기 층(Lights)만 천천히 오른쪽에서 왼쪽으로 움직인다."""
    h, w = camera.canvas_h, camera.canvas_w
    bg_scale = h / VISIBLE_H
    tile_w = round(SRC_W * bg_scale)
    flow = age * LIGHT_SPEED * (h / 720.0)
    for (name, _), image in zip(LAYERS, background.images):
        shift = flow if 'Lights' in name else 0.0
        x = -(round(shift) % tile_w)               # 왼쪽으로 흐르다 한 장 길이만큼 가면 이어진다
        while x < w:
            image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H, x, 0, tile_w, h)
            x += tile_w


TITLE = 'SHADOW'
TITLE_SHAKE = 0.010        # 글자가 흔들리는 폭 (화면 높이 대비)


def draw_title():
    """제목: 부드러운 장식 글꼴로, 글자마다 따로 살짝살짝 흔들린다 (그림자가 일렁이는 느낌)."""
    w, h = camera.canvas_w, camera.canvas_h
    font, size = fonts.get_title(h * 0.17)
    tracking = size * 0.06                                          # 글자 사이를 조금 벌려 겹치지 않게
    total = fonts.measure(font, TITLE) + tracking * (len(TITLE) - 1)
    left = w / 2 - total / 2
    base_y = h * 0.74
    amp = h * TITLE_SHAKE
    for i, ch in enumerate(TITLE):
        x = left + fonts.measure(font, TITLE[:i]) + tracking * i   # 앞 글자까지의 폭 (글자 사이 간격 반영)
        cw = fonts.measure(font, ch)
        # 천천히 출렁이는 움직임 + 가끔 파르르 떠는 잔떨림 (글자마다 시간차)
        dy = math.sin(age * 1.7 + i * 0.9) * amp * 0.7 + math.sin(age * 6.5 + i * 2.3) * amp * 0.25
        dx = math.sin(age * 1.3 + i * 1.7) * amp * 0.45
        glow = 0.88 + 0.12 * math.sin(age * 2.1 + i * 1.1)         # 밝기도 살짝 일렁인다
        color = (int(214 * glow), int(228 * glow), int(255 * glow))
        gx = x + dx
        font.draw(gx + size * 0.03, base_y + dy - size * 0.03, ch, (4, 8, 18))     # 그림자
        font.draw(gx, base_y + dy, ch, color)


def render():
    clear_canvas()
    draw_background()
    ui.dim(0.18)                                      # 글씨가 잘 보이도록 살짝 어둡게
    if screen == 'MAIN':
        draw_title()
        for button in main_buttons:
            button.draw()
    else:
        ui.dim(0.45)
        if screen == 'SETTINGS':
            settings_panel.draw()
        else:
            info_panel.draw()
    if starting:                                       # 게임 시작: 화면이 어두워진다
        ui.dim(min(1.0, fade))
        ui.dim(min(1.0, fade))
    update_canvas()

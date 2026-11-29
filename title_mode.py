"""타이틀 화면.

게임 배경 그대로에 바람이 부는 것처럼 배경 층이 살짝 좌우로 흔들린다.
[게임 시작] [설정] [정보] 버튼이 있고, 마우스를 올리면 눌린 모양으로 바뀌며 소리가 난다.
- 설정: 배경음악 / 효과음 음량 (슬라이더). settings.json 에 저장된다.
- 정보: 조작법과 만든 이야기.
"""
import math

from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE

import bgm
import camera
import game_framework
import settings
import sound
import ui
from background import Background, SRC_W, VISIBLE_H

# ---- 바람에 흔들리는 정도: 배경 층의 시차 값 -> 흔들림 폭 (화면 높이 720 기준 픽셀) ----
SWAY_BY_SPEED = {0.00: 0.0, 0.05: 0.4, 0.10: 0.6, 0.18: 1.0, 0.28: 1.4, 0.38: 1.8, 0.50: 2.2, 0.65: 2.0, 0.80: 1.2, 1.00: 0.0}
SWAY_SPEED = 0.55         # 흔들리는 빠르기 (rad/s)
FADE_TIME = 0.5           # 게임 시작 때 어두워지는 시간 (초)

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

# ---------------------------------------------------------------- 모드 상태
background = None
main_buttons = []
info_back = None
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


def init():
    global background, main_buttons, info_back, settings_panel, screen, age, fade, starting
    camera.init()
    camera.x = 0.0
    settings.load()
    bgm.play()                            # 곡은 게임 안에서도 이어진다
    bgm.apply_settings()
    ui.load_images()
    background = Background()
    w, h = camera.canvas_w, camera.canvas_h
    bw = h * 0.50
    main_buttons = [ui.Button('start', w / 2, h * 0.47, bw, start_game),
                    ui.Button('settings', w / 2, h * 0.345, bw, lambda: go('SETTINGS')),
                    ui.Button('info', w / 2, h * 0.22, bw, lambda: go('INFO'))]
    info_back = ui.back_button(lambda: go('MAIN'))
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
            if screen == 'MAIN':
                game_framework.quit()
            else:
                sound.play('click')
                go('MAIN')
        elif screen == 'MAIN':
            ui.handle_buttons(event, main_buttons)
        elif screen == 'SETTINGS':
            settings_panel.handle_event(event)
        elif screen == 'INFO':
            ui.handle_buttons(event, [info_back])


def update():
    global age, fade
    age += game_framework.real_frame_time
    if starting:
        fade += game_framework.real_frame_time / FADE_TIME
        if fade >= 1.0:
            import play_mode                          # 필요한 순간에 불러온다 (게임 쪽 준비가 무겁다)
            game_framework.change_mode(play_mode)


def draw_background():
    """게임 배경 그대로, 층마다 바람에 살짝 좌우로 흔들린다."""
    h, w = camera.canvas_h, camera.canvas_w
    bg_scale = h / VISIBLE_H
    tile_w = round(SRC_W * bg_scale)
    gust = 0.65 + 0.35 * math.sin(age * 0.3)
    for i, (image, speed) in enumerate(zip(background.images, background.speeds)):
        amp = SWAY_BY_SPEED.get(round(speed, 2), 0.0) * (h / 720.0) * gust
        sway = amp * math.sin(age * SWAY_SPEED + i * 0.9)
        x = -(round(sway) % tile_w)
        while x < w:
            image.clip_draw_to_origin(0, 0, SRC_W, VISIBLE_H, x, 0, tile_w, h)
            x += tile_w


def draw_title():
    w, h = camera.canvas_w, camera.canvas_h
    bob = math.sin(age * 1.0) * h * 0.003
    ui.draw_text('SHADOW', False, w / 2, h * 0.72 + bob, 0.17, (214, 228, 255))
    text, korean = ui.label('subtitle')
    ui.draw_text(text, korean, w / 2, h * 0.62 + bob, 0.042, (170, 195, 235))


def draw_info():
    w, h = camera.canvas_w, camera.canvas_h
    pw, ph = ui.draw_panel('info')
    y = h / 2 + ph * 0.27
    step = h * 0.036
    for (ko, en), heading in INFO_LINES:
        text, korean = (ko, True) if ui.KO_PATH else (en, False)
        if text:
            color = (150, 200, 255) if heading else (215, 225, 245)
            ui.draw_text(text, korean, w / 2, y, 0.029 if not heading else 0.032, color, shadow=False)
            y -= step
        else:
            y -= step * 0.5                           # 빈 줄은 반만
    info_back.draw()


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
            draw_info()
    if starting:                                       # 게임 시작: 화면이 어두워진다
        ui.dim(min(1.0, fade))
        ui.dim(min(1.0, fade))
    update_canvas()

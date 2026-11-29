"""안내 문구 창: 구간에 들어서면 화면 가운데에 안내가 뜨고 게임은 멈춘다. E 키를 누르면 이어서 진행한다.

게임 위에 겹쳐 쌓이는 모드이다 (game_framework.push_mode). 열려 있는 동안 게임 장면은 멈춘 채 어둡게 보인다.
"""
import math
import sys

from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_e

import camera
import fonts
import game_framework
import game_world
import sound
import ui

title = ''
text = ''
age = 0.0
lines = []


def show(title_text, body_text):
    """안내 창을 연다 (게임 진행 중 어디서든 부를 수 있다)."""
    global title, text
    title, text = title_text, body_text
    game_framework.push_mode(sys.modules[__name__])


def wrap(body, size, max_width):
    """글을 창 폭에 맞춰 줄바꿈한다 (띄어쓰기 기준)."""
    result, line = [], ''
    for word in body.split(' '):
        trial = word if not line else line + ' ' + word
        if fonts.text_width(trial, size) <= max_width or not line:
            line = trial
        else:
            result.append(line)
            line = word
    if line:
        result.append(line)
    return result


def init():
    global age, lines
    ui.load_images()
    age = 0.0
    _, size = fonts.get(camera.canvas_h * 0.030)
    lines = wrap(text, size, camera.canvas_h * 1.0 * 0.80)
    sound.play('click')


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_e:
            sound.play('click')
            game_framework.pop_mode()                 # E: 닫고 게임으로 돌아간다
            return


def update():
    global age
    age += game_framework.real_frame_time             # 게임은 멈춰 있고, 깜빡이는 안내만 움직인다


def render():
    clear_canvas()
    game_world.render()                               # 멈춘 게임 장면
    ui.dim(0.55)
    w, h = camera.canvas_w, camera.canvas_h
    pw = h * 1.0
    ph = h * (0.30 + 0.05 * len(lines))
    ui.images['panel'].draw(w / 2, h / 2, pw, ph)
    top = h / 2 + ph / 2
    if title:
        ui.draw_text(title, True, w / 2, top - ph * 0.17, 0.034, (150, 200, 255))
    y = top - ph * 0.40
    for line in lines:
        ui.draw_text(line, True, w / 2, y, 0.030, (232, 238, 250), shadow=False)
        y -= h * 0.055
    blink = 0.65 + 0.35 * math.sin(age * 4.0)         # E 안내가 숨 쉬듯 깜빡인다
    shade = int(255 * blink)
    ui.draw_text('E  키를 눌러 계속', True, w / 2, h / 2 - ph / 2 + ph * 0.14, 0.024, (shade, int(shade * 0.87), int(shade * 0.55)), shadow=False)
    update_canvas()

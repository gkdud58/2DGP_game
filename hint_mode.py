"""안내 문구 창: 구간에 들어서면 화면 가운데에 안내가 뜨고 게임은 멈춘다. E 키를 누르면 이어서 진행한다.

여러 쪽짜리 안내(show_pages)도 있다: E 를 누를 때마다 다음 쪽으로 넘어가고 마지막 쪽에서 E 를 누르면 닫힌다.
쪽마다 도형으로 그린 귀여운 그림(hint_art.py)을 넣을 수 있다.

게임 위에 겹쳐 쌓이는 모드이다 (game_framework.push_mode). 열려 있는 동안 게임 장면은 멈춘 채 어둡게 보인다.
"""
import math
import sys

from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_e, SDLK_q

import camera
import fonts
import game_framework
import game_world
import hint_art
import sound
import ui

lines_in = []             # 보여 줄 문장들
pages_in = []             # 여러 쪽 안내: 쪽마다 {'art': 그림 이름 또는 None, 'lines': [(글, 종류)]}  종류: n 보통, gold, red, green
page = 0                  # 지금 보는 쪽
age = 0.0
lines = []                # 창 폭에 맞춰 줄바꿈한 결과
seen = set()              # 이미 보여 준 안내 (죽어서 다시 시작해도 같은 안내를 또 띄우지 않는다. 새 게임을 시작하면 비운다)


def show(texts):
    """안내 창을 연다. texts: 문장 목록 (또는 문장 하나)."""
    global lines_in, pages_in
    pages_in = []
    lines_in = [texts] if isinstance(texts, str) else list(texts)
    game_framework.push_mode(sys.modules[__name__])


def show_pages(pages):
    """여러 쪽짜리 안내 창을 연다. E 로 쪽을 넘긴다."""
    global pages_in, lines_in
    pages_in = list(pages)
    lines_in = []
    game_framework.push_mode(sys.modules[__name__])


def show_pages_once(key, pages):
    if key not in seen:
        seen.add(key)
        show_pages(pages)


def show_once(key, texts):
    """key 로 처음 부를 때만 안내 창을 연다."""
    if key not in seen:
        seen.add(key)
        show(texts)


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
    global age, lines, page
    ui.load_images()
    hint_art.load()
    age = 0.0
    page = 0
    _, size = fonts.get(camera.canvas_h * 0.030)
    lines = []
    for sentence in lines_in:
        lines += wrap(sentence, size, camera.canvas_h * 1.0 * 0.80)
    sound.play('click')


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    global page
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if pages_in and event.type == SDL_KEYDOWN and event.key == SDLK_q:
            if page > 0:
                sound.play('click')
                page -= 1                             # Q: 이전 쪽
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_e:
            sound.play('click')
            if pages_in and page < len(pages_in) - 1:
                page += 1                             # E: 다음 쪽
                return
            game_framework.pop_mode()                 # E: 닫고 게임으로 돌아간다
            return


def update():
    global age
    age += game_framework.real_frame_time             # 게임은 멈춰 있고, 깜빡이는 안내만 움직인다


LINE_STYLE = {'n': (0.030, (232, 238, 250)), 'gold': (0.040, (255, 222, 140)),
              'red': (0.046, (255, 120, 130)), 'green': (0.046, (120, 230, 150))}
PAGE_SCALE = 0.62         # 여러 쪽 안내 창의 전체 크기 (화면 높이 대비)


def key_hint(x, y, H, letter, caption, direction, active, blink):
    """[키] 세모 (+ 아래에 작은 설명). direction: 세모가 가리키는 쪽 (-1 왼쪽, 1 오른쪽)."""
    shade = 0.55 + 0.45 * blink if active else 0.22
    gold = (int(255 * shade), int(222 * shade), int(140 * shade))
    hint_art.shape('tri', x, y, H * 0.045, H * 0.045, gold, direction * -math.pi / 2)
    kx = x + direction * H * 0.075
    hint_art.shape('rrect', kx, y, H * 0.055, H * 0.055, (70, 80, 120), alpha=1.0 if active else 0.45)
    ui.draw_text(letter, False, kx, y - H * 0.004, 0.032 * PAGE_SCALE, (235, 240, 255) if active else (120, 130, 160), shadow=False)
    ui.draw_text(caption, True, x + direction * H * 0.03, y - H * 0.062, 0.028 * PAGE_SCALE, gold, shadow=False)


def render_pages():
    """그림 + 글이 있는 여러 쪽 안내 한 쪽을 그린다."""
    w, h = camera.canvas_w, camera.canvas_h
    H = h * PAGE_SCALE
    pw, ph = H * 1.0, H * 0.86
    ui.images['panel'].draw(w / 2, h / 2, pw, ph)
    top = h / 2 + ph / 2
    current = pages_in[page]
    if current.get('art'):
        hint_art.draw_scene(current['art'], w / 2, top - 0.285 * H, H / 850.0, age)
    y = top - (0.545 if len(current['lines']) >= 3 else 0.58) * H          # 줄이 많으면 조금 위에서 시작한다
    for text, kind in current['lines']:
        frac, color = LINE_STYLE[kind]
        frac *= PAGE_SCALE
        _, size = fonts.get(h * frac)
        for line in wrap(text, size, pw * 0.86):
            ui.draw_text(line, True, w / 2, y, frac, color, shadow=(kind != 'n'))
            y -= h * (frac + 0.022 * PAGE_SCALE)
    count = len(pages_in)
    row = top - 0.755 * H
    for i in range(count):                            # 쪽 표시 (점)
        x = w / 2 + (i - (count - 1) / 2) * H * 0.035
        hint_art.shape('circle', x, row, H * 0.014, H * 0.014, (255, 222, 140) if i == page else (120, 130, 160))
    blink = 0.5 + 0.5 * math.sin(age * 4.0)
    key_hint(w / 2 - H * 0.20, row, H, 'Q', '이전', -1, page > 0, blink)                              # Q: 이전 쪽
    key_hint(w / 2 + H * 0.20, row, H, 'E', '다음' if page < count - 1 else '닫기', 1, True, blink)    # E: 다음 쪽 / 닫기


def render():
    clear_canvas()
    game_world.render()                               # 멈춘 게임 장면
    ui.dim(0.55)
    if pages_in:
        render_pages()
        update_canvas()
        return
    w, h = camera.canvas_w, camera.canvas_h
    pw = h * 1.0
    ph = h * (0.26 + 0.055 * len(lines))
    ui.images['panel'].draw(w / 2, h / 2, pw, ph)
    top = h / 2 + ph / 2
    y = top - ph * 0.27
    for line in lines:
        ui.draw_text(line, True, w / 2, y, 0.030, (232, 238, 250), shadow=False)
        y -= h * 0.055
    blink = 0.65 + 0.35 * math.sin(age * 4.0)         # E 안내가 숨 쉬듯 깜빡인다
    shade = int(255 * blink)
    ui.draw_text('E  키를 눌러 계속', True, w / 2, h / 2 - ph / 2 + ph * 0.14, 0.024, (shade, int(shade * 0.87), int(shade * 0.55)), shadow=False)
    update_canvas()

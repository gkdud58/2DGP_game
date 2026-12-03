"""저장소 화면: 새 게임 또는 저장된 게임을 고른다 (칸 4개 + 뒤로).

저장된 칸에는 플레이 시간이 나오고, 마우스를 올리면 오른쪽 끝에 [삭제] 가 나온다.
[삭제] 는 한 번 누르면 [정말?] 로 바뀌고, 한 번 더 눌러야 지워진다.
"""
from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT

import camera
import game_framework
import save_data
import sound
import title_mode
import ui
from background import Background

FADE_TIME = 0.5

background = None
slots = []                # 칸마다 저장 내용(dict) 또는 None
hover = None              # 마우스가 올라간 칸 (0~3), 'back', None
confirm = None            # 삭제 확인 중인 칸
age = 0.0
fade = 0.0
starting = False


def row_cy(i):
    return camera.canvas_h * (0.66 - 0.14 * i)


def row_rect(i):
    w, h = camera.canvas_w, camera.canvas_h
    cy = row_cy(i)
    return w / 2 - h * 0.50, cy - h * 0.07, w / 2 + h * 0.50, cy + h * 0.07       # x0, y0, x1, y1


def delete_rect(i):
    x0, y0, x1, y1 = row_rect(i)
    h = camera.canvas_h
    cx, cy = x1 - h * 0.10, row_cy(i)
    return cx - h * 0.08, cy - h * 0.028, cx + h * 0.08, cy + h * 0.028


def back_rect():
    w, h = camera.canvas_w, camera.canvas_h
    cx, cy = w / 2 + h * 0.32, h * 0.09
    return cx - h * 0.065, cy - h * 0.032, cx + h * 0.065, cy + h * 0.032


def inside(rect, x, y):
    return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]


def init():
    global background, slots, hover, confirm, age, fade, starting
    camera.init()
    camera.x = 0.0
    ui.load_images()
    background = Background()
    slots = save_data.load_all()
    hover, confirm, age, fade, starting = None, None, 0.0, 0.0, False


def finish():
    pass


def pause():
    pass


def resume():
    pass


def go_back():
    game_framework.change_mode(title_mode)


def find_hover(x, y):
    if inside(back_rect(), x, y):
        return 'back'
    for i in range(save_data.SLOT_COUNT):
        if inside(row_rect(i), x, y):
            return i
    return None


def handle_events():
    global hover, confirm, starting
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if starting:
            continue
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            sound.play('click')
            go_back()
            return
        pos = ui.mouse_xy(event)
        if pos is None:
            continue
        x, y = pos
        if event.type == SDL_MOUSEMOTION:
            now = find_hover(x, y)
            if now != hover and now is not None:
                sound.play('hover')
            hover = now
            if confirm is not None and confirm != now:
                confirm = None                       # 칸에서 마우스가 벗어나면 삭제 확인을 취소한다
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            target = find_hover(x, y)
            if target == 'back':
                sound.play('click')
                go_back()
                return
            if target is None:
                continue
            sound.play('click')
            if slots[target] is not None and inside(delete_rect(target), x, y):
                if confirm == target:
                    save_data.delete(target)
                    slots[target] = None
                    confirm = None
                else:
                    confirm = target
                continue
            save_data.select(target)                 # 빈 칸이면 새 게임, 아니면 이어하기
            starting = True


def update():
    global age, fade
    age += game_framework.real_frame_time
    if starting:
        fade += game_framework.real_frame_time / FADE_TIME
        if fade >= 1.0:
            import play_mode
            game_framework.change_mode(play_mode)


def draw_row(i):
    w, h = camera.canvas_w, camera.canvas_h
    x0, y0, x1, y1 = row_rect(i)
    cy = row_cy(i)
    active = hover == i
    bright = (255, 255, 255) if active else (205, 215, 230)
    line_y = cy + h * 0.056
    ui.images['gray'].draw((x0 + x1) / 2, line_y, x1 - x0, max(2, h * 0.003))
    ui.draw_text_left(f'{i + 1}.', False, x0 + h * 0.05, cy, 0.048, bright)
    data = slots[i]
    if data is None:
        ui.draw_text_left('새 게임', True, x0 + h * 0.16, cy, 0.036, bright)
        return
    ui.draw_text_left('이어하기', True, x0 + h * 0.16, cy, 0.036, bright)
    ui.draw_text_left(save_data.format_time(data['play_time']), False, x0 + h * 0.42, cy, 0.032, (170, 200, 245))
    if active:                                       # 마우스를 올리면 오른쪽 끝에 삭제 버튼
        dx0, dy0, dx1, dy1 = delete_rect(i)
        asking = confirm == i
        ui.images['blue' if asking else 'gray'].draw((dx0 + dx1) / 2, (dy0 + dy1) / 2, dx1 - dx0, dy1 - dy0)
        ui.draw_text('정말?' if asking else '삭제', True, (dx0 + dx1) / 2, (dy0 + dy1) / 2 - h * 0.010, 0.024, (255, 255, 255))


def render():
    clear_canvas()
    title_mode.draw_background(background, age)
    ui.dim(0.35)
    for i in range(save_data.SLOT_COUNT):
        draw_row(i)
    w, h = camera.canvas_w, camera.canvas_h
    bx0, by0, bx1, by1 = back_rect()
    ui.draw_text('뒤로', True, (bx0 + bx1) / 2, by0 + h * 0.016, 0.036,
                 (255, 255, 255) if hover == 'back' else (205, 215, 230))
    if starting:
        ui.dim(min(1.0, fade))
    update_canvas()

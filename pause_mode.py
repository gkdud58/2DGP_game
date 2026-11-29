"""일시정지 메뉴 (플레이 중 ESC): 게임 재개 / 설정 / 로비로 이동 / 게임 종료.

게임 위에 겹쳐 쌓이는 모드이다 (game_framework.push_mode). 아래의 게임 장면은 멈춘 채 어둡게 보인다.
"""
import sys

from pico2d import get_events, clear_canvas, update_canvas
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE

import camera
import game_framework
import game_world
import settings
import sound
import ui

menu_buttons = []
settings_panel = None
info_panel = None
screen = 'MENU'           # MENU SETTINGS INFO


def go(name):
    global screen
    screen = name


def resume_game():
    game_framework.pop_mode()


def to_lobby():
    import title_mode
    game_framework.pop_mode()                 # 일시정지 메뉴를 닫고
    game_framework.change_mode(title_mode)    # 게임 장면을 끝내고 타이틀로


def quit_game():
    game_framework.quit()


def init():
    global menu_buttons, settings_panel, info_panel, screen
    ui.load_images()
    w, h = camera.canvas_w, camera.canvas_h
    bw = h * 0.333                            # 버튼 가로 (처음의 2/3)
    ys = (0.60, 0.50, 0.40, 0.30, 0.20)
    menu_buttons = [ui.Button('resume', w / 2, h * ys[0], bw, resume_game),
                    ui.Button('settings', w / 2, h * ys[1], bw, lambda: go('SETTINGS')),
                    ui.Button('info', w / 2, h * ys[2], bw, lambda: go('INFO')),
                    ui.Button('lobby', w / 2, h * ys[3], bw, to_lobby),
                    ui.Button('quit', w / 2, h * ys[4], bw, quit_game)]
    settings_panel = ui.SettingsPanel(lambda: go('MENU'))
    info_panel = ui.InfoPanel(lambda: go('MENU'))
    screen = 'MENU'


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
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            sound.play('click')
            if screen != 'MENU':
                go('MENU')
            else:
                resume_game()
                return
        elif screen == 'MENU':
            ui.handle_buttons(event, menu_buttons)
        elif screen == 'SETTINGS':
            settings_panel.handle_event(event)
        else:
            info_panel.handle_event(event)
        if not game_framework.running or game_framework.stack[-1] is not sys.modules[__name__]:
            return                            # 메뉴가 닫혔다 (재개 · 로비): 남은 입력은 무시


def update():
    pass                                      # 게임은 멈춘다


def render():
    clear_canvas()
    game_world.render()                       # 멈춘 게임 장면
    ui.dim(0.6)
    w, h = camera.canvas_w, camera.canvas_h
    if screen == 'MENU':
        ui.draw_text(*ui.label('paused'), w / 2, h * 0.77, 0.065, (214, 228, 255))
        for button in menu_buttons:
            button.draw()
    elif screen == 'SETTINGS':
        settings_panel.draw()
    else:
        info_panel.draw()
    update_canvas()

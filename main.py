import ctypes
import time

from pico2d import *

from background import Background
from character import Character, ATTACK_DAMAGE
from enemy import Dummy

HITSTOP_TIME = 0.02   # 적을 맞췄을 때 화면이 잠깐 멈추는 시간 (초)


def get_screen_size():
    # 실제 모니터 해상도 (윈도우 배율 설정에 영향받지 않도록 DPI 인식 설정)
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        return (ctypes.windll.user32.GetSystemMetrics(0),
                ctypes.windll.user32.GetSystemMetrics(1))
    except Exception:
        return 1920, 1080


screen_w, screen_h = get_screen_size()
open_canvas(screen_w, screen_h, sync=True, full=True)   # 수직동기화로 부드럽게
background = Background(get_canvas_width(), get_canvas_height())

character = Character()
dummies = [Dummy(500), Dummy(900)]   # 허수아비
last_time = time.perf_counter()
hitstop = 0.0
running =  True

while running:
    for event in get_events():
        if event.type == SDL_QUIT:
            running = False
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                running = False
            elif event.key == SDLK_LEFT:
                character.key_down('left')
            elif event.key == SDLK_RIGHT:
                character.key_down('right')
            elif event.key == SDLK_SPACE:
                character.key_down('jump')
        elif event.type == SDL_MOUSEBUTTONDOWN:
            if event.button == SDL_BUTTON_LEFT:
                character.key_down('attack')   # 좌클릭 = 평타
        elif event.type == SDL_KEYUP:
            if event.key == SDLK_LEFT:
                character.key_up('left')
            elif event.key == SDLK_RIGHT:
                character.key_up('right')

    now = time.perf_counter()
    dt = min(now - last_time, 0.05)
    last_time = now

    if hitstop > 0.0:
        # 히트스탑 시간만큼만 정확히 덜어낸다 (프레임 전체를 멈추면 최소 한 프레임이 멈춰 버린다)
        frozen = min(hitstop, dt)
        hitstop -= frozen
        dt -= frozen

    character.update(dt)
    background.update(character.x)   # 카메라는 주인공을 따라간다

    swing = character.attack_range()
    for dummy in dummies:
        dummy.update(dt, character.x)
        if swing and swing[0] <= dummy.hit_range()[1] and dummy.hit_range()[0] <= swing[1]:
            if dummy.take_hit(ATTACK_DAMAGE, character.attack_id):
                hitstop = HITSTOP_TIME

    clear_canvas()
    background.draw()
    center_x = get_canvas_width() // 2
    for dummy in dummies:
        dummy.draw(center_x + (dummy.x - character.x) * background.scale, background.scale)
    character.draw(get_canvas_width() // 2, background.scale)   # 주인공은 화면 가운데 고정
    update_canvas()

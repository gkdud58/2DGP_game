import ctypes
import time

from pico2d import *

from background import Background
from character import Character, ATTACK_DAMAGE
from enemy import Dummy

SLOWMO_TIME = 0.12    # 적을 맞췄을 때 느려지는 시간 (실제 초)
SLOWMO_SCALE = 0.1    # 그동안의 시간 속도 (0.1 = 10분의 1로 느려짐)


def boxes_overlap(a, b):
    # 상자 = (왼쪽, 아래, 오른쪽, 위). 가로와 세로가 모두 겹쳐야 맞은 것이다.
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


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
slowmo = 0.0
running =  True

while running:
    for event in get_events():
        if event.type == SDL_QUIT:
            running = False
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                running = False
            elif event.key == SDLK_a:
                character.key_down('left')
            elif event.key == SDLK_d:
                character.key_down('right')
            elif event.key == SDLK_SPACE:
                character.key_down('jump')
        elif event.type == SDL_MOUSEBUTTONDOWN:
            if event.button == SDL_BUTTON_LEFT:
                # 좌클릭 = 평타. 몸 중심에서 마우스 쪽으로 휘두른다 (pico2d 마우스 y는 위가 0이라 뒤집는다)
                aim_x = event.x - get_canvas_width() / 2
                aim_y = (get_canvas_height() - event.y) - character.center_screen_y(background.scale)
                character.attack(aim_x, aim_y)
        elif event.type == SDL_KEYUP:
            if event.key == SDLK_a:
                character.key_up('left')
            elif event.key == SDLK_d:
                character.key_up('right')

    now = time.perf_counter()
    dt = min(now - last_time, 0.05)
    last_time = now

    if slowmo > 0.0:
        slowmo -= dt              # 슬로우 시간은 실제 시간으로 센다
        dt *= SLOWMO_SCALE        # 주인공과 적이 함께 아주 느려진다 (멈추지는 않는다)

    character.update(dt)
    background.update(character.x)   # 카메라는 주인공을 따라간다

    swing = character.attack_range()
    for dummy in dummies:
        dummy.update(dt, character.x)
        if swing and boxes_overlap(swing, dummy.hit_box()):
            if dummy.take_hit(ATTACK_DAMAGE, character.attack_id):
                slowmo = SLOWMO_TIME

    clear_canvas()
    background.draw()
    center_x = get_canvas_width() // 2
    for dummy in dummies:
        dummy.draw(center_x + (dummy.x - character.x) * background.scale, background.scale)
    character.draw(get_canvas_width() // 2, background.scale)   # 주인공은 화면 가운데 고정
    update_canvas()

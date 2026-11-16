import ctypes

from pico2d import *

from background import Background

CAMERA_SPEED = 6.0   # 틱당 배경 스크롤 속도 (원본 픽셀)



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

camera_x = 0.0
left = right = False
running = True

while running:
    for event in get_events():
        if event.type == SDL_QUIT:
            running = False
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                running = False
            elif event.key == SDLK_LEFT:
                left = True
            elif event.key == SDLK_RIGHT:
                right = True
        elif event.type == SDL_KEYUP:
            if event.key == SDLK_LEFT:
                left = False
            elif event.key == SDLK_RIGHT:
                right = False

    camera_x += CAMERA_SPEED * (right - left)
    background.update(camera_x)

    clear_canvas()
    background.draw()
    update_canvas()

close_canvas()

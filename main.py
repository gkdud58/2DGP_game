import ctypes

from pico2d import open_canvas, close_canvas

import bgm
import cursor
import game_framework
import settings

import title_mode as start_mode        # 게임은 타이틀 화면에서 시작한다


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
settings.load()
cursor.install()                                         # 마우스 커서를 물방울 모양으로
bgm.play()                                              # 창이 뜨자마자 배경음악부터 틀고 시작한다
game_framework.run(start_mode)
close_canvas()
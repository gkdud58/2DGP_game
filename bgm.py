"""배경음악. Resources/Sounds/ 안의 곡을 반복 재생한다 (효과음은 sound.py).

같은 곡이 이미 재생 중이면 다시 시작하지 않는다 (체크포인트에서 재시작해도 음악이 끊기지 않는다).
"""
from pico2d import load_music

import settings

FOREST = 'Resources/Sounds/Nordic Exploration  Forgotten Forest.wav'
VOLUME = 45               # 0~128 (설정 음량이 기본값일 때). 효과음이 묻히지 않도록 낮게

current = None            # 지금 재생 중인 곡 경로
music = None


def play(path=FOREST, volume=None):
    global current, music
    if current == path:
        return
    try:
        music = load_music(path)
        music.set_volume(int(VOLUME * settings.bgm_scale()) if volume is None else volume)
        music.repeat_play()
        current = path
    except Exception as error:
        current = None
        print('배경음악을 재생하지 못했습니다:', error)        # 조용히 넘어가지 않고 알려 준다


def apply_settings():
    """설정 화면에서 음량을 바꿨을 때 지금 재생 중인 곡에 바로 반영한다."""
    if music is not None:
        try:
            music.set_volume(min(128, int(VOLUME * settings.bgm_scale())))
        except Exception:
            pass

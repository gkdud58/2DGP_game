"""배경음악. Resources/Sounds/ 안의 곡을 반복 재생한다 (효과음은 sound.py).

같은 곡이 이미 재생 중이면 다시 시작하지 않는다 (체크포인트에서 재시작해도 음악이 끊기지 않는다).
"""
from pico2d import load_music

FOREST = 'Resources/Sounds/Nordic Exploration  Forgotten Forest.wav'
VOLUME = 45               # 0~128. 효과음이 묻히지 않도록 낮게

current = None            # 지금 재생 중인 곡 경로
music = None


def play(path=FOREST, volume=VOLUME):
    global current, music
    if current == path:
        return
    try:
        music = load_music(path)
        music.set_volume(volume)
        music.repeat_play()
        current = path
    except Exception:
        current = None


def set_volume(volume):
    if music is not None:
        try:
            music.set_volume(volume)
        except Exception:
            pass

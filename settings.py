"""사용자 설정(음량). 타이틀의 설정 화면에서 바꾸고 settings.json 에 저장한다."""
import json

PATH = 'settings.json'
DEFAULT_LEVEL = 0.7       # 기본 음량 (0~1). 이 값일 때 원래 정해 둔 음량 그대로 나온다

bgm_level = DEFAULT_LEVEL
sfx_level = DEFAULT_LEVEL


def load():
    global bgm_level, sfx_level
    try:
        with open(PATH, encoding='utf-8') as f:
            data = json.load(f)
        bgm_level = max(0.0, min(1.0, float(data.get('bgm', DEFAULT_LEVEL))))
        sfx_level = max(0.0, min(1.0, float(data.get('sfx', DEFAULT_LEVEL))))
    except Exception:
        pass                  # 파일이 없거나 깨졌으면 기본값


def save():
    try:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump({'bgm': round(bgm_level, 2), 'sfx': round(sfx_level, 2)}, f)
    except Exception:
        pass


def bgm_scale():
    return bgm_level / DEFAULT_LEVEL


def sfx_scale():
    return sfx_level / DEFAULT_LEVEL

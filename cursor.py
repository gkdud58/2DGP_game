"""마우스 커서를 물방울 모양으로 바꾼다 (운영체제 커서로 등록하므로 어떤 화면에서도 끊김 없이 따라온다).

물방울의 뾰족한 끝(왼쪽 위)이 클릭 · 조준하는 자리이다.
클릭하면(왼쪽 · 오른쪽 버튼) 물방울이 눌려서 퍼졌다가 돌아온다: 커서 그림 4장을 0.2초 동안 차례로 바꿔 끼운다.
그림 파일이 없거나 등록에 실패하면 원래 커서를 그대로 쓴다.
"""
from sdl2 import (SDL_CreateColorCursor, SDL_SetCursor, SDL_ShowCursor, SDL_ENABLE, SDL_FreeSurface, SDL_GetMouseState,
                  SDL_BUTTON_LMASK, SDL_BUTTON_RMASK, sdlimage)

IDLE = b'Resources/ui/cursor_drop.png'
CLICK = [b'Resources/ui/cursor_drop_click%d.png' % i for i in range(1, 5)]
HOTSPOT = (22, 22)        # 그림에서 물방울 끝의 위치 (픽셀, tools/make_cursor.py 가 알려 준다)
FRAME_TIME = 0.05         # 클릭 그림 한 장이 보이는 시간 (초)

_idle = None
_clicks = []              # 클릭 모양 커서들 (살려 두어야 계속 쓸 수 있다)
_shown = None             # 지금 설정된 커서
_click_t = None           # 클릭한 뒤 지난 시간 (None 이면 클릭 중이 아님)
_was_down = False


def _load(path):
    surface = sdlimage.IMG_Load(path)
    if not surface:
        return None
    cursor = SDL_CreateColorCursor(surface, HOTSPOT[0], HOTSPOT[1])
    SDL_FreeSurface(surface)
    return cursor or None


def install():
    global _idle, _clicks, _shown
    try:
        _idle = _load(IDLE)
        if _idle is None:
            return False
        _clicks = [c for c in (_load(p) for p in CLICK) if c is not None]
        _set(_idle)
        SDL_ShowCursor(SDL_ENABLE)
        return True
    except Exception:
        return False


def _set(cursor):
    global _shown
    if cursor is not _shown:
        SDL_SetCursor(cursor)
        _shown = cursor


def update(dt):
    """매 프레임 부른다: 버튼을 막 눌렀으면 클릭 모양 재생을 시작하고, 재생 중이면 시간에 맞는 그림으로 바꾼다."""
    global _click_t, _was_down
    if _idle is None:
        return
    down = bool(SDL_GetMouseState(None, None) & (SDL_BUTTON_LMASK | SDL_BUTTON_RMASK))
    if down and not _was_down and _clicks:
        _click_t = 0.0
    _was_down = down
    if _click_t is None:
        return
    _click_t += dt
    index = int(_click_t / FRAME_TIME)
    if index >= len(_clicks):
        _click_t = None
        _set(_idle)
    else:
        _set(_clicks[index])

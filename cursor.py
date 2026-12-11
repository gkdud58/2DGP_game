"""마우스 커서를 물방울 모양으로 바꾼다 (운영체제 커서로 등록하므로 어떤 화면에서도 끊김 없이 따라온다).

물방울의 뾰족한 끝(왼쪽 위)이 클릭 · 조준하는 자리이다. 그림 파일이 없거나 등록에 실패하면 원래 커서를 그대로 쓴다.
"""
from sdl2 import SDL_CreateColorCursor, SDL_SetCursor, SDL_ShowCursor, SDL_ENABLE, SDL_FreeSurface, sdlimage

PATH = b'Resources/ui/cursor_drop.png'
HOTSPOT = (6, 6)          # 그림에서 물방울 끝의 위치 (픽셀, tools/make_cursor.py 가 알려 준다)

_cursor = None            # 등록한 커서 (살려 두어야 계속 쓸 수 있다)


def install():
    global _cursor
    try:
        surface = sdlimage.IMG_Load(PATH)
        if not surface:
            return False
        _cursor = SDL_CreateColorCursor(surface, HOTSPOT[0], HOTSPOT[1])
        SDL_FreeSurface(surface)
        if not _cursor:
            return False
        SDL_SetCursor(_cursor)
        SDL_ShowCursor(SDL_ENABLE)
        return True
    except Exception:
        return False

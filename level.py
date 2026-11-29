"""스테이지의 바닥 구조: 월드 끝 벽, 바닥과 발판(서 있을 수 있는 면), 체크포인트 기록.

서 있을 수 있는 면은 모두 Surface 이다. 바닥도 구멍 사이사이의 Surface 로 나뉘어 있고, 발판은 높이가 있는 Surface 이다.
발판은 '위에서 떨어질 때만' 착지한다 (아래에서 뛰어오를 때와 옆으로 걸어갈 때는 통과).
구멍에는 Surface 가 없어서 떨어진다. 얕은 구멍(depth)은 바닥보다 낮은 Surface 가 있어서 떨어져도 낙사하지 않는다.
모든 값은 월드 픽셀이다 (미터는 camera.meters 로 바꾼다).
"""
import camera

WORLD_MIN_M = -4.0        # 왼쪽 벽 (시작 지점 기준 미터)
WORLD_MAX_M = 60.0        # 오른쪽 벽
LAND_EPS = 2.0            # 발 높이가 면보다 이만큼 낮아도 올라선 것으로 본다 (월드 픽셀)
FALL_DEPTH_M = 4.0        # 바닥보다 이만큼 아래로 떨어지면 구멍에 빠진 것

sealed = False            # True 면 보스방 문이 닫힌 것: 방 밖의 적은 들어오지도 방 안을 겨누지도 못한다
checkpoint_x = None       # 마지막으로 닿은 체크포인트의 x (월드 픽셀). 재시작해도 유지된다. None 이면 처음 시작 지점
surfaces = []             # 서 있을 수 있는 면들
pits = []                 # 구멍: (왼쪽 x, 오른쪽 x, 깊이 월드 픽셀 또는 None=낙사)


class Surface:
    """서 있을 수 있는 가로 면. h 는 면의 높이(바닥 = 0). 움직이는 발판은 dx 에 이번 프레임에 움직인 거리가 들어간다."""

    def __init__(self, x0, x1, h, moving=False):
        self.x0, self.x1, self.h = x0, x1, h
        self.moving = moving
        self.dx = 0.0

    def width(self):
        return self.x1 - self.x0


def min_x():
    return camera.meters(WORLD_MIN_M)


def max_x():
    return camera.meters(WORLD_MAX_M)


def clamp(x, margin=0.0):
    """x 를 벽 안으로 되돌린다. margin 은 몸 반너비(월드 픽셀) - 몸이 벽을 파고들지 않게 한다.

    카메라가 고정된 보스방에서는 화면 가로 끝도 벽이 된다 (화면 비율이 달라 화면이 방보다 좁아도 화면 밖으로 못 나간다).
    """
    low, high = min_x(), max_x()
    if camera.locked:
        half_view = camera.canvas_w / 2.0 / camera.scale          # 화면 가로의 절반 (월드 픽셀)
        low = max(low, camera.lock_x - half_view)
        high = min(high, camera.lock_x + half_view)
    return max(low + margin, min(high - margin, x))


def lock_walls(min_m, max_m, sealed=True):
    """벽을 좁힌다 (보스방 문이 닫힌다). sealed=False 로 부르면 문이 열린 것."""
    global WORLD_MIN_M, WORLD_MAX_M
    WORLD_MIN_M, WORLD_MAX_M = min_m, max_m
    set_sealed(sealed)


def set_sealed(value):
    global sealed
    sealed = value


def reset(min_m=-4.0, max_m=60.0):
    """스테이지를 새로 시작한다: 벽을 정하고 면 목록을 비운다."""
    global WORLD_MIN_M, WORLD_MAX_M
    WORLD_MIN_M, WORLD_MAX_M = min_m, max_m
    set_sealed(False)
    surfaces.clear()
    pits.clear()


def add_surface(x0, x1, h, moving=False):
    surface = Surface(x0, x1, h, moving)
    surfaces.append(surface)
    return surface


def add_pit(x0, x1, depth=None):
    """구멍을 만든다. depth(월드 픽셀)를 주면 그 깊이의 얕은 홈(떨어져도 안전), 없으면 빠지는 구멍."""
    pits.append((x0, x1, depth))


def build_ground():
    """구멍을 뺀 나머지 바닥 면을 만들고, 얕은 홈에는 낮은 면을 깐다. 구멍을 다 추가한 뒤 한 번 부른다."""
    cuts = sorted((a, b) for a, b, _ in pits)
    cursor = min_x() - camera.meters(2.0)
    for a, b in cuts:
        if a > cursor:
            add_surface(cursor, a, 0.0)
        cursor = max(cursor, b)
    add_surface(cursor, max_x() + camera.meters(2.0), 0.0)
    for a, b, depth in pits:
        if depth is not None:
            add_surface(a, b, -depth)


def trench_limit(prev_x, x, y, half):
    """얕은 홈 안(발이 바닥보다 아래)에 있으면 홈의 벽에 막힌다. 뛰어올라 바닥 높이를 넘어야 나갈 수 있다."""
    if y >= -LAND_EPS:
        return x
    for a, b, depth in pits:
        if depth is not None and a <= prev_x <= b:
            return max(a + half, min(b - half, x))
    return x


def floor_below(x, y):
    """(x, 발 높이 y) 바로 아래(같은 높이 포함)에서 가장 높은 면. 없으면 None (구멍 위)."""
    best = None
    for s in surfaces:
        if s.x0 <= x <= s.x1 and s.h <= y + LAND_EPS and (best is None or s.h > best.h):
            best = s
    return best


def top_at(x):
    """x 에서 가장 높은 면 (적을 발판 위에 세울 때 쓴다). 없으면 None."""
    best = None
    for s in surfaces:
        if s.x0 <= x <= s.x1 and (best is None or s.h > best.h):
            best = s
    return best


def set_checkpoint(x):
    global checkpoint_x
    checkpoint_x = x

"""스테이지의 경계(월드 끝 벽).

지금은 연습장 하나만 있다. 맵 로더(stage.py)가 생기면 구간별 값으로 바꾼다.
벽은 눈에 보이지 않고, 주인공과 적이 이 범위 밖으로 나가지 못하게 한다.
"""
import camera

WORLD_MIN_M = -4.0        # 왼쪽 벽 (시작 지점 기준 미터)
WORLD_MAX_M = 60.0        # 오른쪽 벽


def min_x():
    return camera.meters(WORLD_MIN_M)


def max_x():
    return camera.meters(WORLD_MAX_M)


def clamp(x, margin=0.0):
    """x 를 벽 안으로 되돌린다. margin 은 몸 반너비(월드 픽셀) - 몸이 벽을 파고들지 않게 한다."""
    return max(min_x() + margin, min(max_x() - margin, x))

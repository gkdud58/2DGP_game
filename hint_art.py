"""안내 창에 나오는 귀여운 도형 그림 (원 · 둥근 사각형 · 삼각형에 색을 입혀 조립한다).

체크포인트 안내 세 쪽: 'intro'(석등 + 저장 + 회복), 'skip'(적을 안 잡고 지나감: 저장 X 회복 X),
'clear'(적을 다 잡고 지나감: 저장 O 회복 O). skip / clear 는 주인공이 적과 석등을 지나가는 모습이 반복해서 움직인다.
좌표는 그림 가운데 (cx, cy) 기준이고, 크기는 u(= 화면 높이 / 1000) 단위이다.
"""
import math

from pico2d import load_image
from sdl2 import SDL_SetTextureColorMod, SDL_SetHint, SDL_GetHint

shapes = {}

LOOP = 4.5                # 주인공이 한 번 지나가는 데 걸리는 시간 (초)

WHITE = (255, 255, 255)
INK = (40, 36, 64)
STONE = (150, 156, 176)
STONE_DARK = (96, 102, 124)
FLAME = (255, 196, 92)
GREEN = (84, 200, 120)
RED = (232, 84, 96)
BLUE = (96, 150, 236)
PINK = (255, 110, 140)
PURPLE = (150, 100, 210)


def load():
    if shapes:
        return
    old = SDL_GetHint(b'SDL_RENDER_SCALE_QUALITY')
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', b'1')              # 도형 가장자리가 부드럽게 늘어나도록 선형 보간
    for name in ('circle', 'rrect', 'tri'):
        shapes[name] = load_image(f'Resources/hint/{name}.png')
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', old if old else b'0')


def shape(name, x, y, w, h, color, angle=0.0, alpha=1.0):
    image = shapes[name]
    SDL_SetTextureColorMod(image.texture, color[0], color[1], color[2])
    image.opacify(alpha)
    if angle:
        image.rotate_draw(angle, x, y, max(1, w), max(1, h))
    else:
        image.draw(x, y, max(1, w), max(1, h))


# ---------------------------------------------------------------- 부품
def lantern(x, y, u, lit, t):
    """석등. (x, y) 는 바닥 가운데. 켜지면 불빛이 일렁인다."""
    shape('rrect', x, y + 9 * u, 84 * u, 18 * u, STONE_DARK)                  # 받침
    shape('rrect', x, y + 46 * u, 34 * u, 60 * u, STONE)                      # 기둥
    shape('rrect', x, y + 100 * u, 70 * u, 54 * u, STONE)                     # 등불 칸
    if lit:
        pulse = 0.85 + 0.15 * math.sin(t * 7.0)
        shape('circle', x, y + 100 * u, 150 * u * pulse, 150 * u * pulse, FLAME, alpha=0.20)
        shape('circle', x, y + 100 * u, 100 * u * pulse, 100 * u * pulse, FLAME, alpha=0.30)
        shape('circle', x, y + 100 * u, 38 * u * pulse, 38 * u * pulse, (255, 226, 140))
        shape('circle', x, y + 100 * u, 18 * u * pulse, 18 * u * pulse, WHITE)
    else:
        shape('rrect', x, y + 100 * u, 38 * u, 36 * u, INK)
    shape('tri', x, y + 142 * u, 96 * u, 36 * u, STONE_DARK)                  # 지붕
    shape('circle', x, y + 162 * u, 12 * u, 12 * u, STONE_DARK)


def eyes(x, y, u, spread, dead, angry, size=1.0):
    for side in (-1, 1):
        ex = x + side * spread * u
        if dead:                                                               # X 눈
            for angle in (math.pi / 4, -math.pi / 4):
                shape('rrect', ex, y, 22 * u * size, 6 * u * size, INK, angle)
        else:
            shape('circle', ex, y, 24 * u * size, 24 * u * size, WHITE)
            shape('circle', ex + side * -1 * u, y - 1 * u, 11 * u * size, 11 * u * size, INK)
            if angry:                                                          # 화난 눈썹
                shape('rrect', ex, y + 17 * u * size, 26 * u * size, 6 * u * size, INK, side * 0.45)


def monster(x, y, u, alive, t):
    """동글동글한 몬스터. (x, y) 는 바닥 가운데. 살아 있으면 통통 튀고, 쓰러지면 회색에 별이 돈다."""
    bob = abs(math.sin(t * 4.0)) * 10 * u if alive else 0.0
    color = PURPLE if alive else (140, 140, 160)
    y += bob
    for side in (-1, 1):                                                       # 뿔
        shape('tri', x + side * 30 * u, y + 88 * u, 24 * u, 30 * u, color, -side * 0.35)
    shape('circle', x, y + 48 * u, 112 * u, 100 * u, color)                    # 몸
    shape('circle', x - 26 * u, y + 28 * u, 26 * u, 16 * u, WHITE, alpha=0.18)           # 볼록한 윤기
    eyes(x, y + 56 * u, u, 24, not alive, alive)
    if alive:
        shape('rrect', x, y + 26 * u, 30 * u, 12 * u, INK)                     # 앙 다문 입
        shape('tri', x - 7 * u, y + 31 * u, 8 * u, 8 * u, WHITE, math.pi)
        shape('tri', x + 7 * u, y + 31 * u, 8 * u, 8 * u, WHITE, math.pi)
    else:
        shape('rrect', x, y + 27 * u, 20 * u, 8 * u, INK)
        shape('circle', x + 12 * u, y + 20 * u, 12 * u, 14 * u, PINK)          # 혀
        for i in range(3):                                                     # 머리 위에서 도는 별
            a = t * 3.0 + i * 2.094
            shape('tri', x + math.cos(a) * 44 * u, y + 118 * u + math.sin(a) * 8 * u, 16 * u, 16 * u, (255, 224, 90), a)


def player(x, y, u, t, moving):
    """귀여운 그림자 주인공 (동그란 몸에 눈 두 개)."""
    bob = abs(math.sin(t * 9.0)) * 7 * u if moving else 0.0
    shape('circle', x, y + 4 * u, 58 * u, 12 * u, INK, alpha=0.25)             # 바닥 그림자
    for side in (-1, 1):
        shape('circle', x + side * 14 * u, y + 8 * u + (bob if side > 0 else 0), 18 * u, 18 * u, (34, 32, 70))
    shape('circle', x, y + 38 * u + bob, 66 * u, 62 * u, (58, 56, 116))
    shape('circle', x - 12 * u, y + 52 * u + bob, 18 * u, 10 * u, WHITE, alpha=0.16)
    for side in (-1, 1):
        shape('circle', x + side * 13 * u + 5 * u, y + 40 * u + bob, 16 * u, 18 * u, WHITE)
        shape('circle', x + side * 13 * u + 8 * u, y + 40 * u + bob, 8 * u, 9 * u, INK)
    shape('rrect', x + 4 * u, y + 20 * u + bob, 66 * u, 9 * u, (110, 190, 255))      # 푸른 목도리


def mark(x, y, u, ok):
    """O(초록 원에 체크) 또는 X(빨간 원에 가위표) 표시."""
    shape('circle', x, y, 38 * u, 38 * u, GREEN if ok else RED)
    if ok:
        shape('rrect', x - 6 * u, y - 2 * u, 15 * u, 5 * u, WHITE, -math.pi / 4)
        shape('rrect', x + 5 * u, y + 1.5 * u, 26 * u, 5 * u, WHITE, math.pi / 4)
    else:
        for angle in (math.pi / 4, -math.pi / 4):
            shape('rrect', x, y, 24 * u, 5.5 * u, WHITE, angle)


def heart(x, y, u, scale, color=PINK):
    s = scale * u
    shape('rrect', x, y - 4 * s, 50 * s, 50 * s, color, math.pi / 4)
    shape('circle', x - 15 * s, y + 14 * s, 36 * s, 36 * s, color)
    shape('circle', x + 15 * s, y + 14 * s, 36 * s, 36 * s, color)
    shape('circle', x - 16 * s, y + 20 * s, 10 * s, 8 * s, WHITE, alpha=0.4)


def disk(x, y, u, scale, color=BLUE):
    """저장 아이콘 (디스켓)."""
    s = scale * u
    shape('rrect', x, y, 66 * s, 66 * s, color)
    shape('rrect', x + 3 * s, y + 20 * s, 34 * s, 22 * s, (210, 216, 232))      # 위쪽 금속 덮개
    shape('rrect', x + 11 * s, y + 20 * s, 8 * s, 14 * s, STONE_DARK)
    shape('rrect', x, y - 16 * s, 46 * s, 26 * s, WHITE)                        # 아래쪽 라벨
    shape('rrect', x, y - 12 * s, 30 * s, 4 * s, (176, 184, 210))
    shape('rrect', x, y - 20 * s, 30 * s, 4 * s, (176, 184, 210))


def result_badge(x, y, u, icon, ok):
    """저장 / 회복 아이콘과 O / X 표시."""
    (disk if icon == 'save' else heart)(x, y, u, 1.0, *(() if ok else ((150, 156, 176),)))
    mark(x + 32 * u, y + 28 * u, u, ok)


def sparkle(x, y, size, t, phase):
    k = 0.6 + 0.4 * math.sin(t * 4.0 + phase)
    shape('rrect', x, y, size * k, size * 0.28 * k, (255, 240, 170), 0.0)
    shape('rrect', x, y, size * 0.28 * k, size * k, (255, 240, 170), 0.0)


# ---------------------------------------------------------------- 장면
def draw_scene(kind, cx, cy, u, t):
    """cx, cy: 그림 가운데. kind: 'intro' | 'skip' | 'clear'."""
    load()
    ground = cy - 20 * u
    if kind == 'intro':
        lantern(cx, ground - 40 * u, u * 1.35, True, t)
        for side in (-1, 1):
            bobbing = math.sin(t * 2.5 + side) * 8 * u
            (disk if side < 0 else heart)(cx + side * 210 * u, cy + 40 * u + bobbing, u, 1.25)
            mark(cx + side * 210 * u + 40 * u, cy + 80 * u + bobbing, u, True)
        for i, (dx, dy) in enumerate(((-90, 190), (100, 170), (-40, 230), (60, 245))):
            sparkle(cx + dx * u, cy + dy * u - 60 * u, 22 * u, t, i * 1.7)
        return
    ok = kind == 'clear'
    lamp_x, mob_x = cx + 150 * u, cx - 130 * u
    p = (t % LOOP) / LOOP
    walk = min(1.0, p / 0.7)                                                    # 처음 70% 동안 걸어서 지나가고, 나머지는 결과를 보여 준다
    px = cx - 290 * u + walk * 580 * u
    passed = px >= lamp_x
    shape('rrect', cx, ground - 6 * u, 640 * u, 12 * u, STONE_DARK, alpha=0.5)    # 바닥 선
    lantern(lamp_x, ground, u, ok and passed, t)
    monster(mob_x, ground, u, not ok, t)
    player(px, ground, u, t, walk < 1.0)
    if passed:                                                                  # 석등을 지나가면 O / X 가 톡 튀어나온다
        pop = min(1.0, (px - lamp_x) / (60 * u) + 0.3) if walk < 1.0 else 1.0
        mark(lamp_x, ground + 200 * u + 10 * u * math.sin(pop * math.pi), u * (0.6 + 0.4 * pop), ok)
        if ok:
            for i, (dx, dy) in enumerate(((-60, 150), (65, 190), (-30, 235))):
                sparkle(lamp_x + dx * u, ground + dy * u, 20 * u, t, i * 2.0)
    base = cy - 170 * u                                                         # 결과: 저장 아이콘과 회복 아이콘
    result_badge(cx - 90 * u, base, u, 'save', ok)
    result_badge(cx + 90 * u, base, u, 'heart', ok)

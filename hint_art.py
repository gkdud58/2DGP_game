"""안내 창에 나오는 귀여운 도형 그림 (원 · 둥근 사각형 · 삼각형에 색을 입혀 조립한다).

시작 안내 다섯 쪽: 'start_space'(점프 · 대쉬), 'start_q'(분신), 'start_e'(푸른 화염), 'start_mouse'(좌클릭 공격 · 우클릭 패링), 'start_combo'.
보스 안내: 'boss_bats'(박쥐 때문에 고생하는 네크로맨서, 입장 전), 'boss_goal'(보호막을 부수고 처치하라, 등장 연출 뒤).
해골병사 안내 두 쪽: 'heavy_front'(정면은 단단해서 마법탄이 튕겨 나감), 'heavy_back'(뒤를 맞으면 통함).
체크포인트 안내 세 쪽: 'intro'(석등 + 저장 + 회복), 'skip'(적을 안 잡고 지나감: 저장 X 회복 X),
'clear'(적을 다 잡고 지나감: 저장 O 회복 O). skip / clear 는 주인공이 적과 석등을 지나가는 모습이 반복해서 움직인다.
좌표는 그림 가운데 (cx, cy) 기준이고, 크기는 u(= 화면 높이 / 1000) 단위이다.
"""
import math

from pico2d import load_image
from sdl2 import SDL_SetTextureColorMod, SDL_SetHint, SDL_GetHint

import camera
import ui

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
BONE = (240, 236, 218)
BONE_SHADE = (196, 190, 170)
BOLT = (110, 190, 255)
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


ghost = False             # True 면 그리는 도형이 모두 푸르고 반투명해진다 (분신)


def shape(name, x, y, w, h, color, angle=0.0, alpha=1.0):
    if ghost:
        color = ((color[0] + 90) // 2, (color[1] + 200) // 2, (color[2] + 255) // 2)
        alpha *= 0.5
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


def skeleton(x, y, u, facing, t, flash=0.0, shake=0.0, weak=False):
    """귀여운 해골병사. (x, y) 는 바닥 가운데. facing: 보는 쪽(-1 왼쪽, 1 오른쪽).
    앞쪽에는 두꺼운 뼈 방패판이 있고, 뒤쪽에는 등뼈가 보인다. weak=True 면 등에 약점 표시가 깜빡인다."""
    x += math.sin(t * 60.0) * shake * u
    f = facing
    shape('circle', x, y + 3 * u, 70 * u, 12 * u, INK, alpha=0.25)                      # 바닥 그림자
    for side in (-1, 1):
        shape('rrect', x + side * 13 * u, y + 17 * u, 14 * u, 34 * u, BONE_SHADE)          # 다리
        shape('rrect', x + side * 13 * u + f * 4 * u, y + 3 * u, 22 * u, 9 * u, BONE_SHADE)  # 발
    shape('rrect', x, y + 40 * u, 52 * u, 16 * u, BONE_SHADE)                          # 골반
    for i in range(4):                                                                  # 뒤쪽 등뼈
        shape('circle', x - f * 30 * u, y + 52 * u + i * 14 * u, 13 * u, 13 * u, BONE_SHADE)
    if weak:
        glow = 0.55 + 0.45 * math.sin(t * 8.0)
        shape('circle', x - f * 30 * u, y + 78 * u, 58 * u, 58 * u, (255, 150, 90), alpha=0.35 * glow)
        shape('circle', x - f * 30 * u, y + 78 * u, 30 * u, 30 * u, (255, 190, 120), alpha=0.7 * glow)
    shape('rrect', x, y + 72 * u, 54 * u, 56 * u, BONE)                                 # 갈비뼈
    for i in range(3):
        shape('rrect', x, y + 60 * u + i * 12 * u, 38 * u, 4 * u, BONE_SHADE)
    shape('rrect', x + f * 34 * u, y + 74 * u, 24 * u, 82 * u, (252, 250, 238))        # 앞쪽 단단한 뼈판
    shape('rrect', x + f * 36 * u, y + 74 * u, 8 * u, 70 * u, WHITE, alpha=0.7)
    for dy in (-26, 0, 26):
        shape('circle', x + f * 34 * u, y + 74 * u + dy * u, 6 * u, 6 * u, BONE_SHADE)  # 뼈판의 징
    shape('rrect', x, y + 104 * u, 38 * u, 14 * u, BONE_SHADE)                          # 턱
    shape('circle', x, y + 124 * u, 66 * u, 58 * u, BONE)                               # 머리뼈
    for side in (-1, 1):
        ex = x + f * 7 * u + side * 14 * u
        shape('circle', ex, y + 126 * u, 19 * u, 21 * u, INK)
        shape('circle', ex + f * 2 * u, y + 125 * u, 7 * u, 7 * u, (255, 96, 96))
    shape('tri', x + f * 8 * u, y + 113 * u, 8 * u, 9 * u, INK, math.pi)
    for i in range(3):
        shape('rrect', x + f * 8 * u + (i - 1) * 8 * u, y + 102 * u, 5 * u, 7 * u, WHITE)  # 이빨
    if flash > 0:                                                                       # 맞으면 붉게 번쩍
        shape('circle', x, y + 80 * u, 150 * u, 150 * u, (255, 90, 80), alpha=0.35 * flash)


def bolt(x, y, u, alpha=1.0, trail=1.0):
    """마법탄. 오른쪽으로 날아갈 때 꼬리가 왼쪽에 남는다(trail > 0), 튕겨 나갈 때는 반대(trail < 0)."""
    for i in range(1, 4):
        shape('circle', x - trail * i * 12 * u, y, (22 - i * 4) * u, (22 - i * 4) * u, BOLT, alpha=0.5 * alpha / i)
    shape('circle', x, y, 26 * u, 26 * u, BOLT, alpha=alpha)
    shape('circle', x, y, 12 * u, 12 * u, WHITE, alpha=alpha)


def burst(x, y, u, k, color=(255, 240, 170)):
    """k(0~1) 동안 퍼지는 별 모양 불꽃."""
    for i in range(8):
        a = i * math.pi / 4
        d = (14 + 38 * k) * u
        shape('rrect', x + math.cos(a) * d, y + math.sin(a) * d, 16 * u * (1 - k * 0.6), 5 * u, color, a, alpha=1.0 - k)


HEAVY_LOOP = 3.2


def draw_heavy(kind, cx, cy, u, t):
    """주인공이 마법탄을 쏜다. front: 정면의 뼈판에 맞고 튕겨 나감, back: 뒤(등)를 맞아 통함."""
    back = kind == 'heavy_back'
    k = u * 1.35
    ground = cy - 95 * u
    px, sx = cx - 250 * u, cx + 85 * u
    f = 1 if back else -1                                    # back: 해골이 오른쪽을 봐서 등이 주인공 쪽이다
    target = sx - (30 if back else 46) * k                  # 탄이 닿는 자리: 등 / 앞쪽 뼈판
    p = (t % HEAVY_LOOP) / HEAVY_LOOP
    fly = 0.45
    hit = p >= fly
    since = (p - fly) / (1 - fly) if hit else 0.0            # 맞은 뒤 0~1
    by = ground + 62 * k
    shape('rrect', cx, ground - 6 * u, 640 * u, 12 * u, STONE_DARK, alpha=0.5)          # 바닥 선
    player(px, ground, k, t, False)
    if not hit:
        x0 = px + 38 * k
        bx = x0 + (target - x0) * (p / fly)
        skeleton(sx, ground, k, f, t, weak=back)
        bolt(bx, by, k)
        return
    recoil = (1 - since) * 8 * k if not back else 0.0
    skeleton(sx + recoil * 0.4, ground, k, f, t, flash=(1 - since) if back else 0.0,
             shake=(1 - since) * 3 if back else 0.0, weak=back)
    if back:
        if since < 0.4:
            burst(target, by + 14 * k, k, since / 0.4)
        mark(sx, ground + 205 * k, u, True)
    else:
        if since < 0.3:
            burst(target, by, k, since / 0.3, (200, 230, 255))
        if since < 0.7:                                      # 튕겨 나간 마법탄
            bx = target - since / 0.7 * 150 * k
            bolt(bx, by + math.sin(since * math.pi) * 40 * k, k, 1.0 - since / 0.7, -1.0)
        mark(sx, ground + 205 * k, u, False)



# ---------------------------------------------------------------- 시작 안내 · 보스 안내
def text_at(x, y, text, size, color):
    """글자를 (x, y) 가운데에 그린다. size 는 픽셀 크기."""
    ui.draw_text(text, True, x, y - size * 0.12, size / camera.canvas_h, color, shadow=False)


def keycap(x, y, w, h, label, pressed, u):
    """키보드 키 모양. 눌리면 아래로 내려앉는다."""
    shape('rrect', x, y - 4 * u, w, h, (40, 48, 80))                                    # 키 아래 두께
    dip = 5 * u if pressed else 0.0
    shape('rrect', x, y + 4 * u - dip, w, h, (255, 222, 140) if pressed else (222, 228, 245))
    text_at(x, y + 4 * u - dip, label, h * 0.5, INK)


def mouse_icon(x, y, u, left, right, t):
    """마우스 그림. 누르는 쪽 버튼이 금색으로 빛난다."""
    shape('rrect', x, y, 58 * u, 84 * u, (222, 228, 245))
    for side, on in ((-1, left), (1, right)):
        shape('rrect', x + side * 14 * u, y + 22 * u, 28 * u, 38 * u, (255, 210, 110) if on else (176, 186, 214))
    shape('rrect', x, y - 8 * u, 56 * u, 3 * u, (120, 130, 160))
    shape('rrect', x, y + 22 * u, 3 * u, 40 * u, (120, 130, 160))


def plus(x, y, u):
    shape('rrect', x, y, 22 * u, 6 * u, (200, 210, 235))
    shape('rrect', x, y, 6 * u, 22 * u, (200, 210, 235))


def enemy_orb(x, y, u):
    shape('circle', x, y, 30 * u, 30 * u, RED, alpha=0.4)
    shape('circle', x, y, 20 * u, 20 * u, RED)
    shape('circle', x, y, 9 * u, 9 * u, (255, 190, 190))


def bubble(x, y, u, alpha=1.0):
    """패링 방패 (비눗방울)."""
    shape('circle', x, y, 96 * u, 96 * u, (150, 210, 255), alpha=0.28 * alpha)
    shape('circle', x, y, 96 * u, 96 * u, (210, 240, 255), alpha=0.2 * alpha)
    shape('circle', x - 22 * u, y + 24 * u, 22 * u, 12 * u, WHITE, alpha=0.7 * alpha, angle=0.6)


def blue_flame(x, y, u, size, t):
    """푸른 화염 덩어리."""
    flick = 1.0 + 0.08 * math.sin(t * 25.0)
    s = size * flick
    shape('circle', x, y, s * 1.9, s * 1.9, (70, 130, 255), alpha=0.25)
    shape('circle', x, y, s * 1.35, s * 1.35, (100, 170, 255), alpha=0.55)
    shape('circle', x, y, s * 0.8, s * 0.8, (170, 220, 255))
    shape('circle', x, y, s * 0.4, s * 0.4, WHITE)
    for i in range(3):
        a = 1.57 + (i - 1) * 0.55 + math.sin(t * 12 + i) * 0.15
        shape('tri', x + math.cos(a) * s * 0.7, y + math.sin(a) * s * 0.75, s * 0.4, s * 0.6, (130, 190, 255), a - 1.57, alpha=0.8)


def soul_orb(x, y, u):
    shape('circle', x, y, 24 * u, 24 * u, (120, 200, 255), alpha=0.35)
    shape('circle', x, y, 14 * u, 14 * u, (190, 235, 255))


def ease(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


def span(p, a, b):
    """p 가 a ~ b 일 때 0 ~ 1."""
    return max(0.0, min(1.0, (p - a) / (b - a)))


def draw_start(kind, cx, cy, u, t):
    k = u * 1.6
    ground = cy - 40 * u
    key_y = cy - 150 * u
    shape('rrect', cx, ground - 6 * u, 640 * u, 12 * u, STONE_DARK, alpha=0.5)          # 바닥 선
    global ghost
    if kind == 'start_space':
        p = (t % 3.0) / 3.0
        tap1, tap2 = p < 0.08, 0.22 <= p < 0.30
        keycap(cx, key_y, 230 * u, 46 * u, 'SPACE', tap1 or tap2, u)
        if p < 0.22:                                                                    # 점프
            a = p / 0.22
            x, y = -170 + 40 * a, 100 * math.sin(a * math.pi / 2)
        elif p < 0.30:                                                                  # 공중에서 한 번 더 누름
            x, y = -130, 100
        elif p < 0.55:                                                                  # 대쉬: 잔상을 끌며 오른쪽으로
            a = ease(span(p, 0.30, 0.55))
            x, y = -130 + 300 * a, 100
            for i in range(1, 4):                                                       # 잔상
                ghost_pos = cx + (x - 34 * i * a) * u
                ghost = True
                player(ghost_pos, ground + y * u, k, t, False)
                ghost = False
        elif p < 0.75:
            a = span(p, 0.55, 0.75)
            x, y = 170, 100 * (1 - a * a)
        else:
            x, y = 170, 0
        player(cx + x * u, ground + y * u, k, t, False)
        if 0.30 <= p < 0.55:
            for i in range(3):                                                          # 대쉬 줄무늬
                shape('rrect', cx + (x - 70 - i * 26) * u, ground + (y + 30 + i * 12) * u, 46 * u, 5 * u, WHITE, alpha=0.5)
    elif kind == 'start_q':
        p = (t % 3.6) / 3.6
        pressed = 0.15 <= p < 0.23 or 0.63 <= p < 0.71
        keycap(cx, key_y, 56 * u, 56 * u, 'Q', pressed, u)
        spot = -150
        if p < 0.63:
            x = spot if p < 0.25 else spot + 300 * ease(span(p, 0.25, 0.60))
        else:
            x = (spot + 300) - 300 * ease(span(p, 0.69, 0.78)) if p >= 0.69 else spot + 300
        moving = 0.25 <= p < 0.60 or 0.69 <= p < 0.78
        if 0.15 <= p < 0.78:                                                            # 분신: 놓은 자리에 반투명하게 서 있다
            alpha_k = ease(span(p, 0.15, 0.25)) * (1 - ease(span(p, 0.74, 0.80)))
            if alpha_k > 0:
                ghost = True
                player(cx + spot * u, ground + math.sin(t * 3) * 4 * k, k, t, False)
                ghost = False
        if 0.69 <= p < 0.78:                                                            # 분신 자리로 날아가는 줄무늬
            for i in range(3):
                shape('rrect', cx + (x + 60 + i * 30) * u, ground + (28 + i * 12) * u, 50 * u, 5 * u, BOLT, alpha=0.6)
        player(cx + x * u, ground, k, t, moving)
        if 0.78 <= p < 0.9:
            burst(cx + spot * u, ground + 40 * k, k, span(p, 0.78, 0.9), BOLT)
    elif kind == 'start_e':
        p = (t % 3.6) / 3.6
        keycap(cx, key_y, 56 * u, 56 * u, 'E', 0.3 <= p < 0.37, u)
        px = cx - 150 * u
        player(px, ground, k, t, False)
        hand = (px + 50 * k, ground + 46 * k)
        if p < 0.35:                                                                    # 혼 구슬 2개가 주인공 둘레를 돈다
            for i in range(2):
                a = t * 3.0 + i * math.pi
                soul_orb(px + math.cos(a) * 62 * k, ground + 48 * k + math.sin(a) * 18 * k, k)
        elif p < 0.55:                                                                  # 구슬이 빨려 들어가 화염이 모인다
            a = span(p, 0.35, 0.55)
            for i in range(2):
                ang = t * 3.0 + i * math.pi
                soul_orb(px + math.cos(ang) * 62 * k * (1 - a) + hand[0] * 0 + (hand[0] - px) * a,
                         ground + 48 * k + math.sin(ang) * 18 * k * (1 - a) + (hand[1] - ground - 48 * k) * a, k * (1 - 0.5 * a))
            blue_flame(hand[0], hand[1], k, 34 * k * a, t)
        elif p < 0.82:                                                                  # 날아간다
            a = span(p, 0.55, 0.82)
            blue_flame(hand[0] + a * 300 * u, hand[1], k, 34 * k + 8 * k * a, t)
        elif p < 0.95:                                                                  # 폭발
            a = span(p, 0.82, 0.95)
            bx = hand[0] + 300 * u
            shape('circle', bx, hand[1], 150 * k * a, 150 * k * a, (100, 170, 255), alpha=0.6 * (1 - a))
            shape('circle', bx, hand[1], 90 * k * a, 90 * k * a, WHITE, alpha=0.8 * (1 - a))
            burst(bx, hand[1], k * 1.4, a, (170, 220, 255))
    elif kind == 'start_mouse':
        p = (t % 2.4) / 2.4
        ax, bx = cx - 150 * u, cx + 150 * u
        shoot = p < 0.12
        guard = 0.30 <= p < 0.62
        mouse_icon(ax, cy + 100 * u, k * 0.9, shoot, False, t)
        mouse_icon(bx, cy + 100 * u, k * 0.9, False, guard, t)
        player(ax - 70 * u, ground, k, t, False)                                         # 왼쪽: 좌클릭 마법 공격
        if p < 0.75:
            a = span(p, 0.0, 0.75)
            bolt(ax - 32 * u + a * 190 * u, ground + 52 * k, k, 1.0 - 0.5 * a)
        player(bx - 70 * u, ground, k, t, False)                                         # 오른쪽: 우클릭 패링
        orb_x = bx + 110 * u - ease(span(p, 0.12, 0.45)) * 125 * u
        if guard:
            bubble(bx - 22 * u, ground + 45 * k, k)
        if p < 0.45:
            enemy_orb(orb_x, ground + 45 * k, k)
        elif p < 0.60:
            burst(bx - 22 * u + 50 * k, ground + 45 * k, k, span(p, 0.45, 0.60), (200, 230, 255))
        if 0.55 <= p < 0.85:                                                             # 막으면 혼 구슬을 얻는다
            a = span(p, 0.55, 0.85)
            soul_orb(bx - 20 * u + (-50 * u) * a, ground + 70 * k + 30 * k * math.sin(a * math.pi), k)
    elif kind == 'start_combo':
        icons_y = cy + 150 * u
        keycap(cx - 190 * u, icons_y, 100 * u, 38 * u, 'SPACE', False, u * 0.9)
        keycap(cx - 90 * u, icons_y, 44 * u, 44 * u, 'Q', False, u * 0.9)
        keycap(cx - 20 * u, icons_y, 44 * u, 44 * u, 'E', False, u * 0.9)
        mouse_icon(cx + 70 * u, icons_y, k * 0.6, True, True, t)
        for x in (-140, -55, 25):
            plus(cx + x * u, icons_y, u * 0.8)
        shape('circle', cx, ground + 60 * k, 220 * k, 150 * k, (255, 222, 140), alpha=0.07)
        ghost = True
        player(cx - 110 * u, ground, k, t, False)                                        # 분신
        ghost = False
        player(cx + 10 * u, ground + abs(math.sin(t * 3.0)) * 10 * k, k, t, False)
        blue_flame(cx + 120 * u, ground + 55 * k, k, 22 * k, t)
        bolt(cx + 80 * u + ((t * 1.5) % 1.0) * 60 * u, ground + 60 * k, k * 0.8)
        for i, (dx, dy) in enumerate(((-150, 100), (160, 110), (-70, 135), (90, 140), (170, 30))):
            sparkle(cx + dx * u, ground + dy * k, 24 * u, t, i * 1.3)


def necromancer(x, ground, k, t, tired):
    """두건 쓴 네크로맨서 (그림 조각으로 조립). (x, ground) 는 발 가운데."""
    shape('circle', x, ground + 3 * k, 100 * k, 12 * k, INK, alpha=0.25)
    shape('tri', x, ground + 62 * k, 120 * k, 124 * k, (60, 44, 100))                   # 망토
    shape('rrect', x, ground + 8 * k, 100 * k, 16 * k, (44, 32, 78))
    shape('rrect', x + 66 * k, ground + 78 * k, 7 * k, 150 * k, (120, 84, 60))           # 지팡이
    glow = 0.7 + 0.3 * math.sin(t * 5.0)
    shape('circle', x + 66 * k, ground + 158 * k, 44 * k * glow, 44 * k * glow, (170, 120, 255), alpha=0.35)
    shape('circle', x + 66 * k, ground + 158 * k, 22 * k, 22 * k, (200, 160, 255))
    shape('circle', x, ground + 128 * k, 84 * k, 80 * k, (74, 54, 120))                  # 두건
    shape('circle', x, ground + 124 * k, 54 * k, 50 * k, (24, 18, 40))
    for side in (-1, 1):
        ex = x + side * 13 * k
        if tired:                                                                        # 지친 눈 (> <)
            shape('rrect', ex, ground + 128 * k, 16 * k, 5 * k, (255, 226, 120), side * 0.5)
            shape('rrect', ex, ground + 124 * k, 16 * k, 5 * k, (255, 226, 120), -side * 0.5)
        else:                                                                            # 화난 눈 (눈썹이 안쪽으로 내려온다)
            shape('rrect', ex, ground + 126 * k, 15 * k, 7 * k, (255, 226, 120), -side * 0.35)
    shape('rrect', x, ground + 108 * k, 16 * k, 5 * k, (255, 226, 120), alpha=0.8)       # 일자 입


def draw_boss_bats(cx, cy, u, t):
    """말 안 듣는 박쥐들 때문에 진땀을 흘리는 네크로맨서."""
    k = u * 1.3
    ground = cy - 70 * u
    shape('rrect', cx, ground - 6 * u, 640 * u, 12 * u, STONE_DARK, alpha=0.5)
    x = cx - 20 * u + math.sin(t * 2.0) * 4 * u                                          # 머리를 절레절레
    necromancer(x, ground, k, t, tired=True)
    for i in range(2):                                                                   # 식은땀
        a = (t * 0.9 + i * 0.5) % 1.0
        sx, sy = x - 46 * k - i * 8 * k, ground + 150 * k - a * 40 * k
        shape('tri', sx, sy + 8 * k, 12 * k, 14 * k, (130, 200, 255), alpha=1 - a)
        shape('circle', sx, sy, 12 * k, 12 * k, (130, 200, 255), alpha=1 - a)
    pulse = 0.85 + 0.15 * math.sin(t * 8.0)                                              # 화난 표시 (#)
    ax, ay = x + 44 * k, ground + 168 * k
    for dx, dy, ang in ((-5, 0, 0.0), (5, 0, 0.0), (0, -5, math.pi / 2), (0, 5, math.pi / 2)):
        shape('rrect', ax + dx * k * pulse, ay + dy * k * pulse, 20 * k * pulse, 4.5 * k, RED, ang + math.pi / 2)
    for i, (rx, ry, w1, w2, ph) in enumerate(((150, 130, 1.3, 2.1, 0.0), (-170, 160, 1.7, 1.1, 2.0), (210, 60, 0.9, 1.9, 4.0))):
        bat_x = cx + rx * u + math.sin(t * w1 + ph) * 55 * u                             # 제멋대로 날아다니는 박쥐
        bat_y = ground + ry * k + math.sin(t * w2 + ph) * 40 * k
        flap = math.sin(t * 16.0 + i)
        for side in (-1, 1):
            shape('tri', bat_x + side * 24 * k, bat_y + 6 * k * flap, 34 * k, 28 * k, (92, 72, 130), side * (1.1 + 0.5 * flap))
        shape('circle', bat_x, bat_y, 32 * k, 30 * k, (52, 40, 78))
        for side in (-1, 1):
            shape('tri', bat_x + side * 9 * k, bat_y + 17 * k, 11 * k, 14 * k, (52, 40, 78))
            shape('circle', bat_x + side * 7 * k, bat_y + 2 * k, 9 * k, 9 * k, WHITE)
            shape('circle', bat_x + side * 7 * k, bat_y + 1 * k, 4 * k, 4 * k, INK)
        shape('rrect', bat_x, bat_y - 8 * k, 8 * k, 4 * k, (255, 150, 170))


def draw_boss_goal(cx, cy, u, t):
    """보스의 붉은 보호막 조각을 마법탄으로 부수는 모습 (보스를 쓰러뜨리는 방법 안내)."""
    k = u * 1.3
    ground = cy - 70 * u
    shape('rrect', cx, ground - 6 * u, 640 * u, 12 * u, STONE_DARK, alpha=0.5)
    px, bx = cx - 230 * u, cx + 100 * u
    player(px, ground, k, t, False)
    necromancer(bx, ground, k, t, tired=False)
    center_y = ground + 92 * k
    radius = 112 * k
    loop = 3.6
    p = (t % loop) / loop
    spin = t * 0.9
    hit_p = 0.45
    # 부서질 조각: 탄이 닿는 순간 왼쪽(180도)에 가장 가까운 조각
    angles_at_hit = [math.pi / 2 + (hit_p * loop) * 0.9 + i * math.tau / 3 for i in range(3)]
    target = min(range(3), key=lambda i: abs(angles_at_hit[i] % math.tau - math.pi))
    for i in range(3):
        a0 = math.pi / 2 + spin + i * math.tau / 3
        alpha, push = 1.0, 0.0
        if i == target:
            if p >= hit_p:
                q = min(1.0, (p - hit_p) / 0.35)
                alpha, push = 1.0 - q, q * 60 * k                            # 깨져서 바깥으로 흩어지며 사라진다
            elif p < 0.08:
                alpha = p / 0.08                                              # 새로 생겨 나타난다
        for j in range(9):                                                    # 조각 하나는 작은 막대 아홉 개를 둥글게 이은 것
            a = a0 + (j - 4) * 0.095
            r = radius + push
            shape('rrect', bx + math.cos(a) * r, center_y + math.sin(a) * r, 24 * k, 8 * k, RED, a + math.pi / 2, alpha)
    if 0.12 <= p < hit_p:                                                     # 주인공이 쏜 마법탄
        s_ = (p - 0.12) / (hit_p - 0.12)
        sx0, sx1 = px + 40 * k, bx - radius
        shape('circle', sx0 + (sx1 - sx0) * s_, center_y - 10 * k + 20 * k * (1 - s_), 26 * k, 26 * k, BOLT)
        shape('circle', sx0 + (sx1 - sx0) * s_, center_y - 10 * k + 20 * k * (1 - s_), 12 * k, 12 * k, WHITE)
    if hit_p <= p < hit_p + 0.18:                                             # 부딪힌 자리의 불꽃
        q = (p - hit_p) / 0.18
        for i in range(8):
            a = i * math.pi / 4
            shape('rrect', bx - radius + math.cos(a) * (14 + 30 * q) * k, center_y + math.sin(a) * (14 + 30 * q) * k,
                  14 * k * (1 - q * 0.5), 5 * k, (255, 240, 170), a, 1 - q)


# ---------------------------------------------------------------- 장면
def draw_scene(kind, cx, cy, u, t):
    """cx, cy: 그림 가운데. kind: 'intro' | 'skip' | 'clear'."""
    load()
    if kind.startswith('start_'):
        draw_start(kind, cx, cy, u, t)
        return
    if kind == 'boss_bats':
        draw_boss_bats(cx, cy, u, t)
        return
    if kind == 'boss_goal':
        draw_boss_goal(cx, cy, u, t)
        return
    if kind.startswith('heavy'):
        draw_heavy(kind, cx, cy, u, t)
        return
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

"""HUD(혼 게이지 구슬, 체력 하트, 보스 체력바)를 배경과 같은 촘촘한 도트 그림으로 만든다.

배경 그림의 도트는 화면에서 한 칸이 약 1.9픽셀(720p 기준)이다. HUD도 그 크기의 도트로 그리도록
그림 자체를 촘촘하게(구슬 64x64, 하트 26x23, 보스 체력바 높이 22) 만들었다.
어두운 남색 / 은빛 / 푸른빛 / 붉은빛 팔레트에, 배경 수풀처럼 점을 엇갈려 찍는 디더링으로 음영을 넣는다.
결과는 Resources/ui/hud_px/ 에 저장된다.
"""
import math
import os
import random

from PIL import Image

OUT = 'Resources/ui/hud_px/'

OUTLINE = (8, 11, 22, 255)
STEEL = [(24, 30, 48, 255), (46, 56, 84, 255), (80, 94, 130, 255), (130, 148, 184, 255), (200, 214, 238, 255)]   # 어둠 ~ 하이라이트
BLUE = [(18, 52, 150, 255), (34, 96, 214, 255), (68, 150, 245, 255), (132, 204, 255, 255), (214, 242, 255, 255)]
RED = [(70, 10, 28, 255), (140, 20, 48, 255), (205, 36, 66, 255), (240, 84, 104, 255), (255, 170, 178, 255)]


def new(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def dither(x, y):
    """체크무늬 디더링 (한 칸 건너 한 칸)."""
    return (x + y) % 2 == 0


# ---------------------------------------------------------------- 혼 그릇 (구슬) 64x64
N = 64
C = (N - 1) / 2.0
R_GLASS = 21.0
R_RING = 26.0


def vessel_back():
    img = new(N, N)
    px = img.load()
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if d <= R_GLASS:
                t = d / R_GLASS
                col = (14, 22, 46, 255) if t < 0.55 else ((10, 17, 38, 255) if t < 0.85 else (6, 11, 26, 255))
                if 0.5 < t < 0.6 and dither(x, y):                 # 색이 바뀌는 곳은 점을 엇갈려 찍어 부드럽게 잇는다
                    col = (10, 17, 38, 255)
                px[x, y] = col
    img.save(OUT + 'vessel_back.png')


def vessel_fill():
    """푸른 액체: 위가 밝고 아래가 짙은 띠, 띠 사이는 디더링, 왼쪽은 밝고 오른쪽 가장자리는 어둡게, 거품 점."""
    img = new(N, N)
    px = img.load()
    top_y, bot_y = C - R_GLASS, C + R_GLASS
    for y in range(N):
        t = (y - top_y) / (bot_y - top_y)
        pos = t * 4.2                                    # 0 ~ 4.2: 띠 번호(소수 부분은 띠 안의 위치)
        band = int(pos)
        frac = pos - band
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if d > R_GLASS:
                continue
            level = max(0, 4 - band - 1)
            if frac > 0.55 and dither(x, y) and level > 0:        # 띠 경계: 아래 색을 체크무늬로 섞는다
                level -= 1
            if x < C - 8 and level < 4 and (x + y) % 3 == 0:       # 왼쪽 빛
                level += 1
            if d > R_GLASS - 3 and x > C and level > 0 and (x + y) % 2 == 0:   # 오른쪽 가장자리 어둡게
                level -= 1
            px[x, y] = BLUE[level]
    rnd = random.Random(7)
    for _ in range(9):                                   # 거품: 밝은 점 두세 개씩
        bx, by = int(C + rnd.uniform(-14, 14)), int(C + rnd.uniform(-4, 17))
        if math.hypot(bx - C, by - C) < R_GLASS - 3:
            px[bx, by] = BLUE[4]
            px[bx + 1, by] = BLUE[3]
            px[bx, by + 1] = BLUE[3]
    img.save(OUT + 'vessel_fill.png')


def vessel_line():
    """액체 윗면의 밝은 점 한 개 (1x1). 게임에서 열마다 윗면 높이에 한 개씩 찍어 물결 모양의 선을 만든다."""
    img = new(1, 1)
    img.putpixel((0, 0), BLUE[4])
    img.save(OUT + 'vessel_line.png')


def vessel_front():
    img = new(N, N)
    px = img.load()
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if R_GLASS < d <= R_RING:
                ang = math.atan2(y - C, x - C)
                light = 0.5 + 0.5 * math.cos(ang - math.radians(-135))
                band = (d - R_GLASS) / (R_RING - R_GLASS)
                value = light * 3.0 + (1 - abs(band - 0.5) * 2) * 1.0
                idx = int(value)
                if value - idx > 0.5 and dither(x, y):        # 음영 사이에도 점을 엇갈려 찍는다
                    idx += 1
                px[x, y] = STEEL[max(0, min(4, idx))]
            elif R_RING < d <= R_RING + 1.2 or R_GLASS - 1.2 < d <= R_GLASS:
                px[x, y] = OUTLINE
    mid = (R_GLASS + R_RING) / 2.0
    for ox, oy in ((0, -1), (1, 0), (0, 1), (-1, 0)):                  # 네 방향의 푸른 마름모 장식
        cx, cy = int(round(C + ox * mid)), int(round(C + oy * mid))
        for dx, dy, c in ((0, 0, 4), (1, 0, 3), (-1, 0, 2), (0, 1, 2), (0, -1, 3), (1, 1, 1), (-1, -1, 1)):
            px[cx + dx, cy + dy] = BLUE[c]
    for k in range(16):                                                  # 둘레의 작은 점
        a = math.radians(k * 22.5 + 11.25)
        px[int(round(C + math.cos(a) * mid)), int(round(C + math.sin(a) * mid))] = STEEL[0]
    gx, gy = int(C), N - 5                                               # 아래의 보석과 받침
    for dx in range(-5, 6):
        for dy in range(-1, 4):
            if abs(dx) + dy < 6:
                px[gx + dx + 1, gy + dy] = STEEL[1]
    for dx, dy, c in ((0, 0, 3), (1, 0, 3), (0, -1, 4), (1, -1, 3), (0, 1, 2), (1, 1, 2), (-1, 0, 2), (2, 0, 2), (0, 2, 1), (1, 2, 1), (-1, 1, 1), (2, 1, 1)):
        px[gx + dx, gy + dy] = BLUE[c]
    img.save(OUT + 'vessel_front.png')


def vessel_shine():
    img = new(N, N)
    px = img.load()
    for deg in range(200, 265, 1):
        a = math.radians(deg)
        x, y = int(round(C + math.cos(a) * (R_GLASS - 3))), int(round(C + math.sin(a) * (R_GLASS - 3)))
        px[x, y] = (255, 255, 255, 220)
    for deg in range(213, 248, 1):
        a = math.radians(deg)
        x, y = int(round(C + math.cos(a) * (R_GLASS - 6))), int(round(C + math.sin(a) * (R_GLASS - 6)))
        px[x, y] = (255, 255, 255, 120)
    for dx, dy in ((0, 0), (1, 0), (0, 1)):
        px[44 + dx, 45 + dy] = (255, 255, 255, 120)
    img.save(OUT + 'vessel_shine.png')


# ---------------------------------------------------------------- 체력 하트 26x23
HW, HH = 26, 23


def heart_mask(x, y):
    """하트 안쪽이면 True. 좌표를 -1.3~1.3 으로 바꿔서 (x²+y²-1)³ - x²y³ <= 0 로 판정한다."""
    u = ((x + 0.5) / HW * 2 - 1) * 1.17                    # 가로: -1.17 ~ 1.17
    v = 1.27 - (y + 0.5) / HH * 2.28                         # 세로: 위 1.27 ~ 아래 -1.01 (하트가 이 범위를 꽉 채운다)
    return (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0


def hearts():
    for name, full in (('heart_full.png', True), ('heart_empty.png', False)):
        img = new(HW, HH)
        px = img.load()
        inside = [[heart_mask(x, y) for y in range(HH)] for x in range(HW)]
        pal = RED if full else [(16, 20, 36, 255), (30, 36, 58, 255), (44, 52, 78, 255), (66, 76, 104, 255), (110, 122, 154, 255)]
        for y in range(HH):
            for x in range(HW):
                if not inside[x][y]:
                    continue
                edge = not (0 < x < HW - 1 and 0 < y < HH - 1 and inside[x - 1][y] and inside[x + 1][y] and inside[x][y - 1] and inside[x][y + 1])
                if edge:
                    px[x, y] = (60, 6, 22, 255) if full else (8, 10, 20, 255)
                    continue
                t = y / (HH - 1)                                            # 위 밝음 ~ 아래 어두움
                light = 1.0 - (x / (HW - 1)) * 0.5                          # 왼쪽이 더 밝다
                value = (1.0 - t) * 2.2 + light * 1.1
                idx = int(value)
                if value - idx > 0.5 and dither(x, y):
                    idx += 1
                px[x, y] = pal[max(0, min(3, idx))]
        if full:                                                            # 윤기: 왼쪽 위 하이라이트와 반짝이는 점
            for (x, y) in ((5, 4), (6, 4), (7, 4), (4, 5), (5, 5), (6, 5), (4, 6), (5, 6), (3, 7), (4, 7)):
                if inside[x][y]:
                    px[x, y] = (255, 244, 246, 255)
            px[9, 3] = px[10, 3] = (255, 255, 255, 255)
        else:
            for (x, y) in ((5, 4), (6, 4), (4, 5), (5, 5)):
                if inside[x][y]:
                    px[x, y] = pal[4]
        img.save(OUT + name)


# ---------------------------------------------------------------- 보스 체력바
FRAME_H = 22            # 틀 높이(도트)
SLOT_TOP, SLOT_H = 6, 10  # 체력이 들어가는 칸: 6번째 줄부터 10줄
CAP_W = 26
TILE_W = 12


def shade_idx(y, y0, y1):
    t = (y - y0) / max(1, (y1 - y0))
    return 4 if y == y0 + 1 else (3 if t < 0.3 else (2 if t < 0.6 else (1 if t < 0.85 else 0)))


def plate(img, x0, x1, y0, y1):
    """강판 모양 블록: 위는 밝고 아래는 어둡게. 음영이 바뀌는 곳은 점을 엇갈려 찍는다."""
    px = img.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y in (y0, y1):
                px[x, y] = OUTLINE
                continue
            idx = shade_idx(y, y0, y1)
            if y > y0 + 1 and shade_idx(y, y0, y1) != shade_idx(y - 1, y0, y1) and dither(x, y):
                idx = shade_idx(y - 1, y0, y1)
            px[x, y] = STEEL[idx]


def boss_frame():
    mid = new(TILE_W, FRAME_H)
    plate(mid, 0, TILE_W - 1, 0, SLOT_TOP - 1)                          # 위쪽 강판
    plate(mid, 0, TILE_W - 1, SLOT_TOP + SLOT_H, FRAME_H - 1)            # 아래쪽 강판
    mid.putpixel((5, 2), STEEL[4])                                      # 리벳
    mid.putpixel((6, 2), STEEL[3])
    mid.putpixel((5, FRAME_H - 3), STEEL[0])
    mid.putpixel((6, FRAME_H - 3), STEEL[1])
    for x in range(TILE_W):                                             # 칸 가장자리 선
        mid.putpixel((x, SLOT_TOP - 1), OUTLINE)
        mid.putpixel((x, SLOT_TOP + SLOT_H), OUTLINE)
    mid.save(OUT + 'boss_frame_mid.png')
    cap = new(CAP_W, FRAME_H)
    px = cap.load()
    mid_y = (FRAME_H - 1) / 2.0
    for y in range(FRAME_H):
        edge = int(round(abs(y - mid_y) ** 1.6 * 0.45))
        for x in range(CAP_W):
            if x < edge:
                continue
            idx = shade_idx(y, 0, FRAME_H - 1)
            if y > 1 and shade_idx(y, 0, FRAME_H - 1) != shade_idx(y - 1, 0, FRAME_H - 1) and dither(x, y):
                idx = shade_idx(y - 1, 0, FRAME_H - 1)
            px[x, y] = OUTLINE if (y in (0, FRAME_H - 1) or x == edge) else STEEL[idx]
    gx, gy = 10, int(mid_y)                                             # 붉은 보석
    for dx, dy, c in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1), (-1, 0, 2), (-1, 1, 1), (0, -1, 4), (1, -1, 3), (-1, -1, 3), (0, 2, 1), (1, 2, 1), (-1, 2, 0), (2, 0, 1), (2, 1, 0), (0, -2, 3), (-1, -2, 2)):
        cap.putpixel((gx + dx, gy + dy), RED[c])
    for x in range(CAP_W - 6, CAP_W):                                   # 칸으로 이어지는 입구
        cap.putpixel((x, SLOT_TOP - 1), OUTLINE)
        cap.putpixel((x, SLOT_TOP + SLOT_H), OUTLINE)
        for y in range(SLOT_TOP, SLOT_TOP + SLOT_H):
            cap.putpixel((x, y), (0, 0, 0, 0))
    cap.save(OUT + 'boss_frame_left.png')
    cap.transpose(Image.FLIP_LEFT_RIGHT).save(OUT + 'boss_frame_right.png')


def column(colors, name):
    img = new(1, len(colors))
    for y, c in enumerate(colors):
        img.putpixel((0, y), c)
    img.save(OUT + name)


def boss_bar_parts():
    n = SLOT_H
    rows = [RED[4]] + [RED[3]] * 2 + [RED[2]] * 3 + [RED[1]] * 2 + [RED[0]]
    column(rows[:n], 'boss_fill.png')                                   # 붉은 체력: 위가 밝고 아래가 짙다
    column([(255, 255, 255, 255), (246, 246, 252, 255), (240, 240, 248, 255), (230, 230, 240, 255), (218, 218, 230, 255),
            (204, 204, 220, 255), (188, 188, 206, 255), (172, 172, 192, 255), (156, 156, 178, 255), (138, 138, 160, 255)][:n], 'boss_lag.png')
    column([(20, 8, 16, 255), (30, 10, 20, 255), (36, 12, 24, 255), (36, 12, 24, 255), (32, 11, 22, 255),
            (28, 10, 20, 255), (24, 9, 18, 255), (20, 7, 14, 255), (16, 6, 12, 255), (12, 4, 9, 255)][:n], 'boss_slot.png')
    for name, cols in (('pip_on.png', (RED[4], RED[3], RED[2], OUTLINE)), ('pip_off.png', ((70, 74, 96, 255), (46, 50, 70, 255), (30, 34, 52, 255), OUTLINE))):
        pip = new(9, 9)
        shape = ("....o....", "...oho...", "..ohhmo..", ".ohhmmmo.", "ohhmmmmdo", ".ommmmdo.", "..omddo..", "...odo...", "....o....")
        cmap = {'o': cols[3], 'h': cols[0], 'm': cols[1], 'd': cols[2]}
        for y, row in enumerate(shape):
            for x, ch in enumerate(row):
                if ch in cmap:
                    pip.putpixel((x, y), cmap[ch])
        pip.save(OUT + name)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    vessel_back()
    vessel_fill()
    vessel_line()
    vessel_front()
    vessel_shine()
    hearts()
    boss_frame()
    boss_bar_parts()
    print('ok')

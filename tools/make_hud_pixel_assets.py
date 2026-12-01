"""HUD(혼 게이지 구슬, 체력 하트, 보스 체력바)를 도트 그림으로 만든다. 배경 그림과 어울리는 어두운 남색 / 은빛 / 푸른빛 / 붉은빛 팔레트.

결과는 Resources/ui/hud_px/ 에 저장된다. 모두 작은 도트 그림이고, 게임에서 정수 배율로 크게 그린다.
"""
import math
import os
import random

from PIL import Image

OUT = 'Resources/ui/hud_px/'

# 팔레트
OUTLINE = (8, 11, 22, 255)
STEEL = [(24, 30, 48, 255), (46, 56, 84, 255), (80, 94, 130, 255), (130, 148, 184, 255), (200, 214, 238, 255)]   # 어둠 ~ 하이라이트
BLUE = [(18, 52, 150, 255), (34, 96, 214, 255), (68, 150, 245, 255), (132, 204, 255, 255), (214, 242, 255, 255)]
RED = [(70, 10, 28, 255), (140, 20, 48, 255), (205, 36, 66, 255), (240, 84, 104, 255), (255, 170, 178, 255)]


def new(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


# ---------------------------------------------------------------- 혼 그릇 (구슬) 48x48
N = 48
C = (N - 1) / 2.0
R_GLASS = 15.5
R_RING = 19.5


def vessel_back():
    img = new(N, N)
    px = img.load()
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if d <= R_GLASS:
                px[x, y] = (14, 22, 46, 255) if d < R_GLASS * 0.7 else (8, 14, 32, 255)
    img.save(OUT + 'vessel_back.png')


def vessel_fill():
    """푸른 액체: 위가 밝고 아래가 짙은 띠 + 띠 사이의 점 무늬(디더링) + 작은 거품."""
    img = new(N, N)
    px = img.load()
    rnd = random.Random(5)
    top_y, bot_y = C - R_GLASS, C + R_GLASS
    for y in range(N):
        t = (y - top_y) / (bot_y - top_y)                       # 0 위 ~ 1 아래
        band = min(4, max(0, int(t * 5)))
        edge_t = (t * 5) - int(t * 5)
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if d > R_GLASS:
                continue
            level = 3 - band + (0 if band < 3 else 0)           # 위 = 밝은 색, 아래 = 짙은 색
            level = max(0, 4 - band - 1)
            # 띠 경계에서는 바로 아래 색을 체크무늬로 섞는다
            if edge_t > 0.62 and (x + y) % 2 == 0 and level > 0:
                level -= 1
            # 왼쪽 위에서 빛을 받는다: 왼쪽은 한 단계 밝게, 오른쪽 가장자리는 한 단계 어둡게
            if x < C - 6 and level < 4:
                level += 1 if (x + y) % 2 == 0 else 0
            if d > R_GLASS - 2 and x > C:
                level = max(0, level - 1)
            px[x, y] = BLUE[level]
    for bx, by in ((18, 30), (27, 34), (22, 24), (30, 27), (16, 37)):      # 거품
        if math.hypot(bx - C, by - C) < R_GLASS - 2:
            px[bx, by] = BLUE[4]
            px[bx + 1, by] = BLUE[3]
    img.save(OUT + 'vessel_fill.png')


def vessel_line():
    """액체 윗면의 밝은 한 줄: 4x1 (게임에서 그 높이의 가로 폭만큼 늘여 그린다)."""
    img = new(4, 1)
    for x in range(4):
        img.putpixel((x, 0), BLUE[4])
    img.save(OUT + 'vessel_line.png')


def vessel_front():
    """은빛 테두리(왼쪽 위가 밝은 도트 음영), 네 방향의 푸른 마름모, 아래의 보석."""
    img = new(N, N)
    px = img.load()
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - C, y - C)
            if R_GLASS < d <= R_RING:
                ang = math.atan2(y - C, x - C)
                light = 0.5 + 0.5 * math.cos(ang - math.radians(-135))
                band = (d - R_GLASS) / (R_RING - R_GLASS)
                idx = int(round(light * 3 + (1 - abs(band - 0.5) * 2) * 0.9))
                px[x, y] = STEEL[max(0, min(4, idx))]
            elif R_RING < d <= R_RING + 1.0 or R_GLASS - 1.0 < d <= R_GLASS:
                px[x, y] = OUTLINE
    # 네 방향의 푸른 마름모 장식
    for ox, oy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        cx, cy = int(round(C + ox * 17.5)), int(round(C + oy * 17.5))
        for dx, dy, c in ((0, 0, 4), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2)):
            px[cx + dx, cy + dy] = BLUE[c]
    # 아래의 보석과 받침
    gx, gy = 23, 44
    for dx in range(-3, 4):
        for dy in range(-1, 3):
            px[gx + dx + 1, gy + dy] = STEEL[1] if abs(dx) + dy < 4 else OUTLINE
    for dx, dy, c in ((0, 0, 3), (1, 0, 3), (0, -1, 4), (1, -1, 2), (0, 1, 2), (1, 1, 1), (-1, 0, 2), (2, 0, 2)):
        px[gx + dx, gy + dy] = BLUE[c]
    img.save(OUT + 'vessel_front.png')


def vessel_shine():
    """유리에 비치는 반사: 왼쪽 위의 하얀 호 두 줄과 작은 점."""
    img = new(N, N)
    px = img.load()
    for deg in range(200, 262, 2):
        a = math.radians(deg)
        x, y = int(round(C + math.cos(a) * (R_GLASS - 2.5))), int(round(C + math.sin(a) * (R_GLASS - 2.5)))
        px[x, y] = (255, 255, 255, 220)
    for deg in range(212, 245, 2):
        a = math.radians(deg)
        x, y = int(round(C + math.cos(a) * (R_GLASS - 5))), int(round(C + math.sin(a) * (R_GLASS - 5)))
        px[x, y] = (255, 255, 255, 120)
    px[32, 34] = (255, 255, 255, 110)
    px[33, 33] = (255, 255, 255, 110)
    img.save(OUT + 'vessel_shine.png')


# ---------------------------------------------------------------- 체력 하트 16x14
HEART_ROWS = (
    "..oooo....oooo..",
    ".ohhRRo..oRRRRo.",
    "ohhRRRRooRRRRRRo",
    "ohRRRRRRRRRRRRro",
    "oRRRRRRRRRRRRRro",
    "oRRRRRRRRRRRRrro",
    "oRRRRRRRRRRRrrdo",
    ".oRRRRRRRRRrrdo.",
    "..oRRRRRRRrrdo..",
    "...oRRRRRrrdo...",
    "....oRRRrrdo....",
    ".....oRrrdo.....",
    "......oddo......",
    ".......oo.......",
)


def hearts():
    cmap_full = {'o': (60, 6, 22, 255), 'h': (255, 244, 246, 255), 'R': RED[3], 'r': RED[2], 'd': RED[1]}
    cmap_empty = {'o': (10, 12, 24, 255), 'h': (96, 108, 140, 255), 'R': (44, 52, 76, 255), 'r': (34, 40, 62, 255), 'd': (24, 28, 46, 255)}
    for name, cmap in (('heart_full.png', cmap_full), ('heart_empty.png', cmap_empty)):
        img = new(16, 14)
        for y, row in enumerate(HEART_ROWS):
            for x, ch in enumerate(row):
                if ch in cmap:
                    img.putpixel((x, y), cmap[ch])
        if name == 'heart_full.png':                       # 반짝이는 점
            img.putpixel((3, 2), (255, 255, 255, 255))
        img.save(OUT + name)


# ---------------------------------------------------------------- 보스 체력바
FRAME_H = 14            # 틀 높이(도트)
SLOT_TOP, SLOT_H = 4, 6  # 체력이 들어가는 칸: 4번째 줄부터 6줄
CAP_W = 16
TILE_W = 8


def plate(img, x0, x1, y0, y1):
    """강판 모양 블록: 위는 밝고 아래는 어둡게 도트 음영을 넣는다."""
    px = img.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y in (y0, y1):
                px[x, y] = OUTLINE
                continue
            t = (y - y0) / max(1, (y1 - y0))
            idx = 4 if y == y0 + 1 else (3 if t < 0.3 else (2 if t < 0.6 else (1 if t < 0.85 else 0)))
            px[x, y] = STEEL[idx]


def boss_frame():
    # 가운데 조각(반복해서 이어 붙인다): 칸(체력이 보이는 곳)은 비워 둔다
    mid = new(TILE_W, FRAME_H)
    plate(mid, 0, TILE_W - 1, 0, 3)                    # 위쪽 강판
    plate(mid, 0, TILE_W - 1, 10, 13)                  # 아래쪽 강판
    mid.putpixel((3, 2), STEEL[4])                     # 리벳
    mid.putpixel((3, 11), STEEL[0])
    for x in range(TILE_W):                            # 칸의 위아래 가장자리 선
        mid.putpixel((x, SLOT_TOP - 1), OUTLINE)
        mid.putpixel((x, SLOT_TOP + SLOT_H), OUTLINE)
    mid.save(OUT + 'boss_frame_mid.png')
    # 왼쪽 끝: 뿔 모양으로 솟은 장식과 붉은 보석
    cap = new(CAP_W, FRAME_H)
    px = cap.load()
    for y in range(FRAME_H):
        edge = int(round(abs(y - 6.5) ** 1.5 * 0.6))               # 양끝이 비스듬히 깎인 모양
        for x in range(CAP_W):
            if x < edge:
                continue
            t = y / (FRAME_H - 1)
            idx = 4 if y == 1 else (3 if t < 0.3 else (2 if t < 0.6 else (1 if t < 0.85 else 0)))
            px[x, y] = OUTLINE if (y in (0, FRAME_H - 1) or x == edge) else STEEL[idx]
    for dx, dy, c in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1), (-1, 0, 1), (0, -1, 4), (0, 2, 1), (-1, 1, 1), (1, -1, 2)):
        cap.putpixel((6 + dx, 6 + dy), RED[c])
    for y in range(SLOT_TOP, SLOT_TOP + SLOT_H):               # 칸으로 이어지는 입구
        cap.putpixel((CAP_W - 1, y), (0, 0, 0, 0))
    for x in range(CAP_W - 4, CAP_W):
        cap.putpixel((x, SLOT_TOP - 1), OUTLINE)
        cap.putpixel((x, SLOT_TOP + SLOT_H), OUTLINE)
        for y in range(SLOT_TOP, SLOT_TOP + SLOT_H):
            cap.putpixel((x, y), (0, 0, 0, 0))
    cap.save(OUT + 'boss_frame_left.png')
    cap.transpose(Image.FLIP_LEFT_RIGHT).save(OUT + 'boss_frame_right.png')


def boss_bar_parts():
    # 체력: 위에서 아래로 6줄 (밝은 붉은색 -> 짙은 붉은색), 가로 1도트 (게임에서 가로로 늘여 쓴다)
    fill = new(1, SLOT_H)
    rows = (RED[4], RED[3], RED[3], RED[2], RED[1], RED[0])
    for y, c in enumerate(rows):
        fill.putpixel((0, y), c)
    fill.save(OUT + 'boss_fill.png')
    # 방금 깎인 체력(뒤늦게 줄어드는 흰 막대): 흰색 -> 연한 회색
    lag = new(1, SLOT_H)
    for y, c in enumerate(((255, 255, 255, 255), (246, 246, 250, 255), (232, 232, 240, 255), (214, 214, 226, 255), (190, 190, 206, 255), (160, 160, 180, 255))):
        lag.putpixel((0, y), c)
    lag.save(OUT + 'boss_lag.png')
    slot = new(1, SLOT_H)
    for y, c in enumerate(((20, 8, 16, 255), (30, 10, 20, 255), (36, 12, 24, 255), (30, 10, 20, 255), (22, 8, 16, 255), (14, 5, 10, 255))):
        slot.putpixel((0, y), c)
    slot.save(OUT + 'boss_slot.png')
    # 보호막 조각 표시: 5x5 마름모 (켜짐 / 꺼짐)
    for name, cols in (('pip_on.png', (RED[4], RED[3], RED[2], OUTLINE)), ('pip_off.png', ((70, 74, 96, 255), (46, 50, 70, 255), (30, 34, 52, 255), OUTLINE))):
        pip = new(7, 7)
        shape = ("...o...", "..oho..", ".ohmmo.", "ohmmmdo", ".omddo.", "..odo..", "...o...")
        cmap = {'o': cols[3], 'h': cols[0], 'm': cols[1], 'd': cols[2]}
        for y, row in enumerate(shape):
            for x, ch in enumerate(row):
                if ch in cmap:
                    pip.putpixel((x, y), cmap[ch])
        pip.save(OUT + name)


def hud_plate():
    """HUD 뒤에 까는 어두운 반투명 받침: 18x18 도트, 모서리 6 / 가운데 6 (9조각으로 나눠 가로세로로 늘여 쓴다).
    모서리가 계단식으로 둥글고, 은은한 푸른 테두리와 안쪽 어두운 줄이 있다."""
    N = 18
    img = new(N, N)
    px = img.load()
    fill = (6, 9, 20, 178)          # 반투명 어두운 남색
    inner = (14, 20, 40, 190)       # 테두리 안쪽의 약간 밝은 줄
    border = (70, 88, 130, 215)     # 푸른 테두리
    corner = (0, 1, 2, 4)           # 모서리에서 잘라낼 칸 수 (계단식 둥근 모서리)
    for y in range(N):
        for x in range(N):
            dx = min(x, N - 1 - x)
            dy = min(y, N - 1 - y)
            cut = corner[dy] if dy < 4 else 0
            cut = max(cut, corner[dx] if dx < 4 else 0) if (dx < 4 and dy < 4) else (cut if dy < 4 else (corner[dx] if dx < 4 else 0))
            if dx < 4 and dy < 4 and dx + dy < 4 - 1 and (dx < corner[3 - dy] ):
                continue
            px[x, y] = fill
    # 테두리와 안쪽 줄
    for y in range(N):
        for x in range(N):
            if px[x, y][3] == 0:
                continue
            edge = (x == 0 or y == 0 or x == N - 1 or y == N - 1 or
                    px[x - 1, y][3] == 0 or px[x + 1, y][3] == 0 or px[x, y - 1][3] == 0 or px[x, y + 1][3] == 0)
            if edge:
                px[x, y] = border
    for y in range(1, N - 1):
        for x in range(1, N - 1):
            if px[x, y] == fill and (px[x - 1, y] == border or px[x + 1, y] == border or px[x, y - 1] == border or px[x, y + 1] == border):
                px[x, y] = inner
    img.save(OUT + 'hud_plate.png')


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
    hud_plate()
    print('ok')

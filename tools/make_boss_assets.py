"""보스방에 쓰는 그림을 만든다: 붉은 보호막(파란 보호막을 붉게 물들임), 사슬 고리, 문 방벽, 번개 예고 표시."""
import math
import random
import os

from PIL import Image, ImageDraw

OUT = 'Resources/boss/'


def shield():
    """Resources/shield 의 파란 보호막 3장을 붉은색으로 바꿔서 한 장(192x64)에 이어 붙인다."""
    sheet = Image.new('RGBA', (64 * 3, 64), (0, 0, 0, 0))
    for i in range(3):
        im = Image.open(f'Resources/shield/{i + 1:02d}.png').convert('RGBA')
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = (min(255, int(b * 1.0)), int(g * 0.35), int(r * 0.55 + b * 0.1), a)
        sheet.paste(im, (i * 64, 0))
    sheet.save(OUT + 'shield_red.png')


def chain():
    """사슬 고리 두 개가 이어진 16x32 (세로로 이어 붙여 쓴다)."""
    img = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((3, 1, 12, 17), outline=(190, 70, 80, 255), width=2)          # 앞을 보는 고리
    d.line((7, 8, 8, 10), fill=(255, 150, 150, 255))
    d.rectangle((6, 15, 9, 31), outline=(120, 40, 56, 255), fill=(160, 56, 72, 255))   # 옆을 보는 고리 (납작)
    d.line((7, 17, 7, 29), fill=(235, 120, 130, 255))
    img.save(OUT + 'chain.png')


def door():
    """문 방벽: 보랏빛 세로 기둥 32x64. 가산 합성으로 그려서 빛나 보이게 한다."""
    img = Image.new('RGBA', (32, 64), (0, 0, 0, 0))
    px = img.load()
    for x in range(32):
        core = max(0.0, 1.0 - abs(x - 15.5) / 15.5)
        for y in range(64):
            wave = 0.6 + 0.4 * math.sin(y * 0.45 + x * 0.3)
            a = int(255 * (core ** 1.6) * wave)
            px[x, y] = (150 + int(80 * core), 90 + int(60 * core), 255, a)
    img.save(OUT + 'door.png')


def thunder_mark():
    """번개가 떨어질 자리를 알리는 바닥 표시: 납작한 보랏빛 타원 64x16."""
    img = Image.new('RGBA', (64, 16), (0, 0, 0, 0))
    px = img.load()
    for x in range(64):
        for y in range(16):
            d = math.hypot((x - 31.5) / 32, (y - 7.5) / 8)
            if d <= 1.0:
                a = int(255 * (1 - d) ** 0.7)
                ring = 1.0 if 0.8 < d <= 1.0 else 0.55
                px[x, y] = (200, 150, 255, int(a * ring))
    img.save(OUT + 'thunder_mark.png')


def shield_arc():
    """보호막 조각 한 개: 120x120 도트. 위쪽 중앙에 있는 100도짜리 호. 룬 표시가 박혀 있고 양 끝이 뾰족하다.
    게임에서 세 개를 120도씩 돌려 놓아 하나의 보호막처럼 보이게 하고, 하나씩 깨뜨린다."""
    N = 120
    c = (N - 1) / 2.0
    R_OUT, R_IN = 57.0, 47.0
    half = math.radians(50)
    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    px = img.load()
    rnd = random.Random(14)
    for y in range(N):
        for x in range(N):
            dx, dy = x - c, c - y                      # 위쪽이 +y
            r = math.hypot(dx, dy)
            th = math.atan2(dy, dx)
            d = abs((th - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)      # 위쪽 중앙에서 벌어진 각도
            if d > half:
                continue
            taper = 1.0 - (d / half) ** 3 * 0.75                  # 양 끝으로 갈수록 얇다
            mid = (R_OUT + R_IN) / 2
            width = (R_OUT - R_IN) / 2 * taper
            off = abs(r - mid)
            if off > width + 0.4:
                continue
            k = off / max(width, 0.5)                           # 0 가운데 ~ 1 가장자리
            light = 0.5 + 0.5 * math.cos(th - math.radians(125))     # 왼쪽 위에서 빛이 온다
            if k > 0.82:
                col = (70, 14, 30)                             # 윤곽
            elif k > 0.5:
                col = (150, 30, 54) if light < 0.6 else (190, 44, 70)
            else:
                col = (230, 70, 92) if light < 0.6 else (255, 130, 140)
            if rnd.random() < 0.07:                            # 도트 질감
                col = tuple(min(255, int(v * 1.18)) for v in col)
            px[x, y] = col + (255,)
    # 룬 표시: 호 위에 박힌 밝은 마름모 네 개
    for ang in (-30, -10, 10, 30):
        a = math.radians(90 + ang)
        cx_, cy_ = c + math.cos(a) * (R_OUT + R_IN) / 2, c - math.sin(a) * (R_OUT + R_IN) / 2
        for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            x, y = int(round(cx_ + ox)), int(round(cy_ + oy))
            if 0 <= x < N and 0 <= y < N and px[x, y][3]:
                px[x, y] = (255, 240, 244, 255) if abs(ox) + abs(oy) <= 1 else (255, 150, 164, 255)
    img.save(OUT + 'shield_arc.png')


def key_icon():
    """열쇠 표시: 14x26 도트의 금빛 열쇠. 열쇠를 쥔 박쥐의 머리 위에 떠서, 이 박쥐를 쓰러뜨려야 보호막 조각이 깨진다는 것을 알려 준다."""
    img = Image.new('RGBA', (14, 26), (0, 0, 0, 0))
    px = img.load()
    dark, mid, light, white = (92, 58, 14), (206, 152, 36), (255, 214, 92), (255, 246, 200)

    def put(x, y, c):
        if 0 <= x < 14 and 0 <= y < 26:
            px[x, y] = c + (255,)

    # 고리(머리): 위쪽 둥근 테두리
    for y in range(0, 10):
        for x in range(0, 14):
            d = math.hypot(x - 6.5, y - 4.5)
            if 2.6 <= d <= 4.9:
                put(x, y, light if x + y < 10 else mid)
            elif 4.9 < d <= 5.9:
                put(x, y, dark)
    put(4, 2, white); put(5, 1, white)
    # 대(몸통)
    for y in range(10, 25):
        put(6, y, light); put(7, y, mid); put(5, y, dark); put(8, y, dark)
    # 이빨 두 개
    for y in (17, 18, 22, 23):
        for x in (9, 10, 11):
            put(x, y, light if y in (17, 22) else mid)
        put(12, y, dark)
    for x in (6, 7):
        put(x, 25, dark)
    img.save(OUT + 'key.png')


def ground_shadow():
    """공중에 뜬 보스 아래 바닥에 비치는 그림자: 납작한 타원 64x16, 가운데가 진하고 가장자리가 흐리다."""
    img = Image.new('RGBA', (64, 16), (0, 0, 0, 0))
    px = img.load()
    for x in range(64):
        for y in range(16):
            d = math.hypot((x - 31.5) / 32.0, (y - 7.5) / 8.0)
            if d <= 1.0:
                px[x, y] = (4, 6, 14, int(210 * (1 - d) ** 0.8))
    img.save(OUT + 'ground_shadow.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    shield(); chain(); door(); thunder_mark(); shield_arc(); key_icon(); ground_shadow()
    print('ok')

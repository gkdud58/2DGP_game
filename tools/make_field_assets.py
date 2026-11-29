import math
import random

from PIL import Image, ImageDraw

OUT = 'Resources/field/'
random.seed(7)


def platform():
    """돌 발판: 48x16. 왼쪽 8 / 가운데 32(늘려 쓴다) / 오른쪽 8. 위쪽에 이끼."""
    W, H = 48, 16
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()
    for x in range(W):
        for y in range(H):
            edge = min(x, W - 1 - x)
            if y >= H - 1 - max(0, 3 - edge) and edge < 3:    # 아래 모서리 둥글게
                continue
            if edge == 0 and y > 12:
                continue
            if y == 0:
                c = (112, 168, 104, 255)          # 이끼 윗면
            elif y <= 2:
                c = (62, 112, 84, 255)
            elif y == H - 1:
                c = (18, 22, 36, 255)             # 아래 그늘
            elif y >= H - 3:
                c = (28, 34, 52, 255)
            else:
                shade = 44 + (6 if (x * 7 + y * 13) % 11 == 0 else 0) + (4 if (x + y) % 5 == 0 else 0)
                c = (shade - 6, shade + 2, shade + 24, 255)
            px[x, y] = c
    for x in range(0, W, 3):                     # 이끼가 늘어진 자국
        if random.random() < 0.5:
            px[x, 3] = (62, 112, 84, 255)
    img.save(OUT + 'platform.png')


def pit():
    """구멍 덮개: 32x48. 위쪽에 풀이 늘어진 들쭉날쭉한 가장자리, 아래는 깊은 어둠."""
    W, H = 32, 48
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    po = out.load()
    for x in range(W):
        jag = 3 + int(2.5 * math.sin(x * 1.3) + 1.5 * math.sin(x * 2.9))
        for row in range(H):                      # row 0 = 맨 위
            if row < jag:
                continue
            depth = (row - jag) / (H - jag)
            c = (int(16 - 9 * depth), int(22 - 12 * depth), int(40 - 24 * depth), 255)
            if row - jag < 2:
                c = (26, 52, 44, 255)
            po[x, row] = c
    out.save(OUT + 'pit.png')


def thorn():
    """가시 덩굴 덩어리: 32x32. 어두운 초록 몸통에 사방으로 가시."""
    S = 32
    img = Image.new('RGBA', (S * 4, S * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S * 2
    for i in range(14):
        a = i / 14 * math.tau + (0.12 if i % 2 else 0)
        r = S * (1.8 if i % 2 == 0 else 1.45)
        w = S * 0.22
        tip = (c + math.cos(a) * r, c + math.sin(a) * r)
        l = (c + math.cos(a + 0.35) * S * 0.7, c + math.sin(a + 0.35) * S * 0.7)
        rr = (c + math.cos(a - 0.35) * S * 0.7, c + math.sin(a - 0.35) * S * 0.7)
        d.polygon([l, tip, rr], fill=(60, 120, 76, 255), outline=(150, 220, 150, 255))
    d.ellipse((c - S * 0.85, c - S * 0.85, c + S * 0.85, c + S * 0.85), fill=(30, 66, 52, 255), outline=(100, 170, 110, 255))
    d.ellipse((c - S * 0.35, c - S * 0.45, c + S * 0.05, c - S * 0.05), fill=(150, 220, 150, 120))
    img.resize((S, S), Image.LANCZOS).save(OUT + 'thorn.png')


def checkpoint():
    """체크포인트 석등: 16x32. 아래 기둥 + 위쪽 그릇 (불꽃은 게임에서 따로 그린다)."""
    W, H = 16, 32
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((5, 10, 10, 29), fill=(52, 60, 84, 255), outline=(26, 30, 46, 255))
    d.rectangle((2, 28, 13, 31), fill=(40, 46, 68, 255), outline=(20, 24, 38, 255))
    d.polygon([(1, 5), (14, 5), (11, 11), (4, 11)], fill=(70, 80, 108, 255), outline=(26, 30, 46, 255))
    d.line((2, 5, 13, 5), fill=(150, 170, 210, 255))
    for y in (14, 18, 22):
        d.line((6, y, 9, y), fill=(76, 88, 120, 255))
    img.save(OUT + 'checkpoint.png')


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    platform(); pit(); thorn(); checkpoint()
    print('ok')

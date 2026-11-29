import math
import random

from PIL import Image, ImageDraw

OUT = 'Resources/field/'
random.seed(7)


def platform():
    """발판: 배경 맨 앞 바닥(Layer_0001, Layer_0000)의 풀밭 띠를 잘라서 만든다. 96x32.
    왼쪽 끝 16 / 가운데 64(반복해서 이어 붙인다) / 오른쪽 끝 16. 아래쪽은 흙이 들쭉날쭉 늘어지고, 양 끝은 둥글게 깎는다."""
    base = Image.new('RGBA', (928, 793), (0, 0, 0, 0))
    for name in ('Layer_0001_8', 'Layer_0000_9'):
        base = Image.alpha_composite(base, Image.open('Resources/Background/' + name + '.png').convert('RGBA'))
    ROW0 = 722                                   # 풀 끝이 시작하는 줄 (바닥선 725 바로 위)
    H, MID, CAP = 32, 64, 16
    slab = base.crop((200, ROW0, 200 + MID, ROW0 + H))     # 가운데 조각
    # 양끝이 이어질 때 어색하지 않도록, 왼쪽 끝은 같은 띠의 앞부분, 오른쪽 끝은 뒷부분에서 가져온다
    left = base.crop((200 - CAP, ROW0, 200, ROW0 + H))
    right = base.crop((200 + MID, ROW0, 200 + MID + CAP, ROW0 + H))
    img = Image.new('RGBA', (CAP + MID + CAP, H), (0, 0, 0, 0))
    img.paste(left, (0, 0)); img.paste(slab, (CAP, 0)); img.paste(right, (CAP + MID, 0))
    px = img.load()
    W = img.width
    for x in range(W):
        # 아래로 늘어진 흙의 길이 (들쭉날쭉)
        depth = 22 + int(3.0 * math.sin(x * 0.55) + 2.0 * math.sin(x * 1.3 + 1.0))
        # 양 끝 둥글게
        edge = min(x, W - 1 - x)
        if edge < 8:
            depth -= int((8 - edge) ** 1.2)
            if edge < 2:
                depth = min(depth, 12)
        for y in range(H):
            if y > depth:
                px[x, y] = (0, 0, 0, 0)
    for y in range(H):                           # 어두운 흙을 조금 밝은 청회색으로 바꿔서 어두운 구멍과 구분되게 한다
        for x in range(W):
            r, g, b, al = px[x, y]
            if al and r + g + b < 90 and y > 6:
                px[x, y] = (40, 52, 82, 255) if (x + y) % 7 else (50, 64, 98, 255)
    for y in range(H):                           # 가장자리 한 줄을 어둡게 해서 윤곽을 살린다
        for x in range(W):
            r, g, b, a = px[x, y]
            if a and (y + 1 >= H or px[x, y + 1][3] == 0) and y > 8:
                px[x, y] = (8, 12, 24, 255)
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

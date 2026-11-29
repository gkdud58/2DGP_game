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
    """체크포인트 석등: 32x72. 이끼 낀 낡은 돌기둥 위에 큰 화로 그릇. 계단식 받침, 갈라진 금, 깨진 모서리.
    (불꽃은 게임에서 따로 그린다)"""
    W, H = 32, 72
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()
    rnd = random.Random(21)
    mask = [[False] * H for _ in range(W)]

    def fill(x0, y0, x1, y1):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if 0 <= x < W and 0 <= y < H:
                    mask[x][y] = True

    # 받침: 3단 계단 (아래가 넓다)
    fill(1, 66, 30, 71)
    fill(4, 61, 27, 65)
    fill(7, 57, 24, 60)
    # 기둥: 아래로 갈수록 살짝 굵다
    for y in range(32, 57):
        half = 5 + (y - 32) // 12
        fill(16 - half, y, 15 + half, y)
    # 기둥 중간의 띠 장식
    fill(9, 43, 22, 44)
    fill(9, 50, 22, 51)
    # 기둥 머리: 넓은 판
    fill(5, 28, 26, 31)
    # 화로 그릇: 위가 넓은 사발
    for y in range(17, 28):
        half = 7 + (27 - y) * 4 // 9 + (1 if y < 20 else 0)
        fill(16 - half - 1, y, 15 + half + 1, y)
    # 그릇 테두리 (위쪽 두꺼운 줄)
    fill(2, 16, 29, 18)
    # 깨진 곳: 가장자리를 무작위로 깎는다
    for _ in range(26):
        x, y = rnd.randrange(W), rnd.randrange(14, H)
        if mask[x][y] and (x < 8 or x > 23 or y > 56 or y < 20):
            for dx in range(rnd.randint(1, 2)):
                for dy in range(rnd.randint(1, 2)):
                    if 0 <= x + dx < W and 0 <= y + dy < H:
                        mask[x + dx][y + dy] = False
    # 색 칠하기
    base, light, dark, edge = (66, 72, 98), (104, 114, 148), (38, 42, 62), (16, 18, 30)
    for x in range(W):
        for y in range(H):
            if not mask[x][y]:
                continue
            n = rnd.random()
            shade = (x - 16) / 16.0                         # 왼쪽은 밝고 오른쪽은 어둡다
            t = 0.5 - shade * 0.45 + (n - 0.5) * 0.35
            c = tuple(int(dark[i] + (light[i] - dark[i]) * max(0.0, min(1.0, t))) for i in range(3))
            if y < 71 and not mask[x][y - 1] if y > 0 else True:
                c = tuple(min(255, v + 34) for v in c)       # 위쪽 면은 밝게
            px[x, y] = c + (255,)
    # 윤곽선
    out = [[False] * H for _ in range(W)]
    for x in range(W):
        for y in range(H):
            if mask[x][y]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and mask[nx][ny]:
                    out[x][y] = True
    for x in range(W):
        for y in range(H):
            if out[x][y]:
                px[x, y] = edge + (255,)
    # 갈라진 금
    for start_x in (13, 19, 11):
        x, y = start_x, rnd.randint(33, 46)
        for _ in range(rnd.randint(7, 12)):
            if 0 <= x < W and 0 <= y < H and mask[x][y]:
                px[x, y] = (22, 24, 38, 255)
            y += 1
            x += rnd.choice((-1, 0, 0, 1))
    # 이끼: 위쪽 면과 아래쪽에 낀다
    moss = [(52, 98, 66), (70, 124, 78), (86, 146, 90)]
    for x in range(W):
        for y in range(H):
            if not mask[x][y]:
                continue
            top_face = y == 0 or not mask[x][y - 1]
            chance = 0.0
            if top_face:
                chance = 0.55
            if y > 52:
                chance = max(chance, 0.30 + (y - 52) * 0.015)         # 바닥에 가까울수록 많이
            if 16 <= y <= 20 and top_face:
                chance = 0.15                                          # 그릇 테두리는 조금만
            if rnd.random() < chance:
                px[x, y] = rnd.choice(moss) + (255,)
    # 늘어진 덩굴
    for x in (6, 8, 23, 25):
        length = rnd.randint(5, 11)
        for k in range(length):
            y = 31 + k
            if 0 <= y < H and not mask[x][y] and x not in (13, 14):
                px[x, y] = rnd.choice(moss[:2]) + (255,)
    # 그릇 안쪽: 어둡게 파이고 숯불이 깔림
    for x in range(8, 24):
        px[x, 17] = (24, 26, 40, 255)
    for x in range(10, 22):
        if rnd.random() < 0.6:
            px[x, 16] = (90, 150, 230, 255) if rnd.random() < 0.5 else (170, 210, 255, 255)
    img.save(OUT + 'checkpoint.png')


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    platform(); pit(); thorn(); checkpoint()
    print('ok')

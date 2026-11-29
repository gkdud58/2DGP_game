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
    """체크포인트 석등: 24x42 도트. 배경 그림과 같은 도트 크기(게임에서 1도트 = 배경 도트 한 칸)와 비슷한 색(어두운 남색 돌,
    이끼 초록)으로 그린 낡은 돌 화로. 빛은 왼쪽 위에서 오고, 이끼는 배경의 수풀처럼 성긴 점무늬로 낀다.
    (불꽃은 게임에서 따로 그린다)"""
    W, H = 24, 42
    rnd = random.Random(8)
    piece = [[None] * W for _ in range(H)]          # 칸마다 어느 부분인지

    def fill(name, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                piece[y][x] = name

    # 화로 테두리와 사발
    fill('rim', 1, 0, 22, 1)
    for y, (x0, x1) in zip(range(2, 7), ((2, 21), (3, 20), (4, 19), (5, 18), (7, 16))):
        fill('bowl', x0, y, x1, y)
    fill('neck', 8, 7, 15, 7)
    fill('collar', 6, 8, 17, 9)
    # 기둥: 아래로 갈수록 굵다 + 띠
    for y in range(10, 33):
        half = 3 if y < 24 else 4
        fill('pillar', 12 - half, y, 11 + half, y)
    fill('band', 8, 17, 15, 18)
    fill('band', 8, 26, 15, 27)
    # 받침 두 단
    fill('base1', 5, 33, 18, 35)
    fill('base2', 2, 36, 21, 41)
    # 깨진 곳 (모서리 한두 칸)
    for x, y in ((1, 0), (22, 1), (6, 8), (17, 9), (2, 36), (21, 41), (5, 33), (3, 41), (19, 36), (9, 10)):
        piece[y][x] = None
    # 색
    stone = [(18, 23, 38), (30, 38, 60), (48, 60, 88), (76, 92, 124), (112, 130, 164)]   # 가장 어둠 ~ 하이라이트
    outline = (8, 11, 22)
    moss = [(26, 58, 44), (42, 92, 58), (76, 142, 84)]
    ember = [(70, 120, 210), (130, 180, 255), (210, 235, 255)]
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()

    def solid(x, y):
        return 0 <= x < W and 0 <= y < H and piece[y][x] is not None

    for y in range(H):
        for x in range(W):
            # 윤곽: 비어 있는 칸 중 몸 옆에 붙은 칸
            if not solid(x, y):
                if solid(x - 1, y) or solid(x + 1, y) or solid(x, y - 1) or solid(x, y + 1):
                    px[x, y] = outline + (255,)
                continue
            name = piece[y][x]
            # 부분마다 폭의 어디쯤인지 (0 왼쪽 ~ 1 오른쪽)
            xs = [xx for xx in range(W) if piece[y][xx] == name]
            f = (x - xs[0]) / max(1, xs[-1] - xs[0])
            level = 3 if f < 0.25 else (2 if f < 0.6 else 1)           # 왼쪽이 밝고 오른쪽이 어둡다
            if not solid(x, y - 1):
                level = min(4, level + 1)                    # 위쪽 면은 밝다
            if not solid(x, y + 1):
                level = max(1, level - 1)                    # 아래쪽 가장자리는 어둡다
            if rnd.random() < 0.12:
                level = max(0, min(4, level + rnd.choice((-1, 1))))      # 돌 질감 점
            px[x, y] = stone[level] + (255,)
    # 갈라진 금
    for sx in (11, 13):
        x, y = sx, rnd.randint(11, 16)
        for _ in range(rnd.randint(5, 8)):
            if solid(x, y):
                px[x, y] = outline + (255,)
            y += 1
            x += rnd.choice((-1, 0, 0, 1))
    # 돌 이음매 (받침의 세로 줄)
    for x, y0, y1 in ((9, 36, 41), (15, 36, 41), (12, 33, 35)):
        for y in range(y0, y1 + 1):
            if solid(x, y):
                px[x, y] = stone[0] + (255,)
    # 이끼: 위쪽 면 / 아래쪽에 성긴 점무늬로
    for y in range(H):
        for x in range(W):
            if not solid(x, y):
                continue
            top = not solid(x, y - 1)
            chance = 0.0
            if top:
                chance = 0.55
            if y >= 30:
                chance = max(chance, 0.25 + (y - 30) * 0.045)
            if y <= 1:
                chance = 0.12
            if rnd.random() < chance and (x + y) % 2 == 0 or (rnd.random() < chance * 0.35):
                px[x, y] = rnd.choice(moss[:2] if y < 30 else moss) + (255,)
    # 화로 위의 불씨 (불꽃의 뿌리)
    for x in range(5, 19):
        if rnd.random() < 0.8:
            px[x, 0] = rnd.choice(ember) + (255,)
    img.save(OUT + 'checkpoint.png')


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    platform(); pit(); thorn(); checkpoint()
    print('ok')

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


def smooth_noise(w, h, cell, seed):
    """부드럽게 번지는 얼룩 무늬 (0~1). 작은 무작위 칸을 늘려서 만든다."""
    rnd = random.Random(seed)
    small = Image.new('L', (w // cell + 2, h // cell + 2))
    small.putdata([rnd.randrange(256) for _ in range(small.width * small.height)])
    return small.resize((small.width * cell, small.height * cell), Image.BICUBIC).crop((0, 0, w, h))


def checkpoint():
    """체크포인트 가로등: 128x288. 어두운 회색의 낡은 돌 받침과 가는 기둥 위에 유리 등롱(불이 들어가는 칸)과 뾰족한 지붕.
    2배로 크게 그린 뒤 줄여서 가장자리를 매끈하게 한다. 게임에서는 선형 보간으로 그린다. (불꽃은 게임에서 따로 그린다)"""
    from PIL import ImageFilter, ImageChops
    OUTW, OUTH = 128, 288
    SS = 2
    W, H = OUTW * SS, OUTH * SS
    u = W / 32.0
    rnd = random.Random(21)

    def X(v): return v * u
    def Y(v): return v * (H / 72.0)

    mask = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(mask)
    # 받침: 2단
    for box in ((4, 65, 28, 72), (8, 60.5, 24, 65.5)):
        d.rounded_rectangle((X(box[0]), Y(box[1]), X(box[2]), Y(box[3])), radius=X(0.7), fill=255)
    # 가는 기둥 (아래가 조금 굵다) + 고리 장식
    d.polygon([(X(13.4), Y(30)), (X(18.6), Y(30)), (X(19.6), Y(61)), (X(12.4), Y(61))], fill=255)
    for y0 in (36.0, 54.0):
        d.rounded_rectangle((X(11.4), Y(y0), X(20.6), Y(y0 + 1.8)), radius=X(0.5), fill=255)
    # 등롱 아랫판과 윗판
    d.rounded_rectangle((X(7.5), Y(27.6), X(24.5), Y(30.6)), radius=X(0.8), fill=255)
    d.rounded_rectangle((X(7.5), Y(13.4), X(24.5), Y(15.4)), radius=X(0.8), fill=255)
    # 등롱 기둥 네 개 (양 끝 두 개와 가운데 가는 두 개)
    for x0, x1 in ((7.9, 9.9), (22.1, 24.1)):
        d.rectangle((X(x0), Y(14), X(x1), Y(28)), fill=255)
    # 뾰족한 지붕과 꼭대기 장식
    d.polygon([(X(5.5), Y(13.6)), (X(26.5), Y(13.6)), (X(19.5), Y(6.8)), (X(12.5), Y(6.8))], fill=255)
    d.polygon([(X(12.5), Y(6.8)), (X(19.5), Y(6.8)), (X(16), Y(3.4))], fill=255)
    d.ellipse((X(14.9), Y(1.6), X(17.1), Y(3.8)), fill=255)
    # 닳고 깨진 곳
    for _ in range(8):
        cx = rnd.choice((rnd.uniform(4, 8), rnd.uniform(24, 28), rnd.uniform(9, 23)))
        cy = rnd.choice((rnd.uniform(65, 72), rnd.uniform(60.5, 61.5), rnd.uniform(27.5, 28.2)))
        r = rnd.uniform(0.35, 0.8)
        d.ellipse((X(cx - r), Y(cy - r), X(cx + r), Y(cy + r)), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.GaussianBlur(0.8))

    # 어두운 회색 돌 (푸른 기가 거의 없는 회색)
    n1 = smooth_noise(W, H, 14, 3)
    n2 = smooth_noise(W, H, 5, 4)
    n3 = smooth_noise(W, H, 22, 9)
    stone = Image.new('RGB', (W, H))
    sp = stone.load()
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    mk = mask.load()
    dark, light = (22, 23, 27), (82, 85, 94)
    for y in range(H):
        for x in range(W):
            if mk[x, y] < 8:
                continue
            side = (x / W - 0.5) * 2
            t = 0.52 - side * 0.34 + (p1[x, y] / 255 - 0.5) * 0.26 + (p2[x, y] / 255 - 0.5) * 0.12
            t -= max(0.0, (y / H - 0.84)) * 0.7
            t = max(0.0, min(1.0, t))
            sp[x, y] = tuple(int(dark[i] + (light[i] - dark[i]) * t) for i in range(3))
    # 이끼: 받침 가까이에만 조금 (어두운 이끼색)
    moss_alpha = Image.new('L', (W, H), 0)
    ma = moss_alpha.load()
    for y in range(H):
        for x in range(W):
            if mk[x, y] < 8:
                continue
            low = max(0.0, (y / H - 0.80)) / 0.20
            patch = max(0.0, (p3[x, y] / 255 - 0.62)) * 1.6
            a = max(low * 0.55 * (0.5 + p2[x, y] / 255 * 0.7), patch * 0.35 * (1 if y / H > 0.45 else 0.3))
            ma[x, y] = int(255 * min(1.0, a))
    moss_alpha = moss_alpha.filter(ImageFilter.GaussianBlur(1.4))
    moss_col = Image.new('RGB', (W, H), (46, 74, 52))
    stone.paste(moss_col, (0, 0), moss_alpha)
    # 이음매, 금, 녹 얼룩
    det = ImageDraw.Draw(stone)
    for y0, xs in ((68.5, (9, 16, 22)), (63.0, (13, 19))):
        for xv in xs:
            det.line((X(xv), Y(y0 - 2.2), X(xv), Y(y0 + 2.2)), fill=(14, 15, 18), width=SS)
    det.line((X(4.6), Y(68.7), X(27.4), Y(68.7)), fill=(14, 15, 18), width=SS)
    for sx in (15.2, 17.2):                                  # 기둥의 금
        x, y = X(sx), Y(rnd.uniform(38, 44))
        for _ in range(rnd.randint(7, 10)):
            nx, ny = x + rnd.uniform(-1.0, 1.0) * u * 0.5, y + Y(rnd.uniform(0.9, 1.5))
            det.line((x, y, nx, ny), fill=(10, 11, 14), width=2 * SS)
            x, y = nx, ny
    # 왼쪽 모서리는 밝게, 오른쪽은 어둡게
    shifted_r = ImageChops.offset(mask, 4 * SS, 0)
    shifted_l = ImageChops.offset(mask, -4 * SS, 0)
    left_rim = ImageChops.subtract(mask, shifted_r).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(255, v * 2))
    right_rim = ImageChops.subtract(mask, shifted_l).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(255, v * 2))
    stone.paste(Image.new('RGB', (W, H), (150, 154, 166)), (0, 0), left_rim.point(lambda v: v // 3))
    stone.paste(Image.new('RGB', (W, H), (8, 8, 10)), (0, 0), right_rim.point(lambda v: v // 2))
    stone = stone.filter(ImageFilter.GaussianBlur(0.5))

    # 윤곽
    edge = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(Image.new('RGBA', (W, H), (10, 10, 13, 255)), (0, 0), edge)
    # 유리: 등롱 안쪽 칸. 어두운 회청색 반투명이라 불빛이 비쳐 보인다
    glass = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    gx0, gx1, gy0, gy1 = X(9.9), X(22.1), Y(15.4), Y(27.6)
    gp = glass.load()
    for y in range(int(gy0), int(gy1)):
        k = (y - gy0) / (gy1 - gy0)
        for x in range(int(gx0), int(gx1)):
            gp[x, y] = (int(36 + 10 * k), int(42 + 10 * k), int(54 + 12 * k), 150)
    gd.line((gx0 + 6, gy0 + 6, gx0 + 6, gy1 - 10), fill=(150, 165, 190, 90), width=2 * SS)     # 유리에 비치는 빛줄기
    gd.line((X(16), gy0, X(16), gy1), fill=(14, 15, 18, 170), width=2 * SS)                       # 가운데 창살
    out.alpha_composite(glass)
    out.paste(stone.convert('RGBA'), (0, 0), mask)
    out.resize((OUTW, OUTH), Image.LANCZOS).save(OUT + 'checkpoint.png')


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    platform(); pit(); thorn(); checkpoint()
    print('ok')

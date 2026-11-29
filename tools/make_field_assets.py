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
    """체크포인트 석등: 128x288 (네모 도트가 아니라 부드러운 그림). 이끼 낀 낡은 돌기둥 위의 큰 화로 그릇.
    2배로 크게 그린 뒤 줄여서 가장자리를 매끈하게 한다. 게임에서는 선형 보간으로 그린다. (불꽃은 게임에서 따로 그린다)"""
    from PIL import ImageFilter
    OUTW, OUTH = 128, 288
    SS = 2                                       # 그릴 때 배율
    W, H = OUTW * SS, OUTH * SS
    u = W / 32.0                                 # 가로 1칸 (32칸 폭 기준 좌표)
    rnd = random.Random(21)

    def X(v): return v * u
    def Y(v): return v * (H / 72.0)

    mask = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(mask)
    # 받침 3단 (모서리 둥글게)
    for box in ((1, 66, 31, 72), (4, 61, 28, 66.2), (7, 57, 25, 61.2)):
        d.rounded_rectangle((X(box[0]), Y(box[1]), X(box[2]), Y(box[3])), radius=X(0.7), fill=255)
    # 기둥 (아래로 갈수록 굵음)
    d.polygon([(X(10.6), Y(31)), (X(21.4), Y(31)), (X(23.2), Y(58)), (X(8.8), Y(58))], fill=255)
    # 띠 장식
    for y0 in (42.6, 49.6):
        d.rounded_rectangle((X(8.6), Y(y0), X(23.4), Y(y0 + 2.0)), radius=X(0.5), fill=255)
    # 기둥 머리 판
    d.rounded_rectangle((X(5), Y(27.5), X(27), Y(31.8)), radius=X(0.8), fill=255)
    # 화로 그릇: 위가 넓은 사발
    d.polygon([(X(2.5), Y(18.5)), (X(29.5), Y(18.5)), (X(23.5), Y(28)), (X(8.5), Y(28))], fill=255)
    d.rounded_rectangle((X(1.5), Y(15.6), X(30.5), Y(19.2)), radius=X(1.0), fill=255)     # 두툼한 테두리
    # 깨지고 닳은 곳: 가장자리를 둥글게 파낸다
    chips = ImageDraw.Draw(mask)
    for _ in range(9):
        cx = rnd.choice((rnd.uniform(0.5, 3), rnd.uniform(29, 31.5), rnd.uniform(5, 27)))
        cy = rnd.choice((rnd.uniform(15.3, 16.6), rnd.uniform(66, 72), rnd.uniform(27.2, 28.2)))
        r = rnd.uniform(0.35, 0.8)
        chips.ellipse((X(cx - r), Y(cy - r), X(cx + r), Y(cy + r)), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.GaussianBlur(0.8))

    # 돌 색: 왼쪽 밝고 오른쪽 어두운 그라데이션 + 얼룩
    n1 = smooth_noise(W, H, 14, 3)
    n2 = smooth_noise(W, H, 5, 4)
    n3 = smooth_noise(W, H, 22, 9)                 # 이끼가 낄 자리
    stone = Image.new('RGB', (W, H))
    sp = stone.load()
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    mk = mask.load()
    dark, light = (36, 41, 62), (112, 123, 158)
    for y in range(H):
        for x in range(W):
            if mk[x, y] < 8:
                continue
            side = (x / W - 0.5) * 2                       # -1 ~ 1
            t = 0.54 - side * 0.34 + (p1[x, y] / 255 - 0.5) * 0.26 + (p2[x, y] / 255 - 0.5) * 0.10
            t -= max(0.0, (y / H - 0.82)) * 0.8             # 바닥 쪽은 그늘이 진다
            t = max(0.0, min(1.0, t))
            sp[x, y] = tuple(int(dark[i] + (light[i] - dark[i]) * t) for i in range(3))
    # 이끼: 위쪽 면과 아래쪽 / 얼룩진 곳에 낀다
    up = mask.filter(ImageFilter.GaussianBlur(5))
    top_face = Image.new('L', (W, H), 0)
    tf, mm = top_face.load(), mask.load()
    for x in range(W):
        for y in range(1, H):
            if mm[x, y] > 128 and mm[x, y - 1] <= 128:
                for k in range(0, 7):
                    if y + k < H:
                        tf[x, y + k] = max(tf[x, y + k], 255 - k * 36)
    top_face = top_face.filter(ImageFilter.GaussianBlur(2.2))
    moss_col = Image.new('RGB', (W, H), (58, 108, 70))
    mc = moss_col.load()
    for y in range(H):
        for x in range(W):
            v = p2[x, y] / 255
            mc[x, y] = (int(48 + 40 * v), int(96 + 56 * v), int(60 + 36 * v))
    moss_alpha = Image.new('L', (W, H), 0)
    ma, tfa = moss_alpha.load(), top_face.load()
    for y in range(H):
        for x in range(W):
            if mk[x, y] < 8:
                continue
            low = max(0.0, (y / H - 0.74)) / 0.26             # 아래로 갈수록 이끼가 많다
            patch = max(0.0, (p3[x, y] / 255 - 0.58)) * 2.2
            a = max(tfa[x, y] / 255 * 0.7, low * 0.85 * (0.55 + p2[x, y] / 255 * 0.6), patch * 0.55)
            ma[x, y] = int(255 * min(1.0, a))
    moss_alpha = moss_alpha.filter(ImageFilter.GaussianBlur(1.4))
    stone.paste(moss_col, (0, 0), moss_alpha)
    # 갈라진 금과 덩굴
    detail = ImageDraw.Draw(stone)
    for sx in (12.8, 19.0, 11.0):
        x, y = X(sx), Y(rnd.uniform(33, 44))
        for _ in range(rnd.randint(7, 11)):
            nx, ny = x + rnd.uniform(-1.3, 1.3) * u * 0.6, y + Y(rnd.uniform(0.9, 1.6))
            detail.line((x, y, nx, ny), fill=(20, 23, 38), width=2 * SS // 1)
            x, y = nx, ny
    for sx in (6.2, 8.0, 23.4, 25.2):
        x, y = X(sx), Y(30.5)
        for _ in range(rnd.randint(5, 9)):
            nx, ny = x + rnd.uniform(-0.5, 0.5) * u * 0.5, y + Y(rnd.uniform(0.9, 1.4))
            detail.line((x, y, nx, ny), fill=(64, 124, 76), width=3 * SS // 1)
            x, y = nx, ny
    # 그릇 안쪽 (불이 타는 곳)
    inner = ImageDraw.Draw(stone)
    inner.ellipse((X(4.5), Y(15.7), X(27.5), Y(18.3)), fill=(20, 24, 40))
    inner.ellipse((X(8), Y(16.2), X(24), Y(17.9)), fill=(96, 150, 230))
    # 돌 쌓은 이음매 (가로줄)와 세로 이음매
    joints = ImageDraw.Draw(stone)
    for y0 in (35.5, 39.5, 54.0):
        joints.line((X(9.5), Y(y0), X(22.6), Y(y0)), fill=(30, 34, 52), width=SS)
    for y0, xs in ((63.0, (9, 18, 24)), (59.0, (14, 20)), (33.5, (14,)), (37.5, (17,))):
        for xv in xs:
            joints.line((X(xv), Y(y0 - 1.6), X(xv), Y(y0 + 1.6)), fill=(30, 34, 52), width=SS)
    joints.line((X(4.2), Y(65.0), X(27.8), Y(65.0)), fill=(30, 34, 52), width=SS)
    joints.line((X(7.2), Y(61.0), X(24.8), Y(61.0)), fill=(30, 34, 52), width=SS)
    # 왼쪽 모서리는 밝게, 오른쪽 모서리는 어둡게 (입체감)
    from PIL import ImageChops
    shifted_r = ImageChops.offset(mask, 4 * SS, 0)
    shifted_l = ImageChops.offset(mask, -4 * SS, 0)
    left_rim = ImageChops.subtract(mask, shifted_r).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(255, v * 2))
    right_rim = ImageChops.subtract(mask, shifted_l).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(255, v * 2))
    stone.paste(Image.new('RGB', (W, H), (150, 162, 198)), (0, 0), left_rim.point(lambda v: v // 3))
    stone.paste(Image.new('RGB', (W, H), (14, 16, 30)), (0, 0), right_rim.point(lambda v: v // 2))
    stone = stone.filter(ImageFilter.GaussianBlur(0.5))

    # 윤곽 (어두운 테두리, 부드럽게)
    edge = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    outline = Image.new('RGBA', (W, H), (14, 16, 28, 255))
    out.paste(outline, (0, 0), edge)
    out.paste(stone.convert('RGBA'), (0, 0), mask)
    out.resize((OUTW, OUTH), Image.LANCZOS).save(OUT + 'checkpoint.png')


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    platform(); pit(); thorn(); checkpoint()
    print('ok')

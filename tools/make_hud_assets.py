"""왼쪽 위 HUD(혼 게이지 구슬과 체력 하트)를 도트가 아닌 부드러운 그림으로 만든다.

3배로 크게 그린 뒤 줄여서 가장자리를 매끈하게 한다. 결과는 Resources/ui/hud/ 에 저장된다.
- orb_back.png   : 구슬 안쪽의 어두운 유리 바닥
- orb_fill.png   : 푸른 혼(액체). 게임에서 아래에서부터 잘라 높이를 맞춘다
- orb_front.png  : 은빛 테두리 장식과 아래의 보석
- orb_shine.png  : 유리에 비치는 반사광
- liquid_line.png: 액체 윗면의 밝은 선 (게임에서 액체 높이의 가로 폭에 맞춰 늘여 그린다)
- heart_full.png / heart_empty.png : 윤기 나는 붉은 하트 / 빈 하트
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

OUT = 'Resources/ui/hud/'
SS = 3                      # 확대해서 그리는 배율
N = 256                     # 구슬 그림 크기
C = N / 2                   # 중심
R_GLASS = 92.0              # 유리 안쪽 반지름
R_RING_OUT = 108.0


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def circle_mask(size, r, cx=None, cy=None):
    m = Image.new('L', (size, size), 0)
    d = ImageDraw.Draw(m)
    cx = size / 2 if cx is None else cx
    cy = size / 2 if cy is None else cy
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    return m


def finish(img, name, size):
    img.resize(size, Image.LANCZOS).save(OUT + name)


def orb_back():
    S = N * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    px = img.load()
    cx = cy = S / 2
    r = R_GLASS * SS
    for y in range(S):
        for x in range(S):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                t = d / r
                px[x, y] = lerp((20, 32, 64, 235), (5, 9, 22, 245), t ** 1.2)
    finish(img, 'orb_back.png', (N, N))


def orb_fill():
    S = N * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    px = img.load()
    cx = cy = S / 2
    r = R_GLASS * SS
    top = (176, 226, 255, 255)
    mid = (70, 150, 240, 255)
    bottom = (22, 70, 190, 255)
    for y in range(S):
        t = (y - (cy - r)) / (2 * r)
        base = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, bottom, (t - 0.5) * 2)
        for x in range(S):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                edge = max(0.0, (d - r * 0.78) / (r * 0.22))        # 가장자리는 조금 어둡게 (깊이감)
                col = lerp(base, (12, 40, 120, 255), edge * 0.45)
                px[x, y] = col
    finish(img, 'orb_fill.png', (N, N))


def orb_front():
    S = N * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    px = img.load()
    cx = cy = S / 2
    r_in, r_out = (R_GLASS - 1) * SS, R_RING_OUT * SS
    light, dark = (214, 226, 246), (46, 58, 92)
    for y in range(S):
        for x in range(S):
            d = math.hypot(x - cx, y - cy)
            if r_in <= d <= r_out:
                ang = math.atan2(y - cy, x - cx)
                shade = 0.5 + 0.5 * math.cos(ang - math.radians(-135))      # 왼쪽 위가 밝다
                band = (d - r_in) / (r_out - r_in)
                tone = lerp(dark, light, shade)
                tone = lerp(tone, (20, 26, 44), abs(band - 0.5) * 0.9)      # 가운데는 밝고 가장자리는 어둡게 (둥근 단면)
                px[x, y] = tone + (255,)
    d = ImageDraw.Draw(img)
    # 바깥 얇은 줄과 안쪽 어두운 줄
    for rr, col, w in ((R_RING_OUT + 1.5, (18, 22, 38, 255), 2), (R_GLASS - 1.5, (12, 18, 34, 255), 2),
                       (R_RING_OUT - 4.5, (236, 242, 255, 160), 1)):
        d.ellipse((cx - rr * SS, cy - rr * SS, cx + rr * SS, cy + rr * SS), outline=col, width=w * SS)
    # 장식: 네 방향의 작은 마름모와 둘레의 작은 점
    for deg in (-90, 0, 90, 180):
        a = math.radians(deg)
        mx, my = cx + math.cos(a) * (R_RING_OUT - 8) * SS, cy + math.sin(a) * (R_RING_OUT - 8) * SS
        rr = 5.0 * SS
        d.polygon([(mx, my - rr), (mx + rr * 0.8, my), (mx, my + rr), (mx - rr * 0.8, my)],
                  fill=(120, 190, 255, 255), outline=(20, 30, 60, 255))
    for k in range(24):
        a = math.radians(k * 15 + 7.5)
        mx, my = cx + math.cos(a) * (R_RING_OUT - 8) * SS, cy + math.sin(a) * (R_RING_OUT - 8) * SS
        d.ellipse((mx - 1.6 * SS, my - 1.6 * SS, mx + 1.6 * SS, my + 1.6 * SS), fill=(26, 34, 58, 255))
    # 아래의 보석: 푸른 눈물 모양과 받침
    gx, gy = cx, cy + (R_RING_OUT + 4) * SS
    d.polygon([(gx - 14 * SS, gy - 8 * SS), (gx + 14 * SS, gy - 8 * SS), (gx + 8 * SS, gy + 6 * SS), (gx - 8 * SS, gy + 6 * SS)],
              fill=(60, 74, 112, 255), outline=(16, 20, 36, 255))
    d.ellipse((gx - 9 * SS, gy - 13 * SS, gx + 9 * SS, gy + 5 * SS), fill=(70, 170, 255, 255), outline=(16, 30, 70, 255))
    d.ellipse((gx - 5 * SS, gy - 10 * SS, gx + 1 * SS, gy - 4 * SS), fill=(226, 246, 255, 255))
    finish(img, 'orb_front.png', (N, N))


def orb_shine():
    S = N * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    r = (R_GLASS - 9) * SS
    # 왼쪽 위의 호 모양 반사광
    d.arc((cx - r, cy - r, cx + r, cy + r), 195, 255, fill=(255, 255, 255, 190), width=7 * SS)
    d.arc((cx - r + 12 * SS, cy - r + 12 * SS, cx + r - 12 * SS, cy + r - 12 * SS), 205, 240, fill=(255, 255, 255, 110), width=4 * SS)
    # 오른쪽 아래의 작은 반사
    d.arc((cx - r, cy - r, cx + r, cy + r), 20, 42, fill=(255, 255, 255, 90), width=4 * SS)
    img = img.filter(ImageFilter.GaussianBlur(1.2 * SS))
    finish(img, 'orb_shine.png', (N, N))


def liquid_line():
    """액체 윗면의 부드러운 밝은 선: 가운데가 밝고 양끝이 흐린 가로 띠 (128x16)."""
    W, H = 128 * SS, 16 * SS
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        for x in range(W):
            tx = abs(x - W / 2) / (W / 2)
            ty = abs(y - H / 2) / (H / 2)
            a = max(0.0, 1.0 - ty ** 1.4) * (1.0 - tx ** 3.0)
            px[x, y] = (220, 244, 255, int(210 * a))
    finish(img, 'liquid_line.png', (128, 16))


def heart_path(cx, cy, size, steps=240):
    pts = []
    for i in range(steps):
        t = math.tau * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 34.0, cy - y * size / 34.0))
    return pts


def hearts():
    W, H = 128, 116
    for name, full in (('heart_full.png', True), ('heart_empty.png', False)):
        S = (W * SS, H * SS)
        img = Image.new('RGBA', S, (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pts = heart_path(S[0] / 2, S[1] * 0.46, S[0] * 0.78)
        d.polygon(pts, fill=(60, 8, 24, 255) if full else (16, 20, 34, 255))               # 윤곽(어두운 바깥)
        inner = heart_path(S[0] / 2, S[1] * 0.465, S[0] * 0.70)
        mask = Image.new('L', S, 0)
        ImageDraw.Draw(mask).polygon(inner, fill=255)
        fill = Image.new('RGBA', S, (0, 0, 0, 0))
        fp = fill.load()
        top, bottom = ((255, 120, 140), (196, 22, 58)) if full else ((54, 62, 86), (30, 36, 56))
        y0, y1 = int(S[1] * 0.12), int(S[1] * 0.88)
        for y in range(S[1]):
            t = min(1.0, max(0.0, (y - y0) / (y1 - y0)))
            col = lerp(top, bottom, t ** 0.9) + (255,)
            for x in range(S[0]):
                fp[x, y] = col
        img.paste(fill, (0, 0), mask)
        d = ImageDraw.Draw(img)
        if full:                                                  # 윤기: 왼쪽 위의 하이라이트
            d.ellipse((S[0] * 0.22, S[1] * 0.20, S[0] * 0.40, S[1] * 0.36), fill=(255, 236, 240, 230))
            d.ellipse((S[0] * 0.43, S[1] * 0.17, S[0] * 0.49, S[1] * 0.22), fill=(255, 236, 240, 170))
        else:
            d.line(inner[:60], fill=(90, 100, 128, 255), width=2 * SS)
        finish(img.filter(ImageFilter.GaussianBlur(0.6)), name, (W, H))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    orb_back()
    orb_fill()
    orb_front()
    orb_shine()
    liquid_line()
    hearts()
    print('ok')

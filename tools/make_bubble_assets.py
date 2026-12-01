"""패링 방패용 비눗방울 그림 12장을 만든다 (도트가 아닌 부드러운 그래픽). 결과: Resources/shield_bubble/01.png ~ 12.png (256x256)

앞 4장은 방울이 커지며 나타나고, 가운데는 살짝 일그러지며 일렁이고, 마지막 3장은 터지며 조각과 물방울이 흩어진다.
실행: python tools/make_bubble_assets.py
"""
import colorsys
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = 'Resources/shield_bubble'
FRAMES = 12
SIZE = 256
SS = 3                      # 확대해서 그린 뒤 줄여 가장자리를 부드럽게
BIG = SIZE * SS
C = BIG / 2


def hue(h, a, s=0.45, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return int(r * 255), int(g * 255), int(b * 255), int(a)


def blank():
    return Image.new('RGBA', (BIG, BIG), (0, 0, 0, 0))


def blur(img, r):
    return img.filter(ImageFilter.GaussianBlur(r * SS))


def bubble_layers(radius, squash, wobble_phase, fade):
    """방울 하나를 그린다. radius: 반지름(확대 픽셀), squash: 가로세로 일그러짐(1 이면 원), fade: 전체 투명도 배율."""
    rx, ry = radius * squash, radius / squash
    box = (C - rx, C - ry, C + rx, C + ry)
    out = blank()

    # 속이 비치는 막: 가장자리로 갈수록 살짝 진한 푸른 흰색
    body = blank()
    d = ImageDraw.Draw(body)
    steps = 26
    for k in range(steps):
        t = k / (steps - 1)
        sx, sy = rx * (1 - 0.26 * (1 - t)), ry * (1 - 0.26 * (1 - t))
        d.ellipse((C - sx, C - sy, C + sx, C + sy), fill=(190, 225, 255, int(2 + 3 * t)))
    out = Image.alpha_composite(out, blur(body, 3))

    # 무지갯빛 테두리: 각도마다 색을 바꿔 가며 짧은 호를 겹쳐 그린다
    rim = blank()
    d = ImageDraw.Draw(rim)
    width = max(3, int(radius * 0.075))
    seg = 72
    for k in range(seg):
        a0, a1 = 360.0 * k / seg, 360.0 * (k + 1.4) / seg
        ang = math.radians(a0)
        h = 0.52 + 0.42 * math.sin(ang * 2.0 + wobble_phase) * 0.5 + 0.12 * math.sin(ang * 3.0 - wobble_phase)
        a = 85 + 55 * (0.5 + 0.5 * math.cos(ang - math.radians(225)))        # 빛이 닿는 쪽이 더 진하다
        d.arc(box, a0, a1, fill=hue(h, a, 0.55), width=width)
    rim_soft = blur(rim, 1.2)
    out = Image.alpha_composite(out, rim_soft)
    thin = blank()
    d = ImageDraw.Draw(thin)
    d.ellipse(box, outline=(235, 248, 255, 120), width=max(2, SS))
    out = Image.alpha_composite(out, blur(thin, 0.5))

    # 안쪽 반사: 반대편(오른쪽 아래)의 은은한 푸른 띠
    glow = blank()
    d = ImageDraw.Draw(glow)
    inner = (C - rx * 0.88, C - ry * 0.88, C + rx * 0.88, C + ry * 0.88)
    d.arc(inner, 20, 70, fill=(150, 220, 255, 120), width=max(4, int(radius * 0.05)))
    d.arc(inner, 80, 110, fill=(255, 190, 235, 70), width=max(3, int(radius * 0.035)))
    out = Image.alpha_composite(out, blur(glow, 2.2))

    # 하이라이트: 왼쪽 위의 하얀 초승달과 작은 점
    hl = blank()
    d = ImageDraw.Draw(hl)
    arc_box = (C - rx * 0.80, C - ry * 0.80, C + rx * 0.80, C + ry * 0.80)
    d.arc(arc_box, 195, 262, fill=(255, 255, 255, 235), width=max(5, int(radius * 0.085)))
    d.arc(arc_box, 270, 292, fill=(255, 255, 255, 170), width=max(4, int(radius * 0.05)))
    d.ellipse((C - rx * 0.55 - radius * 0.045, C - ry * 0.55 - radius * 0.045,
               C - rx * 0.55 + radius * 0.045, C - ry * 0.55 + radius * 0.045), fill=(255, 255, 255, 230))
    out = Image.alpha_composite(out, blur(hl, 1.0))

    if fade < 1.0:
        alpha = out.getchannel('A').point(lambda v: int(v * fade))
        out.putalpha(alpha)
    return out


def pop_layers(progress, rng):
    """터지는 모습: 막 조각이 바깥으로 흩어지며 사라지고 작은 물방울이 튄다. progress 0~1."""
    out = blank()
    radius = SIZE * SS * 0.42 * (1.0 + 0.16 * progress)
    d = ImageDraw.Draw(out)
    pieces = 14
    a_base = 1.0 - progress
    for k in range(pieces):
        a0 = 360.0 * k / pieces + rng.uniform(-5, 5)
        a1 = a0 + 360.0 / pieces * rng.uniform(0.35, 0.65) * (1.0 - 0.5 * progress)
        r = radius * (1.0 + 0.10 * progress * rng.uniform(0.5, 1.4))
        box = (C - r, C - r, C + r, C + r)
        h = 0.5 + 0.45 * math.sin(math.radians(a0) * 2.0)
        d.arc(box, a0, a1, fill=hue(h, 200 * a_base, 0.5), width=max(3, int(radius * 0.06 * (1 - 0.5 * progress))))
    out = blur(out, 0.8)
    drops = blank()
    d = ImageDraw.Draw(drops)
    for k in range(18):
        ang = rng.uniform(0, math.tau)
        dist = radius * (0.95 + 0.55 * progress * rng.uniform(0.6, 1.3))
        r = SS * rng.uniform(1.4, 3.6) * (1.0 - 0.45 * progress)
        x, y = C + math.cos(ang) * dist, C + math.sin(ang) * dist
        d.ellipse((x - r, y - r, x + r, y + r), fill=(235, 248, 255, int(220 * a_base)))
    return Image.alpha_composite(out, blur(drops, 0.5))


def make():
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(7)
    for i in range(FRAMES):
        if i < 4:                                       # 커지며 나타난다
            t = (i + 1) / 4.0
            ease = 1 - (1 - t) ** 2
            radius = BIG * 0.40 * (0.62 + 0.38 * ease)
            squash = 1.0 + 0.05 * math.sin(i * 1.7)
            img = bubble_layers(radius, squash, i * 0.5, 0.35 + 0.65 * ease)
        elif i < 9:                                     # 일렁인다
            ph = (i - 4) * 1.3
            radius = BIG * 0.40 * (1.0 + 0.012 * math.sin(ph))
            squash = 1.0 + 0.045 * math.sin(ph * 1.3)
            img = bubble_layers(radius, squash, ph, 1.0)
        else:                                           # 터진다
            p = (i - 8) / 3.0
            base = bubble_layers(BIG * 0.40 * (1.0 + 0.10 * p), 1.0 + 0.04 * p, i, max(0.0, 0.55 - 0.55 * p))
            img = Image.alpha_composite(base, pop_layers(p, rng))
        img = img.resize((SIZE, SIZE), Image.LANCZOS)
        img.save(f'{OUT}/{i + 1:02d}.png')
    print('saved', FRAMES)


if __name__ == '__main__':
    make()

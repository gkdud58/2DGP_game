"""타이틀 화면에 쓰는 그림을 만든다: 버튼(기본 / 마우스를 올린 눌린 모양), 설정 · 정보 창, ."""
import math
import os
import random

from PIL import Image, ImageDraw

OUT = 'Resources/title/'
random.seed(5)


def button(name, hover):
    W, H = 320, 72
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not hover:
        fill, edge, edge2 = (16, 24, 46, 205), (108, 138, 190, 255), (56, 74, 112, 255)
    else:
        fill, edge, edge2 = (30, 48, 92, 214), (170, 215, 255, 255), (96, 150, 220, 255)
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=10, fill=fill, outline=edge, width=2)
    d.rounded_rectangle((7, 7, W - 8, H - 8), radius=7, outline=edge2, width=1)
    if hover:                                   # 눌린 모양: 위쪽 안쪽이 살짝 어둡다 (그림자는 겹쳐 그려서 테두리나 투명한 구멍이 생기지 않게 한다)
        shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        for i in range(7):
            sd.line((10, 9 + i, W - 11, 9 + i), fill=(0, 4, 16, int(70 * (1 - i / 7))))
        img.alpha_composite(shade)
        d = ImageDraw.Draw(img)
    else:
        d.line((12, 5, W - 13, 5), fill=(190, 210, 245, 200), width=1)    # 위쪽 하이라이트 (튀어나온 모양)
        d.line((12, H - 4, W - 13, H - 4), fill=(8, 12, 24, 255), width=1)
    for cx in (14, W - 15):                     # 양 끝 장식
        d.polygon([(cx, H // 2 - 5), (cx + 4, H // 2), (cx, H // 2 + 5), (cx - 4, H // 2)],
                  fill=(150, 190, 255, 255) if hover else (92, 118, 168, 255))
    img.save(OUT + name)


def panel():
    W, H = 720, 480
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=16, fill=(8, 12, 26, 228), outline=(108, 138, 190, 255), width=2)
    d.rounded_rectangle((9, 9, W - 10, H - 10), radius=12, outline=(50, 66, 104, 255), width=1)
    img.save(OUT + 'panel.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    button('button.png', False)
    button('button_hover.png', True)
    panel()
    print('ok')

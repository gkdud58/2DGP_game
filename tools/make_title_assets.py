"""타이틀 화면에 쓰는 그림을 만든다: 버튼(기본 / 마우스를 올린 눌린 모양), 설정 · 정보 창, 바람에 날리는 이파리."""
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
        fill, edge, edge2 = (7, 11, 24, 238), (170, 215, 255, 255), (96, 150, 220, 255)
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=10, fill=fill, outline=edge, width=2)
    d.rounded_rectangle((7, 7, W - 8, H - 8), radius=7, outline=edge2, width=1)
    if hover:                                   # 눌린 모양: 위쪽 안쪽이 어둡고 아래쪽 테두리가 밝다
        for i in range(9):
            a = int(120 * (1 - i / 9))
            d.line((10, 9 + i, W - 11, 9 + i), fill=(0, 0, 8, a))
        d.line((12, H - 5, W - 13, H - 5), fill=(190, 230, 255, 255), width=1)
        for x in range(30, W - 30, 3):          # 은은한 푸른 빛
            d.point((x, H // 2), fill=(120, 180, 255, 40))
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


def leaves():
    """이파리 세 모양을 한 장(48x16)에: 16x16 칸마다 하나."""
    sheet = Image.new('RGBA', (48, 16), (0, 0, 0, 0))
    colors = [((74, 138, 84), (122, 190, 120)), ((52, 106, 74), (98, 160, 108)), ((96, 152, 78), (150, 204, 112))]
    for k, (dark, light) in enumerate(colors):
        big = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        pts = []
        for i in range(21):
            t = i / 20
            w = math.sin(math.pi * t) * (13 - k * 1.5)
            pts.append((32 + (t - 0.5) * 50, 32 - w))
        for i in range(20, -1, -1):
            t = i / 20
            w = math.sin(math.pi * t) * (13 - k * 1.5)
            pts.append((32 + (t - 0.5) * 50, 32 + w))
        d.polygon(pts, fill=dark + (255,))
        d.line((7, 32, 57, 32), fill=light + (255,), width=3)
        sheet.paste(big.resize((16, 16), Image.LANCZOS), (k * 16, 0))
    sheet.save(OUT + 'leaf.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    button('button.png', False)
    button('button_hover.png', True)
    panel()
    leaves()
    print('ok')

"""보스방에 쓰는 그림을 만든다: 붉은 보호막(파란 보호막을 붉게 물들임), 사슬 고리, 문 방벽, 번개 예고 표시."""
import math
import os

from PIL import Image, ImageDraw

OUT = 'Resources/boss/'


def shield():
    """Resources/shield 의 파란 보호막 3장을 붉은색으로 바꿔서 한 장(192x64)에 이어 붙인다."""
    sheet = Image.new('RGBA', (64 * 3, 64), (0, 0, 0, 0))
    for i in range(3):
        im = Image.open(f'Resources/shield/{i + 1:02d}.png').convert('RGBA')
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = (min(255, int(b * 1.0)), int(g * 0.35), int(r * 0.55 + b * 0.1), a)
        sheet.paste(im, (i * 64, 0))
    sheet.save(OUT + 'shield_red.png')


def chain():
    """사슬 고리 두 개가 이어진 16x32 (세로로 이어 붙여 쓴다)."""
    img = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((3, 1, 12, 17), outline=(190, 70, 80, 255), width=2)          # 앞을 보는 고리
    d.line((7, 8, 8, 10), fill=(255, 150, 150, 255))
    d.rectangle((6, 15, 9, 31), outline=(120, 40, 56, 255), fill=(160, 56, 72, 255))   # 옆을 보는 고리 (납작)
    d.line((7, 17, 7, 29), fill=(235, 120, 130, 255))
    img.save(OUT + 'chain.png')


def door():
    """문 방벽: 보랏빛 세로 기둥 32x64. 가산 합성으로 그려서 빛나 보이게 한다."""
    img = Image.new('RGBA', (32, 64), (0, 0, 0, 0))
    px = img.load()
    for x in range(32):
        core = max(0.0, 1.0 - abs(x - 15.5) / 15.5)
        for y in range(64):
            wave = 0.6 + 0.4 * math.sin(y * 0.45 + x * 0.3)
            a = int(255 * (core ** 1.6) * wave)
            px[x, y] = (150 + int(80 * core), 90 + int(60 * core), 255, a)
    img.save(OUT + 'door.png')


def thunder_mark():
    """번개가 떨어질 자리를 알리는 바닥 표시: 납작한 보랏빛 타원 64x16."""
    img = Image.new('RGBA', (64, 16), (0, 0, 0, 0))
    px = img.load()
    for x in range(64):
        for y in range(16):
            d = math.hypot((x - 31.5) / 32, (y - 7.5) / 8)
            if d <= 1.0:
                a = int(255 * (1 - d) ** 0.7)
                ring = 1.0 if 0.8 < d <= 1.0 else 0.55
                px[x, y] = (200, 150, 255, int(a * ring))
    img.save(OUT + 'thunder_mark.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    shield(); chain(); door(); thunder_mark()
    print('ok')

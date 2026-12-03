"""승리 연출(cutscene.py)에 쓰는 도트 그림을 만든다: 사슬 고리 · 족쇄 · 사슬 파편 · 혼불(보라 / 파랑) · 사슬이 끊길 때의 불꽃.
보스(네크로맨서)의 어두운 쇠빛 + 보랏빛 룬 색에 맞춘다. 작게 그려 게임에서 크게 늘려 쓰는 도트 그림이다 (안티앨리어싱 없음).
결과: Resources/cutscene/*.png (white.png 는 화면 번쩍임용 흰 조각)
"""
import math
import random

from PIL import Image, ImageDraw

OUT = 'Resources/cutscene/'
DARK = (24, 18, 38, 255)
STEEL_D = (62, 54, 88, 255)
STEEL = (112, 104, 144, 255)
STEEL_L = (178, 170, 212, 255)
STEEL_HI = (226, 220, 244, 255)
RUNE = (186, 120, 255, 255)
RUNE_L = (236, 200, 255, 255)
CLEAR = (0, 0, 0, 0)


def link_face():
    """정면 고리 (24x14): 가운데가 뚫려 있다."""
    im = Image.new('RGBA', (24, 14), CLEAR)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 23, 13), radius=6, fill=DARK)
    d.rounded_rectangle((1, 1, 22, 12), radius=5, fill=STEEL)
    d.rounded_rectangle((1, 7, 22, 12), radius=5, fill=STEEL_D)            # 아래쪽 그늘
    d.rounded_rectangle((1, 1, 22, 8), radius=5, fill=STEEL)
    d.rectangle((5, 3, 18, 10), fill=DARK)                                   # 구멍 테두리
    d.rectangle((6, 4, 17, 9), fill=CLEAR)                                   # 구멍
    for x in range(4, 20):
        im.putpixel((x, 1), STEEL_L)                                         # 윗면 하이라이트
    for x in range(6, 14):
        im.putpixel((x, 2), STEEL_HI)
    for x, y in ((2, 6), (21, 6)):
        im.putpixel((x, y), RUNE)                                            # 양끝의 보랏빛 룬
    return im


def link_edge():
    """옆면 고리 (14x10): 얇게 보인다."""
    im = Image.new('RGBA', (14, 10), CLEAR)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 13, 9), radius=4, fill=DARK)
    d.rounded_rectangle((1, 1, 12, 8), radius=3, fill=STEEL_L)
    d.rounded_rectangle((1, 5, 12, 8), radius=3, fill=STEEL)
    for x in range(3, 11):
        im.putpixel((x, 2), STEEL_HI)
    im.putpixel((6, 5), RUNE)
    im.putpixel((7, 5), RUNE_L)
    return im


def shackle():
    """족쇄 (32x32): 쇠 고리에 보랏빛 룬 보석이 박혀 있고, 오른쪽 위에 사슬을 거는 고리가 있다."""
    im = Image.new('RGBA', (32, 32), CLEAR)
    d = ImageDraw.Draw(im)
    d.ellipse((2, 4, 27, 29), fill=DARK)
    d.ellipse((4, 6, 25, 27), fill=STEEL)
    d.ellipse((4, 6, 25, 27), outline=STEEL_L, width=1)
    d.ellipse((9, 11, 20, 22), fill=DARK)                                    # 안쪽 구멍
    d.ellipse((10, 12, 19, 21), fill=CLEAR)
    d.arc((4, 6, 25, 27), 200, 290, fill=STEEL_HI, width=2)                  # 빛 받는 쪽
    d.rectangle((21, 2, 30, 9), fill=DARK)                                   # 사슬 거는 고리
    d.rectangle((22, 3, 29, 8), fill=STEEL_L)
    d.rectangle((24, 4, 27, 7), fill=DARK)
    d.rectangle((12, 24, 17, 28), fill=DARK)                                 # 룬 보석
    d.rectangle((13, 25, 16, 27), fill=RUNE)
    im.putpixel((14, 25), RUNE_L)
    return im


def shards():
    """끊긴 사슬 조각 4가지 (12x12 x 4칸)."""
    sheet = Image.new('RGBA', (48, 12), CLEAR)
    d = ImageDraw.Draw(sheet)
    d.arc((1, 1, 10, 10), 20, 250, fill=DARK, width=3)                       # 0: 부서진 고리 호
    d.arc((1, 1, 10, 10), 20, 250, fill=STEEL_L, width=1)
    d.rectangle((14, 4, 21, 7), fill=DARK)                                   # 1: 막대
    d.rectangle((15, 5, 20, 6), fill=STEEL_L)
    d.polygon([(26, 10), (30, 1), (34, 10)], fill=DARK)                      # 2: 뾰족한 조각
    d.polygon([(28, 9), (30, 4), (32, 9)], fill=STEEL)
    d.rectangle((39, 4, 44, 8), fill=DARK)                                   # 3: 작은 부스러기
    d.rectangle((40, 5, 43, 7), fill=STEEL_D)
    sheet.putpixel((41, 5), RUNE)
    return sheet


def wisp_frames(core, mid, outer, frames=6):
    """위로 피어오르는 혼불 (16x24 x frames): 물방울 모양 불꽃이 일렁인다."""
    sheet = Image.new('RGBA', (16 * frames, 24), CLEAR)
    px = sheet.load()
    for f in range(frames):
        phase = f / frames * math.tau
        for y in range(24):
            t = y / 23.0                                                     # 0 위(꼬리) -> 1 아래(몸통)
            half = 6.5 * math.sin(min(1.0, t * 1.15) * math.pi * 0.5) ** 1.2
            half = max(0.0, half - 1.2 * (1 - t))
            if t > 0.8:
                half *= math.sqrt(max(0.0, 1 - ((t - 0.8) / 0.2) ** 2))          # 아래쪽을 둥글게
            center = 8 + math.sin(phase + t * 3.2) * (1.6 * (1 - t) + 0.3)   # 꼬리가 살랑거린다
            for x in range(16):
                dx = abs(x + 0.5 - center)
                if dx <= half:
                    depth = dx / (half + 1e-6)
                    if depth < 0.35 and t > 0.45:
                        col = core
                    elif depth < 0.7:
                        col = mid
                    else:
                        col = outer
                    px[f * 16 + x, y] = col
    return sheet


def snap_burst(frames=6):
    """사슬이 끊길 때의 불꽃 (48x48 x frames): 퍼지는 고리와 뾰족한 살."""
    sheet = Image.new('RGBA', (48 * frames, 48), CLEAR)
    d = ImageDraw.Draw(sheet)
    rnd = random.Random(7)
    for f in range(frames):
        p = f / (frames - 1)
        cx, cy = f * 48 + 24, 24
        radius = 4 + 17 * p
        alpha = int(255 * (1 - p * 0.85))
        ring = (236, 214, 255, alpha)
        d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=ring, width=max(1, int(3 - 2 * p)))
        inner = max(0, radius - 4)
        if inner > 2:
            d.ellipse((cx - inner, cy - inner, cx + inner, cy + inner), outline=(150, 90, 240, int(alpha * 0.7)), width=1)
        for i in range(10):
            a = i * math.tau / 10 + rnd.uniform(-0.12, 0.12)
            r0, r1 = radius * 0.6, radius + 4 + 3 * (1 - p)
            d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                   fill=(255, 245, 255, alpha), width=1)
        if f < 2:
            d.ellipse((cx - 5 + f * 2, cy - 5 + f * 2, cx + 5 - f * 2, cy + 5 - f * 2), fill=(255, 255, 255, 255))
    return sheet


def hub():
    """사슬이 모이는 보랏빛 핵 (48x48): 보스가 사라진 자리에 남는 룬 매듭."""
    im = Image.new('RGBA', (48, 48), CLEAR)
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 43, 43), fill=(90, 50, 170, 70))
    d.ellipse((10, 10, 37, 37), fill=(150, 90, 240, 120))
    d.ellipse((15, 15, 32, 32), fill=DARK)
    d.ellipse((16, 16, 31, 31), fill=(120, 60, 220, 255))
    d.ellipse((19, 19, 28, 28), fill=RUNE)
    d.ellipse((22, 22, 25, 25), fill=(255, 245, 255, 255))
    for a in range(0, 360, 60):                                              # 룬 가시
        r = math.radians(a)
        d.line((24 + math.cos(r) * 11, 24 + math.sin(r) * 11, 24 + math.cos(r) * 19, 24 + math.sin(r) * 19), fill=RUNE_L, width=1)
    return im


link_face().save(OUT + 'link_face.png')
link_edge().save(OUT + 'link_edge.png')
shackle().save(OUT + 'shackle.png')
shards().save(OUT + 'shards.png')
wisp_frames((255, 246, 255, 255), (200, 150, 255, 255), (112, 72, 210, 255)).save(OUT + 'wisp_purple.png')
wisp_frames((255, 255, 255, 255), (170, 214, 255, 255), (86, 130, 235, 255)).save(OUT + 'wisp_blue.png')
snap_burst().save(OUT + 'snap_burst.png')
hub().save(OUT + 'hub.png')
Image.new('RGBA', (4, 4), (255, 255, 255, 255)).save(OUT + 'white.png')       # 화면 번쩍임용
Image.new('RGBA', (4, 4), (255, 40, 50, 255)).save(OUT + 'red.png')           # 맞았을 때 붉은 번쩍임용

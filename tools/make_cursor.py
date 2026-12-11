"""마우스 커서 그림(검 모양)을 만든다. 칼끝이 왼쪽 위를 향하고, 칼끝이 클릭하는 자리(핫스팟)이다.
20x20 도트로 그려 2배로 키운다(40x40). 배경 그림 팔레트와 같은 남색 · 회청색 + 손잡이만 금색. 결과: Resources/ui/cursor_sword.png
"""
from PIL import Image, ImageDraw

INK = (12, 16, 32, 255)
STEEL_D = (74, 86, 112, 255)
STEEL = (128, 146, 176, 255)
STEEL_L = (206, 220, 240, 255)
GOLD = (214, 172, 78, 255)
GOLD_D = (140, 104, 44, 255)
GRIP = (96, 62, 48, 255)

art = Image.new('RGBA', (20, 20), (0, 0, 0, 0))
d = ImageDraw.Draw(art)


def px(points, color):
    for x, y in points:
        art.putpixel((x, y), color)


# 칼날: 왼쪽 위(칼끝)에서 오른쪽 아래로 이어지는 대각선, 두께 3칸
blade = [(i, i) for i in range(0, 12)]
for x, y in blade:                      # 테두리
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (1, -1), (-1, 1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < 20 and 0 <= ny < 20 and art.getpixel((nx, ny))[3] == 0:
            art.putpixel((nx, ny), INK)
for x, y in blade:
    art.putpixel((x, y), STEEL)
for x, y in blade[1:11]:
    if x + 1 < 20:
        art.putpixel((x + 1, y), STEEL_D) if (x + 1, y) not in blade else None     # 아래쪽 면(그늘)
    if y + 1 < 20 and x - 1 >= 0:
        pass
for x, y in blade[2:10]:
    art.putpixel((x, y - 1) if y - 1 >= 0 else (x, y), STEEL_L)                    # 위쪽 면(빛)
art.putpixel((0, 0), STEEL_L)                                                     # 칼끝

# 가드(칼날에 수직인 금색 막대): (13,11) ~ (11,13) 대각선 방향
for i, (x, y) in enumerate(((10, 14), (11, 13), (12, 12), (13, 11), (14, 10))):
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nx, ny = x + dx, y + dy
        if art.getpixel((nx, ny))[3] == 0:
            art.putpixel((nx, ny), INK)
for x, y in ((10, 14), (11, 13), (12, 12), (13, 11), (14, 10)):
    art.putpixel((x, y), GOLD)
art.putpixel((12, 12), GOLD_D)

# 손잡이와 마구리
for x, y in ((13, 13), (14, 14), (15, 15)):
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nx, ny = x + dx, y + dy
        if art.getpixel((nx, ny))[3] == 0:
            art.putpixel((nx, ny), INK)
for x, y in ((13, 13), (14, 14), (15, 15)):
    art.putpixel((x, y), GRIP)
for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
    art.putpixel((16 + dx, 16 + dy), GOLD)
for x, y in ((15, 16), (15, 17), (16, 15), (17, 15), (18, 16), (18, 17), (16, 18), (17, 18)):
    if art.getpixel((x, y))[3] == 0:
        art.putpixel((x, y), INK)

art.resize((40, 40), Image.NEAREST).save('Resources/ui/cursor_sword.png')

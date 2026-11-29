from PIL import Image, ImageDraw, ImageFilter

# 혼 게이지 그릇: 바닥 그림(어두운 유리) / 채움 그림(푸른 혼) / 앞 그림(테두리와 반짝임). 모두 128x128
S = 128
C = S / 2
R = 54


def circle_mask(r):
    m = Image.new('L', (S * 4, S * 4), 0)
    d = ImageDraw.Draw(m)
    c = S * 2
    d.ellipse((c - r * 4, c - r * 4, c + r * 4, c + r * 4), fill=255)
    return m.resize((S, S), Image.LANCZOS)


inner = circle_mask(R - 4)
outer = circle_mask(R)

# 바닥: 어두운 푸른 유리
back = Image.new('RGBA', (S, S), (0, 0, 0, 0))
back.paste(Image.new('RGBA', (S, S), (14, 20, 40, 215)), (0, 0), inner)
back.save('Resources/ui/vessel_back.png')

# 채움: 아래는 진한 파랑, 위는 흰색에 가까운 파랑 (세로 그라데이션)
fill = Image.new('RGBA', (S, S), (0, 0, 0, 0))
px = fill.load()
for y in range(S):
    t = y / (S - 1)                       # 0 위 -> 1 아래
    col = (int(215 - 95 * t), int(235 - 65 * t), 255, 255)
    for x in range(S):
        px[x, y] = col
clipped = Image.new('RGBA', (S, S), (0, 0, 0, 0))
clipped.paste(fill, (0, 0), inner)
clipped.save('Resources/ui/vessel_fill.png')

# 앞: 하얀 테두리 + 왼쪽 위 반짝임
front = Image.new('RGBA', (S, S), (0, 0, 0, 0))
rim = Image.new('RGBA', (S, S), (225, 238, 255, 255))
ring = Image.new('L', (S, S), 0)
ring.paste(outer, (0, 0))
ring.paste(0, (0, 0), inner)
front.paste(rim, (0, 0), ring)
d = ImageDraw.Draw(front)
d.arc((C - R + 10, C - R + 10, C + R - 10, C + R - 10), 200, 260, fill=(255, 255, 255, 230), width=5)
front.save('Resources/ui/vessel_front.png')
print('ok')

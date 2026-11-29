from PIL import Image

# 화살: 오른쪽을 향한 32x8 (깃 - 대 - 촉)
img = Image.new('RGBA', (32, 8), (0, 0, 0, 0))
px = img.load()
for x in range(3, 27):
    px[x, 3] = (170, 130, 80, 255)
    px[x, 4] = (120, 88, 52, 255)
for i in range(4):                                  # 깃
    px[2 + i, 1 + (i % 2)] = (225, 225, 235, 255)
    px[2 + i, 6 - (i % 2)] = (225, 225, 235, 255)
    px[1 + i, 2] = (225, 225, 235, 255)
    px[1 + i, 5] = (225, 225, 235, 255)
for k, x in enumerate(range(26, 32)):                # 촉
    half = max(0, 2 - k // 2)
    for y in range(3 - half, 5 + half):
        px[x, y] = (210, 220, 235, 255) if k < 5 else (255, 255, 255, 255)
img.save('Resources/effect/arrow.png')

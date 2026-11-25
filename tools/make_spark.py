from PIL import Image

# 불꽃 튀는 스파크 한 줄기: 가운데가 밝고 양끝이 가늘어지는 가로 줄 (32x8)
W, H = 32, 8
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
px = img.load()
for x in range(W):
    t = x / (W - 1)                     # 0 꼬리 -> 1 머리
    half = 0.5 + 3.0 * t                # 머리쪽이 굵다
    for y in range(H):
        d = abs(y - (H - 1) / 2) / half
        if d <= 1.0:
            a = int(255 * (1 - d) ** 0.8 * (0.25 + 0.75 * t))
            core = d < 0.45 and t > 0.5
            px[x, y] = (255, 255, 255, a) if core else (150, 210, 255, a)
img.save('Resources/effect/spark.png')

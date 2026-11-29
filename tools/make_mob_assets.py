"""병사 그림에서 발 밑 그림자를 지운 복사본을 Resources/Soldier_clean/ 에 만든다.

그림자는 발 밑의 칙칙한 갈색 타원(색 83,69,69 한 가지)이라서 그 색만 투명하게 바꾼다.
원본 Resources/Soldier_normal 은 그대로 둔다.
"""
import glob
import os

from PIL import Image

SHADOW = (83, 69, 69)
SRC = 'Resources/Soldier_normal/'
OUT = 'Resources/Soldier_clean/'

os.makedirs(OUT, exist_ok=True)
for path in sorted(glob.glob(SRC + '*.png')):
    im = Image.open(path).convert('RGBA')
    px = im.load()
    removed = 0
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) == SHADOW:
                px[x, y] = (0, 0, 0, 0)
                removed += 1
    im.save(OUT + os.path.basename(path))
    print(os.path.basename(path), 'removed', removed)

"""마우스 커서 그림(물방울 모양)을 만든다. 주인공 머리 옆의 푸른 물방울(Resources/player/flame_drop.png)과 같은 색:
연한 파랑 테두리 + 진한 파랑 속 + 흰 하이라이트. 뾰족한 끝이 왼쪽 위를 향하고, 그 끝이 클릭 · 조준하는 자리(핫스팟)이다.
24x24 도트로 그려 2배로 키운다(48x48). 결과: Resources/ui/cursor_drop.png
"""
import math

from PIL import Image

N = 24
TIP = (3, 3)                              # 물방울 끝이 되는 도트 자리 (바깥 테두리가 들어갈 자리를 남겨 둔다)
INK = (12, 16, 32, 255)                   # 가장 바깥 어두운 테두리 (밝은 배경에서도 보이게)
EDGE = (138, 161, 246, 255)               # 연한 파랑 테두리 (flame_drop 과 같은 색)
FILL = (43, 78, 149, 255)                 # 진한 파랑 속
FILL_L = (66, 108, 190, 255)              # 속의 밝은 부분 (아래쪽)
WHITE = (255, 255, 255, 255)

r2 = math.sqrt(2.0)
LENGTH, RADIUS, CENTER = 19.0, 6.2, 13.0   # 물방울 길이 · 아랫부분 반지름 · 아랫부분 둥근 원의 중심(끝에서의 거리)


def inside(x, y):
    s = ((x - TIP[0]) + (y - TIP[1])) / r2            # 끝에서 축(오른쪽 아래)을 따라 간 거리
    t = ((x - TIP[0]) - (y - TIP[1])) / r2            # 축에서 옆으로 떨어진 거리
    if s < 0 or s > CENTER + RADIUS:
        return False, s, t
    tangent = CENTER - RADIUS * 0.22                   # 원뿔이 아랫부분 원에 매끈하게 이어지는 자리
    if s <= tangent:                                   # 끝에서 둥글어지기 전까지: 곡선으로 넓어지는 원뿔
        half = math.sqrt(max(0.0, RADIUS ** 2 - (tangent - CENTER) ** 2)) * (s / tangent) ** 0.88
    else:                                              # 아랫부분: 둥근 원
        half = math.sqrt(max(0.0, RADIUS ** 2 - (s - CENTER) ** 2))
    return abs(t) <= half + 0.05, s, t


art = Image.new('RGBA', (N, N), (0, 0, 0, 0))
mask = {}
for y in range(N):
    for x in range(N):
        ok, s, t = inside(x, y)
        mask[(x, y)] = (ok, s, t)
for (x, y), (ok, s, t) in mask.items():
    if not ok:
        continue
    edge = any(not mask.get((x + dx, y + dy), (False,))[0] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    if edge:
        art.putpixel((x, y), EDGE)
    else:
        art.putpixel((x, y), FILL_L if s > CENTER + 1.2 else FILL)
for (x, y), (ok, s, t) in mask.items():                # 바깥 어두운 테두리
    if ok:
        continue
    if any(mask.get((x + dx, y + dy), (False,))[0] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
        art.putpixel((x, y), INK)
for (x, y), (ok, s, t) in mask.items():                # 하이라이트: 둥근 부분 위쪽(왼쪽) 면의 흰 점들
    if ok and 9.6 <= s <= 11.6 and -3.6 <= t <= -1.8 and art.getpixel((x, y)) == FILL:
        art.putpixel((x, y), WHITE)
    if ok and 13.4 <= s <= 14.4 and -4.2 <= t <= -3.2 and art.getpixel((x, y)) == FILL:
        art.putpixel((x, y), (190, 208, 252, 255))

art.resize((N * 2, N * 2), Image.NEAREST).save('Resources/ui/cursor_drop.png')
print('tip hotspot', (TIP[0] * 2, TIP[1] * 2))

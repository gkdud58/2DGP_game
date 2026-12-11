"""마우스 커서 그림(검 모양)을 만든다. 일반 화살표 커서처럼 끝이 왼쪽 위를 향하고, 칼끝이 클릭하는 자리(핫스팟)이다.
24x24 도트로 그려 2배로 키운다(48x48). 두툼한 칼날(가운데 홈), 금색 가드 · 마구리, 갈색 손잡이. 배경 그림 팔레트와 맞춘 남색 테두리.
결과: Resources/ui/cursor_sword.png
"""
import math

from PIL import Image

N = 24
TIP = (3, 3)                              # 칼끝이 되는 도트 자리 (테두리가 들어갈 자리를 남겨 둔다)
INK = (12, 16, 32, 255)
STEEL_L = (214, 228, 246, 255)            # 칼날 빛 받는 면
STEEL = (150, 170, 202, 255)              # 칼날 몸통
STEEL_D = (86, 102, 134, 255)             # 칼날 그늘 면
GOLD = (222, 180, 84, 255)
GOLD_D = (150, 110, 46, 255)
GRIP = (112, 70, 52, 255)
GRIP_D = (74, 46, 38, 255)

r2 = math.sqrt(2.0)


def part(x, y):
    """도트 (x, y) 가 검의 어느 부분인지 (None 이면 비어 있음). 칼끝에서 오른쪽 아래로 뻗은 대각선이 칼의 축이다."""
    u = ((x - TIP[0]) + (y - TIP[1])) / r2        # 칼끝에서 축을 따라 간 거리
    v = ((x - TIP[0]) - (y - TIP[1])) / r2        # 축에서 옆으로 떨어진 거리 (오른쪽 위 +)
    if u < 0:
        return None
    if u <= 11.5:                                  # 칼날: 끝이 뾰족하고 금방 넓어진다
        half = min(2.9, 0.55 + 0.42 * u)
        if abs(v) <= half:
            if abs(v) <= 0.55:
                return 'blade_edge'                # 가운데 홈
            return 'blade_l' if v > 0 else 'blade_d'
        return None
    if u <= 13.4 and abs(v) <= 4.9:
        return 'guard_d' if abs(v) > 3.9 else 'guard'
    if 13.4 < u <= 17.0 and abs(v) <= 1.25:
        return 'grip' if int(u) % 2 == 0 else 'grip_d'
    if 17.0 < u <= 19.6 and abs(v) <= 2.1:
        return 'pommel'
    return None


COLORS = {'blade_edge': STEEL_L, 'blade_l': STEEL, 'blade_d': STEEL_D, 'guard': GOLD, 'guard_d': GOLD_D,
          'grip': GRIP, 'grip_d': GRIP_D, 'pommel': GOLD}

art = Image.new('RGBA', (N, N), (0, 0, 0, 0))
kinds = {(x, y): part(x, y) for x in range(N) for y in range(N)}
for (x, y), kind in kinds.items():
    if kind:
        art.putpixel((x, y), COLORS[kind])
for (x, y), kind in kinds.items():                 # 바깥에 어두운 테두리
    if kind:
        continue
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (dx or dy) and kinds.get((x + dx, y + dy)):
                art.putpixel((x, y), INK)
for x in range(N):                                 # 칼날 위쪽 가장자리에 밝은 선 (입체감)
    for y in range(N):
        if kinds[(x, y)] == 'blade_l' and not kinds.get((x, y - 1)):
            art.putpixel((x, y), STEEL_L)

art.resize((N * 2, N * 2), Image.NEAREST).save('Resources/ui/cursor_sword.png')
print('tip hotspot', (TIP[0] * 2, TIP[1] * 2))

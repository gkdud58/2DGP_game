"""마우스 커서 그림(물방울 모양)을 만든다. 주인공 머리 옆의 푸른 물방울(Resources/player/flame_drop.png)과 같은 색:
연한 파랑 테두리 + 진한 파랑 속 + 흰 하이라이트. 뾰족한 끝이 왼쪽 위를 향하고, 그 끝이 클릭 · 조준하는 자리(핫스팟)이다.

만드는 그림 (36x36 도트를 2.5배로 키운 90x90, 모두 같은 핫스팟):
- cursor_drop.png                : 평소 모양
- cursor_drop_click1~4.png       : 클릭했을 때 물방울이 눌려 퍼지는 모습 (납작해졌다가 돌아오며, 끝에서 물결이 번지고 작은 물방울이 튄다)
"""
import math

from PIL import Image

N = 36
TIP = (11, 11)                            # 물방울 끝이 되는 도트 자리 (둘레에 물결이 번질 여유를 남겨 둔다)
SCALE = 2.5                               # 도트 한 칸을 화면 몇 픽셀로 키우는가 (2 였던 것을 조금 키웠다)
INK = (12, 16, 32, 255)                   # 가장 바깥 어두운 테두리 (밝은 배경에서도 보이게)
EDGE = (138, 161, 246, 255)               # 연한 파랑 테두리 (flame_drop 과 같은 색)
FILL = (43, 78, 149, 255)                 # 진한 파랑 속
FILL_L = (66, 108, 190, 255)              # 속의 밝은 부분 (아래쪽)
WHITE = (255, 255, 255, 255)
OUT = 'Resources/ui/'

r2 = math.sqrt(2.0)
RADIUS, CENTER = 6.2, 13.0                # 아랫부분 반지름 · 아랫부분 둥근 원의 중심(끝에서의 거리)


def drop(len_k=1.0, rad_k=1.0):
    """물방울 한 장. len_k 가 작을수록 짧아지고(눌림) rad_k 가 클수록 옆으로 퍼진다."""
    radius, center = RADIUS * rad_k, CENTER * len_k

    def inside(x, y):
        s = ((x - TIP[0]) + (y - TIP[1])) / r2            # 끝에서 축(오른쪽 아래)을 따라 간 거리
        t = ((x - TIP[0]) - (y - TIP[1])) / r2            # 축에서 옆으로 떨어진 거리
        if s < 0 or s > center + radius:
            return False, s, t
        tangent = center - radius * 0.22                   # 원뿔이 아랫부분 원에 매끈하게 이어지는 자리
        if s <= tangent:
            half = math.sqrt(max(0.0, radius ** 2 - (tangent - center) ** 2)) * (s / tangent) ** 0.88
        else:
            half = math.sqrt(max(0.0, radius ** 2 - (s - center) ** 2))
        return abs(t) <= half + 0.05, s, t

    return inside, center


def render(len_k=1.0, rad_k=1.0, ripple=None, droplets=()):
    """ripple: (반지름, 점선 정도 1.0 이면 이어진 선, 0.5 면 듬성듬성) 끝에서 번지는 물결. droplets: [(각도, 거리)] 튀는 작은 물방울."""
    art = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    if ripple:
        radius, density = ripple
        for y in range(N):
            for x in range(N):
                d = math.hypot(x - TIP[0], y - TIP[1])
                if abs(d - radius) < 0.62 and (density >= 1.0 or (x + y) % 2 == 0):
                    art.putpixel((x, y), EDGE)
    for angle, dist in droplets:                           # 작은 물방울 (2x2 도트)
        cx = TIP[0] + math.cos(math.radians(angle)) * dist
        cy = TIP[1] + math.sin(math.radians(angle)) * dist
        for dx in (0, 1):
            for dy in (0, 1):
                x, y = int(round(cx)) + dx, int(round(cy)) + dy
                if 0 <= x < N and 0 <= y < N:
                    art.putpixel((x, y), EDGE if (dx + dy) % 2 == 0 else FILL_L)
    inside, center = drop(len_k, rad_k)
    mask = {(x, y): inside(x, y) for y in range(N) for x in range(N)}
    for (x, y), (ok, s, t) in mask.items():
        if not ok:
            continue
        edge = any(not mask.get((x + dx, y + dy), (False,))[0] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        art.putpixel((x, y), EDGE if edge else (FILL_L if s > center + 1.2 else FILL))
    for (x, y), (ok, s, t) in mask.items():                # 바깥 어두운 테두리
        if ok:
            continue
        if any(mask.get((x + dx, y + dy), (False,))[0] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
            art.putpixel((x, y), INK)
    for (x, y), (ok, s, t) in mask.items():                # 하이라이트
        if ok and 9.6 * len_k <= s <= 11.6 * len_k and -3.6 * rad_k <= t <= -1.8 * rad_k and art.getpixel((x, y)) == FILL:
            art.putpixel((x, y), WHITE)
    return art


def save(art, name):
    size = int(round(N * SCALE))
    art.resize((size, size), Image.NEAREST).save(OUT + name)


save(render(), 'cursor_drop.png')
save(render(0.84, 1.12), 'cursor_drop_click1.png')                                              # 눌리기 시작
save(render(0.66, 1.30, ripple=(4, 1.0)), 'cursor_drop_click2.png')                             # 가장 납작 + 물결이 번지기 시작
save(render(0.80, 1.16, ripple=(8, 1.0), droplets=((205, 11), (250, 11), (160, 11))), 'cursor_drop_click3.png')   # 돌아오며 물결 + 튄 물방울
save(render(0.95, 1.04, ripple=(11, 0.5), droplets=((205, 14), (250, 14), (160, 14))), 'cursor_drop_click4.png')  # 거의 원래대로, 옅어지는 물결
print('hotspot', (int(TIP[0] * SCALE), int(TIP[1] * SCALE)), 'size', int(round(N * SCALE)))

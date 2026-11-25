"""스킬 이펙트 그림을 만드는 스크립트 (한 번 실행해서 Resources/effect, Resources/ui 에 저장).

실행: python tools/make_skill_assets.py   (프로젝트 폴더에서)
"""
import glob
import math

from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = 'Resources/effect/'
UI = 'Resources/ui/'


def blue_flame():
    # 기존 불덩이(주황)를 색상만 돌려서 푸른 화염으로 만든다. 64x64 x 6프레임
    files = sorted(glob.glob('Resources/fireball/*.png'))
    sheet = Image.new('RGBA', (64 * len(files), 64), (0, 0, 0, 0))
    for i, f in enumerate(files):
        im = Image.open(f).convert('RGBA')
        r, g, b, a = im.split()
        h, s, v = Image.merge('RGB', (r, g, b)).convert('HSV').split()
        h = h.point(lambda p: (p + 134) % 256)          # 주황 -> 파랑
        rgb = Image.merge('HSV', (h, s, v)).convert('RGB')
        sheet.paste(Image.merge('RGBA', (*rgb.split(), a)), (i * 64, 0))
    sheet.save(OUT_DIR + 'blueflame.png')


def explosion():
    # 파란 폭발. 128x128 x 6프레임. 커지면서 옅어진다.
    n, S = 6, 128
    sheet = Image.new('RGBA', (S * n, S), (0, 0, 0, 0))
    for i in range(n):
        t = i / (n - 1)
        r = 14 + t * 48
        glow = Image.new('L', (S, S), 0)
        ImageDraw.Draw(glow).ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), fill=int(230 * (1 - t * 0.75)))
        glow = glow.filter(ImageFilter.GaussianBlur(5))
        frame = Image.new('RGBA', (S, S), (70, 150, 255, 0))
        frame.putalpha(glow)
        core = Image.new('L', (S, S), 0)
        rc = r * 0.55 * (1 - t * 0.5)
        ImageDraw.Draw(core).ellipse((S / 2 - rc, S / 2 - rc, S / 2 + rc, S / 2 + rc), fill=int(255 * (1 - t)))
        core = core.filter(ImageFilter.GaussianBlur(3))
        white = Image.new('RGBA', (S, S), (225, 240, 255, 0))
        white.putalpha(core)
        frame.alpha_composite(white)
        ring = Image.new('L', (S, S), 0)
        ImageDraw.Draw(ring).ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=int(255 * (1 - t * 0.6)), width=4)
        ringimg = Image.new('RGBA', (S, S), (160, 210, 255, 0))
        ringimg.putalpha(ring.filter(ImageFilter.GaussianBlur(1)))
        frame.alpha_composite(ringimg)
        sheet.paste(frame, (i * S, 0))
    sheet.save(OUT_DIR + 'explosion.png')


def wave():
    # 반격 파동: 퍼지는 고리. 128x128 x 4프레임
    n, S = 4, 128
    sheet = Image.new('RGBA', (S * n, S), (0, 0, 0, 0))
    for i in range(n):
        t = i / (n - 1)
        r = 22 + t * 40
        ring = Image.new('L', (S, S), 0)
        ImageDraw.Draw(ring).ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r),
                                     outline=int(255 * (1 - t * 0.7)), width=int(10 - t * 6))
        frame = Image.new('RGBA', (S, S), (150, 215, 255, 0))
        frame.putalpha(ring.filter(ImageFilter.GaussianBlur(1.5)))
        sheet.paste(frame, (i * S, 0))
    sheet.save(OUT_DIR + 'wave.png')


def soul_orb():
    """혼 구슬: 거의 흰색이고 가장자리만 옅은 푸른빛이 도는 구슬. 32x32"""
    S = 32
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r in range(15, 0, -1):
        k = r / 15                                       # 1 = 바깥, 0 = 가운데
        d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r),
                  fill=(int(175 + 80 * (1 - k)), int(210 + 45 * (1 - k)), 255, int(255 * (1 - k * 0.4))))
    im.save(OUT_DIR + 'soul_orb.png')


def soul_glow():
    """혼 구슬의 후광: 가운데가 가장 밝고 바깥으로 부드럽게 사라진다. 64x64.

    게임에서는 가산 합성(밝게 겹침)으로 그려서 어두운 배경 위에서 빛나 보이게 한다.
    """
    S = 64
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    px = im.load()
    c = (S - 1) / 2
    for y in range(S):
        for x in range(S):
            r = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / c            # 0 = 가운데, 1 = 가장자리
            if r < 1.0:
                a = (1.0 - r) ** 2.2                                 # 가운데에서 급하게 줄어드는 부드러운 빛
                px[x, y] = (190, 222, 255, int(255 * a))
    im.save(OUT_DIR + 'soul_glow.png')


def clone_sheet():
    # 분신: 주인공 스프라이트를 푸른 톤으로 칠한다
    im = Image.open('Resources/player/moveleftfixed_noshadow.png').convert('RGBA')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = (r + g + b) / 3
            px[x, y] = (int(30 + lum * 0.45), int(80 + lum * 0.7), min(255, int(150 + lum * 0.6)), a)
    im.save(OUT_DIR + 'clone_sheet.png')


def needle():
    """주인공이 드는 바늘 모양 칼. 도트가 아닌 부드러운 PNG이고, 칼끝이 한 점으로 뾰족하다.

    320x52, 오른쪽이 칼끝. 4배로 크게 그린 뒤 줄여서 가장자리를 매끄럽게 만든다.
    왼쪽부터: 손잡이 끝(마개) -> 손잡이(x 22~70) -> 날밑(x 70~82) -> 칼날(x 82~320)
    """
    W, H, K = 320, 52, 4
    big = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = H * K / 2

    def S(v):
        return v * K

    OUT = (26, 30, 54, 255)           # 윤곽
    STEEL = (150, 162, 192, 255)
    # 칼날 윤곽 (칼끝에서 한 점으로 모인다)
    d.polygon([(S(80), c - S(13.5)), (S(319.5), c), (S(80), c + S(13.5))], fill=OUT)
    # 칼날 위쪽은 밝게, 아래쪽은 어둡게 칠해서 입체감을 준다
    d.polygon([(S(82), c - S(11)), (S(318), c), (S(82), c)], fill=(244, 249, 255, 255))
    d.polygon([(S(82), c), (S(318), c), (S(82), c + S(11))], fill=(139, 158, 200, 255))
    d.line([(S(84), c), (S(314), c)], fill=(255, 255, 255, 255), width=int(S(1.2)))   # 가운데 줄
    # 날밑
    d.rounded_rectangle((S(70), c - S(20), S(82), c + S(20)), radius=S(4), fill=STEEL,
                        outline=OUT, width=int(S(2)))
    # 손잡이와 감은 줄
    d.rounded_rectangle((S(22), c - S(7.5), S(71), c + S(7.5)), radius=S(3), fill=(92, 80, 118, 255),
                        outline=OUT, width=int(S(2)))
    for x in (30, 38, 46, 54, 62):
        d.line([(S(x), c - S(6)), (S(x + 3), c + S(6))], fill=(58, 50, 84, 255), width=int(S(2)))
    # 손잡이 끝 마개
    d.ellipse((S(3), c - S(11), S(25), c + S(11)), fill=STEEL, outline=OUT, width=int(S(2)))
    big.resize((W, H), Image.LANCZOS).save(OUT_DIR + 'needle.png')


def magic_bolt():
    """마법 평타 탄환: 머리가 밝고 꼬리가 가늘게 사라지는 혜성 모양. 64x32 x 4프레임 (오른쪽으로 날아간다)."""
    n, W, H, K = 4, 64, 32, 4
    sheet = Image.new('RGBA', (W * n, H), (0, 0, 0, 0))
    for i in range(n):
        big = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        hx, hy = 50 * K, 16 * K
        r = (7 + (i % 2) * 1.5) * K                    # 프레임마다 머리가 살짝 커졌다 작아진다
        tail = (40 + 3 * i) * K
        for step in range(48, -1, -1):                 # 꼬리 끝에서 머리 쪽으로 겹쳐 그린다
            t = step / 48
            x = hx - t * tail
            rr = max(r * (1 - t) * 0.85, 0.6 * K)
            d.ellipse((x - rr, hy - rr, x + rr, hy + rr), fill=(150, 120, 255, int(210 * (1 - t) ** 1.4)))
        glow = big.filter(ImageFilter.GaussianBlur(3 * K))
        big = Image.alpha_composite(glow, big)
        d = ImageDraw.Draw(big)
        for scale, color in ((1.0, (110, 150, 255, 255)), (0.72, (185, 215, 255, 255)), (0.42, (255, 255, 255, 255))):
            rr = r * scale
            d.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), fill=color)
        sheet.paste(big.resize((W, H), Image.LANCZOS), (i * W, 0))
    sheet.save(OUT_DIR + 'magic_bolt.png')


def idle_sheet():
    """옆모습 대기 모션(Resources/player/idle_side.png, 32x32 x 6프레임).

    걷기 시트의 서 있는 옆모습(첫 프레임)을 쓴다. 몸은 바닥을 기준으로 아주 살짝 늘었다 줄어들며
    숨을 쉬고, 몸 옆의 푸른 불꽃은 따로 위아래로 흔들린다. 행을 옮기는 방식이라 도트가 뭉개지지 않는다.
    """
    src = Image.open('Resources/player/moveleftfixed_noshadow.png').convert('RGBA').crop((0, 0, 32, 32))
    sp = src.load()
    feet = 29                                           # 몸통 맨 아래 행
    breath = [1.00, 1.035, 1.07, 1.035, 1.00, 0.97]     # 세로 배율: 숨을 들이쉬고 내쉰다
    flame_dy = [0, -1, -1, 0, 1, 1]                     # 불꽃의 위아래 흔들림 (도트)

    def is_flame(x, y):
        return x >= 21 and y <= 14 and sp[x, y][3] > 0

    sheet = Image.new('RGBA', (32 * len(breath), 32), (0, 0, 0, 0))
    out = sheet.load()
    for i, (k, fdy) in enumerate(zip(breath, flame_dy)):
        for yo in range(32):                            # 몸통: 바닥을 기준으로 세로로 늘이고 줄인다
            ys = round(feet - (feet - yo) / k)
            if not 0 <= ys < 32:
                continue
            for x in range(32):
                if sp[x, ys][3] and not is_flame(x, ys):
                    out[i * 32 + x, yo] = sp[x, ys]
        for y in range(32):                             # 불꽃: 따로 옮긴다
            for x in range(32):
                if is_flame(x, y) and 0 <= y + fdy < 32:
                    out[i * 32 + x, y + fdy] = sp[x, y]
    sheet.save('Resources/player/idle_side.png')


def split_flame():
    """주인공 몸통 시트에서 머리 옆 푸른 불꽃(물방울)을 떼어낸다.

    불꽃이 몸 그림에 구워져 있으면 따로 움직일 수 없어서, 몸통 시트(불꽃 없음)와 불꽃 그림을 나눈다.
    결과: body_walk.png(걷기), body_idle.png(대기), body_cast.png(R 충전 몸통), flame_drop.png(불꽃).
    마지막에 프레임별 불꽃 위치 (몸 중심에서 앞쪽, 위쪽 도트)를 출력한다 - character.py 의 FLAME_ 표에 쓴다.
    """
    def is_blue(px):
        r, g, b, a = px
        return a > 0 and b - r > 40

    sheets = [('moveleftfixed_noshadow', 'body_walk', 32, 9), ('idle_side', 'body_idle', 32, 6),
              ('hitmotion', 'body_cast', 40, 4)]
    positions = {}
    flame_sprite = None
    for src_name, dst_name, fw, n in sheets:
        im = Image.open(f'Resources/player/{src_name}.png').convert('RGBA')
        px = im.load()
        centers = []
        for i in range(n):
            xs = [x for x in range(fw) for y in range(32) if is_blue(px[i * fw + x, y])]
            ys = [y for x in range(fw) for y in range(32) if is_blue(px[i * fw + x, y])]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            if flame_sprite is None:                                  # 걷기 첫 프레임의 불꽃을 불꽃 그림으로 쓴다
                flame_sprite = im.crop((i * fw + x0, y0, i * fw + x1 + 1, y1 + 1))
            for y in range(y0, y1 + 1):                               # 불꽃 상자 안(하얀 중심 포함)을 지운다
                for x in range(x0, x1 + 1):
                    px[i * fw + x, y] = (0, 0, 0, 0)
            centers.append((round((x0 + x1 + 1) / 2 - fw / 2, 2), round(16 - (y0 + y1 + 1) / 2, 2)))
        im.save(f'Resources/player/{dst_name}.png')
        positions[dst_name] = centers
    flame_sprite.save('Resources/player/flame_drop.png')
    print('flame sprite size', flame_sprite.size)
    for name, centers in positions.items():
        print(name, centers)


# 평타 몸통 자세 (앞으로 기울이는 정도). 그림은 오른쪽을 본다.
#  (이동 dx, 머리 쪽이 더 밀리는 정도 lean)  단위: 도트. lean 은 바닥에서 28도트 높이에서의 이동량이다.
HIT_POSES = [(-1, -3),   # 준비: 뒤로 젖힌다
             (1, 2),     # 휘두름
             (3, 5),     # 타격: 크게 내딛으며 앞으로 기울인다
             (1, 2)]     # 복귀
HIT_FRAME_W = 40         # 기울이면 몸이 밖으로 나가서 가로로 여유를 둔다 (양쪽 4도트)


def hitmotion():
    """평타 몸통 프레임 시트(Resources/player/hitmotion.png, 40x32 x 4프레임).

    기존 달리기 3번째 프레임을 행 단위로 밀어서(shear) 기운 자세를 만든다.
    회전이 아니라 행을 옮기는 방식이라 도트가 뭉개지지 않는다.
    """
    src = Image.open('Resources/player/moveleftfixed_noshadow.png').convert('RGBA').crop((64, 0, 96, 32))
    sp = src.load()
    sheet = Image.new('RGBA', (HIT_FRAME_W * len(HIT_POSES), 32), (0, 0, 0, 0))
    out = sheet.load()
    feet = 29                                            # 몸통 맨 아래 행
    for i, (dx, lean) in enumerate(HIT_POSES):
        for y in range(32):
            shift = dx + round(lean * max(feet - y, 0) / 28)
            for x in range(32):
                if sp[x, y][3]:
                    nx = i * HIT_FRAME_W + 4 + x + shift
                    if i * HIT_FRAME_W <= nx < (i + 1) * HIT_FRAME_W:
                        out[nx, y] = sp[x, y]
    sheet.save('Resources/player/hitmotion.png')


def hearts():
    """체력 하트: 가득 찬 하트와 빈 하트. 도트 11x10 을 16x16 칸에 그린다."""
    shape = ["..###...###..",
             ".#####.#####.",
             "#############",
             "#############",
             "#############",
             ".###########.",
             "..#########..",
             "...#######...",
             "....#####....",
             ".....###.....",
             "......#......"]
    for name, fill, edge, shine in (('heart', (226, 66, 90, 255), (60, 14, 28, 255), (255, 170, 185, 255)),
                                     ('heart_empty', (56, 52, 68, 255), (28, 26, 38, 255), None)):
        w, h = len(shape[0]), len(shape)
        im = Image.new('RGBA', (w + 2, h + 2), (0, 0, 0, 0))
        px = im.load()
        for y, row in enumerate(shape):
            for x, ch in enumerate(row):
                if ch == '#':
                    px[x + 1, y + 1] = fill
        # 가장자리: 채워진 칸과 맞닿은 빈 칸을 어두운 색으로
        edges = []
        for y in range(im.height):
            for x in range(im.width):
                if px[x, y][3] == 0 and any(0 <= x + dx < im.width and 0 <= y + dy < im.height and px[x + dx, y + dy][3] and px[x + dx, y + dy] == fill
                                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    edges.append((x, y))
        for x, y in edges:
            px[x, y] = edge
        if shine:
            for x, y in ((3, 3), (4, 3), (3, 4)):
                px[x, y] = shine
        im.save(UI + name + '.png')


def ui_pixels():
    for name, color in {'dark': (16, 20, 32, 200), 'gray': (170, 180, 200, 150),
                        'blue': (90, 170, 255, 230), 'red': (200, 70, 70, 140)}.items():
        Image.new('RGBA', (4, 4), color).save(UI + f'{name}.png')


if __name__ == '__main__':
    blue_flame()
    explosion()
    wave()
    soul_orb()
    soul_glow()
    clone_sheet()
    needle()
    hitmotion()
    magic_bolt()
    idle_sheet()
    split_flame()
    hearts()
    ui_pixels()
    print('done')

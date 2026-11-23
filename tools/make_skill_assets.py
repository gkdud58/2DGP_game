"""스킬 이펙트 그림을 만드는 스크립트 (한 번 실행해서 Resources/effect, Resources/ui 에 저장).

실행: python tools/make_skill_assets.py   (프로젝트 폴더에서)
"""
import glob
import math

from PIL import Image, ImageDraw, ImageFilter

OUT = 'Resources/effect/'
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
    sheet.save(OUT + 'blueflame.png')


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
    sheet.save(OUT + 'explosion.png')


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
    sheet.save(OUT + 'wave.png')


def soul_orb():
    # 혼 구슬: 가운데가 하얗고 바깥이 푸른 빛. 32x32
    S = 32
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r in range(15, 0, -1):
        k = r / 15
        d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r),
                  fill=(int(120 + 130 * (1 - k)), int(180 + 70 * (1 - k)), 255, int(255 * (1 - k * 0.65))))
    im.save(OUT + 'soul_orb.png')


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
    im.save(OUT + 'clone_sheet.png')


def needle():
    """주인공이 드는 바늘 모양 무기. 오른쪽을 향한 도트 그림 30x9 (손잡이가 왼쪽, 칼끝이 오른쪽)."""
    W, H, mid = 30, 9, 4
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = im.load()
    OUT_C = (28, 32, 58, 255)          # 윤곽
    HI, MD, LO = (240, 246, 255, 255), (190, 205, 232, 255), (105, 122, 162, 255)

    def put(x, y, c):
        px[x, y] = c

    # 칼날: 가운데부터 칼끝까지 점점 가늘어진다
    for x in range(8, 30):
        t = 3 if x <= 16 else (2 if x <= 22 else 1)
        if t == 3:
            cols = {mid - 1: HI, mid: MD, mid + 1: LO}
        elif t == 2:
            cols = {mid: HI, mid + 1: LO}
        else:
            cols = {mid: HI}
        for y, c in cols.items():
            put(x, y, c)
    # 윤곽선 (칼날 위아래와 칼끝)
    for x in range(8, 30):
        ys = [y for y in range(H) if px[x, y][3]]
        top, bottom = min(ys), max(ys)
        if top - 1 >= 0 and not px[x, top - 1][3]:
            put(x, top - 1, OUT_C)
        if bottom + 1 < H and not px[x, bottom + 1][3]:
            put(x, bottom + 1, OUT_C)
    put(29, mid, MD)
    # 날밑(손잡이와 칼날 사이의 작은 가로대)
    for y in range(1, 8):
        put(7, y, (150, 160, 190, 255) if 2 <= y <= 6 else OUT_C)
    # 손잡이: 감긴 줄무늬
    for x in range(2, 7):
        c = (92, 80, 118, 255) if x % 2 == 0 else (62, 54, 86, 255)
        for y in (mid - 1, mid, mid + 1):
            put(x, y, c)
        put(x, mid - 2, OUT_C)
        put(x, mid + 2, OUT_C)
    # 손잡이 끝(둥근 마개)
    for y in range(mid - 1, mid + 2):
        put(1, y, (150, 160, 190, 255))
    put(0, mid, OUT_C)
    put(1, mid - 2, OUT_C)
    put(1, mid + 2, OUT_C)
    im.save(OUT + 'needle.png')


def ui_pixels():
    for name, color in {'dark': (16, 20, 32, 200), 'gray': (170, 180, 200, 150),
                        'blue': (90, 170, 255, 230), 'red': (200, 70, 70, 140)}.items():
        Image.new('RGBA', (4, 4), color).save(UI + f'{name}.png')


if __name__ == '__main__':
    blue_flame()
    explosion()
    wave()
    soul_orb()
    clone_sheet()
    needle()
    ui_pixels()
    print('done')

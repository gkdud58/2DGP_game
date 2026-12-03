"""승리 연출(cutscene.py)에 쓰는 사슬 도트 그림을 만든다: 사슬 고리 2종 · 족쇄 · 끊긴 사슬 파편.
색은 배경 그림(숲의 어두운 남색 · 회청색)에서 뽑은 차분한 팔레트만 쓴다 (번쩍이는 색 없음). 안티앨리어싱 없음.
결과: Resources/cutscene/*.png
"""
from PIL import Image, ImageDraw

OUT = 'Resources/cutscene/'
# 배경 그림에서 뽑은 색
INK = (12, 16, 32, 255)          # 가장 어두운 남색 (테두리)
SHADE = (32, 40, 64, 255)        # 그늘
MID = (50, 64, 98, 255)          # 몸통
GRAY = (68, 76, 84, 255)         # 쇠의 회색
LIGHT = (92, 100, 108, 255)      # 빛 받는 면
CLEAR = (0, 0, 0, 0)


def link_face():
    """정면 고리 (20x12): 가운데가 뚫려 있다."""
    im = Image.new('RGBA', (20, 12), CLEAR)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 19, 11), radius=5, fill=INK)
    d.rounded_rectangle((1, 1, 18, 10), radius=4, fill=GRAY)
    d.rectangle((2, 7, 17, 9), fill=MID)                                    # 아래쪽 그늘
    d.rectangle((5, 3, 14, 8), fill=INK)                                    # 구멍 테두리
    d.rectangle((6, 4, 13, 7), fill=CLEAR)                                  # 구멍
    for x in range(4, 16):
        im.putpixel((x, 1), LIGHT)                                          # 윗면 빛
    return im


def link_edge():
    """옆면 고리 (12x8): 얇게 보인다."""
    im = Image.new('RGBA', (12, 8), CLEAR)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 11, 7), radius=3, fill=INK)
    d.rounded_rectangle((1, 1, 10, 6), radius=2, fill=GRAY)
    d.rectangle((2, 5, 9, 6), fill=MID)
    for x in range(3, 9):
        im.putpixel((x, 1), LIGHT)
    return im


def shackle():
    """족쇄 (24x24): 쇠 고리, 오른쪽 위에 사슬을 거는 고리가 있다."""
    im = Image.new('RGBA', (24, 24), CLEAR)
    d = ImageDraw.Draw(im)
    d.ellipse((1, 3, 21, 23), fill=INK)
    d.ellipse((2, 4, 20, 22), fill=GRAY)
    d.ellipse((6, 8, 16, 18), fill=INK)                                     # 안쪽 구멍
    d.ellipse((7, 9, 15, 17), fill=CLEAR)
    d.arc((2, 4, 20, 22), 190, 280, fill=LIGHT, width=2)                    # 빛 받는 쪽
    d.arc((2, 4, 20, 22), 20, 100, fill=MID, width=2)                       # 그늘 쪽
    d.rectangle((16, 1, 23, 7), fill=INK)                                   # 사슬 거는 고리
    d.rectangle((17, 2, 22, 6), fill=GRAY)
    d.rectangle((19, 3, 20, 5), fill=INK)
    return im


def shards():
    """끊긴 사슬 조각 4가지 (12x12 x 4칸)."""
    sheet = Image.new('RGBA', (48, 12), CLEAR)
    d = ImageDraw.Draw(sheet)
    d.arc((1, 1, 10, 10), 20, 250, fill=INK, width=3)                       # 0: 부서진 고리 호
    d.arc((1, 1, 10, 10), 20, 250, fill=GRAY, width=1)
    d.rectangle((14, 4, 21, 7), fill=INK)                                   # 1: 막대
    d.rectangle((15, 5, 20, 6), fill=GRAY)
    d.polygon([(26, 10), (30, 1), (34, 10)], fill=INK)                      # 2: 뾰족한 조각
    d.polygon([(28, 9), (30, 4), (32, 9)], fill=MID)
    d.rectangle((39, 4, 44, 8), fill=INK)                                   # 3: 작은 부스러기
    d.rectangle((40, 5, 43, 7), fill=SHADE)
    return sheet


link_face().save(OUT + 'link_face.png')
link_edge().save(OUT + 'link_edge.png')
shackle().save(OUT + 'shackle.png')
shards().save(OUT + 'shards.png')
Image.new('RGBA', (4, 4), (200, 40, 50, 255)).save(OUT + 'red.png')           # 보스에게 쓰러질 때 화면이 붉게 물드는 용

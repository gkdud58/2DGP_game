"""안내 창의 귀여운 도형 그림(hint_art.py)에 쓰는 흰색 기본 도형을 만든다: 원, 둥근 사각형, 삼각형.
게임에서 색을 입혀 쓰므로 흰색으로 만든다. 4배로 그려 줄여서 가장자리를 부드럽게 한다."""
from PIL import Image, ImageDraw

N, K = 128, 4
big = N * K


def save(name, draw):
    img = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    draw(ImageDraw.Draw(img))
    img.resize((N, N), Image.LANCZOS).save(f'Resources/hint/{name}.png')


save('circle', lambda d: d.ellipse((0, 0, big - 1, big - 1), fill='white'))
save('rrect', lambda d: d.rounded_rectangle((0, 0, big - 1, big - 1), radius=big * 0.28, fill='white'))
save('tri', lambda d: d.polygon([(big / 2, 0), (big - 1, big - 1), (0, big - 1)], fill='white'))

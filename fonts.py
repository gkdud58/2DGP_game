"""게임 전체가 쓰는 글꼴: 갈무리11 (Galmuri11, 도트 한글 글꼴, SIL Open Font License 1.1, 만든 이 quiple / 이민서).

한글과 영어가 모두 나오고 도트 그림과 잘 어울린다. 글자가 또렷하도록 글자 크기는 11 의 배수로 맞춘다.
"""
from pico2d import load_font

PATH = 'Resources/font/Galmuri11.ttf'
DOT = 11                  # 이 글꼴의 도트 한 칸 크기

_cache = {}


def snap(size):
    """글자 크기를 11 의 배수로 맞춘다 (도트가 번지지 않게)."""
    return max(DOT, int(round(size / DOT)) * DOT)


def get(size):
    """(글꼴, 실제 글자 크기). size 는 원하는 픽셀 크기."""
    size = snap(size)
    if size not in _cache:
        _cache[size] = load_font(PATH, size)
    return _cache[size], size


def text_width(text, size):
    """글자 폭의 어림값 (가운데 맞춤에 쓴다). 한글은 1칸, 영어 대문자 0.7, 숫자 0.65, 소문자 0.58, 공백 0.42."""
    total = 0.0
    for c in text:
        if ord(c) >= 128:
            total += 1.0
        elif c == ' ':
            total += 0.42
        elif c in '.,:;!\'|':
            total += 0.34
        elif c.isupper():
            total += 0.70
        elif c.isdigit():
            total += 0.65
        elif c == '%':
            total += 0.83
        else:
            total += 0.58
    return total * size

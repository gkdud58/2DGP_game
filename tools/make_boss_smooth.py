"""보스 스프라이트 시트를 부드럽게 만든다 (도트 느낌 줄이기). 프레임마다 K배로 키우고 가장자리 · 색을 살짝 번지게 한다.
결과: Resources/boss/Necromancer_smooth.png (원본 가로세로의 K배)
실행: python tools/make_boss_smooth.py
"""
from PIL import Image, ImageFilter

SRC = 'Resources/boss/Necromancer_creativekind-Sheet.png'
DST = 'Resources/boss/Necromancer_smooth.png'
FRAME_W, FRAME_H = 160, 128
K = 2


def main():
    src = Image.open(SRC).convert('RGBA')
    out = Image.new('RGBA', (src.width * K, src.height * K), (0, 0, 0, 0))
    for fy in range(0, src.height, FRAME_H):
        for fx in range(0, src.width, FRAME_W):
            frame = src.crop((fx, fy, fx + FRAME_W, fy + FRAME_H))
            big = frame.resize((FRAME_W * K, FRAME_H * K), Image.LANCZOS)
            pm = big.convert('RGBa').filter(ImageFilter.GaussianBlur(0.35)).convert('RGBA')     # 투명 가장자리가 검게 번지지 않게 알파 곱한 상태로 번짐
            out.paste(pm, (fx * K, fy * K))
    out.save(DST)
    print(out.size)


if __name__ == '__main__':
    main()

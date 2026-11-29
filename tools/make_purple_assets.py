"""보라색으로 물들인 그림을 만든다: 열쇠를 쥔 박쥐(Bat -> Bat_purple)와 보스의 마법(fireball -> fireball_purple).

모든 점의 색상(hue)을 보라색으로 돌리고, 박쥐는 어두운 배경에서도 눈에 띄게 조금 밝고 선명하게,
보스의 마법은 어두운 보라색이 되도록 밝기를 낮춘다. 원본은 그대로 둔다.
"""
import colorsys
import glob
import os

from PIL import Image


def recolor(src, dst, hue, sat_min, sat_mul, val_mul, val_add=0.0, gray_sat=0.12, keep_red=False):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im = Image.open(src).convert('RGBA')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if keep_red and r >= 150 and r - g >= 90:          # 박쥐의 빨간 눈은 보라색으로 물들이지 않고 그대로 둔다
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if s < 0.12:                                  # 거의 회색이면 색을 입히지 않고 밝기만 맞춘다
                v = min(1.0, v * val_mul + val_add)
                nr, ng, nb = colorsys.hsv_to_rgb(hue, gray_sat, v)
            else:
                s = min(1.0, max(sat_min, s * sat_mul))
                v = min(1.0, v * val_mul + val_add)
                nr, ng, nb = colorsys.hsv_to_rgb(hue, s, v)
            px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    im.save(dst)


if __name__ == '__main__':
    PURPLE = 275 / 360.0
    for path in sorted(glob.glob('Resources/Bat/*.png')):                 # 열쇠 박쥐: 밝은 보라
        recolor(path, 'Resources/Bat_purple/' + os.path.basename(path), PURPLE, 0.55, 1.1, 1.55, 0.08, keep_red=True)
    for path in sorted(glob.glob('Resources/fireball/*.png')):            # 보스의 마법: 어두운 보라
        recolor(path, 'Resources/fireball_purple/' + os.path.basename(path), PURPLE, 0.6, 1.0, 0.62, 0.0, 0.38)
    print('ok')

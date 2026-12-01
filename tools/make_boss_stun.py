"""기절한 보스(무릎 꿇고 고개를 숙인 모습) 그림을 만든다: 기존 HURT 첫 프레임을 도트 그대로 잘라 다시 조립한다.
위쪽 몸은 앞으로 숙이고, 아래 로브는 눌러서 바닥에 퍼지게 하고, 지팡이는 그대로 짚고 있다.
결과: Resources/boss/stun.png (160x128 프레임 5장: 숨 쉬듯 오르내리는 4장 + 맞았을 때 흰 실루엣 1장)
실행: python tools/make_boss_stun.py
"""
from PIL import Image

SRC = 'Resources/boss/Necromancer_creativekind-Sheet.png'
DST = 'Resources/boss/stun.png'
FW, FH = 160, 128
HURT_ROW = 5
SPLIT_Y = 92          # 프레임 안에서 몸통 / 로브(다리) 경계
STAFF_X = 91          # 이 가로 위치 오른쪽은 지팡이(몸과 따로 둔다)
FEET_Y = 115          # 발(지팡이 끝)이 닿는 높이
LEG_H = 12            # 눌린 로브 높이
LEAN = 18             # 앞으로(왼쪽으로) 숙이는 각도
DROP = 16             # 위쪽 몸이 내려가는 양


def build(src, bob):
    frame = src.crop((0, HURT_ROW * FH, FW, (HURT_ROW + 1) * FH))
    out = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    # 지팡이: 그대로
    staff = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    staff.paste(frame.crop((STAFF_X, 0, FW, FH)), (STAFF_X, 0))
    out.alpha_composite(staff)
    # 아래 로브: 세로로 눌러 바닥에 퍼지게
    legs = frame.crop((0, SPLIT_Y, STAFF_X, FEET_Y + 1))
    bb = legs.getbbox()
    legs = legs.crop(bb)
    w = int(legs.width * 1.18)
    legs = legs.resize((w, LEG_H), Image.NEAREST)
    cx = (bb[0] + bb[2]) // 2
    out.alpha_composite(legs, (cx - w // 2, FEET_Y - LEG_H + 1))
    # 위쪽 몸: 지팡이를 뺀 몸통과 머리를 숙여서 내린다
    upper = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    upper.paste(frame.crop((0, 0, STAFF_X, SPLIT_Y)), (0, 0))
    ub = upper.getbbox()
    pivot = ((ub[0] + ub[2]) // 2, SPLIT_Y)
    upper = upper.rotate(LEAN, resample=Image.NEAREST, center=pivot)
    shifted = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    shifted.paste(upper, (-4, DROP + bob))
    out.alpha_composite(shifted)
    return out


def main():
    src = Image.open(SRC).convert('RGBA')
    sheet = Image.new('RGBA', (FW * 5, FH), (0, 0, 0, 0))
    for i, bob in enumerate((0, 0, 1, 1)):
        sheet.paste(build(src, bob), (i * FW, 0))
    flash = build(src, 0)
    white = Image.new('RGBA', flash.size, (255, 255, 255, 255))
    white.putalpha(flash.getchannel('A'))
    sheet.paste(white, (4 * FW, 0))
    sheet.save(DST)
    print(sheet.size)


if __name__ == '__main__':
    main()

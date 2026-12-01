"""효과음을 직접 합성해서 Resources/sound/*.wav 로 저장하는 스크립트 (추가 라이브러리 없이 파이썬 기본 모듈만 쓴다).

소리는 사인파 · 잡음 · 지수 감쇠를 섞어 만든 간단한 효과음이다. 마음에 안 드는 소리는 여기서 값을 바꿔 다시 만들거나,
같은 이름의 wav 파일로 바꿔치기하면 된다 (sound.py 가 이름으로 불러온다).
"""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = 'Resources/sound/'
random.seed(11)


def write(name, samples, volume=0.8):
    peak = max(1e-6, max(abs(s) for s in samples))
    data = b''.join(struct.pack('<h', int(max(-1.0, min(1.0, s / peak * volume)) * 32767)) for s in samples)
    with wave.open(OUT + name + '.wav', 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data)


def tone(duration, f0, f1=None, shape='sine', decay=6.0, attack=0.005, vib=0.0):
    """f0 에서 f1 로 미끄러지는 음. decay 가 클수록 빨리 사라진다."""
    f1 = f0 if f1 is None else f1
    n = int(RATE * duration)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = f0 + (f1 - f0) * t
        if vib:
            f *= 1.0 + vib * math.sin(i / RATE * 40.0)
        phase += 2 * math.pi * f / RATE
        v = math.sin(phase)
        if shape == 'square':
            v = 1.0 if v >= 0 else -1.0
            v *= 0.5
        elif shape == 'saw':
            v = ((phase / (2 * math.pi)) % 1.0) * 2 - 1
            v *= 0.6
        env = min(1.0, i / (RATE * attack)) * math.exp(-decay * t)
        out.append(v * env)
    return out


def noise(duration, decay=8.0, lowpass=0.0, attack=0.002):
    """잡음. lowpass 가 클수록(0~0.99) 낮고 둔탁한 소리."""
    n = int(RATE * duration)
    out, prev = [], 0.0
    for i in range(n):
        t = i / n
        v = random.uniform(-1, 1)
        prev = prev * lowpass + v * (1 - lowpass)
        out.append(prev * min(1.0, i / (RATE * attack)) * math.exp(-decay * t))
    return out


def sweep_noise(duration, start_lp, end_lp, decay=3.0, attack=0.02):
    """잡음의 높낮이가 변하는 휙 소리 (대시 · 화염)."""
    n = int(RATE * duration)
    out, prev = [], 0.0
    for i in range(n):
        t = i / n
        lp = start_lp + (end_lp - start_lp) * t
        prev = prev * lp + random.uniform(-1, 1) * (1 - lp)
        env = math.sin(math.pi * min(1.0, t * 1.0)) ** 0.7 * math.exp(-decay * t * 0.5)
        out.append(prev * env * min(1.0, i / (RATE * attack)))
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def delay(track, seconds):
    return [0.0] * int(RATE * seconds) + track


def gain(track, g):
    return [v * g for v in track]


def make():
    os.makedirs(OUT, exist_ok=True)
    # 좌클릭 마법 평타: 짧은 지직 + 올라가는 음
    write('bolt_cast', mix(tone(0.13, 1500, 600, decay=7), gain(noise(0.08, decay=14, lowpass=0.3), 0.35)), 0.7)
    # 마법탄 적중: 스파크 튀는 소리
    write('bolt_hit', mix(gain(noise(0.12, decay=16, lowpass=0.0), 0.8), tone(0.08, 2400, 1200, decay=10)), 0.7)
    # 분신 설치: 반짝이며 올라가는 소리
    write('clone_place', mix(tone(0.28, 380, 760, decay=4, vib=0.02), tone(0.28, 570, 1140, decay=5, vib=0.02),
                             delay(tone(0.18, 1520, 1900, decay=8), 0.08)), 0.75)
    # 대시 / 분신으로 돌아가기: 휙
    write('dash', mix(sweep_noise(0.22, 0.2, 0.9, decay=4.0), gain(tone(0.2, 900, 220, decay=6), 0.3)), 0.8)
    # 푸른 화염 충전: 점점 높아지고 커지는 소리
    n = int(RATE * 0.5)
    charge = [(math.sin(2 * math.pi * (180 * i / RATE + 520 * (i / RATE) ** 2) * 1.0) * (i / n) ** 1.3) for i in range(n)]
    write('flame_charge', mix(charge, gain(sweep_noise(0.5, 0.6, 0.2, decay=0.0), 0.3)), 0.7)
    # 푸른 화염 발사: 낮고 넓은 휙
    write('flame_fire', mix(sweep_noise(0.35, 0.7, 0.3, decay=2.0), tone(0.3, 300, 120, decay=5, shape='saw')), 0.85)
    # 폭발: 낮은 쿵 + 잡음 꼬리
    write('explosion', mix(gain(noise(0.55, decay=5.5, lowpass=0.85), 2.2), tone(0.4, 110, 38, decay=5),
                           gain(noise(0.25, decay=14, lowpass=0.1), 0.5)), 0.95)
    # 패링: 쇠끼리 부딪히는 맑은 소리
    write('parry', mix(tone(0.4, 1320, 1320, decay=7), tone(0.4, 1980, 1980, decay=9), tone(0.3, 3170, 3170, decay=12),
                       gain(noise(0.04, decay=20), 0.9)), 0.85)
    # 주인공이 맞음: 둔탁한 쿵 + 내려가는 음
    write('hurt', mix(tone(0.25, 260, 80, decay=6, shape='saw'), gain(noise(0.15, decay=12, lowpass=0.7), 1.2)), 0.9)
    # 혼 구슬을 얻음: 맑은 땡
    write('soul', mix(tone(0.2, 1175, 1175, decay=8), delay(tone(0.25, 1760, 1760, decay=7), 0.07)), 0.6)
    # 적이 쓰러짐: 내려가는 소리 + 잡음
    write('enemy_die', mix(tone(0.3, 420, 90, decay=5, shape='square'), gain(noise(0.25, decay=9, lowpass=0.6), 0.7)), 0.7)
    # 칼 휘두름
    write('swing', sweep_noise(0.14, 0.5, 0.85, decay=2.0, attack=0.01), 0.55)
    # 활 쏘기: 시위가 튕기는 소리
    write('arrow', mix(tone(0.16, 520, 180, decay=9, vib=0.05), gain(noise(0.05, decay=18), 0.4)), 0.6)
    # 정면 방어로 튕김: 짧은 쇳소리
    write('block', mix(tone(0.18, 1700, 1500, decay=14), tone(0.12, 2600, 2600, decay=18), gain(noise(0.03, decay=20), 0.7)), 0.7)
    # 점프
    write('jump', mix(tone(0.12, 300, 520, decay=8), gain(noise(0.08, decay=10, lowpass=0.6), 0.3)), 0.4)
    # 체크포인트: 두 음 차임
    write('checkpoint', mix(tone(0.5, 880, 880, decay=4.5), delay(tone(0.6, 1320, 1320, decay=4), 0.15)), 0.6)
    # ---- 보스방 ----
    # 번개: 갈라지는 높은 지직 + 낮은 우르릉
    write('thunder', mix(gain(noise(0.5, decay=6.0, lowpass=0.1), 1.0), gain(noise(0.9, decay=3.5, lowpass=0.93), 2.0),
                         tone(0.5, 90, 40, decay=4)), 0.95)
    # 사슬 끊김: 쇠사슬이 툭 끊기는 소리
    write('chain_break', mix(tone(0.25, 2100, 900, decay=11, shape='square'), tone(0.3, 1400, 1400, decay=12),
                             gain(noise(0.08, decay=18), 0.9)), 0.8)
    # 포탈 소환: 소용돌이가 올라가는 소리
    write('portal', mix(sweep_noise(0.9, 0.9, 0.3, decay=0.0), gain(tone(0.9, 120, 520, decay=1.5, vib=0.04), 0.8)), 0.7)
    # 보스 포효: 낮고 긴 울림
    write('boss_roar', mix(tone(1.0, 95, 55, shape='saw', decay=1.6, vib=0.05), gain(noise(0.9, decay=2.0, lowpass=0.9), 1.4)), 0.9)
    # 승리: 밝은 세 음
    write('victory', mix(tone(0.6, 784, 784, decay=3), delay(tone(0.6, 988, 988, decay=3), 0.18), delay(tone(0.9, 1175, 1175, decay=2.5), 0.36)), 0.65)
    # ---- 타이틀 ----
    # 버튼에 마우스를 올림: 가볍고 짧은 틱
    write('hover', mix(tone(0.07, 1500, 1900, decay=9), gain(tone(0.05, 3000, 3000, decay=14), 0.3)), 0.5)
    # 버튼을 누름: 조금 낮고 묵직한 딸깍
    write('click', mix(tone(0.12, 700, 420, decay=9), gain(noise(0.03, decay=20, lowpass=0.5), 0.6)), 0.7)
    # 푸른 화염 폭발: 묵직한 저음의 쿵 + 길게 깔리는 울림 위에 맑은 마법 파편음이 살짝 얹힌다
    burst = mix(tone(0.55, 85, 28, decay=4.5),                                     # 깊고 긴 쿵
                gain(tone(0.35, 150, 55, shape='saw', decay=7), 0.55),               # 거친 저음 몸통
                gain(noise(0.7, decay=3.6, lowpass=0.93), 2.4),                     # 낮게 우르르 깔리는 울림
                gain(noise(0.16, decay=14, lowpass=0.35), 0.8),                     # 터지는 순간의 둔탁한 타격
                gain(delay(tone(0.4, 1568, 1568, decay=8), 0.03), 0.35),              # 맑은 마법 파편음 (작게)
                gain(delay(tone(0.35, 2349, 2349, decay=10), 0.07), 0.25))
    write('blue_burst', burst, 0.95)
    # 푸른 화염 발사(E): 보스의 불덩이 소리(flame_fire)와 다른, 낮게 깔리다 쏘아 올라가는 '우웅 - 슈웅'
    n = int(RATE * 0.42)
    rise = [math.sin(2 * math.pi * (110 * (i / RATE) + 620 * (i / RATE) ** 2)) * math.sin(math.pi * min(1.0, i / n)) ** 0.7 * math.exp(-2.2 * i / n)
            for i in range(n)]
    write('blue_shot', mix(rise, gain(sweep_noise(0.3, 0.92, 0.35, decay=2.0), 0.8), gain(tone(0.12, 1900, 900, decay=10), 0.35)), 0.85)
    print('ok', len(os.listdir(OUT)), 'files')


if __name__ == '__main__':
    make()

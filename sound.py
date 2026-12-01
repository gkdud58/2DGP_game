"""효과음 재생. Resources/sound/<이름>.wav 를 처음 쓸 때 불러온다.

사용: sound.play('parry')
소리 장치나 파일에 문제가 있어도 게임이 멈추지 않도록 오류는 조용히 넘긴다.
"""
from pico2d import load_wav

import settings

VOLUME = {                # 이름 -> 음량 (0~128). 적어 두지 않은 소리는 DEFAULT
    'bolt_cast': 40, 'bolt_hit': 45, 'clone_place': 55, 'dash': 55, 'flame_charge': 60, 'flame_fire': 70,
    'explosion': 80, 'parry': 70, 'hurt': 75, 'soul': 45, 'enemy_die': 55, 'swing': 40, 'arrow': 45,
    'block': 55, 'jump': 30, 'checkpoint': 55,
    'thunder': 85, 'chain_break': 65, 'portal': 55, 'boss_roar': 80, 'victory': 60,
    'hover': 40, 'click': 60, 'blue_burst': 85, 'blue_shot': 70,
}
DEFAULT = 60

cache = {}                # 이름 -> 불러온 소리 (불러오기에 실패하면 None)
enabled = True


def play(name):
    if not enabled:
        return
    if name not in cache:
        try:
            cache[name] = load_wav(f'Resources/sound/{name}.wav')
        except Exception:
            cache[name] = None
    wav = cache[name]
    if wav is not None:
        try:
            wav.set_volume(min(128, int(VOLUME.get(name, DEFAULT) * settings.sfx_scale())))     # 설정의 효과음 음량을 반영
            wav.play()
        except Exception:
            pass

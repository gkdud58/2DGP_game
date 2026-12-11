"""게임 저장 (pickle). 저장칸 4개, 칸마다 saves/slot{번호}.pkl 파일 하나.

저장하는 것: 마지막 체크포인트 위치, 플레이 시간(초), 저장한 시각, 이미 본 안내.
자동저장: 체크포인트에 불이 켜질 때와, 플레이 화면이 끝날 때(게임을 끄거나 로비로 나갈 때).
이어하기: 마지막 체크포인트에서 시작한다.
"""
import os
import pickle
import time

import level

SLOT_COUNT = 4
DIR = 'saves'

current_slot = None       # 지금 플레이 중인 칸 (0부터). None 이면 저장하지 않는다
play_time = 0.0           # 지금 칸의 누적 플레이 시간 (초)
deaths = 0                # 쓰러진 횟수 (클리어 화면의 결과에 쓴다)
kills = 0                 # 처치한 적의 수


def path(slot):
    return os.path.join(DIR, f'slot{slot + 1}.pkl')


def load(slot):
    """저장된 내용(dict)을 돌려준다. 비었거나 깨졌으면 None."""
    try:
        with open(path(slot), 'rb') as f:
            data = pickle.load(f)
        return {'play_time': float(data['play_time']), 'saved_at': data.get('saved_at', ''),
                'checkpoint_x': data['checkpoint_x'], 'hints': data['hints'],
                'deaths': int(data.get('deaths', 0)), 'kills': int(data.get('kills', 0))}
    except Exception:
        return None


def load_all():
    return [load(i) for i in range(SLOT_COUNT)]


def write(slot, data):
    """임시 파일에 쓴 뒤 바꿔치기해서, 쓰다가 꺼져도 원래 파일이 깨지지 않게 한다."""
    data = dict(data, saved_at=time.strftime('%Y-%m-%d %H:%M:%S'))
    try:
        os.makedirs(DIR, exist_ok=True)
        tmp = path(slot) + '.tmp'
        with open(tmp, 'wb') as f:
            pickle.dump(data, f)
        os.replace(tmp, path(slot))
    except Exception:
        pass


def delete(slot):
    try:
        os.remove(path(slot))
    except OSError:
        pass


def select(slot):
    """칸을 골라 게임 상태를 맞춘다. 빈 칸이면 새 게임, 저장이 있으면 이어하기."""
    global current_slot, play_time, deaths, kills
    import hint_mode
    data = load(slot)
    current_slot = slot
    hint_mode.seen.clear()
    if data is None:
        level.checkpoint_x = None
        play_time = 0.0
        deaths = kills = 0
    else:
        level.checkpoint_x = data.get('checkpoint_x')
        play_time = float(data.get('play_time', 0.0))
        deaths, kills = data.get('deaths', 0), data.get('kills', 0)
        hint_mode.seen.update(data.get('hints', ()))


def autosave():
    if current_slot is None:
        return
    import hint_mode
    write(current_slot, {'checkpoint_x': level.checkpoint_x,
                         'play_time': play_time,
                         'deaths': deaths, 'kills': kills,
                         'hints': sorted(hint_mode.seen)})


def format_time(seconds):
    s = int(seconds)
    return f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'

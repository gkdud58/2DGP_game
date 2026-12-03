"""스테이지 불러오기: Resources/map/*.json 을 읽어 바닥 구조 · 발판 · 장애물 · 체크포인트 · 적을 만든다.

JSON 의 위치는 모두 시작 지점 기준 미터이고, 불러오면서 월드 픽셀로 바꾼다.
순서가 중요하다: build_terrain() -> (주인공을 월드에 추가) -> spawn_enemies().
"""
import json

import camera
import game_world
import level
from archer import Archer
from boss import BossRoom
from background import FrontGround
from checkpoint import Checkpoint
from enemy import register_enemy
from hazard import Thorn
from heavy_soldier import HeavySoldier
import hint_mode
from terrain import Platform, MovingPlatform, PitCover
from soldier import Soldier
from soul_orb import SoulOrb
from vampire import Vampire

ENEMY_TYPES = {'soldier': Soldier, 'archer': Archer, 'heavy': HeavySoldier, 'vampire': Vampire}
M = camera.meters

# 게임을 처음 시작할 때의 조작 안내 다섯 쪽 (E 로 넘긴다)
START_PAGES = [
    {'art': 'start_space', 'lines': [('Space 바', 'gold'), ('점프하고, 공중에서 한 번 더 누르면 대쉬합니다', 'n'), ('이동은 A, D', 'n')]},
    {'art': 'start_q', 'lines': [('Q 키', 'gold'), ('분신을 놓고, 다시 누르면 분신에게 돌아갑니다', 'n'),
                                 ('분신은 한 대 맞으면 사라집니다', 'n')]},
    {'art': 'start_e', 'lines': [('E 키', 'gold'), ('혼 구슬 2개를 써서 푸른 화염을 쏩니다', 'n')]},
    {'art': 'start_mouse', 'lines': [('좌클릭 · 우클릭', 'gold'), ('좌클릭: 마우스 방향으로 마법 공격', 'n'),
                                      ('우클릭: 적의 공격을 막는 패링 (혼을 얻습니다)', 'n')]},
    {'art': 'start_combo', 'lines': [('여러 스킬을 조합해보세요!', 'gold')]},
]

# 해골병사(중갑병)가 처음 화면에 들어올 때 보여 주는 안내 (E 로 쪽을 넘긴다)
HEAVY_PAGES = [
    {'art': 'heavy_front', 'lines': [('해골병사는 정면이', 'gold'), ('단단한 뼈로 이뤄져 있습니다.', 'gold')]},
    {'art': 'heavy_back', 'lines': [('뒤를 타격해보면 어떨까요?', 'gold')]},
]
HEAVY_HINT_RANGE_M = 13.0      # 해골병사가 이 거리 안(화면 안)에 들어오면 안내한다


class Stage:
    def __init__(self, path, player):
        with open(path, encoding='utf-8') as f:
            self.data = json.load(f)
        self.player = player
        self.sections = self.data['sections']
        self.current = None               # 지금 주인공이 있는 구간
        self.pickups = []                 # 아직 주지 않은 혼 구슬 [x, 개수]
        self.checkpoints = {}             # 구간 id -> 그 구간의 체크포인트
        self.boss_room = None             # 보스방 진행 (보스가 있는 스테이지만)
        self.heavies = []                 # 중갑병(해골병사)들: 처음 가까워지면 안내한다

    # ---- 바닥과 발판 ----
    def build_terrain(self):
        world = self.data.get('world', {})
        level.reset(world.get('min_m', -4.0), world.get('max_m', 60.0))
        covers = []
        for sec in self.sections:
            for pit in sec.get('pits', []):
                a, b = M(pit['x'][0]), M(pit['x'][1])
                depth = M(pit['depth']) if 'depth' in pit else None
                level.add_pit(a, b, depth)
                covers.append(PitCover(a, b, depth))
        level.build_ground()
        # 맨 앞 바닥 층은 모든 그림보다 앞에 그린다 (가장 윗층(3)에 제일 먼저 추가해서 HUD 보다는 뒤). 구멍 자리는 비워 둔다.
        game_world.add_object(FrontGround(), 3)
        for sec in self.sections:
            cp = sec.get('checkpoint')
            if cp:
                x = M(cp['x'])
                lamp = Checkpoint(x, level.top_at(x).h, self.player)
                self.checkpoints[sec['id']] = lamp
                game_world.add_object(lamp, 1)
        for cover in covers:
            game_world.add_object(cover, 1)
        for sec in self.sections:
            for p in sec.get('platforms', []):
                game_world.add_object(Platform(M(p['x'][0]), M(p['x'][1]), M(p['height'])), 1)
            for p in sec.get('moving_platforms', []):
                game_world.add_object(MovingPlatform(M(p['x'][0]), M(p['x'][1]), M(p['height']),
                                                     p['range'], p['speed']), 1)
            for h in sec.get('hazards', []):
                game_world.add_object(Thorn(M(h['x']), h['range'], h['speed'], M(h['height'])), 1)
            for pk in sec.get('pickups', []):
                self.pickups.append([M(pk['x']), pk.get('count', 1)])

    # ---- 적 ----
    def spawn_enemies(self):
        """적을 세운다. 이미 지나간 체크포인트 앞의 적은 처치한 것으로 보고 다시 세우지 않는다."""
        spawned = []
        for sec in self.sections:
            for room in sec.get('rooms', []):
                for e in room['enemies']:
                    x = M(e['x'])
                    if level.checkpoint_x is not None and x < level.checkpoint_x:
                        continue
                    surface = level.top_at(x)
                    kwargs = {'shoot_interval': e['shoot_interval']} if 'shoot_interval' in e else {}
                    enemy = ENEMY_TYPES[e['type']](x, self.player, y=surface.h,
                                                   bounds=(surface.x0, surface.x1), **kwargs)
                    game_world.add_object(enemy, 1)
                    register_enemy(enemy)
                    enemy.stationary = sec['type'] == 'jump' or e.get('stationary', False)     # 점프 구간의 적은 제자리에 서 있는다
                    spawned.append(enemy)
                    if isinstance(enemy, HeavySoldier):
                        self.heavies.append(enemy)
                    if sec['id'] in self.checkpoints:
                        self.checkpoints[sec['id']].guards.append(enemy)      # 이 구간의 적을 다 잡아야 석등이 켜진다
        if any('boss' in sec for sec in self.sections):
            self.boss_room = BossRoom(self.player)
            game_world.add_object(self.boss_room, 1)
        return spawned

    def start_x(self):
        return level.checkpoint_x if level.checkpoint_x is not None else 0.0

    # ---- 시작 안내와 혼 구슬 지급 ----
    def update(self):
        px = self.player.x
        # 게임을 처음 시작할 때의 조작 안내 (화면 가운데, 게임이 멈추고 E 로 쪽을 넘긴다)
        hint_mode.show_pages_once('start', START_PAGES)
        if not self.player.dead and any(e.is_alive() and abs(e.x - px) <= M(HEAVY_HINT_RANGE_M) for e in self.heavies):
            hint_mode.show_pages_once('heavy', HEAVY_PAGES)      # 해골병사가 처음 보이면 한 번만
        for pickup in self.pickups[:]:
            if px >= pickup[0] - M(6.0):                      # 구간 입구에서 혼 구슬을 준다
                self.pickups.remove(pickup)
                for i in range(pickup[1]):
                    game_world.add_object(SoulOrb(px + M(1.0 + i * 0.8), self.player.y + 60.0, self.player), 2)

    def draw(self):
        pass

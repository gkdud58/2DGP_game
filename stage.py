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
from checkpoint import Checkpoint
from enemy import register_enemy
from hazard import Thorn
from heavy_soldier import HeavySoldier
import hint_mode
from terrain import Platform, MovingPlatform, PitCover
from soldier import Soldier
from soul_orb import SoulOrb
from vampire import Vampire

seen_hints = set()          # 이미 보여 준 안내 (죽어서 다시 시작해도 같은 안내를 또 띄우지 않는다. 새 게임을 시작하면 비운다)

ENEMY_TYPES = {'soldier': Soldier, 'archer': Archer, 'heavy': HeavySoldier, 'vampire': Vampire}
M = camera.meters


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
        for cover in covers:                                  # 구멍 덮개를 먼저 그리고, 그 위에 발판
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
        for sec in self.sections:
            cp = sec.get('checkpoint')
            if cp:
                x = M(cp['x'])
                lamp = Checkpoint(x, level.top_at(x).h, self.player)
                self.checkpoints[sec['id']] = lamp
                game_world.add_object(lamp, 1)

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
                    if sec['id'] in self.checkpoints:
                        self.checkpoints[sec['id']].guards.append(enemy)      # 이 구간의 적을 다 잡아야 석등이 켜진다
        if any('boss' in sec for sec in self.sections):
            self.boss_room = BossRoom(self.player)
            game_world.add_object(self.boss_room, 1)
        return spawned

    def start_x(self):
        return level.checkpoint_x if level.checkpoint_x is not None else 0.0

    # ---- 구간 안내와 혼 구슬 지급 ----
    def update(self):
        px = self.player.x
        for sec in self.sections:
            if M(sec['x'][0]) <= px < M(sec['x'][1]):
                if sec is not self.current:
                    self.current = sec
                    if sec['id'] not in seen_hints and sec.get('hint'):
                        seen_hints.add(sec['id'])
                        hint_mode.show(sec.get('name', ''), sec['hint'])      # 화면 가운데에 안내를 띄우고 게임을 멈춘다 (E 로 계속)
                break
        for pickup in self.pickups[:]:
            if px >= pickup[0] - M(6.0):                      # 구간 입구에서 혼 구슬을 준다
                self.pickups.remove(pickup)
                for i in range(pickup[1]):
                    game_world.add_object(SoulOrb(px + M(1.0 + i * 0.8), self.player.y + 60.0, self.player), 2)

    def draw(self):
        pass

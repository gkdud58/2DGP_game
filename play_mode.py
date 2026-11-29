import sys

from pico2d import *
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_t, SDLK_r, SDLK_n

import camera
import game_framework
import game_world
import level
from background import Background
from character import Character
from clone import Clone
from enemy import Dummy, register_enemy
from enemy_attack import EnemyOrb
from soldier import Soldier
from hud import SoulGauge, HeartBar, GameOverBanner

character = None
dummies = []                # 허수아비 (공격하지 않는 연습용)
soldiers = []               # 영혼 병사
SOLDIER_XS_M = (20, 32, 36)   # 연습장에서 병사가 서 있는 위치 (미터)


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_t:
            spawn_test_orb()          # 테스트용: 허수아비가 투사체를 쏜다 (패링 · 분신 확인용)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_r and character.dead:
            restart()                 # 쓰러졌을 때 R 로 다시 시작
        elif event.type == SDL_KEYDOWN and event.key == SDLK_n:
            spawn_soldiers()          # 테스트용: 병사를 다시 세운다
        else:
            character.handle_event(event)


def restart():
    """처음부터 다시 시작한다 (모드를 finish -> init 으로 다시 돌린다)."""
    game_framework.change_mode(sys.modules[__name__])


def spawn_soldiers():
    """[N] 살아 있는 병사가 없으면 연습장에 병사들을 다시 세운다."""
    global soldiers
    if any(s.is_alive() for s in soldiers):
        return
    soldiers = [Soldier(camera.meters(x), character) for x in SOLDIER_XS_M]
    for soldier in soldiers:
        game_world.add_object(soldier, 1)
        register_enemy(soldier)


def spawn_test_orb():
    """[T] 가장 가까운 살아 있는 허수아비가 분신(없으면 주인공) 쪽으로 투사체를 쏜다."""
    alive = [d for d in dummies if d.is_alive()]
    if not alive:
        return
    shooter = min(alive, key=lambda d: abs(d.x - character.x))
    target = Clone.current or character
    direction = 1 if target.x > shooter.x else -1
    game_world.add_object(EnemyOrb(shooter.x + direction * 30.0, 35.0, direction), 2)


def init():
    global character, dummies, soldiers
    camera.init()
    level.reset(-4.0, 60.0)         # 연습장: 평평한 바닥 하나
    level.build_ground()

    game_world.add_object(Background(), 0)

    character = Character()
    dummies = [Dummy(camera.meters(10), character)]        # 허수아비 (10m 지점, 연습용)
    for dummy in dummies:
        game_world.add_object(dummy, 1)
        register_enemy(dummy)
    soldiers = []
    game_world.add_object(character, 1)
    spawn_soldiers()
    game_world.add_collision_pair('player:soul', character, None)
    game_world.add_collision_pair('enemy_attack:player', None, character)

    game_world.add_object(SoulGauge(character), 3)
    game_world.add_object(HeartBar(character), 3)
    game_world.add_object(GameOverBanner(character), 3)


def pause():
    pass


def resume():
    pass


def finish():
    global character, dummies, soldiers
    game_world.clear()
    Clone.current = None              # 남아 있던 분신 참조를 지운다
    game_framework.slow_left = 0.0    # 슬로우 모션도 초기화
    character = None
    dummies = []
    soldiers = []


def update():
    game_world.update()
    game_world.handle_collisions()
    camera.follow(character.x)        # 카메라는 주인공을 따라간다


def render():
    clear_canvas()
    game_world.render()
    update_canvas()

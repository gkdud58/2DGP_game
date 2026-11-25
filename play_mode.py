from pico2d import *
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_t

import camera
import game_framework
import game_world
from background import Background
from character import Character
from clone import Clone
from enemy import Dummy, register_enemy
from enemy_attack import EnemyOrb
from hud import SoulGauge, SkillBar

character = None
dummies = []


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_t:
            spawn_test_orb()          # 테스트용: 허수아비가 투사체를 쏜다 (패링 · 분신 확인용)
        else:
            character.handle_event(event)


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
    global character, dummies
    camera.init()

    game_world.add_object(Background(), 0)

    character = Character()
    dummies = [Dummy(camera.meters(16), character), Dummy(camera.meters(29), character)]   # 허수아비 (16m, 29m 지점)
    for dummy in dummies:
        game_world.add_object(dummy, 1)
        register_enemy(dummy)
    game_world.add_object(character, 1)
    game_world.add_collision_pair('player:soul', character, None)
    game_world.add_collision_pair('enemy_attack:player', None, character)

    game_world.add_object(SoulGauge(character), 3)
    game_world.add_object(SkillBar(character), 3)


def pause():
    pass


def resume():
    pass


def finish():
    global character, dummies
    game_world.clear()
    character = None
    dummies = []


def update():
    game_world.update()
    game_world.handle_collisions()
    camera.follow(character.x)        # 카메라는 주인공을 따라간다


def render():
    clear_canvas()
    game_world.render()
    update_canvas()

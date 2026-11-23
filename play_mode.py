from pico2d import *
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE

import camera
import game_framework
import game_world
from background import Background
from character import Character
from enemy import Dummy, register_enemy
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
        else:
            character.handle_event(event)


def init():
    global character, dummies
    camera.init()

    game_world.add_object(Background(), 0)

    character = Character()
    dummies = [Dummy(500, character), Dummy(900, character)]   # 허수아비
    for dummy in dummies:
        game_world.add_object(dummy, 1)
        register_enemy(dummy)
    game_world.add_object(character, 1)
    game_world.add_collision_pair('player:soul', character, None)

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

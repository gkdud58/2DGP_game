import sys

from pico2d import *
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_r, SDLK_e

import camera
import game_framework
import bgm
import game_world
import level
from background import Background
from character import Character
from clone import Clone
from hud import SoulGauge, HeartBar, GameOverBanner, Notice, BossBar, EndingBanner
from stage import Stage

STAGE_PATH = 'Resources/map/stage1.json'

character = None
stage = None
key_block = 0.0            # 안내 창을 E 로 닫은 직후 잠깐 E 입력을 무시한다 (누른 채로 있어도 푸른 화염이 나가지 않게)


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            import pause_mode
            game_framework.push_mode(pause_mode)      # ESC: 일시정지 메뉴 (재개 · 설정 · 로비 · 종료)
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_r and (character.dead or ending()):
            restart()                 # 쓰러졌을 때 R 로 마지막 체크포인트에서(엔딩 뒤에는 처음부터) 다시 시작
        elif key_block > 0.0 and event.type == SDL_KEYDOWN and event.key == SDLK_e:
            continue
        else:
            character.handle_event(event)


def ending():
    return stage is not None and stage.boss_room is not None and stage.boss_room.won


def restart():
    """마지막 체크포인트에서 다시 시작한다 (모드를 finish -> init 으로 다시 돌린다. 체크포인트는 level 에 남아 있다)."""
    if ending():
        import stage as stage_module
        stage_module.seen_hints.clear()              # 엔딩 뒤 새로 시작하면 안내도 처음부터
    game_framework.change_mode(sys.modules[__name__])


def init():
    global character, stage
    camera.init()
    bgm.play()                        # 배경음악 (이미 재생 중이면 그대로 둔다)

    game_world.add_object(Background(), 0)

    character = Character()
    stage = Stage(STAGE_PATH, character)
    stage.build_terrain()                 # 바닥 · 발판 · 장애물 · 체크포인트 (주인공보다 먼저 갱신되어야 한다)
    start = stage.start_x()
    character.x = start
    character.y = level.top_at(start).h
    character.safe = (character.x, character.y)
    game_world.add_object(character, 1)
    stage.spawn_enemies()
    game_world.add_object(stage, 1)

    game_world.add_collision_pair('player:soul', character, None)
    game_world.add_collision_pair('enemy_attack:player', None, character)
    game_world.add_collision_pair('hazard:player', None, character)

    game_world.add_object(SoulGauge(character), 3)
    game_world.add_object(HeartBar(character), 3)
    game_world.add_object(Notice(), 3)
    if stage.boss_room is not None:
        game_world.add_object(BossBar(stage.boss_room), 3)
        game_world.add_object(EndingBanner(stage.boss_room), 3)
    game_world.add_object(GameOverBanner(character), 3)


def pause():
    pass


def resume():
    # 메뉴에 있는 동안 키를 뗐을 수 있으니 눌린 키를 비우고 다시 계산한다 (계속 달리는 것을 막는다)
    global key_block
    key_block = 0.5
    if character is not None:
        character.pressed_keys.clear()
        character.refresh_move()


def finish():
    global character, stage
    game_world.clear()
    Clone.current = None              # 남아 있던 분신 참조를 지운다
    game_framework.slow_left = 0.0    # 슬로우 모션도 초기화
    Notice.current = None
    camera.unlock()
    character = None
    stage = None


def update():
    global key_block
    key_block = max(0.0, key_block - game_framework.real_frame_time)
    game_world.update()
    game_world.handle_collisions()
    camera.follow(character.x)        # 카메라는 주인공을 따라간다


def render():
    clear_canvas()
    game_world.render()
    update_canvas()

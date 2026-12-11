import sys

from pico2d import *
from sdl2 import SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_r, SDLK_e, SDLK_1, SDLK_2, SDLK_3, SDLK_4, SDLK_5, SDLK_6, SDLK_7, SDLK_0, SDLK_p, SDL_GetModState, KMOD_CTRL

import camera
import cutscene
import game_framework
import bgm
import game_world
import level
import save_data
from background import Background
from character import Character, MAX_HP, MAX_SOULS
from clone import Clone
import ui
from hud import SoulGauge, HeartBar, GameOverBanner, BossBar, BossIntroLine, EndingBanner
from stage import Stage

STAGE_PATH = 'Resources/map/stage1.json'

character = None
stage = None
ending_banner = None
gameover_banner = None
death_scene_started = False
CHEAT_KEYS = (SDLK_1, SDLK_2, SDLK_3, SDLK_4, SDLK_5, SDLK_6, SDLK_7, SDLK_0)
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
        elif character.dead and gameover_banner is not None and event.type in ui.MOUSE_EVENTS:
            if gameover_banner.ready():              # 화면이 다 나온 뒤에 버튼을 누를 수 있다
                ui.handle_buttons(event, gameover_banner.buttons)
            if game_framework.stack[-1] is not sys.modules[__name__]:
                return
        elif ending() and ending_banner is not None and event.type in ui.MOUSE_EVENTS:
            if ending_banner.ready():                # 결과 화면이 다 나온 뒤에 [로비로 돌아가기] 를 누를 수 있다
                ui.handle_buttons(event, ending_banner.buttons)
            if game_framework.stack[-1] is not sys.modules[__name__]:
                return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_r and (character.dead or ending()):
            restart()                 # 쓰러졌을 때 R 로 마지막 체크포인트에서(엔딩 뒤에는 처음부터) 다시 시작
        elif event.type == SDL_KEYDOWN and event.key in CHEAT_KEYS and SDL_GetModState() & KMOD_CTRL:
            number = CHEAT_KEYS.index(event.key) + 1
            if number <= 6:
                warp_to_checkpoint(number)   # 개발용: Ctrl+1 ~ 6 으로 체크포인트 1 ~ 6 으로 간다
                return
            if number == 8:
                boss_to_last_hp()            # 개발용: Ctrl+0 으로 보스 체력을 1 로 만든다
                return
            warp_to_boss()                   # 개발용: Ctrl+7 로 보스방으로 바로 간다
        elif event.type == SDL_KEYDOWN and event.key == SDLK_p:
            cheat_clear()             # 개발용: P 로 게임을 클리어한 것으로 한다 (엔딩 화면)
        elif key_block > 0.0 and event.type == SDL_KEYDOWN and event.key == SDLK_e:
            continue
        else:
            character.handle_event(event)


def cheat_clear():
    """[개발용] P: 보스와 적을 모두 없애고 게임을 클리어한 것으로 한다. 엔딩 문구와 [로비로 돌아가기] 가 나온다."""
    room = stage.boss_room if stage is not None else None
    if room is None or room.state == 'WON' or character.dead:
        return
    from mob import Mob
    boss = room.boss
    if room.state == 'FIGHT' and boss.is_alive():
        boss.hp = 0
        boss.begin_dying()                                   # 보스전 중이면 진짜 승리 연출(흩어짐 -> 사슬 -> 줌인)을 보여 준다
        return
    boss.clear_minions()
    boss.state = 'DEAD'
    game_world.remove_collision_object(boss)
    game_world.remove_object(boss)
    for layer in game_world.world[1:3]:                      # 적과 날아다니는 공격을 모두 치운다
        for o in layer[:]:
            if isinstance(o, Mob) or type(o).__name__ in ('Fireball', 'ThunderStrike', 'BatRam', 'EnemyOrb', 'EnemyArrow', 'MeleeHit'):
                game_world.remove_object(o)
    room.on_boss_dead()


def warp_to_checkpoint(number):
    """[개발용] Ctrl+1 ~ 6: 그 번호의 체크포인트에서 다시 시작한 것처럼 이동한다.
    그 체크포인트가 켜진 상태이고, 앞에서 처치한 적은 다시 나오지 않으며, 체력과 혼 구슬이 가득 찬다."""
    if stage is None:
        return
    lamps = sorted(stage.checkpoints.values(), key=lambda lamp: lamp.x)
    if not 1 <= number <= len(lamps):
        return
    level.set_checkpoint(lamps[number - 1].x)
    restart()                                        # 체크포인트에서 다시 시작하는 것과 같은 과정
    character.hp = MAX_HP
    character.souls = MAX_SOULS


def warp_to_boss():
    """[개발용] Ctrl+1: 주인공을 보스방 입구 안쪽으로 옮긴다. 문이 닫히며 보스전이 시작된다.
    체력을 가득 채우고 혼 구슬도 가득 준다. 이미 보스전 중이거나 끝났으면 아무 일도 하지 않는다."""
    room = stage.boss_room if stage is not None else None
    if room is None or room.state != 'WAIT' or character.dead:
        return
    import boss
    character.x = camera.meters(boss.TRIGGER_M + 1.0)
    character.y = 0.0
    character.vy = 0.0
    character.safe = (character.x, 0.0)
    character.hp = MAX_HP
    character.souls = MAX_SOULS
    character.pressed_keys.clear()
    character.refresh_move()
    camera.x = character.x


def boss_to_last_hp():
    """[개발용] Ctrl+0: 보스 체력을 1 로 만든다 (한 대만 맞으면 쓰러진다). 보스전 전이면 보스방으로 먼저 간다."""
    room = stage.boss_room if stage is not None else None
    if room is None or character.dead:
        return
    warp_to_boss()
    if room.boss.is_alive():
        room.boss.hp = 1


def ending():
    return stage is not None and stage.boss_room is not None and stage.boss_room.won


def to_lobby():
    import pause_mode
    pause_mode.to_lobby()


def restart():
    """마지막 체크포인트에서 다시 시작한다 (모드를 finish -> init 으로 다시 돌린다. 체크포인트는 level 에 남아 있다)."""
    if ending():
        import hint_mode
        hint_mode.seen.clear()                       # 엔딩 뒤 새로 시작하면 안내도 처음부터
    game_framework.change_mode(sys.modules[__name__])


def init():
    global character, stage, ending_banner, gameover_banner, death_scene_started
    cutscene.reset()
    death_scene_started = False
    camera.init()
    bgm.play()                        # 배경음악 (이미 재생 중이면 그대로 둔다)

    game_world.add_object(Background(skip_front=True), 0)      # 맨 앞 바닥 층은 FrontGround 가 따로 그린다 (체크포인트보다 앞)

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
    if stage.boss_room is not None:
        game_world.add_object(BossBar(stage.boss_room), 3)
        game_world.add_object(BossIntroLine(stage.boss_room), 3)         # 보스 등장 연출의 대사
        ending_banner = EndingBanner(stage.boss_room)
        game_world.add_object(ending_banner, 3)
    gameover_banner = GameOverBanner(character)
    gameover_banner.set_actions(restart, game_framework.quit)       # [마지막 체크포인트] 와 [게임 종료]
    game_world.add_object(gameover_banner, 3)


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
    save_data.autosave()              # 게임을 끄거나 나갈 때 자동저장 (마지막 체크포인트 + 플레이 시간)
    global character, stage, ending_banner, gameover_banner
    game_world.clear()
    cutscene.reset()
    Clone.current = None              # 남아 있던 분신 참조를 지운다
    game_framework.slow_left = 0.0    # 슬로우 모션도 초기화
    camera.unlock()
    character = None
    stage = None
    ending_banner = None
    gameover_banner = None


def update():
    global key_block, death_scene_started
    key_block = max(0.0, key_block - game_framework.real_frame_time)
    save_data.play_time += game_framework.real_frame_time
    game_world.update()
    game_world.handle_collisions()
    if character.dead and not death_scene_started:
        death_scene_started = True
        save_data.deaths += 1                          # 쓰러진 횟수 (클리어 화면의 결과)
        save_data.autosave()
        room = stage.boss_room
        if room is not None and room.state == 'FIGHT':
            character.killed_by_boss = True        # 보스전 중에 쓰러지면 누구에게 맞았든(박쥐 등) 보스에게 진 것으로 본다
        if character.killed_by_boss and room is not None:
            room.begin_boss_kill()                 # 보스에게 쓰러짐: 사슬이 박히는 연출
    camera.follow(character.x)        # 카메라는 주인공을 따라간다


def render():
    clear_canvas()
    cutscene.render(game_world.world)         # 승리 연출 중에는 주인공에게 확대해서 그린다
    update_canvas()

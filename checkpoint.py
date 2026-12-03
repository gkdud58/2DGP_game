import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD

import camera
import game_framework
import level
import save_data
import sound
from character import MAX_HP
import hint_mode

DOT = 520 / 380               # 도트 한 칸의 월드 픽셀 수: 배경 그림과 같은 도트 크기로 보이게 한다
LAMP_W, LAMP_H = 24 * DOT, 42 * DOT    # 석등 그림 크기 (24x42 도트)
FLAME_HEIGHT = LAMP_H + 4.0   # 불꽃이 떠 있는 높이 (월드 픽셀): 화로 위


# 처음 체크포인트에 도착했을 때 보여 주는 안내 (E 로 쪽을 넘긴다)
HINT_PAGES = [
    {'art': 'intro', 'lines': [('체크포인트', 'gold'), ('체력이 회복되고 게임이 저장되는 구간입니다.', 'n')]},
    {'art': 'skip', 'lines': [('몬스터를 잡지 않고 체크포인트를 지나가면', 'n'), ('저장 X  ·  회복 X', 'red')]},
    {'art': 'clear', 'lines': [('몬스터를 모두 잡고 체크포인트를 지나가면', 'n'), ('저장 O  ·  회복 O', 'green')]},
]


class Checkpoint:
    """체크포인트 석등. 주인공이 지나가면 불이 켜지고, 그 자리가 저장된다 (체력도 가득 찬다).

    체력이 0이 되어 다시 시작하면 마지막으로 켠 석등에서 시작한다.
    석등이 있는 구간의 적(guards)을 모두 쓰러뜨려야 불이 켜진다.
    """
    lamp = None
    glow = None

    def __init__(self, x, height, player):
        if Checkpoint.lamp is None:
            Checkpoint.lamp = load_image('Resources/field/checkpoint.png')
            Checkpoint.glow = load_image('Resources/effect/soul_glow.png')
            SDL_SetTextureBlendMode(Checkpoint.glow.texture, SDL_BLENDMODE_ADD)
        self.x, self.h = x, height
        self.player = player
        self.age = 0.0
        self.guards = []                  # 이 구간의 적들. 모두 쓰러져야 켜진다
        self.lit = level.checkpoint_x is not None and level.checkpoint_x >= x     # 이미 켠 석등은 켜진 채로 시작

    def enemies_left(self):
        return sum(1 for e in self.guards if e.is_alive())

    def update(self):
        self.age += game_framework.frame_time
        if not self.player.dead and self.player.x >= self.x:
            # 처음으로 체크포인트에 도착했을 때 한 번 안내한다 (화면 가운데, E 로 넘어간다)
            hint_mode.show_pages_once('checkpoint', HINT_PAGES)
        if not self.lit and not self.player.dead and self.player.x >= self.x:
            if self.enemies_left() > 0:
                return                                    # 아직 못 켠다
            self.lit = True
            if level.checkpoint_x is None or self.x > level.checkpoint_x:
                level.set_checkpoint(self.x)
                save_data.autosave()                      # 불이 켜지는 순간 저장
            self.player.hp = MAX_HP
            sound.play('checkpoint')

    def draw(self):
        sx = camera.to_screen_x(self.x)
        if sx < -100 or sx > camera.canvas_w + 100:
            return
        scale = camera.scale
        Checkpoint.lamp.draw(sx, camera.to_screen_y(self.h + LAMP_H / 2), LAMP_W * scale, LAMP_H * scale)
        fy = camera.to_screen_y(self.h + FLAME_HEIGHT)
        glow = Checkpoint.glow
        if self.lit:
            pulse = 0.85 + 0.15 * math.sin(self.age * 7.0 + math.sin(self.age * 2.3) * 2.0)    # 불꽃이 일렁인다
            glow.opacify(0.8 * pulse)
            size = 110 * scale * pulse
            glow.draw(sx, fy, size, size)
            glow.opacify(1.0)
        else:
            glow.opacify(0.18)                               # 꺼진 석등은 희미한 빛
            glow.draw(sx, fy, 36 * scale, 36 * scale)
            glow.opacify(1.0)

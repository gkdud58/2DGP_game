import math

from pico2d import load_image
from sdl2 import SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD, SDL_SetTextureScaleMode, SDL_ScaleModeLinear

import camera
import game_framework
import level
import sound
from character import MAX_HP
import hint_mode

LAMP_W, LAMP_H = 48.0, 108.0   # 석등 그림 크기 (월드 픽셀). 32x72 도트를 1.5배로 (처음엔 32x64 였다)
FLAME_HEIGHT = 94.0           # 불꽃이 떠 있는 높이 (월드 픽셀): 화로 그릇 바로 위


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
            SDL_SetTextureScaleMode(Checkpoint.lamp.texture, SDL_ScaleModeLinear)    # 도트처럼 각지지 않고 부드럽게 보이도록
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
            hint_mode.show_once('checkpoint', ['체크포인트에 도착했습니다.',
                                               '이 구간의 적을 모두 쓰러뜨리면 불이 켜지고 저장됩니다.',
                                               '쓰러지면 마지막 체크포인트에서 다시 시작합니다.'])
        if not self.lit and not self.player.dead and self.player.x >= self.x:
            if self.enemies_left() > 0:
                return                                    # 아직 못 켠다
            self.lit = True
            if level.checkpoint_x is None or self.x > level.checkpoint_x:
                level.set_checkpoint(self.x)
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
            # 겹쳐 그려서 중심은 눈부시게 하얗고 바깥은 넓게 번지는 밝은 불빛 (가산 합성)
            for size, alpha in ((260, 0.22), (150, 0.34), (86, 0.42), (40, 0.50)):
                glow.opacify(min(1.0, alpha * pulse))
                glow.draw(sx, fy, size * scale * pulse, size * scale * pulse)
            glow.opacify(0.22 * pulse)                       # 돌기둥도 불빛을 받아 푸르게 밝아진다
            glow.draw(sx, camera.to_screen_y(self.h + LAMP_H * 0.55), 150 * scale, 190 * scale)
            glow.opacify(1.0)
        else:
            glow.opacify(0.18)                               # 꺼진 석등은 희미한 빛
            glow.draw(sx, fy, 36 * scale, 36 * scale)
            glow.opacify(1.0)

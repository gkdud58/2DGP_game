"""보스전이 끝날 때의 연출: 승리(VictoryScene)와 보스에게 쓰러졌을 때(BossKillScene).

승리 연출 (보스방에서 이어서, 글자 없음):
  1. 보스가 사망 애니메이션(보스 그림의 DEAD 줄)대로 점점 흩어진다 (3초). 보스와 주인공은 사슬로 이어져 있다.
  2. 주인공과의 사슬이 팽팽해졌다가 끊어진다. 주인공에게 줌인하며 주인공의 픽셀이 천천히 흩어져 사라진다 (8초).
  그 뒤 엔딩 문구.
보스에게 쓰러졌을 때(BossKillScene)는 보스와 주인공을 잇는 사슬이 점점 더 깊이 박힌다 (약 1.5초).

사슬은 배경과 같은 차분한 팔레트의 도트 그림(Resources/cutscene/, tools/make_chain_assets.py)이다. 번쩍이는 효과는 쓰지 않는다.
확대는 게임 장면을 한 장의 그림(렌더 타깃)에 그린 뒤 주인공 둘레를 잘라 크게 다시 그리는 방식이다.
"""
import ctypes
import math
import random

from sdl2 import (SDL_CreateTexture, SDL_DestroyTexture, SDL_SetRenderTarget, SDL_RenderClear, SDL_RenderCopy, SDL_Rect,
                  SDL_SetHint, SDL_GetHint, SDL_SetRenderDrawColor, SDL_SetTextureBlendMode, SDL_SetTextureAlphaMod,
                  SDL_RenderReadPixels, SDL_BLENDMODE_BLEND, SDL_PIXELFORMAT_RGBA8888, SDL_PIXELFORMAT_ABGR8888,
                  SDL_TEXTUREACCESS_TARGET)
from pico2d import pico2d as p2
from pico2d import load_image

import camera
import game_framework
import game_world
import sound
import ui

DIR = 'Resources/cutscene/'
ATTACK_TYPES = ('Fireball', 'ThunderStrike', 'BatRam', 'EnemyOrb', 'EnemyArrow', 'MeleeHit')

# ---- 승리 연출 시간표 (초) ----
T_BOSS = 3.0              # 1. 보스가 흩어지는 시간 (보스 사망 애니메이션 길이와 같다)
T_PLAYER = 8.0            # 2. 주인공 사슬이 끊기고 주인공이 흩어지는 시간

# ---- 화면 효과 상태 (play_mode.render 가 읽는다) ----
zoom = 1.0                # 1 이면 확대 없음
focus = (0.0, 0.0)        # 확대할 때 가운데에 둘 월드 위치 (x, 높이)
black = 0.0               # 화면을 덮는 어둠 (0~1)
red_flash = 0.0           # 보스에게 쓰러질 때 화면이 붉게 번쩍이는 정도
hide_hud = False          # True 면 HUD 를 그리지 않는다 (always_show 인 것만 그린다)
_target = None
_target_size = (0, 0)
_images = {}


def img(name):
    """연출용 그림을 한 번만 불러온다."""
    if name not in _images:
        _images[name] = load_image(DIR + name + '.png')
    return _images[name]


def reset():
    """연출 상태를 처음으로 되돌린다 (게임 장면을 새로 시작할 때)."""
    global zoom, focus, black, red_flash, hide_hud, _target
    zoom, focus, black, red_flash, hide_hud = 1.0, (0.0, 0.0), 0.0, 0.0, False
    if _target is not None:
        SDL_DestroyTexture(_target)
        _target = None


def ease(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


def clear_attacks():
    """날아다니는 적의 공격을 모두 치운다."""
    for layer in game_world.world[1:3]:
        for o in layer[:]:
            if type(o).__name__ in ATTACK_TYPES:
                game_world.remove_object(o)


def new_target(smooth):
    """화면 크기의 렌더 타깃 그림을 만든다. smooth=True 면 늘려 그릴 때 부드럽게 한다."""
    old = SDL_GetHint(b'SDL_RENDER_SCALE_QUALITY')
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', b'1' if smooth else b'0')
    tex = SDL_CreateTexture(p2.renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET, camera.canvas_w, camera.canvas_h)
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', old if old else b'0')
    SDL_SetTextureBlendMode(tex, SDL_BLENDMODE_BLEND)
    return tex


# ---------------------------------------------------------------- 화면 그리기 (확대 포함)
def render(world):
    """게임 장면을 그린다. zoom > 1 이면 장면을 한 장에 그린 뒤 focus 둘레를 잘라 크게 보여 준다."""
    global _target, _target_size
    w, h = camera.canvas_w, camera.canvas_h
    if zoom > 1.001:
        renderer = p2.renderer
        if _target is None or _target_size != (w, h):
            if _target is not None:
                SDL_DestroyTexture(_target)
            _target, _target_size = new_target(True), (w, h)
        SDL_SetRenderTarget(renderer, _target)
        SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255)
        SDL_RenderClear(renderer)
        for layer in world[:3]:
            for o in layer[:]:
                o.draw()
        SDL_SetRenderTarget(renderer, None)
        fx = camera.to_screen_x(focus[0])
        fy = h - camera.to_screen_y(focus[1])                           # 렌더 타깃은 위가 0
        sw, sh = w / zoom, h / zoom
        sx = max(0.0, min(w - sw, fx - sw / 2))
        sy = max(0.0, min(h - sh, fy - sh / 2))
        SDL_RenderCopy(renderer, _target, SDL_Rect(int(sx), int(sy), int(sw), int(sh)), None)
    else:
        for layer in world[:3]:
            for o in layer[:]:
                o.draw()
    if black > 0.0:
        ui.dim(black)
    if red_flash > 0.0:
        red = img('red')
        red.opacify(min(1.0, red_flash))
        red.draw(w / 2, h / 2, w, h)
        red.opacify(1.0)
    for o in world[3]:
        if hide_hud and not getattr(o, 'always_show', False):
            continue
        o.draw()


# ---------------------------------------------------------------- 사슬 그리기 (도트 그림)
def draw_chain(x1, y1, x2, y2, k=1.0, alpha=1.0, sag=0.0, reveal=1.0, shake=0.0, t=0.0):
    """(x1, y1) 에서 (x2, y2) 까지 이어진 사슬 (월드 좌표: x, 바닥에서의 높이). 정면 고리와 옆면 고리가 번갈아 이어진다.

    sag: 가운데가 처지는 정도 (월드 픽셀, 음수면 아래로). reveal: 앞에서부터 얼마나 그릴까 (0~1, 뻗어 나가는 모습).
    shake: 팽팽하게 떨리는 정도.
    """
    face, edge = img('link_face'), img('link_edge')
    sc = camera.scale
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    spacing = 13.0 * k
    n = max(1, int(dist * reveal / spacing))
    for i in range(n + 1):
        s = reveal * i / n
        px = x1 + dx * s
        py = y1 + dy * s + sag * 4 * s * (1 - s)
        if shake:
            py += shake * math.sin(t * 43.0 + i * 2.1)
            px += shake * 0.5 * math.sin(t * 37.0 + i * 1.3)
        angle = math.atan2(dy + sag * 4 * (1 - 2 * s), dx)
        image, iw, ih = (face, 20, 12) if i % 2 == 0 else (edge, 12, 8)
        image.opacify(alpha)
        image.composite_draw(angle, '', camera.to_screen_x(px), camera.to_screen_y(py), iw * k * sc, ih * k * sc)
    face.opacify(1.0)
    edge.opacify(1.0)


def draw_cuff(x, y, size, alpha=1.0):
    cuff = img('shackle')
    cuff.opacify(alpha)
    cuff.draw(camera.to_screen_x(x), camera.to_screen_y(y), size * camera.scale, size * camera.scale)
    cuff.opacify(1.0)


class Shards:
    """끊긴 사슬 조각들: 사방으로 튀었다가 아래로 떨어지며 사라진다."""

    def __init__(self):
        self.items = []       # [x, y, vx, vy, angle, spin, life, max_life, size, frame]

    def shatter(self, x1, y1, x2, y2, sag=0.0, k=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(2, int(dist / (24.0 * k)))
        for i in range(n + 1):
            s = i / n
            px, py = x1 + (x2 - x1) * s, y1 + (y2 - y1) * s + sag * 4 * s * (1 - s)
            lf = random.uniform(0.9, 1.6)
            self.items.append([px, py, random.uniform(-70, 70), random.uniform(10, 110), random.uniform(0, math.tau),
                               random.uniform(-7, 7), lf, lf, random.uniform(12, 17) * k, random.randrange(4)])

    def update(self):
        dt = game_framework.real_frame_time
        for d in self.items:
            d[3] -= 480.0 * dt                                                  # 중력
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[4] += d[5] * dt
            d[6] -= dt
        self.items = [d for d in self.items if d[6] > 0 and d[1] > -20]

    def draw(self):
        sheet = img('shards')
        sc = camera.scale
        for x, y, vx, vy, angle, spin, life, max_life, size, frame in self.items:
            sheet.opacify(min(1.0, life / max_life * 2.0))
            sheet.clip_composite_draw(frame * 12, 0, 12, 12, angle, '', camera.to_screen_x(x), camera.to_screen_y(y), size * sc, size * sc)
        sheet.opacify(1.0)


# ---------------------------------------------------------------- 주인공 픽셀 흩어짐
class PixelScatter:
    """주인공의 모습을 한 장의 그림으로 찍어 두고, 작은 픽셀 덩어리로 나눠 시간차를 두고 천천히 흩어지게 한다.

    위쪽 덩어리부터 흩어지기 시작하고, 덩어리마다 위 · 옆으로 조금씩 떠오르며 옅어진다.
    """
    BLOCK_DOTS = 2            # 덩어리 하나가 주인공 그림 도트 몇 칸인가

    def __init__(self, player):
        from character import SPRITE_SCALE
        self.player = player
        self.tex = new_target(False)
        renderer = p2.renderer
        w, h = camera.canvas_w, camera.canvas_h
        SDL_SetRenderTarget(renderer, self.tex)
        SDL_SetRenderDrawColor(renderer, 0, 0, 0, 0)
        SDL_RenderClear(renderer)
        player.fade = 1.0
        player.draw()                                                           # 지금 모습을 투명한 바탕에 그려 둔다
        buf = ctypes.create_string_buffer(w * h * 4)
        SDL_RenderReadPixels(renderer, None, SDL_PIXELFORMAT_ABGR8888, buf, w * 4)
        SDL_SetRenderTarget(renderer, None)
        player.fade = 0.0                                                       # 진짜 주인공은 숨기고 덩어리들만 그린다
        data = buf.raw
        self.bs = max(2, int(SPRITE_SCALE * camera.scale * self.BLOCK_DOTS))
        left = int(camera.to_screen_x(player.x - 80))
        right = int(camera.to_screen_x(player.x + 80))
        feet = h - camera.to_screen_y(player.y)                                 # 발의 화면 y (위가 0)
        top = int(feet - (player.BODY_HEIGHT + 70) * camera.scale)
        bottom = int(feet + 20 * camera.scale)
        left, top = max(0, left), max(0, top)
        right, bottom = min(w, right), min(h, bottom)
        ox, oy = camera.to_screen_x(player.x), feet
        rnd = random.Random(5)
        self.blocks = []                                                        # [원본 x, y, 기준에서의 떨어진 거리 x, y, 시작 지연, 올라갈 높이, 옆으로 흐를 거리]
        span = max(1, bottom - top)
        for by in range(top, bottom, self.bs):
            for bx in range(left, right, self.bs):
                if not any(data[((y * w) + x) * 4 + 3] > 16
                           for y in range(by, min(h, by + self.bs), 2) for x in range(bx, min(w, bx + self.bs), 2)):
                    continue                                                    # 투명한 곳은 건너뛴다
                height = 1.0 - (by - top) / span                                # 위쪽일수록 1
                delay = (1.0 - height) * 0.45 + rnd.random() * 0.30             # 위쪽이 먼저, 조금씩 무작위
                self.blocks.append((bx, by, bx - ox, by - oy, delay, rnd.uniform(30, 110), rnd.uniform(-45, 45)))

    def draw(self, progress):
        """progress 0 -> 1: 점점 흩어진다."""
        renderer = p2.renderer
        sc = camera.scale
        ox = camera.to_screen_x(self.player.x)
        feet = camera.canvas_h - camera.to_screen_y(self.player.y)
        bs = self.bs
        for bx, by, rx, ry, delay, lift, drift in self.blocks:
            local = (progress * 1.45 - delay) / 0.55                            # 덩어리마다 시작 시각이 다르다
            if local >= 1.0:
                continue
            local = max(0.0, local)
            move = local * local * (3 - 2 * local)
            SDL_SetTextureAlphaMod(self.tex, int(255 * (1.0 - local)))
            SDL_RenderCopy(renderer, self.tex, SDL_Rect(bx, by, bs, bs),
                           SDL_Rect(int(ox + rx + drift * sc * move), int(feet + ry - lift * sc * move), bs, bs))
        SDL_SetTextureAlphaMod(self.tex, 255)

    def destroy(self):
        SDL_DestroyTexture(self.tex)


# ---------------------------------------------------------------- 승리
class VictoryScene:
    """보스를 쓰러뜨린 뒤의 연출 (보스방에서 이어진다): 보스가 흩어짐 -> 주인공 사슬이 끊김 -> 줌인하며 주인공이 흩어짐 -> 엔딩 문구."""
    SNAP_AT = 2.8              # 2 단계에서 주인공 사슬이 끊기는 시각 (단계 시작 기준)
    TIGHT_TIME = 1.6           # 끊기기 전에 팽팽해지는 시간
    ZOOM_AT, ZOOM_TIME, ZOOM_TO = 3.2, 3.2, 2.7
    SCATTER_AT, SCATTER_TIME = 3.8, 3.6
    BLACK_AT = 5.8

    def __init__(self, room, boss, body_center, player):
        global hide_hud
        self.room, self.player = room, player
        self.t = 0.0
        self.anchor = (boss.x, boss.y + body_center)
        self.shards = Shards()
        game_world.add_object(self.shards, 2)
        clear_attacks()
        self.end_at = T_BOSS + T_PLAYER
        self.snapped = False
        self.snap_t = 0.0
        self.finished = False
        self.scatter = None
        player.frozen = True
        player.victory = True
        player.pressed_keys.clear()
        player.refresh_move()
        hide_hud = True

    def player_center(self):
        p = self.player
        return p.x, p.y + p.BODY_HEIGHT * 0.45

    def update(self):
        global zoom, focus, black
        dt = game_framework.real_frame_time
        self.t += dt
        local = self.t - T_BOSS                                                   # 2 단계 시작 기준 시간
        ax, ay = self.anchor
        if local >= self.SNAP_AT and not self.snapped:                           # 주인공과의 사슬이 끊긴다
            self.snapped = True
            self.snap_t = self.t
            sound.play('chain_break')
            px, py = self.player_center()
            self.shards.shatter(ax, ay, px, py, sag=-10.0, k=1.1)
        if local < 0.0:
            return
        px, py = self.player_center()
        if local >= self.ZOOM_AT:                                                 # 주인공에게 확대
            zoom = 1.0 + (self.ZOOM_TO - 1.0) * ease((local - self.ZOOM_AT) / self.ZOOM_TIME)
            focus = (px, py)
            if camera.locked:                                                      # 카메라도 주인공 쪽으로 천천히
                camera.lock_x += (self.player.x - camera.lock_x) * min(1.0, 3.0 * dt)
        if local >= self.SCATTER_AT and self.scatter is None:
            self.scatter = PixelScatter(self.player)
        black = 0.92 * ease((local - self.BLACK_AT) / (T_PLAYER - self.BLACK_AT))
        if self.t >= self.end_at and not self.finished:
            self.finished = True
            self.room.finish_victory()                                             # 엔딩 문구로

    def draw(self):
        t = self.t
        local = t - T_BOSS
        ax, ay = self.anchor
        link_in = ease(t / 0.6)
        if not self.snapped:                                                       # 주인공과 이어진 사슬
            px, py = self.player_center()
            tight = ease((local - (self.SNAP_AT - self.TIGHT_TIME)) / self.TIGHT_TIME) if local > 0 else 0.0
            draw_chain(ax, ay, px, py, 1.0, 1.0, -48.0 * (1.0 - tight), link_in, 4.0 * tight, t)
            draw_cuff(ax, ay, 22, link_in)
            draw_cuff(px, py, 24, link_in)
        else:                                                                      # 끊긴 뒤 족쇄가 옅어지며 떨어진다
            a = max(0.0, 1.0 - (t - self.snap_t) / 0.5)
            if a > 0:
                draw_cuff(ax, ay, 22, a)
                px, py = self.player_center()
                draw_cuff(px, py, 24, a)
        if self.scatter is not None:
            self.scatter.draw(max(0.0, min(1.0, (local - self.SCATTER_AT) / self.SCATTER_TIME)))


# ---------------------------------------------------------------- 보스에게 쓰러짐
class BossKillScene:
    """보스의 공격에 쓰러졌을 때: 보스와 주인공을 잇는 사슬이 날아와 박히고, 쿵쿵 세 번 더 깊이 박힌다. 약 1.5초."""
    LENGTH = 1.5
    THUMPS = (0.30, 0.65, 1.0)
    OFFSETS = ((0.0, 0.0), (-38.0, 30.0), (36.0, -26.0))        # 사슬이 늘어날 때 보스 쪽에서 갈라지는 자리

    def __init__(self, boss, body_center, player):
        self.boss, self.body_center, self.player = boss, body_center, player
        self.t = 0.0
        self.hits = 0
        self.last_hit = -9.0
        clear_attacks()

    def anchor(self):
        return self.boss.x, self.boss.y + self.body_center

    def player_center(self):
        return self.player.x, self.player.y + self.player.BODY_HEIGHT * 0.45

    def update(self):
        global red_flash
        dt = game_framework.real_frame_time
        self.t += dt
        red_flash = max(0.0, red_flash - dt * 2.2)
        while self.hits < len(self.THUMPS) and self.t >= self.THUMPS[self.hits]:
            self.hits += 1
            self.last_hit = self.t
            red_flash = 0.12
            sound.play('hurt')
            sound.play('block')

    def draw(self):
        ax, ay = self.anchor()
        px, py = self.player_center()
        t = self.t
        dx, dy = ax - px, ay - py
        dist = math.hypot(dx, dy) or 1.0
        ux, uy = dx / dist, dy / dist                                        # 주인공에서 보스 쪽을 가리키는 방향
        reveal = ease(t / 0.25)
        depth = (0.0, 0.3, 0.6, 0.9)[min(3, self.hits)]                      # 맞을 때마다 몸 속으로 더 박힌다
        end_x = px + ux * (26.0 * (1.0 - depth))
        end_y = py + uy * (26.0 * (1.0 - depth))
        shake = 7.0 * math.exp(-(t - self.last_hit) * 9.0) if self.hits else 0.0
        for i in range(min(max(1, self.hits), len(self.OFFSETS))):
            ox, oy = self.OFFSETS[i]
            draw_chain(ax + ox, ay + oy, end_x, end_y + oy * 0.2, 0.9 + 0.15 * self.hits, 1.0,
                       -14.0 * (1.0 - reveal), reveal, shake, t)
        if reveal >= 1.0:                                                    # 박힌 끝의 족쇄
            draw_cuff(end_x, end_y, 22 + 4 * self.hits)

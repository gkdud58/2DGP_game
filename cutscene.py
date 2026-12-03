"""보스전이 끝날 때의 연출: 승리(VictoryScene)와 보스에게 쓰러졌을 때(BossKillScene).

- 승리: 보스가 흩어지고 → 보스와 연결된 병사들의 사슬이 끊기며 병사들이 소멸 → 주인공의 사슬도 끊김
        → 주인공에게 확대(줌인)되며 천천히 소멸 → 엔딩 문구. (연출 중에는 글자가 나오지 않는다)
- 보스에게 쓰러짐: 보스와 주인공을 잇는 사슬이 점점 더 깊이 박힌다 (오래 끌지 않는다: 약 1.5초).

사슬은 이 연출에서만 그려진다(평소의 보호막 조각과는 별개). 그림은 hint_art 의 도형(둥근 사각형 · 원)으로 조립한다.
확대는 게임 장면을 한 장의 그림(렌더 타깃)에 그린 뒤, 주인공 둘레만 잘라 크게 다시 그리는 방식이다.
"""
import math
import random

from sdl2 import (SDL_CreateTexture, SDL_DestroyTexture, SDL_SetRenderTarget, SDL_RenderClear, SDL_RenderCopy, SDL_Rect,
                  SDL_SetHint, SDL_GetHint, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET)
from pico2d import pico2d as p2

import camera
import game_framework
import game_world
import hint_art
import sound
import ui

STEEL = (176, 166, 204)
STEEL_LIGHT = (222, 214, 242)
LINK_DARK = (26, 20, 44)
GLOW = (150, 96, 230)
MOTE_COLORS = ((170, 120, 255), (120, 90, 220), (230, 210, 255), (90, 70, 170))
ATTACK_TYPES = ('Fireball', 'ThunderStrike', 'BatRam', 'EnemyOrb', 'EnemyArrow', 'MeleeHit')

# ---- 화면 효과 상태 (play_mode.render 가 읽는다) ----
zoom = 1.0                # 1 이면 확대 없음
focus = (0.0, 0.0)        # 확대할 때 가운데에 둘 월드 위치 (x, 높이)
black = 0.0               # 화면을 덮는 어둠 (0~1)
flash = 0.0               # 흰 번쩍임
red_flash = 0.0           # 붉은 번쩍임
hide_hud = False          # True 면 HUD(체력 · 혼 게이지 · 보스 체력바)를 그리지 않는다 (always_show 인 것만 그린다)
_target = None
_target_size = (0, 0)


def reset():
    """연출 상태를 처음으로 되돌린다 (게임 장면을 새로 시작할 때)."""
    global zoom, focus, black, flash, red_flash, hide_hud, _target
    zoom, focus, black, flash, red_flash, hide_hud = 1.0, (0.0, 0.0), 0.0, 0.0, 0.0, False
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
            old = SDL_GetHint(b'SDL_RENDER_SCALE_QUALITY')
            SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', b'1')               # 늘려 그릴 때 부드럽게
            _target = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET, w, h)
            SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', old if old else b'0')
            _target_size = (w, h)
        SDL_SetRenderTarget(renderer, _target)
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
    if flash > 0.0:
        hint_art.shape('rrect', w / 2, h / 2, w, h, (255, 255, 255), alpha=min(1.0, flash))
    if red_flash > 0.0:
        hint_art.shape('rrect', w / 2, h / 2, w, h, (255, 40, 50), alpha=min(1.0, red_flash))
    for o in world[3]:
        if hide_hud and not getattr(o, 'always_show', False):
            continue
        o.draw()


# ---------------------------------------------------------------- 사슬 그리기
def draw_chain(x1, y1, x2, y2, k=1.0, alpha=1.0, sag=0.0, reveal=1.0, shake=0.0, t=0.0):
    """(x1, y1) 에서 (x2, y2) 까지 이어진 사슬 (월드 좌표: x, 바닥에서의 높이). 고리가 번갈아 정면 · 옆면으로 보인다.

    sag: 가운데가 처지는 정도 (월드 픽셀, 음수면 아래로). reveal: 앞에서부터 얼마나 그릴까 (0~1, 뻗어 나가는 모습).
    shake: 팽팽하게 떨리는 정도.
    """
    hint_art.load()
    sc = camera.scale
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    spacing = 11.0 * k
    n = max(1, int(dist * reveal / spacing))
    for i in range(n + 1):
        s = reveal * i / n
        px = x1 + dx * s
        py = y1 + dy * s + sag * 4 * s * (1 - s)
        if shake:
            py += shake * math.sin(t * 43.0 + i * 2.1)
            px += shake * 0.5 * math.sin(t * 37.0 + i * 1.3)
        angle = math.atan2(dy + sag * 4 * (1 - 2 * s), dx)
        sx, sy = camera.to_screen_x(px), camera.to_screen_y(py)
        if i == 0:
            hint_art.shape('circle', sx, sy, 22 * k * sc, 22 * k * sc, GLOW, alpha=0.30 * alpha)     # 연결 끝의 빛
        if i % 2 == 0:                                                          # 정면 고리: 가운데가 뚫려 보인다
            hint_art.shape('rrect', sx, sy, 19 * k * sc, 12 * k * sc, LINK_DARK, angle, alpha)
            hint_art.shape('rrect', sx, sy, 16 * k * sc, 9 * k * sc, STEEL, angle, alpha)
            hint_art.shape('rrect', sx, sy, 8 * k * sc, 3.5 * k * sc, LINK_DARK, angle, alpha)
        else:                                                                   # 옆면 고리
            hint_art.shape('rrect', sx, sy, 12 * k * sc, 8 * k * sc, LINK_DARK, angle, alpha)
            hint_art.shape('rrect', sx, sy, 10 * k * sc, 5.5 * k * sc, STEEL_LIGHT, angle, alpha)


# ---------------------------------------------------------------- 입자와 파편
class Effects:
    """흩어지는 입자(motes)와 사슬 파편(debris). 월드 좌표로 움직이고 서서히 사라진다."""

    def __init__(self):
        self.motes = []       # [x, y, vx, vy, life, max_life, size, color]
        self.debris = []      # [x, y, vx, vy, angle, spin, life, max_life, size]

    def emit(self, x, y, n=1, spread=30.0, rise=40.0, size=(3.0, 7.0), life=(0.7, 1.5), colors=MOTE_COLORS):
        for _ in range(n):
            lf = random.uniform(*life)
            self.motes.append([x + random.uniform(-spread, spread), y + random.uniform(-spread, spread) * 0.7,
                               random.uniform(-20, 20), random.uniform(0.3, 1.0) * rise, lf, lf,
                               random.uniform(*size), random.choice(colors)])

    def shatter(self, x1, y1, x2, y2, sag=0.0, k=1.0):
        """사슬이 끊겨 고리들이 사방으로 흩어진다."""
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(2, int(dist / (22.0 * k)))
        for i in range(n + 1):
            s = i / n
            px, py = x1 + (x2 - x1) * s, y1 + (y2 - y1) * s + sag * 4 * s * (1 - s)
            lf = random.uniform(0.7, 1.2)
            self.debris.append([px, py, random.uniform(-90, 90), random.uniform(20, 150), random.uniform(0, math.tau),
                                random.uniform(-9, 9), lf, lf, 12.0 * k])
        self.emit((x1 + x2) / 2, (y1 + y2) / 2, 6, spread=max(10.0, dist * 0.3), rise=30.0)

    def update(self):
        dt = game_framework.real_frame_time
        for m in self.motes:
            m[0] += m[2] * dt
            m[1] += m[3] * dt
            m[4] -= dt
        self.motes = [m for m in self.motes if m[4] > 0]
        for d in self.debris:
            d[3] -= 520.0 * dt                                                  # 중력
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[4] += d[5] * dt
            d[6] -= dt
        self.debris = [d for d in self.debris if d[6] > 0]

    def draw(self):
        hint_art.load()
        sc = camera.scale
        for x, y, vx, vy, life, max_life, size, color in self.motes:
            f = life / max_life
            s = size * sc * (0.4 + 0.6 * f)
            hint_art.shape('circle', camera.to_screen_x(x), camera.to_screen_y(y), s, s, color, alpha=min(1.0, f * 1.4))
        for x, y, vx, vy, angle, spin, life, max_life, size in self.debris:
            f = life / max_life
            hint_art.shape('rrect', camera.to_screen_x(x), camera.to_screen_y(y), size * sc, size * 0.6 * sc, STEEL, angle, f)


# ---------------------------------------------------------------- 승리
class VictoryScene:
    """보스를 쓰러뜨린 뒤의 연출. 시간 순서:

    0 ~ BOSS_TIME        보스가 흩어진다 (보스 그림은 Necromancer.draw 가 그린다). 보스와 병사 · 주인공이 사슬로 이어져 있다.
    BREAK_START 부터      병사들의 사슬이 하나씩 끊기고, 끊긴 병사는 소멸한다.
    snap_at              주인공과의 사슬이 팽팽해졌다가 끊긴다.
    그 뒤                 주인공에게 확대하며 주인공이 천천히 소멸하고, 화면이 어두워진다. 끝나면 엔딩 문구.
    """
    BOSS_TIME = 1.6
    LINK_TIME = 0.5            # 사슬이 뻗어 나가는 시간
    BREAK_START = 1.9
    BREAK_GAP = 0.45
    DISSOLVE_TIME = 0.9
    TENSION = 0.9              # 주인공 사슬이 팽팽해지는 시간
    ZOOM_TIME = 2.6
    ZOOM_TO = 2.7
    FADE_TIME = 2.6

    def __init__(self, room, boss, body_center, player):
        global hide_hud
        self.room, self.player = room, player
        self.t = 0.0
        self.anchor = (boss.x, boss.y + body_center)
        self.fx = Effects()
        game_world.add_object(self.fx, 2)
        clear_attacks()
        alive = [m for m in boss.minions if m.state != 'DEAD']
        alive.sort(key=lambda m: abs(m.x - boss.x))
        boss.minions = []
        self.links = []
        for i, m in enumerate(alive):
            game_world.remove_collision_object(m)                 # 더 이상 맞지도 때리지도 않는다
            m.set_state('IDLE')
            m.frozen = True
            self.links.append({'m': m, 'break_at': self.BREAK_START + i * self.BREAK_GAP, 'broken': False, 't0': 0.0})
        last = self.BREAK_START + max(0, len(alive) - 1) * self.BREAK_GAP
        self.snap_at = last + (self.DISSOLVE_TIME * 0.5 if alive else 0.0) + self.TENSION + (0.3 if alive else 0.0)
        self.zoom_start = self.snap_at + 0.15
        self.fade_start = self.snap_at + 0.7
        self.end_at = self.fade_start + self.FADE_TIME + 0.4
        self.snapped = False
        self.finished = False
        self.orb = 1.0
        player.frozen = True
        player.victory = True
        player.pressed_keys.clear()
        player.refresh_move()
        hide_hud = True

    def player_center(self):
        p = self.player
        return p.x, p.y + p.BODY_HEIGHT * 0.45

    def update(self):
        global zoom, focus, black, flash
        dt = game_framework.real_frame_time
        self.t += dt
        t = self.t
        ax, ay = self.anchor
        if t < self.BOSS_TIME + 0.3:                                              # 보스가 흩어지며 입자가 피어오른다
            self.fx.emit(ax + random.uniform(-45, 45), ay + random.uniform(-70, 65), 2, spread=8.0, rise=60.0,
                         size=(3.0, 8.0))
        for link in self.links:
            m = link['m']
            if not link['broken'] and t >= link['break_at']:
                link['broken'] = True
                link['t0'] = t
                sound.play('chain_break')
                self.fx.shatter(ax, ay, m.x, m.y + m.HEIGHT / 2, sag=-30.0)
            if link['broken']:
                m.fade = max(0.0, 1.0 - (t - link['t0']) / self.DISSOLVE_TIME)
                if m.fade > 0.0:
                    self.fx.emit(m.x, m.y + m.HEIGHT / 2, 1, spread=14.0, rise=45.0, size=(3.0, 6.0))
                elif not link.get('gone'):
                    link['gone'] = True
                    game_world.remove_object(m)
        if not self.snapped and t >= self.snap_at:                                # 주인공과의 사슬이 끊긴다
            self.snapped = True
            sound.play('chain_break')
            sound.play('explosion')
            px, py = self.player_center()
            self.fx.shatter(ax, ay, px, py, sag=-10.0, k=1.2)
            flash = 0.8
        flash = max(0.0, flash - dt * 2.5)
        if self.snapped:
            self.orb = max(0.0, self.orb - dt * 2.0)
        px, py = self.player_center()
        if t >= self.zoom_start:                                                  # 주인공에게 확대
            a = ease((t - self.zoom_start) / self.ZOOM_TIME)
            zoom = 1.0 + (self.ZOOM_TO - 1.0) * a
            focus = (px, py)
            if camera.locked:                                                      # 카메라도 주인공 쪽으로 천천히
                camera.lock_x += (self.player.x - camera.lock_x) * min(1.0, 3.0 * dt)
        if t >= self.fade_start:                                                  # 주인공이 천천히 소멸
            a = (t - self.fade_start) / self.FADE_TIME
            self.player.fade = max(0.0, 1.0 - ease(a))
            if a < 1.0:
                self.fx.emit(px, py + random.uniform(-30, 30), 2, spread=14.0, rise=55.0, size=(3.0, 7.0),
                             colors=((150, 200, 255), (210, 235, 255), (120, 160, 240)))
            black = 0.9 * ease((t - (self.fade_start + self.FADE_TIME * 0.45)) / (self.FADE_TIME * 0.55 + 0.3))
        if t >= self.end_at and not self.finished:
            self.finished = True
            self.room.finish_victory()                                             # 엔딩 문구로

    def draw(self):
        t = self.t
        ax, ay = self.anchor
        link_in = ease(t / self.LINK_TIME)
        orb = self.orb * ease((t - 0.5) / 1.0)                                      # 보스가 흩어지는 동안 서서히 드러난다
        if orb > 0.0:                                                              # 사슬이 모인 자리의 보랏빛 핵
            pulse = 0.85 + 0.15 * math.sin(t * 9.0)
            size = 70 * pulse * orb * camera.scale
            hint_art.shape('circle', camera.to_screen_x(ax), camera.to_screen_y(ay), size * 1.8, size * 1.8, GLOW, alpha=0.22 * orb)
            hint_art.shape('circle', camera.to_screen_x(ax), camera.to_screen_y(ay), size, size, (190, 150, 255), alpha=0.6 * orb)
            hint_art.shape('circle', camera.to_screen_x(ax), camera.to_screen_y(ay), size * 0.45, size * 0.45, (255, 245, 255), alpha=0.9 * orb)
        for link in self.links:
            if link['broken']:
                continue
            m = link['m']
            near = max(0.0, 1.0 - (link['break_at'] - t) / 0.35) if t < link['break_at'] else 0.0
            draw_chain(ax, ay, m.x, m.y + m.HEIGHT / 2, 0.9, 1.0, -30.0, link_in, 2.5 * near, t)
        if not self.snapped:
            px, py = self.player_center()
            tight = ease((t - (self.snap_at - self.TENSION)) / self.TENSION)        # 끊기기 직전에 팽팽해진다
            draw_chain(ax, ay, px, py, 1.25, 1.0, -45.0 * (1.0 - tight), link_in, 4.0 * tight, t)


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
        self.fx = Effects()
        game_world.add_object(self.fx, 2)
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
            red_flash = 0.20
            sound.play('hurt')
            sound.play('block')
            px, py = self.player_center()
            self.fx.emit(px, py, 8, spread=16.0, rise=50.0, size=(3.0, 7.0), colors=((255, 90, 110), (200, 60, 120), (255, 200, 210)))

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
        count = max(1, self.hits)
        for i in range(min(count, len(self.OFFSETS))):
            ox, oy = self.OFFSETS[i]
            draw_chain(ax + ox, ay + oy, end_x, end_y + oy * 0.2, 1.0 + 0.25 * self.hits, 1.0,
                       -14.0 * (1.0 - reveal) , reveal, shake, t)
            if reveal >= 1.0:                                                # 박힌 끝의 뾰족한 촉
                a = math.atan2(-(dy + oy), -(dx + ox))
                hint_art.shape('tri', camera.to_screen_x(end_x), camera.to_screen_y(end_y), 16 * camera.scale, 26 * camera.scale,
                               STEEL_LIGHT, a - math.pi / 2)
        if self.hits:
            pulse = max(0.0, 1.0 - (t - self.last_hit) * 4.0)
            size = (40 + 40 * pulse) * camera.scale
            hint_art.shape('circle', camera.to_screen_x(px), camera.to_screen_y(py), size, size, (255, 70, 100), alpha=0.35 * pulse)

"""보스전이 끝날 때의 연출: 승리(VictoryScene)와 보스에게 쓰러졌을 때(BossKillScene).

승리 연출은 장면 세 개가 '휙' 넘어가는 카메라 전환으로 이어진다 (모두 도트 그림으로 그린다):
  1. 보스방 (3초)      보스가 사망 애니메이션(보스 그림의 DEAD 줄)대로 흩어진다. 보스와 이어진 사슬이 화면 밖 멀리까지 뻗어 있다.
  2. 숲 (6초)          안 보이던 곳: 보스와 멀리까지 사슬로 이어진 잡몹(해골병사 · 병사 둘 · 흡혈귀)의 사슬이 하나씩 끊기고 소멸한다.
  3. 보스방 (8초)      카메라가 다시 보스방으로 넘어온다. 주인공과의 사슬이 끊기고, 주인공에게 줌인하며 주인공이 천천히 소멸한다.
  그 뒤 엔딩 문구. (연출 중에는 글자가 나오지 않는다)

보스에게 쓰러졌을 때(BossKillScene)는 보스와 주인공을 잇는 사슬이 점점 더 깊이 박힌다 (약 1.5초).

그림은 Resources/cutscene/ (tools/make_chain_assets.py 로 만든 사슬 · 족쇄 · 파편 · 혼불 · 불꽃)과 기존 그림들을 쓴다.
확대와 카메라 전환은 장면을 한 장의 그림(렌더 타깃)에 그린 뒤 잘라서 / 밀어서 다시 그리는 방식이다.
"""
import math
import random

from sdl2 import (SDL_CreateTexture, SDL_DestroyTexture, SDL_SetRenderTarget, SDL_RenderClear, SDL_RenderCopy, SDL_Rect,
                  SDL_SetHint, SDL_GetHint, SDL_SetRenderDrawColor, SDL_SetTextureBlendMode, SDL_SetTextureAlphaMod,
                  SDL_SetTextureColorMod, SDL_BLENDMODE_BLEND, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET)
from pico2d import pico2d as p2
from pico2d import load_image

import camera
import game_framework
import game_world
import sound
import ui

DIR = 'Resources/cutscene/'
ATTACK_TYPES = ('Fireball', 'ThunderStrike', 'BatRam', 'EnemyOrb', 'EnemyArrow', 'MeleeHit')
M = camera.meters

# ---- 승리 연출 시간표 (초) ----
T_ROOM1 = 3.0             # 1. 보스방: 보스 소멸
T_PAN = 0.6               # 카메라가 휙 넘어가는 시간
T_FOREST = 6.0            # 2. 숲: 잡몹 사슬이 끊김
T_ROOM2 = 8.0             # 3. 보스방: 주인공 사슬이 끊김

# ---- 화면 효과 상태 (play_mode.render 가 읽는다) ----
zoom = 1.0                # 1 이면 확대 없음
focus = (0.0, 0.0)        # 확대할 때 가운데에 둘 월드 위치 (x, 높이)
black = 0.0               # 화면을 덮는 어둠 (0~1)
flash = 0.0               # 흰 번쩍임
red_flash = 0.0           # 붉은 번쩍임
hide_hud = False          # True 면 HUD 를 그리지 않는다 (always_show 인 것만 그린다)
view = 'room'             # 지금 보이는 장면: 'room'(게임 장면) | 'forest'(잡몹 장면)
pan = None                # 카메라 전환 중이면 (진행 0~1, 방향 +1/-1, 나가는 장면, 들어오는 장면)
forest_drawer = None      # 숲 장면을 그리는 함수
_targets = [None, None]
_target_size = (0, 0)
_images = {}
_glow = {}


def img(name):
    """연출용 그림을 한 번만 불러온다."""
    if name not in _images:
        _images[name] = load_image(DIR + name + '.png')
    return _images[name]


def reset():
    """연출 상태를 처음으로 되돌린다 (게임 장면을 새로 시작할 때)."""
    global zoom, focus, black, flash, red_flash, hide_hud, view, pan, forest_drawer
    zoom, focus, black, flash, red_flash, hide_hud = 1.0, (0.0, 0.0), 0.0, 0.0, 0.0, False
    view, pan, forest_drawer = 'room', None, None
    for i, tex in enumerate(_targets):
        if tex is not None:
            SDL_DestroyTexture(tex)
            _targets[i] = None


def ease(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


def smoother(a):
    a = max(0.0, min(1.0, a))
    return a * a * a * (a * (a * 6 - 15) + 10)


def clear_attacks():
    """날아다니는 적의 공격을 모두 치운다."""
    for layer in game_world.world[1:3]:
        for o in layer[:]:
            if type(o).__name__ in ATTACK_TYPES:
                game_world.remove_object(o)


# ---------------------------------------------------------------- 화면 그리기 (확대 · 카메라 전환 포함)
def _ensure_targets():
    global _target_size
    w, h = camera.canvas_w, camera.canvas_h
    if _targets[0] is not None and _target_size == (w, h):
        return
    for i, tex in enumerate(_targets):
        if tex is not None:
            SDL_DestroyTexture(tex)
    old = SDL_GetHint(b'SDL_RENDER_SCALE_QUALITY')
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', b'1')                       # 늘려 그릴 때 부드럽게
    for i in range(2):
        _targets[i] = SDL_CreateTexture(p2.renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET, w, h)
        SDL_SetTextureBlendMode(_targets[i], SDL_BLENDMODE_BLEND)
    SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', old if old else b'0')
    _target_size = (w, h)


def _draw_view(name, world):
    if name == 'forest':
        if forest_drawer is not None:
            forest_drawer()
    else:
        for layer in world[:3]:
            for o in layer[:]:
                o.draw()


def _render_to(index, name, world):
    renderer = p2.renderer
    SDL_SetRenderTarget(renderer, _targets[index])
    SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255)
    SDL_RenderClear(renderer)
    _draw_view(name, world)
    SDL_SetRenderTarget(renderer, None)


def _copy(index, dst_x, w, h, alpha=1.0):
    SDL_SetTextureAlphaMod(_targets[index], int(255 * max(0.0, min(1.0, alpha))))
    SDL_RenderCopy(p2.renderer, _targets[index], None, SDL_Rect(int(dst_x), 0, int(w), int(h)))
    SDL_SetTextureAlphaMod(_targets[index], 255)


def _render_pan(world):
    """카메라가 휙 넘어가는 효과: 나가는 장면과 들어오는 장면이 옆으로 빠르게 밀려 가며, 지나간 자리에 잔상(모션 블러)이 남는다."""
    p, d, outgoing, incoming = pan
    _ensure_targets()
    w, h = camera.canvas_w, camera.canvas_h
    _render_to(0, outgoing, world)
    _render_to(1, incoming, world)
    e = smoother(p)
    speed = math.sin(p * math.pi)                                          # 한가운데에서 가장 빠르다
    sw = w * (1.0 + 0.22 * speed)                                          # 빨라질수록 옆으로 늘어난다
    off = e * w
    blur = speed * w * 0.07
    for index, base in ((0, -d * off), (1, d * (w - off))):
        x = base - (sw - w) / 2
        for j in range(5, 0, -1):                                          # 잔상: 움직이는 반대쪽으로 흐릿하게
            _copy(index, x + d * j * blur, sw, h, 0.42 / j)
        _copy(index, x, sw, h)


def render(world):
    """게임 장면을 그린다. 카메라 전환 중이면 밀어서, zoom > 1 이면 focus 둘레를 잘라 크게 보여 준다."""
    w, h = camera.canvas_w, camera.canvas_h
    if pan is not None:
        _render_pan(world)
    elif zoom > 1.001:
        _ensure_targets()
        _render_to(0, view, world)
        fx = camera.to_screen_x(focus[0])
        fy = h - camera.to_screen_y(focus[1])                           # 렌더 타깃은 위가 0
        sw, sh = w / zoom, h / zoom
        sx = max(0.0, min(w - sw, fx - sw / 2))
        sy = max(0.0, min(h - sh, fy - sh / 2))
        SDL_RenderCopy(p2.renderer, _targets[0], SDL_Rect(int(sx), int(sy), int(sw), int(sh)), None)
    else:
        _draw_view(view, world)
    if black > 0.0:
        ui.dim(black)
    if flash > 0.0:
        white = img('white')
        white.opacify(min(1.0, flash))
        white.draw(w / 2, h / 2, w, h)
        white.opacify(1.0)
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
    shake: 팽팽하게 떨리는 정도. 화면 밖의 고리는 그리지 않는다.
    """
    face, edge = img('link_face'), img('link_edge')
    sc = camera.scale
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    spacing = 15.0 * k
    n = max(1, int(dist * reveal / spacing))
    w, h = camera.canvas_w, camera.canvas_h
    for i in range(n + 1):
        s = reveal * i / n
        px = x1 + dx * s
        py = y1 + dy * s + sag * 4 * s * (1 - s)
        if shake:
            py += shake * math.sin(t * 43.0 + i * 2.1)
            px += shake * 0.5 * math.sin(t * 37.0 + i * 1.3)
        sx, sy = camera.to_screen_x(px), camera.to_screen_y(py)
        if sx < -40 or sx > w + 40 or sy < -40 or sy > h + 40:
            continue
        angle = math.atan2(dy + sag * 4 * (1 - 2 * s), dx)
        image, iw, ih = (face, 24, 14) if i % 2 == 0 else (edge, 14, 10)
        image.opacify(alpha)
        image.composite_draw(angle, '', sx, sy, iw * k * sc, ih * k * sc)
    face.opacify(1.0)
    edge.opacify(1.0)


def draw_pulses(x1, y1, x2, y2, t, sag=0.0, speed=0.9, count=3, alpha=0.9):
    """사슬을 타고 흐르는 보랏빛 룬 불빛 (x1 에서 x2 쪽으로 흐른다)."""
    if 'g' not in _glow:
        _glow['g'] = load_image('Resources/effect/soul_glow.png')
        SDL_SetTextureColorMod(_glow['g'].texture, 190, 120, 255)
    g = _glow['g']
    sc = camera.scale
    for j in range(count):
        s = (t * speed + j / count) % 1.0
        px = x1 + (x2 - x1) * s
        py = y1 + (y2 - y1) * s + sag * 4 * s * (1 - s)
        g.opacify(alpha * math.sin(s * math.pi))
        g.draw(camera.to_screen_x(px), camera.to_screen_y(py), 46 * sc, 46 * sc)
    g.opacify(1.0)


# ---------------------------------------------------------------- 입자 · 파편 · 불꽃 (도트 그림)
class Effects:
    """혼불(wisp) · 사슬 파편(shard) · 끊길 때의 불꽃(burst). 월드 좌표로 움직이고 서서히 사라진다."""

    def __init__(self):
        self.wisps = []       # [x, y, vx, vy, life, max_life, size, blue, age]
        self.shards = []      # [x, y, vx, vy, angle, spin, life, max_life, size, frame]
        self.bursts = []      # [x, y, age, size]

    def emit(self, x, y, n=1, spread=30.0, rise=50.0, size=(9.0, 16.0), life=(0.9, 1.7), blue=False):
        for _ in range(n):
            lf = random.uniform(*life)
            self.wisps.append([x + random.uniform(-spread, spread), y + random.uniform(-spread, spread) * 0.7,
                               random.uniform(-14, 14), random.uniform(0.4, 1.0) * rise, lf, lf,
                               random.uniform(*size), blue, random.uniform(0, 1)])

    def burst(self, x, y, size=90.0):
        self.bursts.append([x, y, 0.0, size])

    def shatter(self, x1, y1, x2, y2, sag=0.0, k=1.0):
        """사슬이 끊겨 조각들이 사방으로 흩어진다."""
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(2, int(dist / (26.0 * k)))
        for i in range(n + 1):
            s = i / n
            px, py = x1 + (x2 - x1) * s, y1 + (y2 - y1) * s + sag * 4 * s * (1 - s)
            lf = random.uniform(0.7, 1.3)
            self.shards.append([px, py, random.uniform(-110, 110), random.uniform(30, 170), random.uniform(0, math.tau),
                                random.uniform(-9, 9), lf, lf, random.uniform(13, 20) * k, random.randrange(4)])
        self.emit((x1 + x2) / 2, (y1 + y2) / 2, 5, spread=max(10.0, dist * 0.3), rise=35.0)

    def update(self):
        dt = game_framework.real_frame_time
        for m in self.wisps:
            m[0] += m[2] * dt
            m[1] += m[3] * dt
            m[4] -= dt
            m[8] += dt
        self.wisps = [m for m in self.wisps if m[4] > 0]
        for d in self.shards:
            d[3] -= 520.0 * dt                                                  # 중력
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[4] += d[5] * dt
            d[6] -= dt
        self.shards = [d for d in self.shards if d[6] > 0]
        for b in self.bursts:
            b[2] += dt
        self.bursts = [b for b in self.bursts if b[2] < 0.4]

    def draw(self):
        sc = camera.scale
        for name in ('wisp_purple', 'wisp_blue'):
            image = img(name)
            for x, y, vx, vy, life, max_life, size, blue, age in self.wisps:
                if blue != (name == 'wisp_blue'):
                    continue
                f = life / max_life
                image.opacify(min(1.0, f * 1.5))
                image.clip_draw(int(age * 10) % 6 * 16, 0, 16, 24, camera.to_screen_x(x), camera.to_screen_y(y),
                                size * 0.67 * sc * (0.5 + 0.5 * f), size * sc * (0.5 + 0.5 * f))
            image.opacify(1.0)
        sheet = img('shards')
        for x, y, vx, vy, angle, spin, life, max_life, size, frame in self.shards:
            sheet.opacify(min(1.0, life / max_life * 1.6))
            sheet.clip_composite_draw(frame * 12, 0, 12, 12, angle, '', camera.to_screen_x(x), camera.to_screen_y(y), size * sc, size * sc)
        sheet.opacify(1.0)
        burst = img('snap_burst')
        for x, y, age, size in self.bursts:
            frame = min(5, int(age / 0.4 * 6))
            burst.clip_draw(frame * 48, 0, 48, 48, camera.to_screen_x(x), camera.to_screen_y(y), size * sc, size * sc)


# ---------------------------------------------------------------- 승리
class VictoryScene:
    """보스를 쓰러뜨린 뒤의 연출: 보스방(보스 소멸) -> [휙] 숲(잡몹 사슬이 끊김) -> [휙] 보스방(주인공 사슬이 끊김, 줌인, 소멸)."""
    SNAP_AT = 2.8              # 마지막 장면에서 주인공 사슬이 끊기는 시각 (장면 시작 기준)
    ZOOM_AT, ZOOM_TIME, ZOOM_TO = 3.2, 3.2, 2.7
    FADE_AT, FADE_TIME = 3.8, 3.4
    BLACK_AT = 5.6
    MOB_BREAK = (1.2, 2.4, 3.4, 4.4)      # 숲 장면에서 잡몹 사슬이 끊기는 시각 (장면 시작 기준)

    def __init__(self, room, boss, body_center, player):
        global hide_hud, forest_drawer, view
        self.room, self.player = room, player
        self.t = 0.0
        self.anchor = (boss.x, boss.y + body_center)
        self.fx = Effects()                                   # 보스방용 (게임 세계에 넣어 같이 갱신 · 그린다)
        game_world.add_object(self.fx, 2)
        self.fx_forest = Effects()                            # 숲 장면용 (이 장면이 직접 갱신 · 그린다)
        clear_attacks()
        self.s_pan1 = T_ROOM1
        self.s_forest = T_ROOM1 + T_PAN
        self.s_pan2 = self.s_forest + T_FOREST
        self.s_room2 = self.s_pan2 + T_PAN
        self.end_at = self.s_room2 + T_ROOM2
        self.snapped = False
        self.finished = False
        self.hub_scale = 1.0
        self.hub_in = 0.0
        self.pan_sound = [False, False]
        self.build_forest()
        player.frozen = True
        player.victory = True
        player.pressed_keys.clear()
        player.refresh_move()
        hide_hud = True
        view = 'room'
        forest_drawer = self.draw_forest

    # ---- 숲 장면 준비 ----
    def build_forest(self):
        from soldier import Soldier
        from heavy_soldier import HeavySoldier
        from vampire import Vampire
        from background import Background, FrontGround
        self.bg = Background(skip_front=True)
        self.front = FrontGround()
        self.forest_x = M(40.0)                                # 카메라가 비추는 곳 (구멍이 없는 평지)
        spots = ((HeavySoldier, -10.0), (Soldier, -4.5), (Soldier, 1.2), (Vampire, 6.8))
        self.mobs = []
        for (cls, rel), break_at in zip(spots, self.MOB_BREAK):
            m = cls(self.forest_x + M(rel), self.player, facing=1)
            m.timer = random.uniform(0, 1)
            self.mobs.append({'m': m, 'break_at': break_at, 'broken': False, 't0': 0.0, 'gone': False})

    def mob_shackle(self, m):
        return m.x, m.y + m.HEIGHT * 0.55

    def mob_far(self, m):
        sx, sy = self.mob_shackle(m)
        return sx + M(48.0), sy + M(48.0) * 0.30               # 멀리 오른쪽 위(보스 쪽)로 화면 밖까지 이어진다

    # ---- 시간표 ----
    def phase(self):
        t = self.t
        if t < self.s_pan1:
            return 'room1', t
        if t < self.s_forest:
            return 'pan1', (t - self.s_pan1) / T_PAN
        if t < self.s_pan2:
            return 'forest', t - self.s_forest
        if t < self.s_room2:
            return 'pan2', (t - self.s_pan2) / T_PAN
        return 'room2', t - self.s_room2

    def player_center(self):
        p = self.player
        return p.x, p.y + p.BODY_HEIGHT * 0.45

    # ---- 갱신 ----
    def update(self):
        global zoom, focus, black, flash, view, pan
        dt = game_framework.real_frame_time
        self.t += dt
        name, local = self.phase()
        ax, ay = self.anchor
        self.fx_forest.update()
        flash = max(0.0, flash - dt * 2.5)

        # 카메라 전환 (휙)
        if name == 'pan1':
            view, pan = 'room', (local, -1, 'room', 'forest')
            if not self.pan_sound[0]:
                self.pan_sound[0] = True
                sound.play('dash')
        elif name == 'pan2':
            view, pan = 'forest', (local, 1, 'forest', 'room')
            if not self.pan_sound[1]:
                self.pan_sound[1] = True
                sound.play('dash')
        else:
            pan = None
            view = 'forest' if name == 'forest' else 'room'

        # 1. 보스방: 보스 소멸 (보스 그림은 Necromancer 가 그린다). 사슬이 모이는 핵이 서서히 드러난다.
        if name in ('room1', 'pan1'):
            self.hub_in = ease((self.t - 1.5) / 1.5)
            if self.t < T_ROOM1 and random.random() < 0.5:
                self.fx.emit(ax + random.uniform(-40, 40), ay + random.uniform(-70, 60), 1, spread=6.0, rise=55.0, size=(8.0, 14.0))

        # 2. 숲: 잡몹의 사슬이 하나씩 끊기고 잡몹이 소멸한다
        if name in ('forest', 'pan1', 'pan2'):
            u = local if name == 'forest' else (0.0 if name == 'pan1' else T_FOREST)
            for rec in self.mobs:
                m = rec['m']
                m.timer += dt
                if not rec['broken'] and u >= rec['break_at']:
                    rec['broken'] = True
                    rec['t0'] = u
                    sound.play('chain_break')
                    sx, sy = self.mob_shackle(m)
                    fx_, fy_ = self.mob_far(m)
                    self.fx_forest.burst(sx, sy, 110.0)
                    self.fx_forest.shatter(sx, sy, sx + (fx_ - sx) * 0.12, sy + (fy_ - sy) * 0.12)
                    m.state, m.timer = 'DEAD', 0.0                     # 쓰러지는 동작
                if rec['broken'] and not rec['gone']:
                    since = u - rec['t0']
                    if since > 0.9:                                     # 쓰러진 뒤 혼불이 되어 흩어지며 사라진다
                        m.fade = max(0.0, 1.0 - (since - 0.9) / 1.1)
                        if m.fade > 0.0 and random.random() < 0.4:
                            self.fx_forest.emit(m.x, m.y + m.HEIGHT * 0.5, 1, spread=16.0, rise=50.0)
                        else:
                            rec['gone'] = True

        # 3. 보스방: 주인공 사슬이 끊기고, 확대하며 주인공이 소멸한다
        if name in ('room2', 'pan2'):
            self.hub_in = 1.0
        if name == 'room2':
            if not self.snapped and local >= self.SNAP_AT:
                self.snapped = True
                sound.play('chain_break')
                sound.play('explosion')
                px, py = self.player_center()
                self.fx.burst(px, py, 130.0)
                self.fx.burst(ax, ay, 150.0)
                self.fx.shatter(ax, ay, px, py, sag=-10.0, k=1.2)
                flash = 0.8
            if self.snapped:
                self.hub_scale = max(0.0, self.hub_scale - dt * 1.6)
            px, py = self.player_center()
            if local >= self.ZOOM_AT:
                a = ease((local - self.ZOOM_AT) / self.ZOOM_TIME)
                zoom = 1.0 + (self.ZOOM_TO - 1.0) * a
                focus = (px, py)
                if camera.locked:                                       # 카메라도 주인공 쪽으로 천천히
                    camera.lock_x += (self.player.x - camera.lock_x) * min(1.0, 3.0 * dt)
            if local >= self.FADE_AT:
                a = (local - self.FADE_AT) / self.FADE_TIME
                self.player.fade = max(0.0, 1.0 - ease(a))
                if a < 1.0 and random.random() < 0.5:
                    self.fx.emit(px, py + random.uniform(-30, 30), 1, spread=14.0, rise=55.0, size=(9.0, 15.0), blue=True)
            black = 0.92 * ease((local - self.BLACK_AT) / (T_ROOM2 - self.BLACK_AT))
            if self.t >= self.end_at and not self.finished:
                self.finished = True
                self.room.finish_victory()                              # 엔딩 문구로

    # ---- 보스방 장면 (게임 세계의 일부로 그려진다) ----
    def draw(self):
        name, local = self.phase()
        if name == 'forest':
            return
        t = self.t
        ax, ay = self.anchor
        sc = camera.scale
        in_room1 = name in ('room1', 'pan1')
        link_in = ease(t / 0.6)
        if self.hub_in > 0.0 and self.hub_scale > 0.0:                    # 사슬이 모인 자리의 보랏빛 핵
            pulse = 0.9 + 0.1 * math.sin(t * 9.0)
            size = 96.0 * pulse * self.hub_scale * (0.6 + 0.4 * self.hub_in) * sc
            hub = img('hub')
            hub.opacify(self.hub_in)
            hub.draw(camera.to_screen_x(ax), camera.to_screen_y(ay), size, size)
            hub.opacify(1.0)
        if in_room1:                                                       # 화면 밖 멀리 잡몹들까지 이어진 사슬
            for i, dy in enumerate((-45.0, -10.0, 25.0, 60.0)):
                far = (ax - M(60.0), ay + dy - M(60.0) * (0.05 + 0.06 * i))
                draw_chain(ax, ay + dy * 0.2, far[0], far[1], 0.7, 1.0, -26.0, link_in, 0.0, t)
                draw_pulses(far[0], far[1], ax, ay + dy * 0.2, t + i * 0.3, -26.0, 0.5, 2, 0.8)
        if not self.snapped:                                               # 주인공과 이어진 사슬
            px, py = self.player_center()
            tight = 0.0 if in_room1 else ease((local - (self.SNAP_AT - 1.6)) / 1.6)     # 끊기기 직전에 팽팽해지며 떨린다
            draw_chain(ax, ay, px, py, 0.85, 1.0, -48.0 * (1.0 - tight), link_in, 4.5 * tight, t)
            draw_pulses(ax, ay, px, py, t, -48.0 * (1.0 - tight), 0.8, 3, 0.9)
            img('shackle').draw(camera.to_screen_x(px), camera.to_screen_y(py), 26 * sc, 26 * sc)

    # ---- 숲 장면 ----
    def draw_forest(self):
        name, local = self.phase()
        u = local if name == 'forest' else (0.0 if name == 'pan1' else T_FOREST)
        old_x = camera.x
        camera.x = self.forest_x
        self.bg.draw()
        sc = camera.scale
        for rec in self.mobs:
            if not rec['gone']:
                rec['m'].draw()
        cuff = img('shackle')
        for rec in self.mobs:
            m = rec['m']
            sx, sy = self.mob_shackle(m)
            fx_, fy_ = self.mob_far(m)
            if not rec['broken']:
                near = max(0.0, 1.0 - (rec['break_at'] - u) / 0.5) if u < rec['break_at'] else 0.0   # 끊기기 직전에 떨린다
                draw_chain(sx, sy, fx_, fy_, 0.7, 1.0, -22.0, 1.0, 3.5 * near, u)
                draw_pulses(fx_, fy_, sx, sy, u + sx * 0.001, -22.0, 0.45, 3, 0.85)
                cuff.draw(camera.to_screen_x(sx), camera.to_screen_y(sy), 24 * sc, 24 * sc)
            else:                                                       # 끊긴 사슬의 먼 쪽이 휙 날아가 사라진다
                w = min(1.0, (u - rec['t0']) / 0.5)
                f = 0.12 + 0.88 * w * w
                if w < 1.0:
                    draw_chain(sx + (fx_ - sx) * f, sy + (fy_ - sy) * f, fx_, fy_, 0.7, 1.0 - w, -22.0, 1.0)
        self.fx_forest.draw()
        self.front.draw()
        ui.dim(0.22)
        camera.x = old_x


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
            self.fx.burst(px, py, 80.0 + 20 * self.hits)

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
            draw_chain(ax + ox, ay + oy, end_x, end_y + oy * 0.2, 0.8 + 0.2 * self.hits, 1.0,
                       -14.0 * (1.0 - reveal), reveal, shake, t)
        if reveal >= 1.0:                                                    # 박힌 끝의 족쇄
            size = (26 + 5 * self.hits) * camera.scale
            img('shackle').draw(camera.to_screen_x(end_x), camera.to_screen_y(end_y), size, size)

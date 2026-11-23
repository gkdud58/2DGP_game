from pico2d import load_image, load_font

import camera
from character import MAX_SOULS

SKILL_ORDER = ('CLONE', 'DASH', 'FLAME', 'PARRY')      # 화면에 나열하는 순서 (E, Shift, Space, 우클릭)


class SoulGauge:
    """화면 왼쪽 위의 혼 게이지. 가진 혼 구슬만큼 밝게 채워진다."""
    image = None

    def __init__(self, owner):
        if SoulGauge.image is None:
            SoulGauge.image = load_image('Resources/effect/soul_orb.png')
        self.owner = owner

    def update(self):
        pass

    def draw(self):
        size = camera.canvas_h * 0.055
        gap = size * 1.1
        x0 = camera.canvas_w * 0.02 + size / 2
        y = camera.canvas_h - camera.canvas_h * 0.03 - size / 2
        for i in range(MAX_SOULS):
            SoulGauge.image.opacify(1.0 if i < self.owner.souls else 0.18)
            SoulGauge.image.draw(x0 + i * gap, y, size, size)
        SoulGauge.image.opacify(1.0)


class SkillBar:
    """화면 왼쪽 아래의 스킬 칸. 쿨타임은 아래에서 위로 줄어드는 막대, 쓸 수 없으면 붉게 표시한다."""
    pixels = None
    font = None
    font_small = None

    def __init__(self, owner):
        if SkillBar.pixels is None:
            SkillBar.pixels = {name: load_image(f'Resources/ui/{name}.png')
                               for name in ('dark', 'gray', 'blue', 'red')}
            SkillBar.font = load_font('Resources/font/ENCR10B.TTF', max(12, int(camera.canvas_h * 0.04)))
            SkillBar.font_small = load_font('Resources/font/ENCR10B.TTF', max(9, int(camera.canvas_h * 0.024)))
        self.owner = owner

    def update(self):
        pass

    def draw(self):
        size = camera.canvas_h * 0.075
        gap = size * 1.15
        x0 = camera.canvas_w * 0.02 + size / 2
        y = camera.canvas_h * 0.03 + size / 2
        for i, name in enumerate(SKILL_ORDER):
            skill = self.owner.skills.get(name)
            if skill is None:
                continue
            x = x0 + i * gap
            SkillBar.pixels['dark'].draw(x, y, size, size)
            ratio = skill.cooldown_ratio()
            if ratio > 0.0:
                SkillBar.pixels['gray'].draw(x, y - size / 2 + size * ratio / 2, size, size * ratio)
            elif not skill.can_use(self.owner):
                SkillBar.pixels['red'].draw(x, y, size, size)       # 분신이 없거나 혼이 모자란다
            label = skill.key
            font = SkillBar.font if len(label) == 1 else SkillBar.font_small      # 긴 글자는 작게
            point = camera.canvas_h * (0.04 if len(label) == 1 else 0.024)
            text_w = len(label) * point * 0.6                                        # 글자 폭 (대략)
            font.draw(x - text_w / 2, y + size * 0.12, label, (230, 240, 255))
            if skill.soul_cost:
                SkillBar.font_small.draw(x - size * 0.12, y - size * 0.3, f'x{skill.soul_cost}', (120, 190, 255))

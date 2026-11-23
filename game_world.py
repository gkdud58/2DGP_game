# 0: 배경, 1: 오브젝트(주인공/적/분신), 2: 이펙트(스킬/투사체), 3: UI
world = [[], [], [], []]

# 충돌 그룹. 이름은 '왼쪽:오른쪽' 형식이고, 값은 [왼쪽 오브젝트들, 오른쪽 오브젝트들]
# 예) 'slash:enemy' -> [[베기들], [적들]]
collision_pairs = {}


def add_object(o, depth=1):
    world[depth].append(o)


add_oject = add_object      # 수업 코드의 이름(add_oject)과도 호환


def add_objects(ol, depth=1):
    world[depth] += ol


def remove_object(o):
    remove_collision_object(o)
    for layer in world:
        if o in layer:
            layer.remove(o)
            return


def update():
    for layer in world:
        for o in layer[:]:
            o.update()


def render():
    for layer in world:
        for o in layer[:]:
            o.draw()


def clear():
    for layer in world:
        layer.clear()
    collision_pairs.clear()


# ---------------- 충돌 ----------------
def collide(a, b):
    """get_bb() = (왼쪽, 아래, 오른쪽, 위) 상자가 겹치는지 검사한다."""
    left_a, bottom_a, right_a, top_a = a.get_bb()
    left_b, bottom_b, right_b, top_b = b.get_bb()
    if left_a > right_b or right_a < left_b:
        return False
    if top_a < bottom_b or bottom_a > top_b:
        return False
    return True


def add_collision_pair(group, a, b):
    """한쪽만 알 때는 반대쪽에 None을 넣는다. 예) add_collision_pair('slash:enemy', slash, None)"""
    if group not in collision_pairs:
        collision_pairs[group] = [[], []]
    if a:
        collision_pairs[group][0].append(a)
    if b:
        collision_pairs[group][1].append(b)


def remove_collision_object(o):
    for pairs in collision_pairs.values():
        if o in pairs[0]:
            pairs[0].remove(o)
        if o in pairs[1]:
            pairs[1].remove(o)


def handle_collisions():
    for group, pairs in list(collision_pairs.items()):
        for a in pairs[0][:]:
            for b in pairs[1][:]:
                # 앞선 충돌 처리에서 지워졌을 수 있으니 다시 확인한다
                if a in pairs[0] and b in pairs[1] and collide(a, b):
                    a.handle_collision(group, b)
                    b.handle_collision(group, a)

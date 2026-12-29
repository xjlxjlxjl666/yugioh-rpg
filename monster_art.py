# -*- coding: utf-8 -*-
"""GBA 风格怪兽像素形象生成器
按种族骨架 + 属性配色 + 卡号抖动，为全卡池程序化生成 16x16 字符模板与调色板，
输出格式与 sprites.MONSTER_TEMPLATES / MONSTER_PALETTES 完全一致。
"""
import random

W = H = 16

# ---------------------------------------------------------------- 属性配色
ATTR_PAL = {
    "地": ((168, 124, 72),  (104, 70, 40),  (216, 178, 128)),
    "水": ((72, 132, 204),  (34, 78, 138),  (144, 198, 242)),
    "炎": ((214, 84, 52),   (136, 38, 26),  (252, 156, 96)),
    "风": ((88, 188, 158),  (38, 120, 100), (162, 234, 206)),
    "光": ((242, 212, 118), (182, 146, 50), (255, 244, 196)),
    "暗": ((126, 74, 164),  (64, 30, 92),   (186, 134, 224)),
    "神": ((250, 230, 158), (198, 160, 58), (255, 250, 220)),
    "无": ((150, 150, 162), (94, 94, 106),  (208, 208, 218)),
}
EYE_BG = (255, 255, 255)
PUPIL = (28, 28, 38)

# 种族细调色相偏移（让同属性不同种族也有区分）
RACE_TINT = {
    "龙": (0, 6, 10), "机械": (14, 10, 4), "岩石": (10, 8, 2), "不死": (-8, -6, 4),
    "恶魔": (10, -6, 12), "天使": (6, 8, 4), "植物": (-12, 12, -6), "昆虫": (-6, 10, -12),
    "水": (-8, 4, 14), "鱼": (-10, 2, 12), "炎": (18, -8, -10), "雷": (10, 10, -12),
    "念动力": (4, -8, 14), "电子界": (-6, 12, 12), "幻想魔": (12, -10, 14),
}


def _clamp(v):
    return max(0, min(255, int(v)))


def palette_for(attr, race):
    base, dark, light = ATTR_PAL.get(attr, ATTR_PAL["无"])
    t = RACE_TINT.get(race, (0, 0, 0))
    f = lambda c: (_clamp(c[0] + t[0]), _clamp(c[1] + t[1]), _clamp(c[2] + t[2]))
    B, D, L = f(base), f(dark), f(light)
    # 角/爪/翼与主体区分
    Hc = (min(255, B[0] + 42), min(255, B[1] + 38), min(255, B[2] + 26))
    Wc = (max(0, L[0] - 24), max(0, L[1] - 30), min(255, L[2] + 6))
    return dict(B=B, D=D, L=L, H=Hc, W=Wc, E=EYE_BG, P=PUPIL)


# ---------------------------------------------------------------- 画布
class Grid(object):
    def __init__(self):
        self.m = [["." for _ in range(W)] for _ in range(H)]

    def set(self, x, y, ch="B"):
        if 0 <= x < W and 0 <= y < H:
            self.m[y][x] = ch

    def get(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            return self.m[y][x]
        return "."

    def rect(self, x, y, w, h, ch="B"):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, ch)

    def ellipse(self, cx, cy, rx, ry, ch="B"):
        if rx <= 0 or ry <= 0:
            return
        for yy in range(H):
            for xx in range(W):
                dx = (xx - cx) / float(rx)
                dy = (yy - cy) / float(ry)
                if dx * dx + dy * dy <= 1.0:
                    self.set(xx, yy, ch)

    def mirror(self):
        """左右对称：左半镜像到右半"""
        for y in range(H):
            for x in range(W // 2):
                v = self.m[y][x]
                if v != ".":
                    self.m[y][W - 1 - x] = v

    def body_cells(self):
        return [(x, y) for y in range(H) for x in range(W) if self.m[y][x] != "."]

    def outline_rows(self):
        return [(y, sum(1 for x in range(W) if self.m[y][x] != ".")) for y in range(H)]


# ---------------------------------------------------------------- 种族骨架
def _creature_core(g, rng, head_cy=6, head_r=3, body_cy=10, body_rx=4, body_ry=3):
    """通用：上方圆头 + 下方椭圆身体"""
    g.ellipse(7, head_cy, head_r, head_r)
    g.ellipse(7, body_cy, body_rx, body_ry)


def _race_dragon(g, rng, big=False):
    hr = 4 if big else 3
    _creature_core(g, rng, head_cy=5, head_r=hr, body_cy=10, body_rx=4, body_ry=3)
    g.rect(5, 8, 7, 2)                 # 颈
    # 角
    g.set(3, 2, "H"); g.set(4, 3, "H"); g.set(3, 3, "H")
    g.set(12, 2, "H"); g.set(11, 3, "H"); g.set(12, 3, "H")
    # 双翼
    for i in range(3):
        g.set(1 + i, 7 + i, "W"); g.set(14 - i, 7 + i, "W")
    g.set(2, 7, "W"); g.set(13, 7, "W")
    # 尾
    g.set(13, 12, "B"); g.set(14, 12, "B"); g.set(14, 13, "H")
    # 腿
    g.rect(4, 13, 2, 2); g.rect(10, 13, 2, 2)


def _race_warrior(g, rng):
    g.ellipse(7, 5, 3, 3)              # 头
    g.rect(4, 8, 8, 5)                 # 躯干
    g.rect(2, 8, 2, 3)                 # 左肩
    g.rect(12, 8, 2, 3)                # 右肩
    g.rect(5, 13, 2, 2); g.rect(9, 13, 2, 2)
    g.set(13, 6, "H"); g.set(13, 7, "H"); g.set(13, 8, "H"); g.set(13, 9, "H")  # 剑
    if rng.random() < 0.5:
        g.rect(3, 4, 10, 2, "H")       # 头盔横饰


def _race_machine(g, rng):
    g.rect(4, 2, 8, 6)                 # 方法体
    g.rect(3, 8, 10, 5)                # 躯干
    g.rect(5, 13, 2, 2); g.rect(9, 13, 2, 2)
    g.set(7, 0, "H"); g.set(7, 1, "H") # 天线
    if rng.random() < 0.6:
        g.rect(1, 9, 2, 3, "H"); g.rect(13, 9, 2, 3, "H")  # 肩炮


def _race_rock(g, rng):
    g.rect(3, 3, 10, 6)                # 石块头
    g.rect(2, 9, 12, 5)                # 身体
    g.rect(4, 14, 3, 1); g.rect(9, 14, 3, 1)
    g.set(2, 4, "B"); g.set(13, 5, "B"); g.set(3, 11, "B")  # 棱角
    g.set(4, 2, "B"); g.set(11, 2, "B")


def _race_demon(g, rng):
    _creature_core(g, rng, head_cy=5, head_r=3, body_cy=10, body_rx=4, body_ry=3)
    g.set(4, 2, "H"); g.set(3, 1, "H"); g.set(10, 2, "H"); g.set(11, 1, "H")  # 弯角
    for i in range(3):
        g.set(1 + i, 8 + i, "W"); g.set(14 - i, 8 + i, "W")


def _race_angel(g, rng):
    _creature_core(g, rng, head_cy=6, head_r=3, body_cy=11, body_rx=3, body_ry=3)
    g.rect(4, 4, 8, 1, "H")            # 光环
    for i in range(4):
        g.set(2 + i, 8 + i // 2, "W"); g.set(13 - i, 8 + i // 2, "W")  # 羽翼


def _race_spellcaster(g, rng):
    g.ellipse(7, 5, 3, 3)              # 头
    g.set(3, 1, "H"); g.rect(4, 1, 7, 1, "H"); g.set(11, 1, "H")  # 尖帽
    g.rect(5, 2, 5, 2, "H")
    for i in range(5):                 # 长袍
        g.rect(5 - i // 2, 8 + i, 5 + (i // 2) * 2, 1)
    g.rect(6, 13, 4, 2)


def _race_beast(g, rng):
    g.ellipse(7, 6, 3, 3)              # 头
    g.ellipse(7, 11, 4, 3)             # 身
    g.set(4, 2, "H"); g.set(3, 3, "H")  # 耳
    g.set(10, 2, "H"); g.set(11, 3, "H")
    g.rect(3, 13, 2, 2); g.rect(10, 13, 2, 2)  # 腿


def _race_winged(g, rng):
    g.ellipse(7, 6, 3, 3)              # 头
    g.ellipse(7, 10, 3, 3)             # 身
    for i in range(4):
        g.set(2 + i, 7 + i // 2, "W"); g.set(13 - i, 7 + i // 2, "W")
    g.set(7, 9, "H"); g.set(8, 9, "H")  # 喙
    g.set(6, 13, "H"); g.set(9, 13, "H")


def _race_insect(g, rng):
    g.ellipse(7, 7, 3, 2, "B")         # 头
    g.ellipse(7, 11, 4, 3)             # 腹
    g.set(5, 2, "H"); g.set(5, 3, "H"); g.set(9, 2, "H"); g.set(9, 3, "H")  # 触角
    g.set(2, 9, "B"); g.set(3, 8, "B"); g.set(11, 9, "B"); g.set(12, 8, "B")  # 足


def _race_plant(g, rng):
    g.rect(7, 8, 2, 7)                 # 茎
    g.ellipse(7, 5, 4, 3)              # 花冠
    g.ellipse(7, 5, 1, 1, "H")         # 花心
    g.set(3, 9, "B"); g.set(4, 8, "B"); g.set(11, 9, "B"); g.set(10, 8, "B")  # 叶


def _race_zombie(g, rng):
    g.ellipse(7, 5, 3, 3)              # 头
    g.rect(4, 8, 8, 5)                 # 躯干
    g.rect(4, 13, 2, 2); g.rect(10, 13, 2, 2)
    g.set(2, 9, "B"); g.set(3, 10, "B"); g.set(12, 9, "B"); g.set(13, 10, "B")  # 手


def _race_fish(g, rng):
    g.ellipse(7, 8, 5, 3)              # 鱼身
    g.set(12, 7, "W"); g.set(13, 6, "W"); g.set(13, 7, "W"); g.set(13, 8, "W")  # 尾
    g.set(3, 5, "B"); g.set(4, 4, "B")  # 背鳍


def _race_dino(g, rng):
    g.ellipse(6, 7, 3, 3)              # 头
    g.ellipse(7, 11, 4, 3)             # 躯干
    g.set(1, 12, "B"); g.set(2, 11, "B"); g.set(3, 11, "B")  # 尾
    g.rect(5, 13, 2, 2); g.rect(9, 13, 2, 2)


def _race_reptile(g, rng):
    g.ellipse(6, 8, 4, 3)
    g.ellipse(8, 12, 4, 2)
    g.set(2, 6, "B"); g.set(3, 6, "B")
    g.set(12, 10, "B"); g.set(13, 11, "B")


def _race_sea(g, rng):
    g.ellipse(7, 8, 4, 4)
    g.set(2, 5, "H"); g.set(3, 4, "H"); g.set(11, 5, "H"); g.set(12, 4, "H")  # 海龙角
    g.set(12, 11, "W"); g.set(13, 12, "W")


def _race_thunder(g, rng):
    g.ellipse(7, 8, 4, 4)
    g.set(3, 2, "H"); g.set(4, 3, "H"); g.set(4, 4, "H"); g.set(5, 4, "H")  # 闪电
    g.set(11, 2, "H"); g.set(10, 3, "H"); g.set(10, 4, "H")


def _race_psychic(g, rng):
    g.ellipse(7, 5, 3, 3)
    g.rect(5, 8, 5, 5)
    g.rect(5, 13, 2, 2); g.rect(9, 13, 2, 2)
    g.ellipse(7, 6, 5, 5 - 2)          # 力场叠影
    g.set(2, 4, "W"); g.set(12, 4, "W")


def _race_cyberse(g, rng):
    g.rect(4, 3, 8, 6)
    g.rect(3, 9, 10, 4)
    g.rect(5, 13, 2, 2); g.rect(9, 13, 2, 2)
    for yy in range(10, 13, 2):
        for xx in range(4, 12, 2):
            g.set(xx, yy, "H")         # 网格
    g.set(7, 1, "H"); g.set(7, 2, "H")


def _race_wyrm(g, rng):
    _creature_core(g, rng, head_cy=5, head_r=3, body_cy=10, body_rx=3, body_ry=4)
    g.set(3, 2, "H"); g.set(4, 2, "H"); g.set(10, 2, "H"); g.set(11, 2, "H")
    g.set(6, 1, "H"); g.set(7, 1, "H"); g.set(8, 1, "H")


def _race_default(g, rng):
    _creature_core(g, rng, head_cy=6, head_r=3, body_cy=11, body_rx=4, body_ry=3)


RACE_DRAW = {
    "龙": _race_dragon, "幻龙": _race_wyrm, "海龙": _race_sea,
    "战士": _race_warrior, "兽战士": _race_warrior,
    "机械": _race_machine, "电子界": _race_cyberse,
    "岩石": _race_rock,
    "恶魔": _race_demon, "幻想魔": _race_demon,
    "天使": _race_angel,
    "魔法师": _race_spellcaster,
    "兽": _race_beast,
    "鸟兽": _race_winged,
    "昆虫": _race_insect,
    "植物": _race_plant,
    "不死": _race_zombie,
    "水": _race_fish, "鱼": _race_fish,
    "恐龙": _race_dino,
    "爬虫类": _race_reptile,
    "炎": _race_demon,
    "雷": _race_thunder,
    "念动力": _race_psychic,
    "创造神": _race_angel, "幻神兽": _race_angel,
}


# ---------------------------------------------------------------- 明暗与眼睛
def _shade(g):
    """顶边高光 / 底边阴影 / 内部保持"""
    m = g.m
    for y in range(H):
        for x in range(W):
            if m[y][x] != "B":
                continue
            up = (y == 0) or (m[y - 1][x] == ".")
            dn = (y == H - 1) or (m[y + 1][x] == ".")
            lf = (x == 0) or (m[y][x - 1] == ".")
            rt = (x == W - 1) or (m[y][x + 1] == ".")
            if up:
                m[y][x] = "L"
            elif dn:
                m[y][x] = "D"
            elif lf or rt:
                m[y][x] = "D"


def _eyes(g, rng, style):
    cells = g.body_cells()
    if not cells:
        return
    ys = [y for x, y in cells]
    top = min(ys)
    # 眼睛放在头部靠上 1/3 处
    ey = top + 2
    row = [x for x, y in cells if y == ey]
    if not row:
        ey = top + 1
        row = [x for x, y in cells if y == ey]
    if not row:
        return
    row = sorted(row)
    lo, hi = row[0], row[-1]
    if hi - lo < 2:
        return
    if style == "single":
        cx = (lo + hi) // 2
        g.set(cx, ey, "P")
        g.set(cx, ey + 1, "P")
        return
    if style == "big":
        cx = (lo + hi) // 2
        for dx in (-1, 1):
            g.set(cx + dx, ey, "E")
            g.set(cx + dx, ey + 1, "E")
            g.set(cx + dx, ey + 1 if rng.random() < 0.5 else ey, "P")
        return
    # 默认双眼
    lx = lo + max(1, (hi - lo) // 4)
    rx = hi - max(1, (hi - lo) // 4)
    if rx - lx >= 2:
        for xx in (lx, rx):
            g.set(xx, ey, "E")
            g.set(xx, ey + 1, "P")
    else:
        g.set(lx, ey, "P")


# ---------------------------------------------------------------- 对外接口
def generate_art(name, race, attr, cid=0, star=4):
    """返回 (template_lines, palette_dict)"""
    seed = int(cid) if cid else (abs(hash(name)) & 0xFFFFFF)
    rng = random.Random(seed)
    fn = RACE_DRAW.get(race, _race_default)
    g = Grid()
    fn(g, rng)
    # 高星卡更壮实一点
    if star >= 8:
        g.rect(3, 12, 10, 2)
    heads = {"龙": "normal", "恶魔": "big", "昆虫": "big", "兽": "normal",
             "机械": "big", "不死": "single", "幻想魔": "single", "幻神兽": "big",
             "创造神": "big"}
    _eyes(g, rng, heads.get(race, "normal"))
    _shade(g)
    tmpl = ["".join(row) for row in g.m]
    pal = palette_for(attr, race)
    return tmpl, pal


if __name__ == "__main__":
    t, p = generate_art("青眼白龙", "龙", "光", 89631139, 8)
    print("\n".join(t))

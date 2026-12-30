# -*- coding: utf-8 -*-
"""GBA 像素风地图美术层（全部程序化绘制，不引入任何外部图片素材）

三部分：
  build_ground()  多层地表瓦片：草地 / 深草 / 土路 / 石板 / 水面 / 沙岸 / 岩地 / 岩壁 / 出口牌
  build_blend()   地表交界过渡：草土之间、路面与石板之间、陆地与水面之间的自动描边（水边有岸）
  build_objects() 立体对象：树、栅栏、花丛、石灯、木桥、卡店 / 旅馆 / 民居 / 道馆 / 冠军之门 / 城堡
                  统一 32x44，上溢 12 像素，形成屋顶立面与树冠的层次感
"""

import math
import random

import pygame

import tileset as T
from tileset import TILE, _dots, _dither, _line_h, _line_v, _new, _px, _rect, _shade

OVER = 12                     # 对象向上溢出的像素
OBJ_H = TILE + OVER

# 地表"硬度"优先级：数字大的材质在交界处把颜色压到数字小的一侧
PRIO = {",": 1, "G": 1, ".": 2, "R": 2, "P": 3, "s": 4, "~": 4}

EDGE_RGB = {
    ",": (106, 178, 96),
    "G": (70, 138, 76),
    ".": (204, 176, 126),
    "R": (124, 124, 134),
    "P": (198, 194, 182),
    "s": (216, 202, 158),
    "~": (76, 144, 214),
}

SAND = (218, 204, 160)
SHALLOW = (104, 176, 232)

# 对象占位的地表（对象本身透明叠在地面之上）
OBJ_BASE = {
    "T": ",", "F": ",", "f": ",", "o": "P", "=": "~",
    "S": "P", "H": "P", "M": "P", "Y": "P", "C": "P", "B": "P",
    "<": ",", ">": ",", "^": ",", "v": ",", " ": ",",
    "q": ",", "w": ",", "e": ",",
}
BUILDINGS = ("S", "H", "M", "Y", "C", "B")
PROPS = ("T", "F", "f", "o", "=")


def base_of(ch):
    return OBJ_BASE.get(ch, ch)


def prio_of(ch):
    return PRIO.get(base_of(ch), 0)


def masks_at(rows, x, y):
    """返回 (水边掩码, 硬地形掩码)，4 位：1=上 2=右 4=下 8=左"""
    base = base_of(rows[y][x])
    p = PRIO.get(base, 0)
    if not p:
        return 0, 0
    h = len(rows)
    w = len(rows[0])
    wm = hm = 0
    for bit, (dx, dy) in ((1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0))):
        nx, ny = x + dx, y + dy
        if not (0 <= nx < w and 0 <= ny < h):
            continue
        nb = base_of(rows[ny][nx])
        if nb == base:
            continue
        if base == "~":
            if nb not in ("~", "s"):
                wm |= bit
        elif nb in ("~", "s"):
            wm |= bit
        elif PRIO.get(nb, 0) > p:
            hm |= bit
    return wm, hm


def mask_at(rows, x, y):
    return masks_at(rows, x, y)[1]


def _grass(seed):
    s = _new((96, 168, 90))
    rng = random.Random(seed * 13 + 3)
    # 大尺度斑块：跨格形成起伏，而不是每格一条横纹
    for _ in range(6):
        cx, cy = rng.randrange(-2, 34), rng.randrange(-2, 34)
        rr = 6 + rng.randrange(8)
        col = rng.choice([(86, 156, 82), (106, 178, 98), (82, 150, 78), (100, 172, 94)])
        pygame.draw.ellipse(s, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(4, rr)))
    _dither(s, 0, 0, TILE, TILE, (90, 160, 86), 0.10, seed + 5)
    for _ in range(20):
        x, y = rng.randrange(1, 30), rng.randrange(4, 30)
        _px(s, x, y, (130, 200, 114))
        _px(s, x, y - 1, (120, 192, 106))
        _px(s, x + 1, y, (76, 144, 80))
    _dots(s, (64, 130, 72), seed + 9, 10)
    if seed % 2:
        _dots(s, (244, 242, 156), seed + 17, 2)
        _dots(s, (250, 250, 250), seed + 23, 1)
    return s


def _tall(seed):
    s = _new((68, 138, 74))
    rng = random.Random(seed + 11)
    for _ in range(5):
        cx, cy = rng.randrange(-2, 34), rng.randrange(-2, 34)
        rr = 6 + rng.randrange(7)
        col = rng.choice([(60, 128, 68), (80, 152, 84), (56, 122, 64)])
        pygame.draw.ellipse(s, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(4, rr)))
    _dither(s, 0, 0, TILE, TILE, (64, 132, 70), 0.2, seed)
    # 草丛簇：3-5 根一组，高矮错落，避免规则竖条
    for _ in range(5):
        bx = rng.randrange(1, 28)
        by = 12 + rng.randrange(18)
        for k in range(rng.randrange(3, 6)):
            x = bx + k * 2 + rng.randrange(-1, 2)
            h = 4 + rng.randrange(6)
            _line_v(s, x, by - h, by, (48, 110, 56))
            _px(s, x, by - h, (104, 180, 100))
        _px(s, bx + 1, by, (40, 96, 48))
    _dots(s, (40, 98, 48), seed + 13, 12)
    _dots(s, (112, 186, 106), seed + 29, 6)
    return s


def _dirt(seed):
    s = _new((198, 170, 120))
    rng = random.Random(seed + 7)
    for _ in range(6):
        cx, cy = rng.randrange(-2, 34), rng.randrange(-2, 34)
        rr = 6 + rng.randrange(8)
        col = rng.choice([(192, 164, 114), (208, 180, 128), (186, 158, 110), (202, 174, 122)])
        pygame.draw.ellipse(s, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(4, rr)))
    # 跨格大斑：让相邻格明暗位置不同，削弱 32px 平铺节奏
    for _ in range(3):
        cx, cy = rng.randrange(-8, 40), rng.randrange(-8, 40)
        rr = 12 + rng.randrange(12)
        col = rng.choice([(190, 162, 112), (208, 182, 132), (184, 156, 108)])
        pygame.draw.ellipse(s, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(6, rr)))
    # 车辙只在部分变体出现，且横向偏移随种子变化，避免格间对齐成竖条
    if seed % 2 == 0:
        bx = 8 + (seed % 3) * 3
        for x in (bx, bx + 13):
            _line_v(s, x, 0, TILE - 1, (190, 162, 112))
            _line_v(s, x + 1, 0, TILE - 1, (206, 178, 126))
    _dither(s, 0, 0, TILE, TILE, (192, 164, 114), 0.14, seed)
    for _ in range(9):
        x, y = rng.randrange(1, 29), rng.randrange(1, 29)
        _rect(s, x, y, 2, 1, (166, 138, 94))
        _px(s, x, y - 1, (228, 204, 160))
    for _ in range(2):
        x, y = rng.randrange(4, 24), rng.randrange(6, 26)
        for k in range(4):
            _px(s, x + k, y + (k % 2), (176, 148, 102))
    return s


def _water(seed):
    s = _new((58, 126, 202))
    _rect(s, 0, 0, TILE, 9, (68, 140, 214))
    _rect(s, 0, 9, TILE, 14, (58, 126, 202))
    _rect(s, 0, 23, TILE, 9, (48, 112, 186))
    rng = random.Random(seed + 3)
    for k, y in enumerate((6, 13, 20, 27)):
        x = rng.randrange(0, 6)
        while x < TILE - 3:
            w = 3 + rng.randrange(5)
            col = (114, 184, 240) if k % 2 == 0 else (96, 168, 230)
            _line_h(s, y, x, min(TILE - 1, x + w), col)
            x += w + 4 + rng.randrange(5)
    _dots(s, (152, 210, 248), seed + 5, 10)
    _dots(s, (38, 96, 170), seed + 7, 10)
    return s


def _rock(seed):
    """冠军之路的岩地：厚石面 + 凿痕 + 少量苔"""
    s = _new((104, 104, 114))
    _rect(s, 0, 0, TILE, 10, (116, 116, 126))
    _rect(s, 0, 10, TILE, 12, (104, 104, 114))
    _rect(s, 0, 22, TILE, 10, (92, 92, 102))
    rng = random.Random(seed + 4)
    for _ in range(6):
        x, y = rng.randrange(2, 27), rng.randrange(2, 27)
        w = 3 + rng.randrange(4)
        _rect(s, x, y, w, 2, (88, 88, 98))
        _rect(s, x, y - 1, w, 1, (124, 124, 136))
    _dither(s, 0, 0, TILE, TILE, (96, 96, 106), 0.18, seed)
    _line_h(s, 15, 0, TILE - 1, (80, 80, 90))
    _line_h(s, 16, 0, TILE - 1, (122, 122, 132))
    _dots(s, (78, 112, 80), seed + 9, 8)
    return s


def _wall(seed):
    """山壁：大尺度岩块起伏 + 纵向裂纹 + 受光岩棱，跨格衔接避免网格感"""
    s = _new((64, 68, 82))
    rng = random.Random(seed + 31)
    for _ in range(6):
        cx, cy = rng.randrange(-10, 42), rng.randrange(-10, 42)
        rr = 10 + rng.randrange(14)
        col = rng.choice([(56, 60, 74), (76, 80, 96), (50, 54, 68), (70, 74, 90)])
        pygame.draw.ellipse(s, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(6, rr)))
    # 受光岩棱
    for _ in range(8):
        x, y = rng.randrange(-2, 26), rng.randrange(-2, 26)
        w = 4 + rng.randrange(8)
        _rect(s, x, y, w, 1, (96, 102, 122))
        _rect(s, x, y + 1, w, 1, (74, 80, 98))
    # 一条断续裂纹（不画成规则竖条）
    if seed % 2 == 0:
        x = rng.randrange(4, 27)
        for k in range(rng.randrange(0, 10), TILE):
            if rng.random() < 0.35:
                continue
            if 0 <= k < TILE and 0 <= x < TILE:
                _px(s, x, k, (50, 54, 66))
            if rng.random() < 0.3:
                x += rng.choice((-1, 0, 1))
    _dither(s, 0, 0, TILE, TILE, (54, 58, 72), 0.14, seed)
    _dots(s, (44, 48, 60), seed + 19, 10)
    _dots(s, (112, 118, 138), seed + 7, 9)
    _dots(s, (72, 106, 74), seed + 3, 7)
    return s


def _flower_patch(seed):
    """可走的小花丛"""
    s = _grass(seed + 100)
    rng = random.Random(seed + 33)
    palette = [(246, 130, 150), (252, 238, 150), (245, 245, 252), (200, 160, 240)]
    for i in range(4):
        x, y = rng.randrange(3, 27), rng.randrange(7, 28)
        col = palette[(seed + i) % len(palette)]
        _rect(s, x, y, 2, 2, col)
        _px(s, x, y + 2, (86, 150, 84))
        _px(s, x + 1, y - 1, _shade(col, -36))
    return s


def _pebbles(seed):
    """可走的小碎石"""
    s = _grass(seed + 200)
    rng = random.Random(seed + 44)
    for _ in range(5):
        x, y = rng.randrange(3, 26), rng.randrange(7, 28)
        _rect(s, x, y, 3, 2, (174, 170, 162))
        _rect(s, x, y, 3, 1, (208, 204, 196))
        _px(s, x + 1, y + 2, (138, 136, 130))
    return s


def _clover(seed):
    """可走的三叶草/苔痕"""
    s = _grass(seed + 300)
    rng = random.Random(seed + 55)
    for _ in range(10):
        x, y = rng.randrange(2, 28), rng.randrange(6, 29)
        _px(s, x, y, (66, 130, 74))
        _px(s, x + 1, y, (86, 152, 88))
        _px(s, x, y + 1, (86, 152, 88))
    return s


def build_ground():
    g = {
        "#": [_wall(i) for i in range(4)],
        ",": [_grass(i) for i in range(4)],
        "G": [_tall(i) for i in range(4)],
        ".": [_dirt(i) for i in range(4)],
        "P": [T._stone(i) for i in range(3)],
        "~": [_water(i) for i in range(4)],
        "s": [T._shore(i) for i in range(3)],
        "R": [_rock(i) for i in range(3)],
    }
    for ch in ("<", ">", "^", "v"):
        g[ch] = [T._exit_tile(2, ch)]
    for ch, base in OBJ_BASE.items():
        g[ch] = g[base]
    g["q"] = [_flower_patch(i) for i in range(3)]
    g["w"] = [_pebbles(i) for i in range(3)]
    g["e"] = [_clover(i) for i in range(3)]
    return g


# ------------------------------------------------------------------ 过渡
def _rgba(col, a=255):
    if len(col) == 4:
        return col
    return (col[0], col[1], col[2], a)


def _band(s, side, col, depth, rng, jag=True):
    """在某一侧画 dither 侵入带（0 上 1 右 2 下 3 左），col 支持 RGBA"""
    col = _rgba(col)
    alt = (min(255, col[0] + 14), min(255, col[1] + 14), min(255, col[2] + 14), col[3])
    for d in range(depth):
        dens = 0.66 - 0.14 * d
        if side in (0, 2):
            y = d if side == 0 else TILE - 1 - d
            for x in range(TILE):
                if rng.random() < dens:
                    _px(s, x, y, col if rng.random() < 0.6 else alt)
        else:
            x = TILE - 1 - d if side == 1 else d
            for y in range(TILE):
                if rng.random() < dens:
                    _px(s, x, y, col if rng.random() < 0.6 else alt)
    if jag:
        for _ in range(10):
            if side in (0, 2):
                x = rng.randrange(TILE)
                y = (0 if side == 0 else TILE - 1) + (1 if rng.random() < 0.5 else -1)
                _px(s, x, y, col)
            else:
                y = rng.randrange(TILE)
                x = (TILE - 1 if side == 1 else 0) + (1 if rng.random() < 0.5 else -1)
                _px(s, x, y, col)


def _edge(ch, mask, kind):
    """透明叠加片：kind='w' 水边沙岸 / 'h' 硬地形压痕"""
    s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    rng = random.Random(mask * 131 + (7 if kind == "w" else 3))
    for side, bit in ((0, 1), (1, 2), (2, 4), (3, 8)):
        if not (mask & bit):
            continue
        if kind == "w":
            _band(s, side, SAND + (255,), 4, rng)
            _band(s, side, (152, 202, 234, 200), 1, rng, jag=False)
        else:
            base = EDGE_RGB.get(ch, (128, 128, 128))
            _band(s, side, (max(0, base[0] - 26), max(0, base[1] - 26), max(0, base[2] - 26), 175), 3, rng)
    return s


def build_blend():
    """{('w'|'h', 地表字符, 掩码): 透明边带 surface}"""
    out = {}
    for ch in (",", "G", ".", "R", "P", "~"):
        for m in range(1, 16):
            out[("w", ch, m)] = _edge(ch, m, "w")
            out[("h", ch, m)] = _edge(ch, m, "h")
    return out


def _tree(seed):
    """树：48x56 的大树冠，向上溢出，形成林冠的高低层次"""
    s = pygame.Surface((48, 56), pygame.SRCALPHA)
    rng = random.Random(seed + 41)
    cx = 24 + rng.choice((-2, 0, 2))
    cy = 26 + rng.randrange(0, 3)
    r = 19 + rng.randrange(0, 3)
    pygame.draw.ellipse(s, (52, 108, 58), pygame.Rect(cx - 16, 47, 32, 7))
    _rect(s, cx - 4, 40, 8, 15, (98, 68, 42))
    _rect(s, cx - 3, 40, 4, 15, (130, 96, 60))
    _rect(s, cx - 6, 52, 12, 3, (82, 56, 34))
    pygame.draw.circle(s, (40, 96, 52), (cx, cy + 2), r)
    pygame.draw.circle(s, (56, 122, 62), (cx - 1, cy), r - 3)
    pygame.draw.circle(s, (76, 146, 74), (cx - 4, cy - 4), r - 7)
    pygame.draw.circle(s, (98, 168, 88), (cx - 6, cy - 8), r - 11)
    for _ in range(42):
        a = rng.uniform(0, 6.283)
        d = rng.uniform(2, r - 2)
        x = int(cx - 2 + d * math.cos(a))
        y = int(cy - 2 + d * math.sin(a) * 0.94)
        _px(s, x, y, (118, 190, 100) if rng.random() < 0.42 else (46, 106, 56))
    _px(s, cx - 10, cy - 12, (146, 210, 120))
    return s


def _bush(seed):
    """矮灌木：让树林有空隙，不是每格都长成大树"""
    s = pygame.Surface((32, 44), pygame.SRCALPHA)
    rng = random.Random(seed + 61)
    pygame.draw.ellipse(s, (50, 104, 56), pygame.Rect(4, 33, 24, 6))
    for (dx, dy, rr) in ((11, 29, 8), (20, 30, 7), (16, 26, 8)):
        pygame.draw.circle(s, (58, 122, 64), (dx, dy), rr)
        pygame.draw.circle(s, (80, 150, 78), (dx - 1, dy - 2), rr - 3)
        pygame.draw.circle(s, (104, 174, 92), (dx - 2, dy - 4), max(2, rr - 5))
    for _ in range(12):
        _px(s, rng.randrange(6, 27), rng.randrange(21, 36), (128, 196, 108))
    return s


def _fence(seed):
    s = pygame.Surface((32, 44), pygame.SRCALPHA)
    for (y0, y1) in ((22, 25), (30, 33)):
        _rect(s, 0, y0, TILE, 3, (168, 132, 90))
        _rect(s, 0, y0, TILE, 1, (204, 170, 122))
        _rect(s, 0, y1 - 1, TILE, 1, (128, 96, 62))
    for x in (5, 16, 27):
        _rect(s, x, 18, 5, 24, (148, 112, 72))
        _rect(s, x, 18, 2, 24, (176, 140, 96))
        _rect(s, x, 17, 5, 2, (126, 94, 60))
        _px(s, x + 3, 18, (206, 174, 126))
    return s


def _flowers(seed):
    s = pygame.Surface((32, 44), pygame.SRCALPHA)
    rng = random.Random(seed + 21)
    palette = [(246, 118, 140), (250, 232, 132), (240, 240, 250), (198, 150, 240)]
    for i in range(7):
        x = 3 + rng.randrange(25)
        y = 16 + rng.randrange(22)
        col = palette[(seed + i) % len(palette)]
        _rect(s, x, y, 2, 2, col)
        _px(s, x, y + 2, (84, 148, 82))
        _px(s, x + 1, y + 3, (84, 148, 82))
        _px(s, x + 1, y - 1, _shade(col, -34))
    return s


def _lantern(seed):
    s = pygame.Surface((32, 44), pygame.SRCALPHA)
    _rect(s, 12, 30, 8, 14, (150, 148, 144))
    _rect(s, 13, 30, 3, 14, (188, 186, 180))
    _rect(s, 10, 42, 12, 2, (120, 118, 116))
    _rect(s, 9, 18, 14, 12, (104, 100, 96))
    _rect(s, 10, 19, 12, 10, (252, 226, 148))
    _rect(s, 11, 20, 10, 3, (255, 244, 196))
    _rect(s, 15, 19, 1, 10, (168, 140, 76))
    _rect(s, 8, 16, 16, 3, (70, 66, 64))
    _rect(s, 14, 13, 4, 4, (70, 66, 64))
    glow = pygame.Surface((32, 44), pygame.SRCALPHA)
    pygame.draw.circle(glow, (255, 238, 170, 46), (16, 24), 14)
    s.blit(glow, (0, 0))
    return s


def _bridge(seed):
    s = pygame.Surface((32, 44), pygame.SRCALPHA)
    _rect(s, 0, 14, TILE, 30, (172, 132, 88))
    for i in range(6):
        y = 15 + i * 5
        _rect(s, 0, y, TILE, 4, (196, 156, 106))
        _rect(s, 0, y, TILE, 1, (222, 186, 138))
        _rect(s, 0, y + 3, TILE, 1, (152, 114, 74))
        for x in (4, 26):
            _px(s, x, y + 1, (128, 94, 60))
    for x in (1, 29):
        _rect(s, x, 13, 2, 31, (140, 104, 66))
        _rect(s, x, 13, 1, 31, (176, 140, 96))
    return s


# ---------------------------------------------------------------- 建筑（48x56 双格立面）
def _base_slab(s):
    """门前铺装：让建筑落在地面上，而不是贴在草地上"""
    _rect(s, 1, 47, 46, 9, (178, 172, 152))
    _rect(s, 1, 47, 46, 1, (210, 204, 184))
    _rect(s, 1, 55, 46, 1, (138, 134, 118))
    for x in range(2, 47, 6):
        _line_v(s, x, 48, 55, (162, 156, 138))


def _facade(roof, wall, door_col, sign=None, twin_door=False, columns=False):
    s = pygame.Surface((48, 56), pygame.SRCALPHA)
    _base_slab(s)
    # 屋身投影（右侧与地面压暗）
    _rect(s, 44, 24, 4, 24, (0, 0, 0, 40))
    T._roof_shingles(s, 2, 0, 44, 22, roof[0], roof[1], roof[2])
    _rect(s, 0, 22, 48, 4, (22, 24, 32))        # 檐口阴影
    _rect(s, 0, 26, 48, 1, (48, 52, 64))
    T._wall_bricks(s, 4, 27, 40, 21, wall)
    _rect(s, 4, 27, 40, 2, _shade(wall, 24))    # 墙面顶部高光
    if twin_door:
        _rect(s, 19, 33, 14, 15, (52, 48, 64))
        _rect(s, 20, 34, 6, 14, (110, 94, 130))
        _rect(s, 26, 34, 6, 14, (110, 94, 130))
        _line_v(s, 26, 33, 47, (38, 34, 48))
        _rect(s, 20, 34, 6, 1, (154, 136, 176))
        _rect(s, 26, 34, 6, 1, (154, 136, 176))
        T._window(s, 7, 31, 9, 8)
        T._window(s, 33, 31, 9, 8)
    else:
        T._door(s, 20, 34, 9, 14, door_col)
        T._window(s, 7, 32, 10, 8)
        T._window(s, 32, 32, 10, 8)
    if columns:
        _rect(s, 5, 27, 3, 21, (206, 202, 194))
        _rect(s, 40, 27, 3, 21, (206, 202, 194))
    if sign == "gold":
        _rect(s, 15, 23, 18, 5, (250, 214, 92))
        _rect(s, 15, 23, 18, 1, (255, 244, 176))
        for i in range(4):
            _px(s, 18 + i * 4, 25, (124, 86, 40))
    elif sign == "white":
        _rect(s, 15, 23, 18, 5, (252, 244, 218))
        _rect(s, 15, 23, 18, 1, (255, 255, 246))
        _px(s, 21, 25, (158, 62, 54))
        _px(s, 23, 25, (158, 62, 54))
        _px(s, 25, 25, (158, 62, 54))
    return s


def _shop(seed):
    return _facade((72, 122, 208), (228, 214, 182), (152, 106, 68), sign="gold")


def _inn(seed):
    s = _facade((198, 82, 74), (240, 228, 200), (128, 84, 52), sign="white")
    _rect(s, 38, 2, 4, 8, (150, 148, 146))
    _rect(s, 38, 2, 2, 8, (184, 182, 180))
    return s


def _house(seed):
    return _facade((128, 106, 84), (222, 208, 178), (140, 100, 64))


def _gym(seed):
    """道馆：深红瓦大屋顶 + 檐下阴影 + 双开门 + 金色徽章浮雕 + 门前台阶"""
    s = pygame.Surface((48, 56), pygame.SRCALPHA)
    _base_slab(s)
    # 屋身右侧投影
    _rect(s, 44, 22, 4, 26, (0, 0, 0, 46))
    # 大屋顶（深红瓦，比民居高、比民居宽）
    T._roof_shingles(s, 1, 1, 46, 21, (150, 74, 70), (170, 92, 86), (120, 58, 56))
    _rect(s, 1, 1, 46, 2, (196, 116, 106))          # 屋脊高光
    _rect(s, 1, 21, 46, 3, (38, 24, 30))            # 檐口深影
    _rect(s, 0, 24, 48, 1, (74, 56, 62))
    # 山花与檐角装饰
    _rect(s, 3, 3, 42, 3, (130, 66, 62))
    for x in (3, 42):
        _rect(s, x, 6, 3, 15, (196, 176, 148))
        _rect(s, x, 6, 1, 15, (222, 204, 176))
    # 墙面
    T._wall_bricks(s, 5, 25, 38, 23, (186, 180, 168))
    _rect(s, 5, 25, 38, 2, (210, 204, 192))
    # 两侧柱
    for x in (6, 39):
        _rect(s, x, 25, 3, 23, (214, 208, 196))
        _rect(s, x, 25, 3, 1, (236, 232, 222))
        _rect(s, x - 1, 23, 5, 2, (188, 182, 170))
    # 窗
    T._window(s, 11, 29, 8, 7)
    T._window(s, 29, 29, 8, 7)
    # 双开门
    _rect(s, 18, 31, 12, 17, (46, 38, 56))
    _rect(s, 19, 32, 5, 16, (108, 88, 130))
    _rect(s, 25, 32, 5, 16, (108, 88, 130))
    _rect(s, 19, 32, 5, 1, (152, 134, 178))
    _rect(s, 25, 32, 5, 1, (152, 134, 178))
    _line_v(s, 24, 31, 48, (34, 28, 42))
    _px(s, 23, 40, (250, 214, 92))
    _px(s, 26, 40, (250, 214, 92))
    # 门楣金色徽章浮雕
    pygame.draw.circle(s, (232, 190, 78), (24, 27), 6)
    pygame.draw.circle(s, (255, 236, 158), (24, 27), 6, 1)
    pygame.draw.circle(s, (140, 96, 40), (24, 27), 6, 1)
    _px(s, 24, 24, (255, 250, 208))
    _px(s, 22, 28, (168, 120, 48))
    _px(s, 26, 28, (168, 120, 48))
    return s


def _champion_gate(seed):
    """冠军之门：两格宽双拱石制门楼"""
    w = 64
    s = pygame.Surface((w, 60), pygame.SRCALPHA)
    # 台基
    _rect(s, 0, 44, w, 14, (150, 146, 138))
    _rect(s, 0, 44, w, 2, (186, 182, 172))
    _dither(s, 0, 46, w, 12, (128, 124, 118), 0.25, seed)
    for x in range(2, w - 2, 9):
        _line_v(s, x, 47, 57, (124, 120, 114))
    # 门楼主体
    _rect(s, 2, 2, w - 4, 34, (96, 92, 108))
    _dither(s, 2, 2, w - 4, 34, (84, 80, 96), 0.2, seed)
    _rect(s, 2, 2, w - 4, 2, (124, 120, 136))
    for y in range(6, 36, 7):
        _line_h(s, 3, y, w - 4, (86, 82, 98))
    # 两侧立柱
    for x in (5, w - 11):
        _rect(s, x, 4, 6, 40, (198, 190, 170))
        _rect(s, x, 4, 2, 40, (228, 220, 200))
        _rect(s, x - 1, 2, 8, 3, (148, 142, 128))
        _rect(s, x - 2, 43, 10, 3, (132, 128, 118))
    # 双拱门
    for cx in (w // 4, w * 3 // 4):
        pygame.draw.circle(s, (232, 196, 96), (cx, 30), 12, 3)
        pygame.draw.circle(s, (255, 232, 150), (cx, 30), 12, 1)
        _rect(s, cx - 8, 32, 16, 20, (34, 30, 42))
        _rect(s, cx - 7, 33, 14, 19, (58, 48, 68))
        _line_v(s, cx, 33, 51, (44, 36, 54))
        pygame.draw.circle(s, (248, 216, 120), (cx, 27), 4)
        _px(s, cx, 25, (255, 246, 200))
    # 中央徽记
    pygame.draw.circle(s, (250, 214, 92), (w // 2, 12), 6)
    pygame.draw.circle(s, (255, 246, 200), (w // 2, 12), 6, 1)
    _px(s, w // 2, 12, (60, 44, 20))
    _dots(s, (255, 232, 150), seed + 3, 10, (4, 2, w - 8, 12))
    return s


def _castle(seed):
    s = pygame.Surface((48, 56), pygame.SRCALPHA)
    _base_slab(s)
    T._wall_bricks(s, 4, 16, 40, 32, (150, 148, 158))
    _rect(s, 4, 16, 40, 3, (178, 176, 186))
    for x in range(4, 44, 7):
        _rect(s, x, 8, 5, 8, (168, 166, 176))
        _rect(s, x, 8, 5, 1, (196, 194, 204))
    _rect(s, 19, 32, 10, 16, (48, 44, 60))
    _rect(s, 20, 33, 8, 15, (72, 64, 88))
    _line_v(s, 24, 32, 47, (40, 36, 52))
    for (x, y) in ((9, 22), (34, 22), (9, 30), (34, 30)):
        _rect(s, x, y, 4, 6, (60, 62, 84))
        _rect(s, x, y, 4, 1, (96, 98, 122))
    return s


def build_objects():
    """{地图字符: {"v": [surface...], "ox": 绘制偏移X, "oy": 绘制偏移Y}}"""
    big = {"ox": -8, "oy": -16}
    small = {"ox": 0, "oy": -12}
    trees = [_tree(i) for i in range(4)] + [_bush(0), _bush(1), None]
    return {
        "T": dict(big, v=trees),
        "F": dict(small, v=[_fence(1)]),
        "f": dict(small, v=[_flowers(1)]),
        "o": dict(small, v=[_lantern(1)]),
        "=": dict(small, v=[_bridge(1)]),
        "S": dict(big, v=[_shop(1)]),
        "H": dict(big, v=[_inn(1)]),
        "M": dict(big, v=[_house(1)]),
        "Y": dict(big, v=[_gym(1)]),
        "C": {"ox": 0, "oy": -16, "v": [_champion_gate(1)]},
        "B": dict(big, v=[_castle(1)]),
    }


def build_noise():
    """低频斑块噪声层：整片平铺后给地面压出明暗起伏，避免大面积纯色"""
    n = pygame.Surface((128, 128), pygame.SRCALPHA)
    rng = random.Random(17)
    for _ in range(50):
        cx, cy = rng.randrange(-6, 134), rng.randrange(-6, 134)
        rr = 10 + rng.randrange(24)
        if rng.random() < 0.55:
            col = (26, 58, 32, rng.randrange(6, 13))
        else:
            col = (252, 255, 224, rng.randrange(5, 10))
        pygame.draw.ellipse(n, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(6, rr)))
    return n

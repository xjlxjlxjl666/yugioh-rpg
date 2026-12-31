# -*- coding: utf-8 -*-
"""GBA（绿宝石）像素风地图美术层：全部程序化绘制，不引入任何外部图片素材。

分层
  build_ground()   地表瓦片：草地 / 深草 / 土路 / 石板 / 水面 / 沙岸 / 岩地 / 岩壁 / 木栈道 / 出口牌
                   每种材质 4~6 个变体，跨格斑块 + 草叶簇 + 石子 + 苔痕，避免整屏纯色与平铺感
  build_blend()    交界过渡：水边岸线与浪花、陆地靠水的湿沙、草地进土路的压边与草叶越界、
                   土路的石质路缘、石板接缝、岩地碎屑——路口与河岸不再是硬方块拼接
  build_objects()  立体对象：树 / 灌木 / 栅栏 / 花丛 / 石灯 / 路灯 / 木桶 / 木箱 / 长椅 /
                   路牌 / 大石 / 木桥 / 卡店 / 旅馆 / 民居 / 8 座道馆（各配属性色与徽章图腾）/
                   冠军之门 / 旧城堡
  build_noise()    低频明暗噪声层：整屏平铺，给地表压出起伏

所有对象统一"底部对齐单元格、向上溢出"的绘制方式（ox / oy），因此屋顶与树冠能压住上一格，
形成 GBA 时代那种有层次的俯视立体感。
"""

import math
import random

import pygame

import tileset as T
from tileset import TILE

OVER = 20                     # 对象向上溢出的像素
OBJ_H = TILE + OVER

# 地表"硬度"优先级：数字大的材质在交界处把颜色压到数字小的一侧
PRIO = {",": 1, "G": 1, ".": 2, "R": 2, "P": 3, "s": 4, "~": 4}

SAND = (222, 208, 164)
SAND_D = (196, 180, 136)
FOAM = (240, 248, 252)
SHALLOW = (110, 180, 234)

# 对象占位的地表（对象本身透明叠在地面之上）
OBJ_BASE = {
    "T": ",", "F": ",", "f": ",", "o": "P", "=": "~",
    "S": "P", "H": "P", "M": "P", "Y": "P", "C": "P", "B": "P",
    "<": ",", ">": ",", "^": ",", "v": ",", " ": ",",
    "q": ",", "w": ",", "e": ",", "h": ",", "m": ",", "n": ",",
    "b": "P", "x": "P", "l": "P", "p": "P", "i": ".", "j": ",",
    "d": "d",
}
BUILDINGS = ("S", "H", "M", "Y", "C", "B")
PROPS = ("T", "F", "f", "o", "=", "b", "x", "l", "p", "i", "j", "d")

# 道馆徽章 → 图腾画法
BADGE_MOTIF = {
    "岩石徽章": "rock", "水纹徽章": "water", "森罗徽章": "leaf", "岩窟徽章": "cave",
    "疾风徽章": "wind", "烈焰徽章": "flame", "幻影徽章": "phantom", "王者徽章": "crown",
}


# ------------------------------------------------------------------ 绘制工具
def _surf(w, h, col=None):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if col is not None:
        s.fill(col)
    return s


def _px(s, x, y, c):
    x, y = int(x), int(y)
    w, h = s.get_size()
    if 0 <= x < w and 0 <= y < h:
        s.set_at((x, y), c)


def _rect(s, x, y, w, h, c):
    s.fill(c, pygame.Rect(int(x), int(y), int(w), int(h)))


def _hline(s, y, x0, x1, c):
    _rect(s, x0, y, x1 - x0 + 1, 1, c)


def _vline(s, x, y0, y1, c):
    _rect(s, x, y0, 1, y1 - y0 + 1, c)


def _shade(c, d):
    return tuple(max(0, min(255, v + d)) for v in c[:3])


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _dither(s, x, y, w, h, c, density, seed):
    rng = random.Random(seed)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if rng.random() < density:
                _px(s, xx, yy, c)


def _dots(s, c, seed, n, area=None):
    rng = random.Random(seed)
    if area is None:
        w, h = s.get_size()
        x0, y0, aw, ah = 1, 1, w - 2, h - 2
    else:
        x0, y0, aw, ah = area
    for _ in range(n):
        _px(s, x0 + rng.randrange(aw), y0 + rng.randrange(ah), c)


def _shadow(s, cx, cy, rw, rh, a=70):
    sh = _surf(rw * 2, rh * 2)
    pygame.draw.ellipse(sh, (16, 30, 20, a), pygame.Rect(0, 0, rw * 2, rh * 2))
    s.blit(sh, (cx - rw, cy - rh))


def _blades(s, rng, bx, by, count, tall=6, col=None, tip=None, lean=True):
    """一簇草叶：中间高两边矮，带 1px 倾斜，顶端偏亮"""
    col = col or (70, 128, 68)
    tip = tip or (148, 208, 120)
    for k in range(count):
        x = bx + k * 2 + rng.randrange(-1, 2)
        hgt = tall - abs(k - count // 2) + rng.randrange(-1, 2)
        hgt = max(2, hgt)
        drift = 0
        if lean:
            drift = rng.choice((-1, 0, 0, 1))
        for d in range(hgt):
            xx = x + (drift if d >= hgt - 2 else 0)
            _px(s, xx, by - d, col if d < hgt - 2 else tip)
        _px(s, x + drift, by - hgt, tip)
        _px(s, x, by, _shade(col, -18))


# ------------------------------------------------------------------ 地表瓦片
# ---------------------------------------------------------------- 低频色场
_FIELD = {}


def _field(base, amp=6.0, key=0):
    """同一种材质共用的低频色场（缓存）。所有变体都从同一张色场起笔，
    相邻瓦片边界就没有色差断层，地面只呈现连续的明暗起伏；
    重复感改由每格不同的草簇/石子/斑块来破。"""
    k = (tuple(base), amp, key)
    if k in _FIELD:
        return _FIELD[k].copy()
    _FIELD[k] = _mottle(base, 1000 + key * 7, amp=amp)
    return _FIELD[k].copy()


def _mottle(base, seed, amp=6.0, size=16, smooth=3):
    """平滑低频色场：先在 16x16 上生成随机场并做环形均值平滑，再放大到 32x32，
    最后逐像素轻抖，得到没有硬边、也没有规律网格的大块明暗起伏。"""
    rng = random.Random(seed)
    grid = [[rng.uniform(-1.0, 1.0) for _ in range(size)] for _ in range(size)]
    for _ in range(smooth):
        ng = [[0.0] * size for _ in range(size)]
        for y in range(size):
            for x in range(size):
                tot = 0.0
                for dy in (-1, 0, 1):
                    row = grid[(y + dy) % size]
                    for dx in (-1, 0, 1):
                        tot += row[(x + dx) % size]
                ng[y][x] = tot / 9.0
        grid = ng
    m = max(max(abs(v) for v in row) for row in grid) or 1.0
    s = pygame.Surface((TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            v = grid[y // 2][x // 2] / m
            jit = rng.uniform(-0.16, 0.16)
            f = 1.0 + amp / 100.0 * (v + jit)
            s.set_at((x, y), tuple(max(0, min(255, int(base[i] * f))) for i in range(3)))
    return s


def _soft_blob(s, cx, cy, rw, rh, col, rng, dens=0.62):
    """抖动椭圆：边缘逐渐变稀，混进底色，避免硬边"色斑" """
    for y in range(-rh, rh + 1):
        for x in range(-rw, rw + 1):
            d = (x / float(rw)) ** 2 + (y / float(rh)) ** 2
            if d > 1.0:
                continue
            if rng.random() < dens * (1.0 - 0.6 * d):
                _px(s, cx + x, cy + y, col)


def _tuft(s, rng, bx, by, tall=4, col=(62, 122, 66), tip=(146, 208, 118)):
    """一小丛草：3 根短叶 + 根部暗影，短而聚，不是零散的竖线噪点"""
    _px(s, bx, by, (86, 146, 84))
    _px(s, bx + 2, by, (86, 146, 84))
    _px(s, bx + 4, by, (86, 146, 84))
    for k in range(3):
        x = bx + k * 2
        hh = max(1, tall - abs(k - 1) + rng.randrange(-1, 2))
        for d in range(hh):
            _px(s, x + (1 if (k != 1 and d >= hh - 1) else 0), by - d,
                col if d < hh - 1 else tip)


def _arcs(s, col, seed, n, area):
    x0, y0, w, h = area
    rng = random.Random(seed)
    for _ in range(n):
        x = x0 + rng.randrange(w)
        y = y0 + rng.randrange(h)
        ww = 4 + rng.randrange(6)
        pygame.draw.arc(s, col, pygame.Rect(x, y - 1, ww, 4), 0.35, 2.75, 1)


# ---------------------------------------------------------------- 地表瓦片
def _grass(seed):
    """草地：共享低频色场打底（无接缝），再加成簇草叶与少量石子/花，
    刻意压掉满屏细碎点噪，只留能看清形状的"簇"。"""
    s = _field((108, 174, 98), amp=6)
    rng = random.Random(seed * 97 + 11)
    # 深浅斑：2 块较大的柔和色斑，跨格连续
    for _ in range(2):
        cx, cy = rng.randrange(0, 32), rng.randrange(0, 32)
        rw = 12 + rng.randrange(9)
        _soft_blob(s, cx, cy, rw, max(4, rw // 2),
                   rng.choice([(100, 166, 92), (118, 186, 106)]), rng, 0.42)
    # 草簇：2~3 处，每处 2~3 根挨在一起，形成成簇的草叶而不是散点
    for _ in range(rng.randrange(2, 4)):
        cx, cy = rng.randrange(3, 26), rng.randrange(12, 31)
        for k in range(rng.randrange(2, 4)):
            _tuft(s, rng, cx + k * 3 - 2, cy + rng.randrange(-1, 2), tall=6)
    # 小石子（成组）
    if seed % 2 == 0:
        x, y = rng.randrange(4, 24), rng.randrange(8, 27)
        _rect(s, x, y, 3, 2, (176, 174, 164))
        _px(s, x, y, (212, 210, 200))
        _px(s, x + 1, y + 2, (146, 144, 136))
    # 花（成小丛）
    if seed % 3 == 0:
        x, y = rng.randrange(4, 22), rng.randrange(8, 26)
        col = (250, 242, 186) if seed % 2 == 0 else (246, 168, 190)
        for i, (dx, dy) in enumerate(((0, 0), (2, 1), (1, 3))):
            _px(s, x + dx, y + dy, col)
            _px(s, x + dx, y + dy - 1, _shade(col, 20))
        _px(s, x + 1, y + 4, (86, 150, 84))
    # 苔痕（成片，不是零星点）
    if seed % 4 == 1:
        _soft_blob(s, rng.randrange(2, 30), rng.randrange(6, 30), 6, 4, (74, 140, 78), rng, 0.4)
    return s


def _tall(seed):
    """深草：成簇草扇层叠，越靠下越暗，踩进去有明显"没到膝盖"的厚度"""
    s = _field((82, 146, 78), amp=6)
    rng = random.Random(seed + 5)
    for _ in range(3):
        _soft_blob(s, rng.randrange(0, 32), rng.randrange(0, 32),
                   9 + rng.randrange(8), 5 + rng.randrange(4),
                   rng.choice([(72, 134, 72), (96, 162, 90)]), rng, 0.5)
    if seed % 2 == 0:
        _rect(s, 0, 29, TILE, 3, (74, 132, 72))

    def fan(bx, by, blades, h, dark, light):
        for k in range(blades):
            x = bx + k * 2 - blades
            hh = max(2, h - abs(k - blades // 2) + rng.randrange(-1, 2))
            for d in range(hh):
                _px(s, x, by - d, dark if d < hh - 2 else light)
            _px(s, x, by - hh, light)

    for (by, h, dark, light, n) in ((31, 8, (54, 112, 60), (126, 192, 108), 4),
                                    (26, 8, (64, 126, 68), (140, 204, 116), 4),
                                    (20, 7, (76, 142, 78), (152, 214, 128), 3)):
        for _ in range(n):
            fan(rng.randrange(1, 27), by, 3 + rng.randrange(2), h, dark, light)
    for _ in range(4):
        _px(s, rng.randrange(1, 30), rng.randrange(3, 18), (156, 216, 130))
    return s


def _dirt(seed):
    s = _field((200, 171, 122), amp=7)
    rng = random.Random(seed + 7)
    for _ in range(3):
        _soft_blob(s, rng.randrange(0, 32), rng.randrange(0, 32),
                   9 + rng.randrange(9), 4 + rng.randrange(5),
                   rng.choice([(212, 186, 138), (188, 159, 112)]), rng, 0.5)
    # 被踩实的暗斑（低对比，成片）
    _soft_blob(s, rng.randrange(6, 26), rng.randrange(8, 24), 8, 4, (186, 157, 110), rng, 0.45)
    # 车辙：断续短划，纵向贯穿，读起来是被踩出来的路
    for bx in (6 + (seed % 3) * 2, 22 + (seed % 4) * 2):
        y = rng.randrange(0, 5)
        while y < TILE:
            ln = 4 + rng.randrange(7)
            _vline(s, bx, y, min(TILE - 1, y + ln), (186, 157, 110))
            _vline(s, bx + 1, y, min(TILE - 1, y + ln), (208, 182, 134))
            y += ln + 2 + rng.randrange(4)
    # 被踏实的浅坑与踩痕
    for _ in range(2):
        _soft_blob(s, rng.randrange(4, 28), rng.randrange(4, 28), 5, 3, (192, 162, 114), rng, 0.4)
    # 碎石：2x2，带高光与投影
    for _ in range(4):
        x, y = rng.randrange(1, 29), rng.randrange(2, 28)
        _rect(s, x, y, 2, 2, (176, 170, 156))
        _px(s, x, y, (210, 204, 190))
        _px(s, x, y + 2, (148, 140, 124))
    # 干裂土纹
    for _ in range(2):
        x, y = rng.randrange(3, 24), rng.randrange(4, 27)
        for k in range(4 + rng.randrange(4)):
            _px(s, x + k, y + (k % 2), (184, 156, 110))
    _dots(s, (218, 194, 150), seed + 23, 3)
    return s


def _stone(seed):
    """石板广场：暖调石材铺装。错缝四块石板 + 块面色差 + 细缝 + 磨痕，缝里长苔"""
    s = _field((163, 159, 147), amp=5)
    rng = random.Random(seed + 29)
    jy = 8 + (seed % 4) * 5
    jx = 5 + (seed * 7) % 14
    jx2 = (jx + 15) % 24 + 3
    # 四块石板各自轻微色差，整片不再是一块冷灰
    quads = ((0, 0, jx - 1, jy - 1), (jx, 0, TILE - 1, jy - 1),
             (0, jy, jx2 - 1, TILE - 1), (jx2, jy, TILE - 1, TILE - 1))
    for (x0, y0, x1, y1) in quads:
        if x1 <= x0 or y1 <= y0:
            continue
        d = rng.randrange(-5, 6)
        _rect(s, x0, y0, x1 - x0 + 1, y1 - y0 + 1,
              _shade((165, 161, 149), d))
        _hline(s, y0, x0, x1, _shade((165, 161, 149), d + 7))
    # 细缝：一条暗线，不再加高亮线，避免"瓷砖格"
    _hline(s, jy, 0, TILE - 1, (138, 134, 122))
    _vline(s, jx, 0, jy - 1, (140, 136, 124))
    _vline(s, jx2, jy, TILE - 1, (140, 136, 124))
    # 磨痕与凹坑
    for _ in range(3):
        x, y = rng.randrange(2, 24), rng.randrange(2, 26)
        _rect(s, x, y, 4 + rng.randrange(4), 1, (152, 148, 136))
    for _ in range(7):
        _px(s, rng.randrange(1, 31), rng.randrange(1, 31), (146, 142, 130))
    # 缝隙里的苔与小石子
    if seed % 2 == 0:
        for _ in range(4):
            x = rng.randrange(1, 27)
            _px(s, x, jy, (112, 146, 100))
            _px(s, x + 1, jy, (128, 158, 108))
    for _ in range(2):
        x, y = rng.randrange(3, 26), rng.randrange(3, 26)
        _px(s, x, y, (192, 188, 174))
        _px(s, x + 1, y + 1, (134, 130, 118))
    # ---- 4 种特别铺装，让大片广场不再是一块布
    kind = seed % 4
    if kind == 0:                      # 嵌入的深色石材（修补贴片）
        x, y = rng.randrange(2, 14), rng.randrange(2, 14)
        _rect(s, x, y, 9, 7, (146, 141, 128))
        _rect(s, x, y, 9, 1, (168, 163, 150))
        _rect(s, x + 1, y + 2, 7, 1, (136, 131, 118))
        _rect(s, x + 1, y + 4, 7, 1, (136, 131, 118))
    elif kind == 1:                    # 裂缝
        x, y = rng.randrange(3, 22), rng.randrange(2, 10)
        while y < TILE - 2:
            _px(s, x, y, (128, 124, 112))
            _px(s, x + 1, y, (152, 148, 136))
            x = max(1, min(29, x + rng.choice((-1, 0, 0, 1))))
            y += 1
    elif kind == 2:                    # 排水格栅
        px0, py0 = rng.randrange(2, 20), rng.randrange(2, 18)
        _rect(s, px0, py0, 10, 9, (120, 118, 108))
        _rect(s, px0 + 1, py0 + 1, 8, 7, (86, 86, 78))
        for i in range(2):
            _rect(s, px0 + 1, py0 + 2 + i * 3, 8, 1, (152, 150, 140))
    else:                              # 苔藓与杂草从缝里钻出
        for _ in range(5):
            x, y = rng.randrange(2, 30), rng.randrange(2, 30)
            _px(s, x, y, (104, 142, 96))
            _px(s, x + 1, y, (122, 158, 106))
            if rng.random() < 0.5:
                _px(s, x, y - 1, (140, 176, 112))
    return s


def _water(seed):
    """水面：纵向深浅渐变 + 零星浪弧 + 反光，不做满屏横条噪点"""
    s = _field((64, 144, 212), amp=6, key=1)
    rng = random.Random(seed * 13 + 3)
    # 深水 / 浅水低频谱块，跨格自然过渡，压掉整片一个蓝的问题
    for _ in range(2):
        _soft_blob(s, rng.randrange(-4, 36), rng.randrange(-4, 36),
                   10 + rng.randrange(8), 6 + rng.randrange(5),
                   rng.choice([(54, 130, 200), (80, 160, 222)]), rng, 0.4)
    # 浪脊：短弧，位置随变体与格子错开，连成一片也不会排成横线
    for k in range(2):
        y = rng.randrange(4, 24)
        x = rng.randrange(-6, 20)
        for i in range(2):
            w = 7 + i * 2
            pygame.draw.arc(s, (142, 198, 242), pygame.Rect(x + i * 12, y - 4, w, 7), 0.7, 2.45, 1)
            pygame.draw.arc(s, (44, 112, 184), pygame.Rect(x + i * 12, y, w, 6), 0.7, 2.45, 1)
    # 碎光：零星亮点，不再画竖向反光带（会形成整列虚线）
    for _ in range(2):
        x, y = rng.randrange(2, 30), rng.randrange(2, 30)
        _px(s, x, y, (176, 220, 248))
        _px(s, x + 1, y + 1, (128, 184, 234))
    return s


def _shore(seed):
    """沙岸：暖沙明暗 + 沙脊弧 + 卵石贝壳，靠近水面一侧偏湿偏暗"""
    s = _field((224, 206, 156), amp=7, key=2)
    rng = random.Random(seed + 13)
    for _ in range(3):
        _soft_blob(s, rng.randrange(0, 32), rng.randrange(0, 32),
                   10 + rng.randrange(8), 5 + rng.randrange(4),
                   rng.choice([(236, 220, 172), (202, 184, 136)]), rng, 0.55)
    _arcs(s, (194, 176, 128), seed + 5, 6, (0, 2, 28, 28))
    _arcs(s, (246, 234, 196), seed + 15, 4, (0, 2, 28, 28))
    for _ in range(3):
        x, y = rng.randrange(1, 28), rng.randrange(2, 28)
        _rect(s, x, y, 2, 2, (178, 170, 148))
        _px(s, x, y, (214, 208, 188))
        _px(s, x, y + 2, (146, 138, 118))
    if seed % 2 == 0:
        x, y = rng.randrange(4, 26), rng.randrange(6, 26)
        _px(s, x, y, (252, 246, 234))
        _px(s, x + 1, y, (248, 230, 226))
        _px(s, x, y - 1, (254, 252, 240))
    _dots(s, (198, 182, 134), seed + 17, 6)
    _dots(s, (240, 230, 190), seed + 29, 5)
    return s


def _rock(seed):
    """岩地：大块石板不规则错缝 + 凿痕 + 苔，避免规则砖墙感"""
    s = _field((110, 110, 120), amp=7, key=3)
    rng = random.Random(seed + 4)
    # 不规则石板边（断续线，而非整条横线）
    for (y, x0, x1) in ((0, 0, TILE - 1), (16, 0, TILE - 1)):
        x = x0
        while x < x1:
            ln = 9 + rng.randrange(10)
            _hline(s, y, x, min(TILE - 1, x + ln), (90, 90, 100))
            _hline(s, min(TILE - 1, y + 1), x, min(TILE - 1, x + ln), (126, 126, 138))
            x += ln + 2 + rng.randrange(4)
    for _ in range(2):
        x = rng.randrange(1, 30)
        y0 = rng.choice((1, 17))
        length = 8 + rng.randrange(9)
        _vline(s, x, y0, min(TILE - 1, y0 + length), (88, 88, 98))
    for _ in range(3):
        x, y = rng.randrange(1, 24), rng.randrange(3, 26)
        w = 5 + rng.randrange(6)
        _rect(s, x, y, w, 1, (98, 98, 108))
        _rect(s, x, y - 1, w, 1, (128, 128, 140))
    for _ in range(2):
        x, y = rng.randrange(2, 27), rng.randrange(2, 28)
        _rect(s, x, y, 3, 2, (130, 130, 142))
        _px(s, x, y, (154, 154, 166))
    _dots(s, (86, 124, 88), seed + 9, 5)
    _dots(s, (74, 110, 78), seed + 21, 3)
    return s


def _wall(seed):
    """山壁：大块岩面起伏（受光棱 + 暗底）叠加断续裂缝，读起来是岩体而不是地砖"""
    s = _field((68, 70, 84), amp=9, key=4)
    rng = random.Random(seed + 31)
    # 2~3 块大岩面：多边形 + 左上受光、右下压暗
    for _ in range(3):
        cx, cy = rng.randrange(-4, 36), rng.randrange(-4, 36)
        rw = 9 + rng.randrange(9)
        rh = 6 + rng.randrange(7)
        pts = [(cx - rw, cy + rh // 2), (cx - rw // 2, cy - rh),
               (cx + rw // 2, cy - rh + 3), (cx + rw, cy + rh // 3),
               (cx + rw // 3, cy + rh), (cx - rw // 2, cy + rh - 2)]
        pygame.draw.polygon(s, (80, 83, 99), pts)
        inner = [(x + 1, y + 1) for (x, y) in pts]
        pygame.draw.polygon(s, (92, 95, 112), inner)
        # 受光棱（左上）与暗底（右下）
        pygame.draw.line(s, (122, 126, 146), pts[1], pts[2], 1)
        pygame.draw.line(s, (104, 108, 126), pts[0], pts[1], 1)
        pygame.draw.line(s, (48, 50, 64), pts[4], pts[5], 1)
        pygame.draw.line(s, (52, 54, 68), pts[3], pts[4], 1)
    # 断续裂缝
    for _ in range(2):
        x = rng.randrange(3, 28)
        y = 0
        while y < TILE:
            if rng.random() < 0.30:
                y += 1
                continue
            _px(s, x, y, (44, 46, 58))
            if rng.random() < 0.22:
                _px(s, x + 1, y, (56, 58, 72))
            x = max(1, min(30, x + rng.choice((-1, 0, 0, 1))))
            y += 1
    # 岩屑高光与苔
    _dots(s, (118, 122, 142), seed + 7, 5)
    _dots(s, (54, 56, 70), seed, 6)
    _dots(s, (86, 120, 86), seed + 3, 4)
    return s


def _plank(seed):
    """木栈道 / 码头：连续横向木板，只有板缝细线，不画逐格边框与立柱，
    这样连成一片时读作一整条木栈道而不是拼起来的箱子。"""
    s = pygame.Surface((TILE, TILE))
    s.fill((158, 118, 80))
    rng = random.Random(seed + 51)
    for i in range(4):
        y = i * 8
        col = (186, 146, 100)
        _rect(s, 0, y, TILE, 7, col)
        _rect(s, 0, y, TILE, 1, (212, 176, 128))
        _rect(s, 0, y + 6, TILE, 1, (132, 98, 66))
        for _ in range(3):
            x = rng.randrange(1, 27)
            _rect(s, x, y + 2 + rng.randrange(3), 2 + rng.randrange(3), 1, (172, 134, 92))
        for x in (5, 21):
            _px(s, x, y + 3, (128, 100, 72))
    _dots(s, (118, 86, 58), seed + 3, 6)
    return s


def _exit_tile(seed, arrow):
    """出口：土路上的木质指引牌，明确告诉玩家这里能走出去"""
    s = _dirt(seed)
    _rect(s, 15, 8, 3, 22, (128, 94, 60))
    _rect(s, 15, 8, 1, 22, (170, 132, 90))
    _rect(s, 4, 5, 24, 13, (108, 76, 46))
    _rect(s, 5, 6, 22, 11, (204, 168, 112))
    _rect(s, 5, 6, 22, 1, (232, 200, 148))
    _rect(s, 5, 16, 22, 1, (162, 126, 78))
    col = (250, 246, 228)
    dk = (150, 116, 72)
    cx, cy = 16, 11
    if arrow in ("<", ">"):
        d = -1 if arrow == "<" else 1
        for i in range(5):
            hh = 4 - i
            _rect(s, cx + d * i, cy - hh, 1, hh * 2 + 1, col)
        _rect(s, cx - d * 4, cy - 2, 4, 5, col)
    else:
        d = -1 if arrow == "^" else 1
        for i in range(5):
            ww = 4 - i
            _rect(s, cx - ww, cy + d * i, ww * 2 + 1, 1, col)
        _rect(s, cx - 2, cy - d * 4, 5, 4, col)
    _px(s, 8, 8, dk)
    _px(s, 25, 14, dk)
    return s


# ---------------------------------------------------------------- 可走装饰（地面层）
def _deco_flowers(seed):
    s = _grass(seed + 100)
    rng = random.Random(seed + 33)
    palette = [(246, 126, 148), (252, 238, 152), (246, 246, 252), (200, 158, 240)]
    for i in range(6):
        x, y = rng.randrange(2, 27), rng.randrange(6, 28)
        col = palette[(seed + i) % len(palette)]
        _rect(s, x, y, 2, 2, col)
        _px(s, x, y - 1, _shade(col, 26))
        _px(s, x + 1, y + 2, (86, 150, 84))
        _px(s, x, y + 2, (70, 132, 70))
        _px(s, x + 1, y + 1, _shade(col, -40))
    return s


def _deco_pebbles(seed):
    """碎石（可走）：3~4 块大小不一的小石头聚在一起，带高光与投影"""
    s = _grass(seed + 200)
    rng = random.Random(seed + 44)
    cx, cy = rng.randrange(6, 22), rng.randrange(10, 26)
    for i in range(4):
        x = cx + rng.randrange(-4, 6)
        y = cy + rng.randrange(-3, 5)
        w = 3 + rng.randrange(3)
        _rect(s, x, y, w, 2 + rng.randrange(2), (172, 168, 158))
        _rect(s, x, y, w, 1, (208, 204, 194))
        _px(s, x + 1, y + 2, (140, 136, 128))
    return s


def _deco_moss(seed):
    """苔痕（可走）：一小片贴地苔藓 + 几根短草，成片而非零星噪点"""
    s = _grass(seed + 300)
    rng = random.Random(seed + 55)
    cx, cy = rng.randrange(8, 22), rng.randrange(10, 26)
    _soft_blob(s, cx, cy, 7, 4, (84, 148, 88), rng, 0.42)
    _soft_blob(s, cx + 1, cy - 1, 4, 3, (104, 168, 102), rng, 0.3)
    for _ in range(3):
        _tuft(s, rng, cx - 4 + rng.randrange(0, 9), cy + 2 + rng.randrange(0, 3), tall=4)
    return s


def _deco_tuft(seed):
    """高草簇（可走）：叶长不齐、部分倾斜、只在少数叶尖发亮，
    底部压一小片暗影，读起来是一丛草而不是一把梳子。"""
    s = _grass(seed + 400)
    rng = random.Random(seed + 77)
    plan = [
        [(9, 30, 5), (20, 31, 4)],
        [(16, 29, 6)],
        [(6, 31, 4), (14, 30, 5), (24, 29, 3)],
        [(22, 30, 6), (11, 28, 3)],
    ][seed % 4]
    for (bx, by, n) in plan:
        sx = bx - 2
        for k in range(n * 3):
            _px(s, sx + k, by + 1, (86, 146, 84) if k % 2 == 0 else (72, 130, 72))
        for k in range(n):
            x = bx + k * 2 + rng.randrange(-1, 1)
            hgt = 4 + rng.randrange(0, 5)
            lean = rng.choice((-1, 0, 0, 0, 1))
            bright = (k == 1) or (rng.random() < 0.28)
            for d in range(hgt):
                xx = x + (lean if d >= hgt - 2 else 0)
                col = (58, 120, 64) if d < hgt - 1 else ((150, 212, 122) if bright else (86, 148, 86))
                _px(s, xx, by - d, col)
            if bright:
                _px(s, x + lean, by - hgt - 1, (168, 226, 138))
    return s


def _deco_mushroom(seed):
    s = _grass(seed + 500)
    rng = random.Random(seed + 88)
    for i in range(3):
        x, y = rng.randrange(4, 26), rng.randrange(10, 28)
        cap = [(226, 96, 86), (238, 190, 96), (198, 116, 90)][(seed + i) % 3]
        _rect(s, x, y, 2, 4, (238, 232, 214))       # 菌柄
        _rect(s, x - 2, y - 3, 6, 4, cap)           # 菌盖
        _rect(s, x - 1, y - 4, 4, 2, _shade(cap, 22))
        _px(s, x - 1, y - 2, (252, 246, 236))
        _px(s, x + 2, y - 1, (252, 246, 236))
        _px(s, x - 2, y + 1, (86, 146, 84))
    return s


def _deco_rubble(seed):
    s = _grass(seed + 600)
    rng = random.Random(seed + 99)
    for _ in range(5):
        x, y = rng.randrange(2, 24), rng.randrange(8, 28)
        w = 4 + rng.randrange(3)
        _rect(s, x, y, w, 3, (168, 164, 156))
        _rect(s, x, y, w, 1, (206, 202, 194))
        _px(s, x + 1, y + 3, (132, 130, 124))
    _dots(s, (150, 146, 138), seed + 5, 6)
    return s


# ------------------------------------------------------------------ 交界过渡
def _rgba(col, a=255):
    if len(col) == 4:
        return col
    return (col[0], col[1], col[2], a)


def _band(s, side, col, depth, rng, jag=True, dens0=0.66):
    """在某一侧画 dither 侵入带（0 上 1 右 2 下 3 左），col 支持 RGBA"""
    col = _rgba(col)
    alt = (min(255, col[0] + 16), min(255, col[1] + 16), min(255, col[2] + 16), col[3])
    for d in range(depth):
        dens = dens0 - 0.14 * d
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
        for _ in range(12):
            if side in (0, 2):
                x = rng.randrange(TILE)
                y = (0 if side == 0 else TILE - 1) + (1 if rng.random() < 0.5 else -1)
                _px(s, x, y, col)
            else:
                y = rng.randrange(TILE)
                x = (TILE - 1 if side == 1 else 0) + (1 if rng.random() < 0.5 else -1)
                _px(s, x, y, col)


def _side_line(s, side, col, inset=0, thick=1):
    col = _rgba(col)
    for t in range(thick):
        if side in (0, 2):
            y = inset + t if side == 0 else TILE - 1 - inset - t
            _hline(s, y, 0, TILE - 1, col)
        else:
            x = TILE - 1 - inset - t if side == 1 else inset + t
            _vline(s, x, 0, TILE - 1, col)


def _edge(ch, mask, kind):
    """透明叠加片：kind='w' 水边/湿沙，'h' 硬地形压边（路缘、草地越界、石板缝）"""
    s = _surf(TILE, TILE)
    rng = random.Random(mask * 131 + (7 if kind == "w" else 3) + (ord(ch) if ch else 0))
    sides = [(0, 1), (1, 2), (2, 4), (3, 8)]
    for side, bit in sides:
        if not (mask & bit):
            continue
        if kind == "w":
            if ch == "~":
                # 水面靠岸：湿沙 + 一道浪花
                _band(s, side, SAND_D + (255,), 3, rng, dens0=0.8)
                _side_line(s, side, FOAM + (235,), 0, 1)
                for _ in range(10):
                    if side in (0, 2):
                        x = rng.randrange(TILE)
                        y = (1 if side == 0 else TILE - 2)
                        _px(s, x, y, FOAM + (255,))
                    else:
                        y = rng.randrange(TILE)
                        x = (TILE - 2 if side == 1 else 1)
                        _px(s, x, y, FOAM + (255,))
            else:
                # 陆地靠水：湿沙带 + 浅水反光
                _band(s, side, SAND + (255,), 3, rng, dens0=0.72)
                _side_line(s, side, (162, 208, 240, 210), 0, 1)
        else:
            if ch in (",", "G"):
                # 草地被硬地形压边：暗绿侵入 + 越界的草叶
                _band(s, side, (74, 136, 74, 185), 3, rng, dens0=0.6)
                for _ in range(6):
                    if side in (0, 2):
                        x = rng.randrange(TILE)
                        y = 0 if side == 0 else TILE - 1
                        hgt = 2 + rng.randrange(2)
                        for d in range(hgt):
                            _px(s, x, y + (-d if side == 0 else d), (86, 152, 86))
                    else:
                        y = rng.randrange(TILE)
                        x = 0 if side == 3 else TILE - 1
                        hgt = 2 + rng.randrange(2)
                        for d in range(hgt):
                            _px(s, x + (d if side == 1 else -d), y, (86, 152, 86))
            elif ch == ".":
                # 土路顶到草地：石质路缘（亮面 + 暗缝）
                _side_line(s, side, (216, 196, 150, 230), 0, 1)
                _side_line(s, side, (170, 142, 100, 200), 1, 1)
                _band(s, side, (188, 160, 112, 150), 2, rng, dens0=0.42)
            elif ch == "P":
                _side_line(s, side, (210, 206, 194, 220), 0, 1)
                _band(s, side, (162, 158, 146, 150), 2, rng, dens0=0.36)
            elif ch == "R":
                _band(s, side, (78, 78, 88, 190), 3, rng, dens0=0.55)
                for _ in range(5):
                    if side in (0, 2):
                        x = rng.randrange(TILE)
                        y = 0 if side == 0 else TILE - 1
                        _px(s, x, y, (128, 128, 140))
                    else:
                        y = rng.randrange(TILE)
                        x = 0 if side == 3 else TILE - 1
                        _px(s, x, y, (128, 128, 140))
            elif ch == "s":
                _band(s, side, SAND_D + (200,), 2, rng, dens0=0.5)
    return s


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


def base_of(ch):
    return OBJ_BASE.get(ch, ch)


def prio_of(ch):
    return PRIO.get(base_of(ch), 0)


# ------------------------------------------------------------------ 立体对象
def _tree(seed):
    """大树：48x64 少线条程序化树冠。4 个变体分别做成阔冠、高冠、双层冠、偏冠，
    多株相邻时树冠互相叠压成林冠，不再是同一棵树的复制。"""
    s = _surf(48, 64)
    rng = random.Random(seed + 41)
    _shadow(s, 24, 55, 14 + (seed % 3) * 2, 4, 66)
    trunk_x = 22 + (seed % 3) - 1
    _rect(s, trunk_x - 3, 36, 8, 22, (92, 62, 40))
    _rect(s, trunk_x - 2, 36, 3, 22, (126, 92, 56))
    _rect(s, trunk_x + 2, 36, 2, 22, (76, 50, 32))
    for y in (43, 48, 52):
        _hline(s, y, trunk_x - 2, trunk_x + 3, (72, 48, 30))
    _rect(s, trunk_x - 6, 54, 14, 4, (84, 56, 34))
    _rect(s, trunk_x - 5, 54, 14, 1, (110, 78, 46))
    if seed % 4 == 0:                                  # 阔冠
        clumps = [(24, 26, 16), (13, 30, 11), (35, 30, 11), (24, 13, 11)]
    elif seed % 4 == 1:                                # 高冠
        clumps = [(24, 22, 13), (20, 12, 9), (28, 14, 8), (16, 30, 9), (32, 29, 9)]
    elif seed % 4 == 2:                                # 双层冠
        clumps = [(24, 18, 12), (18, 30, 12), (31, 30, 11), (24, 34, 9)]
    else:                                              # 偏冠
        clumps = [(20, 24, 14), (32, 27, 10), (13, 30, 9), (22, 14, 9)]
    for (cx, cy, r) in clumps:
        pygame.draw.circle(s, (34, 88, 48), (cx, cy + 2), r)
        pygame.draw.circle(s, (50, 114, 58), (cx, cy), r - 1)
    for (cx, cy, r) in clumps:
        pygame.draw.circle(s, (72, 144, 72), (cx - 1, cy - 1), max(3, r - 4))
    for (cx, cy, r) in clumps:
        pygame.draw.circle(s, (98, 170, 88), (cx - 2, cy - 3), max(2, r - 7))
    for (cx, cy, r) in clumps[:2]:
        pygame.draw.circle(s, (118, 190, 100), (cx - 3, cy - 5), max(2, r - 9))
    for _ in range(56):
        a = rng.uniform(0, 6.283)
        d = rng.uniform(2, 15)
        x = int(24 + d * math.cos(a))
        y = int(24 + d * math.sin(a) * 0.92)
        _px(s, x, y, (120, 194, 100) if rng.random() < 0.40 else (38, 96, 52))
    for _ in range(8):
        _px(s, rng.randrange(9, 40), rng.randrange(9, 38), (144, 210, 120))
    if seed % 3 == 1:                       # 结果的树
        for _ in range(5):
            x, y = rng.randrange(13, 36), rng.randrange(14, 36)
            _px(s, x, y, (224, 90, 84))
            _px(s, x, y - 1, (250, 146, 130))
    return s


def _bush(seed):
    s = _surf(32, 44)
    rng = random.Random(seed + 61)
    _shadow(s, 16, 38, 11, 4, 66)
    for (dx, dy, rr) in ((11, 30, 8), (20, 31, 7), (16, 26, 9)):
        pygame.draw.circle(s, (44, 102, 54), (dx, dy + 1), rr)
        pygame.draw.circle(s, (62, 128, 66), (dx, dy), rr - 1)
        pygame.draw.circle(s, (86, 156, 80), (dx - 1, dy - 2), max(2, rr - 3))
        pygame.draw.circle(s, (110, 180, 96), (dx - 2, dy - 4), max(2, rr - 5))
    for _ in range(14):
        _px(s, rng.randrange(5, 27), rng.randrange(18, 36), (132, 200, 110))
    if seed % 2:
        for _ in range(3):
            _px(s, rng.randrange(8, 25), rng.randrange(22, 34), (226, 120, 120))
    return s


def _fence(seed):
    """木栅栏：立柱出头带帽、两道扁横杆带下缘投影，脚下有草，读起来是一段围栏"""
    s = _surf(32, 44)
    _shadow(s, 16, 40, 15, 3, 58)
    # 两道横杆（先画杆，再压立柱，交界更自然）
    for (y0, hh) in ((21, 3), (30, 3)):
        _rect(s, 0, y0, TILE, hh, (168, 130, 88))
        _rect(s, 0, y0, TILE, 1, (206, 172, 122))
        _rect(s, 0, y0 + hh - 1, TILE, 1, (128, 96, 62))
        _rect(s, 0, y0 + hh, TILE, 1, (96, 70, 44, 90))
    # 立柱：两根（16px 间距），出头 4px 带斜帽
    for x in (4, 20):
        _rect(s, x, 16, 4, 24, (150, 114, 74))
        _rect(s, x, 16, 2, 24, (186, 150, 104))
        _rect(s, x + 3, 16, 1, 24, (124, 92, 60))
        _px(s, x, 15, (122, 90, 58))
        _px(s, x + 1, 14, (122, 90, 58))
        _px(s, x + 2, 15, (122, 90, 58))
        _px(s, x + 3, 16, (150, 114, 74))
        _px(s, x + 1, 22, (112, 82, 52))
        _px(s, x + 1, 31, (112, 82, 52))
    # 立脚下的小草
    rng = random.Random(seed + 3)
    for x in (2, 9, 18, 26):
        for k in range(2):
            _px(s, x + k, 40 - k, (86, 150, 84))
            _px(s, x + k, 41 - k, (64, 122, 66))
    return s


def _flowers_obj(seed):
    s = _surf(32, 44)
    rng = random.Random(seed + 21)
    palette = [(246, 118, 140), (252, 232, 140), (240, 240, 250), (198, 150, 240)]
    for i in range(9):
        x = 2 + rng.randrange(27)
        y = 14 + rng.randrange(24)
        col = palette[(seed + i) % len(palette)]
        _rect(s, x, y, 2, 2, col)
        _px(s, x, y + 2, (84, 148, 82))
        _px(s, x + 1, y + 3, (84, 148, 82))
        _px(s, x + 1, y - 1, _shade(col, -34))
    return s


def _lantern_stone(seed):
    s = _surf(32, 44)
    _shadow(s, 16, 42, 9, 3, 66)
    _rect(s, 11, 30, 10, 14, (146, 144, 138))
    _rect(s, 12, 30, 4, 14, (186, 184, 176))
    _rect(s, 9, 41, 14, 3, (118, 116, 112))
    _rect(s, 8, 17, 16, 13, (104, 100, 96))
    _rect(s, 9, 18, 14, 11, (252, 228, 152))
    _rect(s, 10, 19, 12, 3, (255, 246, 200))
    _vline(s, 15, 18, 28, (168, 140, 76))
    _rect(s, 7, 15, 18, 3, (72, 68, 66))
    _rect(s, 13, 11, 6, 5, (72, 68, 66))
    _rect(s, 12, 9, 8, 3, (86, 82, 78))
    glow = _surf(32, 44)
    pygame.draw.circle(glow, (255, 238, 170, 44), (16, 24), 15)
    s.blit(glow, (0, 0))
    return s


def _lamp(seed):
    """街灯：铁杆 + 灯头 + 光晕，给城镇广场一点生活气"""
    s = _surf(32, 44)
    _shadow(s, 16, 42, 8, 3, 60)
    _rect(s, 12, 40, 9, 3, (96, 96, 104))
    _rect(s, 14, 18, 4, 24, (110, 110, 120))
    _rect(s, 14, 18, 2, 24, (150, 150, 162))
    _rect(s, 10, 12, 12, 3, (86, 86, 96))
    _rect(s, 11, 4, 10, 9, (74, 74, 84))
    _rect(s, 12, 5, 8, 7, (252, 226, 150))
    _rect(s, 13, 6, 6, 2, (255, 246, 202))
    _rect(s, 13, 15, 6, 2, (86, 86, 96))
    _px(s, 15, 2, (120, 120, 132))
    glow = _surf(32, 44)
    pygame.draw.circle(glow, (255, 236, 168, 40), (16, 10), 13)
    s.blit(glow, (0, 0))
    return s


def _barrel(seed):
    s = _surf(32, 44)
    rng = random.Random(seed + 71)
    _shadow(s, 16, 40, 9, 3, 70)
    _rect(s, 9, 16, 14, 26, (146, 104, 62))
    _rect(s, 10, 16, 5, 26, (176, 134, 84))
    _rect(s, 9, 16, 14, 3, (110, 78, 48))
    for y in (21, 28, 35):
        _rect(s, 8, y, 16, 3, (108, 108, 118))
        _rect(s, 8, y, 16, 1, (150, 150, 162))
    _rect(s, 9, 18, 14, 2, (196, 158, 104))
    _px(s, 12, 24, (120, 88, 56))
    _px(s, 20, 31, (120, 88, 56))
    _dots(s, (108, 78, 48), seed + 5, 5, (10, 18, 12, 20))
    return s


def _crate(seed):
    s = _surf(32, 44)
    _shadow(s, 16, 40, 10, 3, 70)
    _rect(s, 7, 18, 18, 24, (166, 124, 78))
    _rect(s, 8, 19, 16, 22, (198, 156, 104))
    _rect(s, 8, 19, 16, 1, (224, 186, 132))
    for y in (26, 33):
        _rect(s, 8, y, 16, 2, (150, 110, 70))
    for x in (14,):
        _vline(s, x, 19, 40, (150, 110, 70))
    _rect(s, 7, 18, 18, 2, (128, 92, 56))
    _px(s, 10, 22, (120, 86, 52))
    _px(s, 22, 36, (120, 86, 52))
    return s


def _bench(seed):
    s = _surf(32, 44)
    _shadow(s, 16, 40, 12, 3, 66)
    _rect(s, 4, 26, 24, 4, (188, 146, 96))
    _rect(s, 4, 26, 24, 1, (222, 182, 128))
    _rect(s, 6, 34, 20, 3, (176, 134, 88))
    _rect(s, 6, 34, 20, 1, (208, 168, 116))
    for x in (6, 23):
        _rect(s, x, 28, 3, 12, (108, 108, 116))
        _rect(s, x, 28, 1, 12, (146, 146, 158))
    for x in (7, 12, 17, 22):
        _rect(s, x, 18, 2, 9, (166, 126, 82))
    _rect(s, 5, 16, 22, 3, (196, 156, 102))
    _rect(s, 5, 16, 22, 1, (226, 190, 136))
    _px(s, 9, 30, (232, 196, 140))
    return s


def _signpost(seed):
    """路牌：木柱 + 两块指路板，板上画箭头与点阵字位"""
    s = _surf(32, 44)
    _shadow(s, 16, 41, 8, 3, 66)
    _rect(s, 14, 14, 4, 28, (132, 96, 60))
    _rect(s, 14, 14, 2, 28, (172, 134, 90))
    _rect(s, 3, 8, 20, 9, (110, 78, 46))
    _rect(s, 4, 9, 18, 7, (206, 170, 116))
    _rect(s, 4, 9, 18, 1, (234, 202, 150))
    for i in range(3):
        _hline(s, 12 + i * 2, 7, 19, (140, 106, 66))
    _rect(s, 10, 20, 19, 8, (110, 78, 46))
    _rect(s, 11, 21, 17, 6, (198, 162, 110))
    _rect(s, 11, 21, 17, 1, (228, 196, 144))
    _px(s, 25, 9, (250, 240, 214))
    _px(s, 26, 10, (250, 240, 214))
    _px(s, 25, 11, (250, 240, 214))
    _px(s, 13, 23, (250, 240, 214))
    _px(s, 12, 24, (250, 240, 214))
    _px(s, 13, 25, (250, 240, 214))
    return s


def _boulder(seed):
    s = _surf(32, 44)
    rng = random.Random(seed + 81)
    _shadow(s, 16, 40, 12, 4, 76)
    pygame.draw.ellipse(s, (118, 118, 128), pygame.Rect(3, 14, 26, 26))
    pygame.draw.ellipse(s, (138, 138, 150), pygame.Rect(5, 15, 22, 21))
    pygame.draw.ellipse(s, (158, 158, 170), pygame.Rect(7, 17, 15, 13))
    pygame.draw.ellipse(s, (108, 108, 118), pygame.Rect(12, 26, 15, 12))
    for _ in range(8):
        _px(s, rng.randrange(8, 25), rng.randrange(17, 36), (98, 98, 108))
    for _ in range(5):
        _px(s, rng.randrange(9, 23), rng.randrange(18, 30), (176, 176, 188))
    _dots(s, (86, 126, 90), seed + 7, 6)
    return s


def _bridge(seed):
    """木桥面：32×32 横板，与格子严丝合缝，连成一排就是一整段桥面；
    栏杆由 draw_map 按"这一侧是否临水"动态贴。"""
    s = _surf(TILE, TILE)
    _rect(s, 0, 0, TILE, TILE, (150, 112, 76))
    for i in range(6):
        y = i * 5 + 1
        col = (202, 162, 112) if i % 2 == 0 else (192, 152, 104)
        _rect(s, 0, y, TILE, 4, col)
        _rect(s, 0, y, TILE, 1, (228, 192, 144))
        _rect(s, 0, y + 3, TILE, 1, (146, 108, 72))
        for x in (7, 18, 27):
            _px(s, x, y + 1, (170, 132, 90))
    for y in (3, 13, 23, 29):
        for x in (3, 29):
            _px(s, x, y, (108, 92, 74))
    return s


def build_rails():
    """桥栏杆：4 个朝向的透明贴片，用于桥面露出的那一侧（临水时）"""
    out = {}
    for side in ("t", "b", "l", "r"):
        s = _surf(TILE, TILE)
        if side in ("t", "b"):
            y = 0 if side == "t" else TILE - 9
            _rect(s, 0, y + 4, TILE, 3, (168, 128, 84))
            _rect(s, 0, y + 4, TILE, 1, (210, 176, 128))
            _rect(s, 0, y + 6, TILE, 1, (122, 92, 62))
            for x in (2, 15, 29):
                _rect(s, x, y, 3, 9, (146, 110, 74))
                _rect(s, x, y, 1, 9, (186, 150, 106))
                _px(s, x, y - 1, (120, 90, 60))
                _px(s, x + 1, y - 1, (120, 90, 60))
        else:
            x = 0 if side == "l" else TILE - 3
            _rect(s, x, 0, 3, TILE, (146, 110, 74))
            _rect(s, x, 0, 1, TILE, (186, 150, 106))
            for y in (2, 15, 29):
                _rect(s, x - 1, y, 5, 2, (168, 128, 84))
        out[side] = s
    return out


# ---------------------------------------------------------------- 徽章图腾
def _motif(s, cx, cy, r, kind, c1, c2, dark):
    """在 (cx,cy) 画半径 r 的属性图腾，c1 主体 / c2 高光 / dark 描边"""
    if kind == "rock":
        # 岩：三块叠石（下方两块，上方一块），比三角形更像"岩"
        _rect(s, cx - r, cy + r - 5, r * 2, 5, dark)
        _rect(s, cx - r + 1, cy + r - 4, r * 2 - 2, 4, c1)
        pygame.draw.ellipse(s, dark, pygame.Rect(cx - r, cy - 2, r + 1, 8))
        pygame.draw.ellipse(s, c1, pygame.Rect(cx - r + 1, cy - 1, r - 1, 6))
        pygame.draw.ellipse(s, dark, pygame.Rect(cx - 1, cy, r + 1, 6))
        pygame.draw.ellipse(s, c1, pygame.Rect(cx, cy + 1, r - 1, 4))
        pygame.draw.ellipse(s, dark, pygame.Rect(cx - 4, cy - r + 1, 9, 8))
        pygame.draw.ellipse(s, c2, pygame.Rect(cx - 3, cy - r + 2, 7, 6))
    elif kind == "water":
        # 水纹：两道带卷头的浪
        for i, yy in enumerate((cy - r + 3, cy + 1)):
            col = c1 if i == 0 else c2
            pygame.draw.arc(s, col, pygame.Rect(cx - r, yy - 4, r * 2, 9), 3.5, 6.0, 2)
            pygame.draw.arc(s, col, pygame.Rect(cx - r + 2, yy + 4, r * 2 - 4, 7), 3.6, 5.9, 2)
            _px(s, cx + r - 1, yy - 3, col)
        _px(s, cx - r + 1, cy + 2, c2)
    elif kind == "leaf":
        # 森：一片带叶脉的叶子
        pts = [(cx, cy - r)]
        for i in range(1, 6):
            pts.append((cx + r - 1 - i, cy - r + i * 2))
        pygame.draw.polygon(s, dark, [(cx, cy - r - 1), (cx + r, cy - 1),
                                      (cx, cy + r), (cx - r, cy - 1)])
        pygame.draw.polygon(s, c1, [(cx, cy - r + 1), (cx + r - 2, cy - 1),
                                    (cx, cy + r - 1), (cx - r + 2, cy - 1)])
        pygame.draw.line(s, c2, (cx, cy - r + 2), (cx, cy + r - 2))
        for i in range(3):
            pygame.draw.line(s, c2, (cx, cy - 2 + i * 3), (cx + 3, cy - 4 + i * 3))
            pygame.draw.line(s, c2, (cx, cy - 2 + i * 3), (cx - 3, cy - 4 + i * 3))
    elif kind == "cave":
        pygame.draw.circle(s, dark, (cx, cy + 1), r)
        _rect(s, cx - r, cy + 1, r * 2, r, dark)
        pygame.draw.circle(s, c1, (cx, cy + 1), r - 2)
        _rect(s, cx - r + 2, cy + 1, (r - 2) * 2, r, c1)
        pygame.draw.circle(s, (30, 28, 40), (cx, cy + 2), max(2, r - 5))
        _rect(s, cx - r + 5, cy + 2, (r - 5) * 2, r, (30, 28, 40))
        _px(s, cx, cy - 2, c2)
        _px(s, cx - 1, cy - 1, c2)
    elif kind == "wind":
        # 疾风：三道回卷的气流
        for i, (yy, w) in enumerate(((cy - 5, r), (cy, r - 2), (cy + 5, r - 4))):
            pygame.draw.arc(s, c1, pygame.Rect(cx - w, yy - 4, w * 2, 8), 3.35, 6.15, 2)
            _px(s, cx + w - 1, yy - 1, c2)
        _px(s, cx - 2, cy + 8, c2)
    elif kind == "flame":
        # 烈焰：水滴形火苗 + 内焰
        pts = [(cx, cy - r)]
        for i in range(1, 7):
            pts.append((cx + int(r * (i / 6.0) ** 0.7), cy - r + i * 2))
        pts.append((cx + 2, cy + r))
        pts.append((cx - 2, cy + r))
        for i in range(6, 0, -1):
            pts.append((cx - int(r * (i / 6.0) ** 0.7), cy - r + i * 2))
        pygame.draw.polygon(s, dark, pts)
        inner = [(cx, cy - r + 3), (cx + r - 4, cy + r - 3), (cx - r + 4, cy + r - 3)]
        pygame.draw.polygon(s, c1, inner)
        pygame.draw.polygon(s, c2, [(cx, cy - 1), (cx + 3, cy + r - 5), (cx - 3, cy + r - 5)])
        pygame.draw.polygon(s, (255, 252, 222), [(cx, cy + 3), (cx + 1, cy + r - 6),
                                                 (cx - 1, cy + r - 6)])
    elif kind == "phantom":
        pygame.draw.polygon(s, dark, [(cx, cy - r - 1), (cx + r + 1, cy), (cx, cy + r + 1),
                                      (cx - r - 1, cy)])
        pygame.draw.polygon(s, c1, [(cx, cy - r + 2), (cx + r - 2, cy), (cx, cy + r - 2),
                                    (cx - r + 2, cy)])
        pygame.draw.ellipse(s, (36, 30, 52), pygame.Rect(cx - 5, cy - 2, 10, 5))
        _px(s, cx - 2, cy, c2)
        _px(s, cx + 2, cy, c2)
        _px(s, cx, cy - 4, c2)
    elif kind == "crown":
        pygame.draw.polygon(s, dark, [(cx - r, cy + r - 3), (cx - r, cy - r + 3),
                                      (cx - r // 2, cy), (cx, cy - r),
                                      (cx + r // 2, cy), (cx + r, cy - r + 3),
                                      (cx + r, cy + r - 3)])
        pygame.draw.polygon(s, c1, [(cx - r + 2, cy + r - 5), (cx - r + 2, cy - r + 5),
                                    (cx - r // 2 + 1, cy + 1), (cx, cy - r + 3),
                                    (cx + r // 2 - 1, cy + 1), (cx + r - 2, cy - r + 5),
                                    (cx + r - 2, cy + r - 5)])
        for dx in (-r + 4, 0, r - 4):
            _px(s, cx + dx, cy + r - 7, c2)
        _rect(s, cx - r + 2, cy + r - 6, (r - 2) * 2, 2, dark)
    else:
        pygame.draw.circle(s, c1, (cx, cy), r)
        pygame.draw.circle(s, c2, (cx - 1, cy - 1), max(2, r - 3))


# ---------------------------------------------------------------- 建筑（2 格宽立面）
def _slab(s, w, y, col=(178, 172, 152)):
    """门前铺装：让建筑落在地面上"""
    _rect(s, 0, y, w, 8, col)
    _rect(s, 0, y, w, 1, _shade(col, 30))
    _rect(s, 0, y + 7, w, 1, _shade(col, -34))
    for x in range(3, w - 1, 7):
        _vline(s, x, y + 1, y + 6, _shade(col, -18))


def _roof(s, x, y, w, h, base, light, dark):
    _rect(s, x, y, w, h, base)
    for row in range(0, h, 5):
        _hline(s, y + row, x, x + w - 1, light)
        _hline(s, y + row + 4, x, x + w - 1, dark)
        off = 0 if (row // 5) % 2 == 0 else 4
        for cx in range(x + off, x + w, 8):
            _vline(s, cx, y + row, min(y + h - 1, y + row + 3), dark)
    _rect(s, x, y, w, 2, _shade(light, 18))            # 屋脊受光
    _rect(s, x, y + h, w, 3, (34, 32, 42))             # 檐口阴影
    _rect(s, x, y + h + 3, w, 1, (58, 56, 66))


def _bricks(s, x, y, w, h, base):
    _rect(s, x, y, w, h, base)
    for row in range(0, h, 5):
        _hline(s, y + row, x, x + w - 1, _shade(base, -24))
        off = 0 if (row // 5) % 2 == 0 else 5
        for cx in range(x + off, x + w, 10):
            _vline(s, cx, y + row, min(y + h - 1, y + row + 4), _shade(base, -18))
    _dither(s, x, y, w, h, _shade(base, -12), 0.09, x * 13 + y * 7)
    _vline(s, x, y, y + h - 1, _shade(base, 26))


def _win(s, x, y, w, h, frame=(96, 74, 54)):
    _rect(s, x, y, w, h, frame)
    _rect(s, x + 1, y + 1, w - 2, h - 2, (74, 106, 146))
    _rect(s, x + 1, y + 1, w - 2, h - 3, (156, 204, 238))
    _rect(s, x + 2, y + 2, w - 4, 2, (206, 234, 252))
    _vline(s, x + w // 2, y + 1, y + h - 2, frame)
    _hline(s, y + h // 2, x + 1, x + w - 2, frame)
    _rect(s, x - 1, y + h, w + 2, 2, _shade(frame, 34))   # 窗台
    _px(s, x + w - 3, y + h - 4, (232, 244, 252))


def _door(s, x, y, w, h, base, twin=False):
    _rect(s, x - 1, y - 1, w + 2, h + 1, (58, 44, 34))
    if twin:
        half = w // 2
        for i in range(2):
            _rect(s, x + i * half, y, half, h, base)
            _rect(s, x + i * half, y, half, 2, _shade(base, 26))
            _vline(s, x + i * half + 1, y + 2, y + h - 2, _shade(base, -22))
            _vline(s, x + i * half + half - 2, y + 2, y + h - 2, _shade(base, -22))
        _vline(s, x + half, y, y + h - 1, (40, 30, 24))
        _px(s, x + half - 2, y + h // 2, (250, 222, 140))
        _px(s, x + half + 1, y + h // 2, (250, 222, 140))
    else:
        _rect(s, x, y, w, h, base)
        _rect(s, x + 1, y + 1, w - 2, h - 2, _shade(base, 18))
        _vline(s, x + 2, y + 2, y + h - 3, _shade(base, 34))
        _px(s, x + w - 3, y + h // 2 + 1, (250, 222, 140))
    _rect(s, x - 2, y + h, w + 4, 2, (206, 198, 176))     # 门槛台阶
    _rect(s, x - 2, y + h, w + 4, 1, (232, 226, 206))


def _sign_board(s, x, y, w, h, board, ink, glyphs=3):
    _rect(s, x - 1, y - 1, w + 2, h + 2, _shade(board, -46))
    _rect(s, x, y, w, h, board)
    _rect(s, x, y, w, 1, _shade(board, 34))
    _rect(s, x, y + h - 1, w, 1, _shade(board, -30))
    for i in range(glyphs):
        gx = x + 3 + i * (w - 6) // max(1, glyphs)
        _rect(s, gx, y + 2, 2, h - 4, ink)
        _px(s, gx + 1, y + 3, _shade(ink, 40))


def _shop(seed):
    """卡店：蓝瓦 + 遮阳篷 + 金招牌 + 门廊立柱"""
    s = _surf(64, 80)
    _slab(s, 64, 72)
    _rect(s, 60, 34, 4, 38, (0, 0, 0, 34))
    _roof(s, 2, 4, 60, 28, (72, 122, 208), (118, 168, 236), (46, 86, 160))
    _bricks(s, 5, 36, 54, 34, (228, 214, 182))
    _rect(s, 5, 36, 54, 2, (242, 232, 208))
    for x in (5, 56):
        _rect(s, x, 36, 3, 34, (208, 196, 166))
    _win(s, 9, 44, 12, 12)
    _win(s, 43, 44, 12, 12)
    # 遮阳篷
    for i in range(8):
        _rect(s, 22 + i * 3, 34, 3, 7, (232, 86, 84) if i % 2 == 0 else (248, 246, 238))
    _rect(s, 22, 41, 24, 2, (188, 66, 64))
    _rect(s, 22, 34, 24, 1, (162, 60, 60))
    # 招牌
    _sign_board(s, 22, 24, 24, 9, (250, 214, 92), (124, 86, 40), 3)
    _door(s, 27, 50, 14, 24, (150, 104, 66))
    # 侧边小货箱与门廊立柱
    for x in (20, 46):
        _rect(s, x, 48, 3, 24, (226, 218, 196))
        _rect(s, x, 48, 1, 24, (248, 242, 224))
        _rect(s, x - 1, 46, 5, 2, (198, 190, 168))
    _rect(s, 54, 60, 7, 12, (196, 156, 104))
    _rect(s, 54, 60, 7, 1, (226, 190, 138))
    return s


def _inn(seed):
    """旅馆：红瓦 + 烟囱 + 白墙 + 门廊 + 招牌"""
    s = _surf(64, 80)
    _slab(s, 64, 72)
    _rect(s, 60, 32, 4, 40, (0, 0, 0, 34))
    _roof(s, 2, 3, 60, 29, (198, 82, 74), (238, 132, 112), (150, 54, 52))
    # 烟囱（带烟）
    _rect(s, 46, 0, 9, 12, (150, 126, 116))
    _rect(s, 46, 0, 3, 12, (186, 162, 150))
    _rect(s, 45, 0, 11, 3, (120, 98, 90))
    _dots(s, (206, 206, 214), seed + 3, 8, (44, -0, 14, 6))
    _bricks(s, 5, 35, 54, 35, (240, 228, 200))
    _rect(s, 5, 35, 54, 2, (252, 244, 224))
    _win(s, 8, 43, 13, 12, (118, 84, 58))
    _win(s, 43, 43, 13, 12, (118, 84, 58))
    _sign_board(s, 24, 26, 18, 8, (252, 244, 218), (158, 62, 54), 2)
    _door(s, 27, 49, 13, 25, (128, 84, 52))
    # 屋檐下的小吊灯
    for x in (6, 56):
        _vline(s, x, 33, 37, (128, 96, 62))
        _rect(s, x - 1, 37, 3, 3, (252, 226, 150))
    return s


def _house(seed):
    """民居：棕瓦 + 石墙 + 单门双窗 + 花箱"""
    s = _surf(64, 80)
    _slab(s, 64, 72, (172, 166, 146))
    _rect(s, 60, 34, 4, 38, (0, 0, 0, 30))
    _roof(s, 3, 6, 58, 26, (128, 106, 84), (172, 150, 122), (92, 74, 58))
    _bricks(s, 7, 37, 50, 31, (222, 208, 178))
    _rect(s, 7, 37, 50, 2, (236, 226, 202))
    _win(s, 11, 45, 11, 11, (104, 80, 58))
    _win(s, 42, 45, 11, 11, (104, 80, 58))
    # 窗下花箱
    for x in (10, 41):
        _rect(s, x, 56, 13, 3, (150, 108, 70))
        for i in range(5):
            _px(s, x + 1 + i * 2, 55, (246, 130, 150) if i % 2 == 0 else (250, 236, 150))
    _door(s, 27, 51, 12, 23, (140, 100, 64))
    _rect(s, 20, 44, 3, 26, (232, 224, 202))
    _rect(s, 44, 44, 3, 26, (232, 224, 202))
    return s


def _gym(gym):
    """道馆：属性配色瓦顶 + 左右塔楼 + 大徽章牌匾 + 双开拱门 + 三级台阶。
    塔楼与大牌匾让道馆在街道上第一眼就能和民居/卡店区分开。"""
    col = gym.get("color") or (150, 120, 96)
    motif = BADGE_MOTIF.get(gym.get("badge"), "crown")
    wall_c = _mix((214, 206, 190), col, 0.14)
    roof_hi = _mix(col, (255, 255, 255), 0.42)
    roof_lo = _mix(col, (14, 10, 18), 0.48)
    plate = _mix(col, (22, 15, 24), 0.30)
    s = _surf(64, 88)
    _rect(s, 61, 24, 3, 56, (0, 0, 0, 40))
    # 塔楼（左右各一，高于主屋顶）
    for (tx, flip) in ((0, 1), (55, -1)):
        _rect(s, tx + 1, 10, 8, 32, _shade(wall_c, -4))
        _rect(s, tx + 1, 10, 3, 32, _shade(wall_c, 26))
        for yy in range(14, 42, 6):
            _hline(s, yy, tx + 1, tx + 8, _shade(wall_c, -26))
        _rect(s, tx + 1, 8, 8, 3, roof_lo)
        # 锥形塔帽
        for i in range(9):
            _rect(s, tx + 1 + i // 2, 8 - i, 8 - i, 1, col if i % 2 == 0 else _shade(col, -14))
        _hline(s, 8, tx + 1, tx + 8, roof_hi)
        _px(s, tx + 4, -2, (250, 222, 132))
        # 塔楼窗口
        _rect(s, tx + 3, 20, 4, 6, (58, 66, 92))
        _rect(s, tx + 3, 20, 4, 1, (104, 118, 152))
        _rect(s, tx + 3, 32, 4, 6, (58, 66, 92))
        _rect(s, tx + 3, 32, 4, 1, (104, 118, 152))
    # 主屋顶：瓦楞 + 屋脊
    _roof(s, 8, 12, 48, 22, col, roof_hi, roof_lo)
    _rect(s, 7, 9, 50, 4, roof_hi)
    _rect(s, 7, 12, 50, 1, _shade(roof_lo, 10))
    _rect(s, 6, 33, 52, 4, (30, 25, 34))                 # 檐口深影
    # 墙体
    _bricks(s, 7, 37, 50, 39, wall_c)
    _rect(s, 7, 37, 50, 2, _shade(wall_c, 30))
    # 大徽章牌匾
    _rect(s, 17, 37, 30, 24, (250, 214, 120))       # 金色边框
    _rect(s, 18, 38, 28, 22, _shade(wall_c, -34))
    _rect(s, 19, 39, 26, 20, plate)
    _rect(s, 19, 39, 26, 1, _shade(plate, 26))
    _px(s, 18, 38, (198, 166, 86))
    _px(s, 45, 59, (198, 166, 86))
    _motif(s, 32, 49, 8, motif, (255, 252, 234), (255, 255, 248), _shade(plate, -46))
    # 幡旗（牌匾两侧）
    for bx in (10, 47):
        _rect(s, bx, 38, 7, 20, col)
        _vline(s, bx, 38, 57, _shade(col, 40))
        _vline(s, bx + 6, 38, 57, _shade(col, -50))
        _hline(s, 38, bx, bx + 6, roof_lo)
        _hline(s, 57, bx, bx + 6, roof_lo)
        for k in range(41, 57, 3):
            _px(s, bx + 3, k, _shade(col, 26))
        _motif(s, bx + 3, 47, 2, motif, (255, 252, 234), (255, 255, 248), _shade(col, -55))
    # 双开拱门
    _rect(s, 21, 60, 22, 18, _shade(wall_c, -20))
    pygame.draw.circle(s, _shade(wall_c, -20), (32, 62), 11)
    _rect(s, 23, 62, 18, 16, (42, 32, 40))
    pygame.draw.circle(s, (42, 32, 40), (32, 64), 9)
    door_c = _mix(col, (96, 72, 94), 0.42)
    _rect(s, 24, 64, 16, 14, door_c)
    pygame.draw.circle(s, door_c, (32, 65), 8)
    _rect(s, 24, 64, 16, 14, door_c)
    _vline(s, 32, 58, 78, (32, 24, 32))
    for i in range(3):
        _vline(s, 27 + i * 4, 66, 76, _shade(door_c, -16))
    _hline(s, 65, 25, 30, _shade(door_c, 24))
    _hline(s, 65, 34, 39, _shade(door_c, 24))
    _px(s, 29, 71, (252, 226, 150))
    _px(s, 35, 71, (252, 226, 150))
    # 三级台阶
    for i, w in enumerate((24, 28, 32)):
        _rect(s, 32 - w // 2, 78 + i * 2, w, 2, _shade((200, 192, 174), 8 - i * 8))
        _hline(s, 78 + i * 2, 32 - w // 2, 32 + w // 2 - 1, _shade((222, 214, 196), 4))
    _rect(s, 32 - 16, 82, 32, 6, (176, 168, 148))
    _rect(s, 32 - 16, 82, 32, 1, (206, 198, 178))
    return s


def _champion_gate(seed):
    """冠军之门：两格宽石制门楼，双拱 + 徽记 + 旗幡 + 门柱雕像"""
    w, h = 64, 76
    s = _surf(w, h)
    # 台基
    _rect(s, 0, 58, w, 18, (152, 148, 140))
    _rect(s, 0, 58, w, 2, (188, 184, 174))
    _dither(s, 0, 60, w, 16, (130, 126, 120), 0.24, seed)
    for x in range(3, w - 3, 9):
        _vline(s, x, 61, 74, (126, 122, 116))
    # 门楼主体
    _rect(s, 3, 4, w - 6, 54, (100, 96, 112))
    _dither(s, 3, 4, w - 6, 54, (86, 82, 98), 0.18, seed)
    _rect(s, 3, 4, w - 6, 3, (130, 126, 142))
    for y in range(10, 56, 8):
        _hline(s, y, 4, w - 5, (88, 84, 100))
        _hline(s, y + 1, 4, w - 5, (118, 114, 130))
    # 门柱
    for x in (2, w - 12):
        _rect(s, x, 6, 10, 56, (198, 190, 170))
        _rect(s, x, 6, 3, 56, (228, 220, 200))
        _rect(s, x - 1, 3, 12, 4, (150, 144, 130))
        _rect(s, x - 2, 56, 14, 4, (132, 128, 118))
        _dither(s, x, 10, 10, 44, (180, 172, 154), 0.16, seed + x)
    # 双拱
    for cx in (w // 4 + 2, w * 3 // 4 - 2):
        pygame.draw.circle(s, (236, 198, 94), (cx, 34), 13, 3)
        pygame.draw.circle(s, (255, 238, 168), (cx, 34), 13, 1)
        _rect(s, cx - 9, 34, 18, 28, (30, 26, 38))
        _rect(s, cx - 8, 35, 16, 27, (52, 44, 62))
        _vline(s, cx, 35, 61, (38, 32, 48))
        for i in range(3):
            _px(s, cx - 6 + i * 5, 46, (70, 60, 82))
        pygame.draw.circle(s, (250, 218, 124), (cx, 31), 4)
        _px(s, cx, 29, (255, 248, 206))
    # 中央徽记（冠军纹章）
    _motif(s, w // 2, 16, 9, "crown", (250, 214, 92), (255, 246, 200), (120, 84, 32))
    _dots(s, (255, 234, 156), seed + 3, 12, (2, 4, w - 4, 14))
    return s


def _castle(seed):
    s = _surf(64, 80)
    _slab(s, 64, 72, (168, 164, 156))
    _rect(s, 60, 22, 4, 50, (0, 0, 0, 34))
    _bricks(s, 6, 20, 52, 52, (152, 150, 160))
    _rect(s, 6, 20, 52, 3, (184, 182, 192))
    for x in range(6, 56, 8):
        _rect(s, x, 10, 6, 11, (162, 160, 170))
        _rect(s, x, 10, 6, 1, (196, 194, 204))
        _rect(s, x, 10, 1, 11, (186, 184, 194))
    for (x, y) in ((11, 30), (41, 30), (11, 44), (41, 44)):
        _rect(s, x, y, 6, 9, (62, 64, 86))
        _rect(s, x, y, 6, 1, (98, 100, 124))
        _rect(s, x, y, 1, 9, (86, 88, 112))
    _door(s, 26, 50, 12, 24, (86, 74, 100), twin=True)
    _motif(s, 32, 36, 5, "phantom", (196, 170, 236), (232, 220, 252), (60, 46, 84))
    _dots(s, (206, 206, 218), seed + 5, 10)
    return s


# ---------------------------------------------------------------- 装配
def build_ground():
    g = {
        "#": [_wall(i) for i in range(4)],
        ",": [_grass(i) for i in range(6)],
        "G": [_tall(i) for i in range(5)],
        ".": [_dirt(i) for i in range(6)],
        "P": [_stone(i) for i in range(6)],
        "~": [_water(i) for i in range(4)],
        "s": [_shore(i) for i in range(4)],
        "R": [_rock(i) for i in range(4)],
        "d": [_plank(i) for i in range(3)],
    }
    for ch in ("<", ">", "^", "v"):
        g[ch] = [_exit_tile(2, ch)]
    for ch, base in OBJ_BASE.items():
        g[ch] = g[base]
    g["q"] = [_deco_flowers(i) for i in range(4)]
    g["w"] = [_deco_pebbles(i) for i in range(4)]
    g["e"] = [_deco_moss(i) for i in range(4)]
    g["h"] = [_deco_tuft(i) for i in range(4)]
    g["m"] = [_deco_mushroom(i) for i in range(3)]
    g["n"] = [_deco_rubble(i) for i in range(4)]
    return g


def build_blend():
    """{('w'|'h', 地表字符, 掩码): 透明边带 surface}"""
    out = {}
    for ch in (",", "G", ".", "R", "P", "~", "s"):
        for m in range(1, 16):
            out[("w", ch, m)] = _edge(ch, m, "w")
            out[("h", ch, m)] = _edge(ch, m, "h")
    return out


def build_objects():
    """{地图字符: {"v": [surface...], "ox":, "oy":}}，道馆额外带 gym_v（按徽章 id 上色）"""
    big = {"ox": -16, "oy": -44}          # 2 格宽建筑：左右各溢出 16px，向上溢出 44px
    mid = {"ox": -8, "oy": -24}
    small = {"ox": 0, "oy": -12}
    trees = []
    for i in range(4):
        trees.append(_tree(i))
    trees += [_tree(3), _bush(0), _bush(1)]
    gym_v = {}
    try:
        import world
        for gm in world.GYMS:
            gym_v[gm["id"]] = _gym(gm)
    except Exception:
        pass
    if not gym_v:
        gym_v = {i: _gym({"id": i, "badge": "", "color": (150, 120, 96)})
                 for i in range(1, 9)}
    return {
        "T": dict(mid, v=trees),
        "F": dict(small, v=[_fence(1)]),
        "f": dict(small, v=[_flowers_obj(1), _flowers_obj(2), _flowers_obj(3)]),
        "o": dict(small, v=[_lantern_stone(1)]),
        "=": {"ox": 0, "oy": 0, "v": [_bridge(1)]},
        "b": dict(small, v=[_barrel(1), _barrel(2)]),
        "x": dict(small, v=[_crate(1)]),
        "l": dict(small, v=[_bench(1)]),
        "p": dict(small, v=[_lamp(1)]),
        "i": dict(small, v=[_signpost(1)]),
        "j": dict(small, v=[_boulder(1), _boulder(2)]),
        "S": dict(big, v=[_shop(1)]),
        "H": dict(big, v=[_inn(1)]),
        "M": dict(big, v=[_house(1), _house(2)]),
        "Y": {"ox": -16, "oy": -56, "v": [gym_v[1]], "gym_v": gym_v},
        "C": {"ox": 0, "oy": -44, "v": [_champion_gate(1)]},
        "B": dict(big, v=[_castle(1)]),
    }


def build_noise():
    """低频斑块噪声层：整片平铺后给地面压出明暗起伏，避免大面积纯色"""
    n = _surf(128, 128)
    rng = random.Random(17)
    for _ in range(56):
        cx, cy = rng.randrange(-6, 134), rng.randrange(-6, 134)
        rr = 10 + rng.randrange(26)
        if rng.random() < 0.55:
            col = (26, 58, 32, rng.randrange(6, 14))
        else:
            col = (252, 255, 224, rng.randrange(5, 11))
        pygame.draw.ellipse(n, col, pygame.Rect(cx - rr, cy - rr // 2, rr * 2, max(6, rr)))
    # 细颗粒，让纯色区域也有质感
    _dither(n, 0, 0, 128, 128, (30, 52, 34, 10), 0.06, 91)
    _dither(n, 0, 0, 128, 128, (250, 252, 226, 8), 0.05, 57)
    return n

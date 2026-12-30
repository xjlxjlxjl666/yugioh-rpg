# -*- coding: utf-8 -*-
"""地图瓦片美术：全部用 pygame 程序化绘制，GBA 绿宝石像素风。

每块瓦片 32x32，带分层高光/阴影/噪点，平地瓦片提供多个变体避免平铺感。
build_tiles() 返回 {字符: Surface 或 [Surface, ...]}，供 draw_map 直接使用。
"""
import random

import pygame

TILE = 32

# ---------------------------------------------------------------- 基础工具


def _px(s, x, y, c):
    if 0 <= x < TILE and 0 <= y < TILE:
        s.set_at((x, y), c)


def _rect(s, x, y, w, h, c):
    s.fill(c, pygame.Rect(x, y, w, h))


def _line_h(s, y, x0, x1, c):
    _rect(s, x0, y, x1 - x0 + 1, 1, c)


def _line_v(s, x, y0, y1, c):
    _rect(s, x, y0, 1, y1 - y0 + 1, c)


def _shade(c, d):
    return tuple(max(0, min(255, v + d)) for v in c)


def _dither(s, x, y, w, h, c, density, seed):
    rng = random.Random(seed)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if rng.random() < density:
                _px(s, xx, yy, c)


def _dots(s, c, seed, n, area=(2, 2, 28, 28)):
    rng = random.Random(seed)
    x0, y0, w, h = area
    for _ in range(n):
        _px(s, x0 + rng.randrange(w), y0 + rng.randrange(h), c)


def _new(fill):
    s = pygame.Surface((TILE, TILE))
    s.fill(fill)
    return s


def _ground_base(seed):
    """统一的草地底色层：上方亮、下方暗、四角压深，形成体积感"""
    s = _new((94, 162, 88))
    _rect(s, 0, 0, TILE, 12, (104, 174, 96))
    _rect(s, 0, 12, TILE, 8, (98, 168, 92))
    _rect(s, 0, 20, TILE, 12, (90, 156, 86))
    _dither(s, 0, 0, TILE, TILE, (86, 150, 82), 0.16, seed)
    _dots(s, (118, 190, 108), seed + 7, 26)
    _dots(s, (76, 138, 74), seed + 13, 18)
    # 四角轻微压暗
    for (cx, cy) in ((0, 0), (TILE - 1, 0), (0, TILE - 1), (TILE - 1, TILE - 1)):
        _px(s, cx, cy, (78, 140, 76))
    return s


# ---------------------------------------------------------------- 平地瓦片


def _grass(seed):
    s = _ground_base(seed)
    rng = random.Random(seed + 31)
    # 草叶：2~3 像素高的竖线，顶端偏亮
    for _ in range(7):
        x = 2 + rng.randrange(26)
        y = 4 + rng.randrange(24)
        h = 2 + rng.randrange(2)
        _line_v(s, x, y, min(TILE - 2, y + h), (122, 196, 112))
        _px(s, x, max(0, y - 1), (140, 208, 126))
    # 一小撮花
    if seed % 3 == 0:
        for (fx, fy, col) in ((9, 21, (246, 232, 140)), (12, 18, (250, 250, 240))):
            _px(s, fx, fy, col)
            _px(s, fx + 1, fy, col)
            _px(s, fx, fy + 1, (208, 172, 76))
    return s


def _tall_grass(seed):
    """深草：可以进去遇敌，做得更密更高，边缘有明确边界"""
    s = _new((74, 142, 78))
    _rect(s, 0, 0, TILE, 10, (84, 154, 84))
    _rect(s, 0, 22, TILE, 10, (66, 130, 70))
    _dither(s, 0, 0, TILE, TILE, (70, 136, 74), 0.2, seed)
    rng = random.Random(seed + 5)
    for i in range(14):
        x = 1 + rng.randrange(29)
        y = 8 + rng.randrange(18)
        h = 5 + rng.randrange(4)
        top = max(1, y - h)
        _line_v(s, x, top, y, (58, 122, 64))
        _line_v(s, x + 1, top + 1, y, (96, 172, 96))
        _px(s, x, top, (128, 200, 118))
        _px(s, x + 1, top + 1, (128, 200, 118))
    # 内部碎影，表现"草很深"
    _dots(s, (48, 108, 54), seed + 11, 20)
    return s


def _dirt(seed):
    s = _new((196, 166, 114))
    _rect(s, 0, 0, TILE, 6, (206, 178, 126))
    _rect(s, 0, 6, TILE, 18, (198, 168, 116))
    _rect(s, 0, 24, TILE, 8, (186, 156, 106))
    _dither(s, 0, 0, TILE, TILE, (188, 158, 108), 0.18, seed)
    # 车辙
    _line_h(s, 13, 0, TILE - 1, (182, 152, 102))
    _line_h(s, 14, 0, TILE - 1, (206, 178, 126))
    _line_h(s, 22, 0, TILE - 1, (184, 154, 104))
    # 碎石
    _dots(s, (160, 132, 88), seed + 3, 14)
    _dots(s, (224, 200, 156), seed + 9, 10)
    # 左右压边，与草地衔接
    _line_v(s, 0, 0, TILE - 1, (168, 140, 96))
    _line_v(s, TILE - 1, 0, TILE - 1, (174, 146, 100))
    return s


def _stone(seed):
    s = _new((186, 182, 170))
    _rect(s, 0, 0, TILE, TILE, (188, 184, 172))
    # 16x16 石板，错缝
    for row in range(2):
        y = row * 16
        _line_h(s, y, 0, TILE - 1, (148, 144, 132))
        off = 0 if row == 0 else 8
        for x in range(off, TILE + 1, 16):
            if 0 <= x < TILE:
                _line_v(s, x, y, y + 15, (148, 144, 132))
        _line_h(s, y + 1, 0, TILE - 1, (206, 202, 190))
        _line_h(s, min(TILE - 1, y + 15), 0, TILE - 1, (166, 162, 150))
    _dither(s, 0, 0, TILE, TILE, (176, 172, 160), 0.12, seed)
    _dots(s, (208, 204, 192), seed + 4, 12)
    return s


def _water(seed):
    s = _new((56, 124, 200))
    _rect(s, 0, 0, TILE, 10, (66, 138, 212))
    _rect(s, 0, 10, TILE, 12, (58, 128, 204))
    _rect(s, 0, 22, TILE, 10, (48, 112, 184))
    # 波纹
    for (y, col) in ((7, (110, 180, 238)), (15, (96, 168, 230)), (24, (84, 156, 220))):
        rng = random.Random(seed + y)
        x = rng.randrange(4)
        while x < TILE - 2:
            w = 3 + rng.randrange(4)
            _line_h(s, y, x, min(TILE - 1, x + w), col)
            x += w + 3 + rng.randrange(4)
    _dots(s, (150, 206, 246), seed + 6, 10)
    _dots(s, (40, 96, 168), seed + 8, 12)
    return s


def _shore(seed):
    """沙岸：水与陆地之间的过渡块"""
    s = _new((214, 200, 158))
    _rect(s, 0, 0, TILE, 10, (222, 208, 168))
    _rect(s, 0, 10, TILE, 12, (212, 198, 156))
    _rect(s, 0, 22, TILE, 10, (200, 186, 144))
    _dither(s, 0, 0, TILE, TILE, (204, 190, 148), 0.16, seed)
    _dots(s, (176, 162, 124), seed + 2, 14)
    _dots(s, (240, 230, 196), seed + 5, 10)
    return s


def _rock(seed):
    """冠军之路的岩地：暗色石面 + 苔痕"""
    s = _new((104, 104, 112))
    _rect(s, 0, 0, TILE, 12, (116, 116, 124))
    _rect(s, 0, 12, TILE, 10, (104, 104, 112))
    _rect(s, 0, 22, TILE, 10, (94, 94, 102))
    _dither(s, 0, 0, TILE, TILE, (96, 96, 104), 0.2, seed)
    rng = random.Random(seed + 4)
    for _ in range(5):
        x = rng.randrange(2, 28)
        y = rng.randrange(3, 28)
        _rect(s, x, y, 3 + rng.randrange(3), 2, (86, 86, 94))
    _line_h(s, 15, 0, TILE - 1, (78, 78, 88))
    _line_h(s, 16, 0, TILE - 1, (124, 124, 132))
    _dots(s, (78, 112, 80), seed + 9, 10)      # 苔痕
    return s


# ---------------------------------------------------------------- 装饰物


def _tree(seed):
    s = _ground_base(seed)
    # 落影
    pygame.draw.ellipse(s, (74, 132, 74), pygame.Rect(5, 22, 22, 8))
    # 树干
    _rect(s, 14, 18, 4, 9, (104, 72, 44))
    _rect(s, 15, 18, 2, 9, (126, 90, 56))
    _rect(s, 13, 26, 6, 2, (88, 60, 38))
    # 三层树冠
    pygame.draw.circle(s, (48, 108, 58), (16, 13), 12)
    pygame.draw.circle(s, (62, 128, 66), (16, 12), 10)
    pygame.draw.circle(s, (82, 152, 78), (14, 10), 8)
    pygame.draw.circle(s, (104, 174, 92), (12, 8), 5)
    # 高光与暗部
    _dots(s, (128, 196, 108), seed + 11, 12, (6, 4, 20, 16))
    _dots(s, (44, 96, 52), seed + 17, 10, (10, 14, 20, 12))
    _px(s, 20, 6, (140, 206, 118))
    _px(s, 19, 5, (140, 206, 118))
    return s


def _fence(seed):
    s = _ground_base(seed)
    # 横杆
    _rect(s, 0, 13, TILE, 3, (176, 140, 96))
    _rect(s, 0, 14, TILE, 1, (204, 170, 122))
    _rect(s, 0, 21, TILE, 3, (168, 132, 90))
    _rect(s, 0, 22, TILE, 1, (198, 164, 116))
    # 木桩
    for x in (5, 16, 27):
        _rect(s, x, 9, 4, 17, (150, 114, 74))
        _rect(s, x, 9, 2, 17, (176, 140, 96))
        _rect(s, x, 8, 4, 2, (128, 96, 62))
    _dots(s, (120, 92, 60), seed + 3, 8, (0, 20, 32, 10))
    return s


def _flowers(seed):
    s = _ground_base(seed)
    rng = random.Random(seed + 21)
    palette = [(246, 118, 140), (250, 232, 132), (240, 240, 250), (198, 150, 240)]
    for i in range(5):
        x = 4 + rng.randrange(24)
        y = 6 + rng.randrange(20)
        col = palette[(seed + i) % len(palette)]
        _px(s, x, y, col)
        _px(s, x + 1, y, col)
        _px(s, x, y + 1, col)
        _px(s, x + 1, y + 1, col)
        _px(s, x, y + 2, (86, 148, 82))
        _px(s, x + 2, y, _shade(col, -30))
    return s


def _sign(seed):
    s = _ground_base(seed)
    _rect(s, 13, 18, 6, 10, (128, 96, 62))
    _rect(s, 14, 18, 3, 10, (152, 118, 78))
    _rect(s, 5, 6, 22, 13, (156, 118, 74))
    _rect(s, 6, 7, 20, 11, (198, 164, 116))
    _rect(s, 6, 7, 20, 1, (226, 196, 150))
    for i in range(3):
        _line_h(s, 10 + i * 3, 9, 22, (128, 96, 62))
    return s


# ---------------------------------------------------------------- 建筑立面


def _roof_shingles(s, x, y, w, h, base, light, dark):
    """带瓦楞与檐口阴影的屋顶"""
    _rect(s, x, y, w, h, base)
    for row in range(0, h, 4):
        _line_h(s, y + row, x, x + w - 1, light)
        _line_h(s, y + row + 3, x, x + w - 1, dark)
        off = 0 if (row // 4) % 2 == 0 else 3
        for cx in range(x + off, x + w, 6):
            _line_v(s, cx, y + row, y + row + 2, dark)
    _rect(s, x, y + h - 2, w, 2, (36, 36, 44))          # 檐口
    _rect(s, x, y + h, w, 2, (22, 22, 30))              # 檐影


def _wall_bricks(s, x, y, w, h, base):
    _rect(s, x, y, w, h, base)
    for row in range(0, h, 4):
        _line_h(s, y + row, x, x + w - 1, _shade(base, -26))
        off = 0 if (row // 4) % 2 == 0 else 4
        for cx in range(x + off, x + w, 8):
            _line_v(s, cx, y + row, y + row + 3, _shade(base, -20))
    _dither(s, x, y, w, h, _shade(base, -14), 0.1, x * 7 + y)
    _line_v(s, x, y, y + h - 1, _shade(base, 22))


def _window(s, x, y, w, h):
    _rect(s, x, y, w, h, (86, 118, 156))
    _rect(s, x + 1, y + 1, w - 2, h - 2, (150, 200, 236))
    _rect(s, x + 1, y + 1, w - 2, 2, (196, 228, 250))
    _line_v(s, x + w // 2, y + 1, y + h - 2, (86, 118, 156))
    _line_h(s, y + h // 2, x + 1, x + w - 2, (86, 118, 156))


def _door(s, x, y, w, h, base):
    _rect(s, x, y, w, h, _shade(base, -18))
    _rect(s, x + 1, y + 1, w - 2, h - 2, base)
    _rect(s, x + 1, y + 1, w - 2, 2, _shade(base, 26))
    _px(s, x + w - 3, y + h // 2, (250, 224, 140))
    _rect(s, x, y + h, w, 1, (28, 28, 36))


def _shop(seed):
    s = _new((196, 178, 134))
    _roof_shingles(s, 0, 2, TILE, 13, (72, 122, 208), (120, 168, 236), (48, 88, 160))
    _wall_bricks(s, 2, 15, 28, 14, (226, 212, 180))
    _window(s, 5, 18, 8, 7)
    _window(s, 19, 18, 8, 7)
    _door(s, 13, 20, 7, 9, (150, 104, 66))
    _rect(s, 10, 15, 12, 3, (250, 214, 92))          # 招牌
    _rect(s, 10, 15, 12, 1, (255, 240, 168))
    for i in range(3):
        _px(s, 12 + i * 3, 16, (120, 84, 40))
    _rect(s, 0, 29, TILE, 3, (176, 160, 128))         # 台阶
    _rect(s, 0, 29, TILE, 1, (204, 190, 156))
    return s


def _inn(seed):
    s = _new((196, 178, 134))
    _roof_shingles(s, 0, 1, TILE, 14, (198, 82, 74), (236, 132, 112), (150, 54, 52))
    _wall_bricks(s, 2, 16, 28, 13, (238, 226, 198))
    _window(s, 4, 19, 7, 7)
    _window(s, 21, 19, 7, 7)
    _door(s, 13, 21, 7, 8, (128, 84, 52))
    _rect(s, 11, 15, 10, 3, (250, 240, 210))
    _rect(s, 11, 15, 10, 1, (255, 255, 240))
    _px(s, 15, 16, (150, 60, 52))
    _px(s, 16, 16, (150, 60, 52))
    _rect(s, 0, 29, TILE, 3, (188, 174, 142))
    return s


def _house(seed):
    s = _new((196, 178, 134))
    _roof_shingles(s, 1, 3, 30, 12, (128, 106, 84), (170, 148, 120), (92, 74, 58))
    _wall_bricks(s, 3, 15, 26, 14, (220, 206, 176))
    _window(s, 6, 18, 7, 6)
    _door(s, 20, 20, 6, 9, (140, 100, 64))
    _rect(s, 0, 29, TILE, 3, (176, 160, 128))
    return s


def _gym(seed):
    """道馆：石砌立面 + 双开大门 + 徽章浮雕 + 台阶"""
    s = _new((150, 146, 138))
    _roof_shingles(s, 0, 0, TILE, 12, (96, 92, 108), (140, 136, 156), (66, 62, 76))
    _wall_bricks(s, 1, 12, 30, 17, (176, 172, 164))
    # 徽章浮雕
    pygame.draw.circle(s, (240, 200, 96), (16, 17), 4)
    pygame.draw.circle(s, (255, 236, 168), (16, 16), 3)
    _px(s, 16, 16, (150, 104, 40))
    # 双开门
    _rect(s, 9, 20, 14, 10, (58, 54, 70))
    _rect(s, 10, 21, 6, 9, (108, 92, 128))
    _rect(s, 16, 21, 6, 9, (108, 92, 128))
    _line_v(s, 15, 20, 29, (40, 36, 50))
    _rect(s, 10, 21, 6, 1, (150, 132, 172))
    _rect(s, 16, 21, 6, 1, (150, 132, 172))
    # 台阶
    _rect(s, 7, 29, 18, 3, (196, 192, 184))
    _rect(s, 7, 29, 18, 1, (216, 212, 204))
    _rect(s, 2, 13, 2, 16, (208, 204, 196))     # 立柱
    _rect(s, 28, 13, 2, 16, (208, 204, 196))
    return s


def _champion_gate(seed):
    """冠军之门：金色拱门 + 双柱 + 纹章"""
    s = _new((104, 100, 116))
    _rect(s, 0, 0, TILE, TILE, (96, 92, 108))
    _dither(s, 0, 0, TILE, TILE, (84, 80, 96), 0.2, seed)
    # 双柱
    for x in (4, 24):
        _rect(s, x, 4, 5, 26, (198, 190, 170))
        _rect(s, x, 4, 2, 26, (224, 216, 196))
        _rect(s, x, 3, 5, 2, (150, 144, 128))
    # 拱
    pygame.draw.circle(s, (232, 196, 96), (16, 16), 12, 3)
    pygame.draw.circle(s, (255, 232, 150), (16, 16), 12, 1)
    _rect(s, 9, 16, 14, 14, (36, 32, 44))
    _rect(s, 10, 17, 12, 13, (58, 48, 68))
    # 纹章
    pygame.draw.circle(s, (248, 216, 120), (16, 13), 4)
    _px(s, 16, 11, (255, 246, 200))
    _px(s, 14, 15, (198, 150, 60))
    _px(s, 18, 15, (198, 150, 60))
    _dots(s, (255, 232, 150), seed + 3, 10, (2, 2, 28, 10))
    return s


def _castle(seed):
    s = _new((196, 178, 134))
    _rect(s, 5, 6, 22, 24, (96, 102, 118))
    for r in range(4):
        for c in range(4):
            bx = 5 + c * 5 + (0 if r % 2 == 0 else 2)
            _rect(s, bx, 6 + r * 6, 5, 6, (88, 94, 110))
            _rect(s, bx, 6 + r * 6 + 5, 5, 1, (62, 68, 84))
    for i in range(3):
        _rect(s, 6 + i * 7, 0, 5, 6, (96, 102, 118))
    _rect(s, 13, 20, 6, 10, (48, 44, 58))
    _rect(s, 14, 21, 4, 9, (76, 64, 84))
    return s


def _bridge(seed):
    s = _new((66, 138, 212))
    _rect(s, 0, 0, TILE, TILE, (58, 128, 204))
    _dither(s, 0, 0, TILE, TILE, (96, 168, 230), 0.1, seed)
    # 桥板
    _rect(s, 0, 2, TILE, 28, (168, 128, 84))
    for y in range(2, 30, 5):
        _line_h(s, y, 0, TILE - 1, (140, 104, 66))
        _line_h(s, y + 1, 0, TILE - 1, (192, 152, 104))
    # 栏杆
    _rect(s, 0, 2, TILE, 3, (120, 88, 58))
    _rect(s, 0, 28, TILE, 3, (120, 88, 58))
    _rect(s, 0, 2, TILE, 1, (158, 120, 82))
    _rect(s, 0, 28, TILE, 1, (158, 120, 82))
    for x in (3, 15, 27):
        _rect(s, x, 3, 2, 27, (196, 158, 110))
    return s


def _lantern(seed):
    s = _new((104, 104, 112))
    _dither(s, 0, 0, TILE, TILE, (94, 94, 102), 0.18, seed)
    _rect(s, 12, 14, 8, 16, (176, 172, 164))
    _rect(s, 13, 14, 3, 16, (206, 202, 194))
    _rect(s, 10, 10, 12, 5, (140, 136, 130))
    _rect(s, 11, 8, 10, 3, (250, 214, 120))
    _rect(s, 12, 9, 8, 2, (255, 246, 190))
    _rect(s, 10, 30, 12, 2, (86, 86, 94))
    _dots(s, (255, 236, 160), seed + 2, 6, (10, 6, 12, 8))
    return s


def _exit_tile(seed, arrow):
    """出口：土路上带箭头指示，告诉玩家这里能走出去"""
    s = _dirt(seed)
    _rect(s, 6, 6, 20, 20, (176, 148, 102))
    _rect(s, 7, 7, 18, 18, (208, 182, 134))
    _rect(s, 7, 7, 18, 1, (232, 206, 158))
    col = (250, 246, 226)
    col2 = (150, 120, 74)
    cx, cy = 16, 16
    if arrow in ("<", ">"):
        d = -1 if arrow == "<" else 1
        for i in range(6):
            _rect(s, cx + d * i - (2 if d < 0 else 0), cy - (5 - i), 3, 2 * (5 - i) + 1, col)
        _rect(s, cx - d * 3, cy - 2, d * 2 if d < 0 else 2, 5, col)
    else:
        d = -1 if arrow == "^" else 1
        for i in range(6):
            _rect(s, cx - (5 - i), cy + d * i - (2 if d < 0 else 0), 2 * (5 - i) + 1, 3, col)
        _rect(s, cx - 2, cy - d * 3, 5, 3, col)
    _rect(s, 6, 24, 20, 2, col2)
    return s


# ---------------------------------------------------------------- 组装


def _cliff(seed):
    """山壁 / 岩壁：顶部受光岩沿 + 错缝石砖立面 + 底部沉影"""
    s = _new((62, 66, 80))
    rng = random.Random(seed + 31)
    for row, (y0, h, base) in enumerate(((10, 11, (74, 78, 94)), (21, 11, (62, 66, 80)))):
        _rect(s, 0, y0, TILE, h, base)
        x = 0 if row == 0 else 9
        while x < TILE:
            w = 10 + rng.randrange(0, 4)
            _rect(s, x, y0, 1, h, _shade(base, -20))
            _rect(s, x + 1, y0, max(0, min(w - 1, TILE - x - 1)), 1, _shade(base, 16))
            x += w
        _dither(s, 0, y0, TILE, h, _shade(base, -12), 0.12, seed + row * 7)
    # 顶部受光的高亮岩沿（模拟山体上缘）
    _rect(s, 0, 0, TILE, 4, (108, 116, 138))
    _rect(s, 0, 4, TILE, 3, (92, 100, 120))
    _rect(s, 0, 7, TILE, 3, (78, 84, 102))
    _dots(s, (132, 142, 164), seed + 3, 10, (1, 0, 30, 4))
    # 底部沉影，压住与地面的衔接
    _rect(s, 0, TILE - 4, TILE, 4, (40, 44, 58))
    _rect(s, 0, TILE - 5, TILE, 1, (52, 56, 72))
    _dots(s, (52, 56, 72), seed + 19, 14, (1, 8, 30, 16))
    # 局部碎石高光
    for _ in range(4):
        x = rng.randrange(2, 28)
        y = rng.randrange(11, 27)
        _px(s, x, y, (100, 108, 130))
        _px(s, x + 1, y, (84, 92, 112))
    return s


def build_tiles():
    tiles = {
        "#": [_cliff(i) for i in range(4)],
        ",": [_grass(i) for i in range(4)],
        "G": [_tall_grass(i) for i in range(4)],
        ".": [_dirt(i) for i in range(4)],
        "P": [_stone(i) for i in range(3)],
        "~": [_water(i) for i in range(4)],
        "s": [_shore(i) for i in range(3)],
        "R": [_rock(i) for i in range(3)],
        "T": [_tree(1)],
        "F": [_fence(1)],
        "f": [_flowers(i) for i in range(3)],
        "o": [_lantern(1)],
        "=": [_bridge(1)],
        "S": [_shop(1)],
        "H": [_inn(1)],
        "M": [_house(1)],
        "Y": [_gym(1)],
        "C": [_champion_gate(1)],
        "B": [_castle(1)],
    }
    for ch in ("<", ">", "^", "v"):
        tiles[ch] = [_exit_tile(2, ch)]
    for ch in ("q", "w", "e"):
        tiles[ch] = tiles[","]
    # 兜底：未知字符按草地处理，避免 KeyError
    tiles.setdefault(" ", tiles[","])
    return tiles

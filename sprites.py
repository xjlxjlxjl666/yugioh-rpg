# -*- coding: utf-8 -*-
"""GBA 风格像素素材生成器 v2（宝可梦绿宝石画面 + 游戏王怪兽形象）
- 逻辑分辨率 480x320，tile=32px
- 每只怪兽用 16x16 字符模板放大为 96x96 像素精灵，眼睛/角/翅膀/配色可辨识
- 地图 tile：砖墙、木地板、草花、树冠层次、精致房屋、城堡
"""
import base64
import io
import random

import pygame

import tileset
import hero_raye_data

MAGENTA = (255, 0, 255)

def _px(surf, x, y, color):
    w, h = surf.get_size()
    if 0 <= x < w and 0 <= y < h:
        surf.set_at((x, y), color)

def _rect(surf, x, y, w, h, color, width=0):
    pygame.draw.rect(surf, color, (x, y, w, h), width)

def _dither(surf, x, y, w, h, dot, density=0.15, seed=0):
    rng = random.Random(seed)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if rng.random() < density:
                _px(surf, xx, yy, dot)

def _blade(surf, x, y, w, h, color):
    for i in range(h):
        _px(surf, x + (i % 2), y + i, color)
        if i % 3 == 0:
            _px(surf, x + 2, y + i, color)

# ============ 怪兽形象模板（16x16 字符画） ============
# B=主体 D=深色 L=浅色 E=眼白 P=瞳孔 H=角/爪 W=翅膀 .=透明
MONSTER_TEMPLATES = {
"栗子球": [
"................",
"................",
"......BBBB......",
".....BBBBBB.....",
"....BBDDDDBB....",
"...BBDPEEPDBB...",
"...BDEPPPPEBD...",
"...BDEPPPPEBD...",
"...BBDEEPEBBB...",
"....BDDEDDBB....",
".....BDBDDB.....",
"......BBBB......",
"......BB........",
"......BB........",
"................",
"................"],
"宝贝龙": [
"................",
"....HH..HH......",
".....HHHH.......",
".....BBBB.......",
"....BBDDBB......",
"...BBEEEEBB.....",
"...BEPPPPPEB....",
"...BBEEEEBB.....",
"...BBDDBBDD.....",
"...BB..BB.......",
"....BBBB........",
"...BBDDBB.......",
"..BB....BB......",
"................",
"................",
"................"],
"圣妖精": [
"................",
".......BB......",
"......BBBB.....",
".....BEEEEB....",
".....EPPPPPE...",
".....BEEEEB....",
"......BBBB.....",
".....WWBBWW....",
"....WWWBBWWW...",
"...WWWBBBBWWW..",
"....WBBBBBBW...",
".....BBBBBB....",
"......BBBB.....",
"................",
"................",
"................"],
"时间魔术师": [
".......HH.......",
"......HHHH......",
".....HHHHHH.....",
".....BLLLLB.....",
".....BBBBBB.....",
"....BBBBBBBB....",
"....BEEBBEEB....",
"....BEPBBPEB....",
"...BBDDDDDDBB...",
"...BBDDDDDDBB...",
"....BBBBBBBB....",
"....BB..BB......",
"....DD..DD......",
"...DD....DD.....",
"................",
"................"],
"哈比女郎": [
"........W.......",
"......HWWW......",
".....HHWWWW.....",
".....BBWWBB.....",
"....BBWWWWBB....",
"....BEEWWEEB....",
"....BEPWWPEB....",
".....BBWWBB.....",
".....DDWWD......",
"......WWWW......",
".....WWWWWW.....",
"....WWWWWWWW....",
"....BBBBBBBB....",
"....BBBBBBBB....",
"................",
"................"],
"黑森林魔女": [
".......BB.......",
"......BBBB......",
".....BBBBBB.....",
".....DDDDDD.....",
"....BDDDDDB.....",
"....BEEEEEDB....",
"....BEPPPPEB....",
"....BEEEEEDB....",
"....BDBDBDBB....",
"...BBBBBBBBBB...",
"...BBDDDDDDBB...",
"...BBDDDDDDBB...",
"...BBDBBDBBBB...",
"....BBBBBBBB....",
"................",
"................"],
"岩石巨兵": [
"................",
".....DDDDDD.....",
"....DDDLLDDD....",
"...DDDLLLLDDD...",
"..DDDLLLLLLDDD..",
"..DDDLLLLLLDDD..",
"..DDDDDDDDDDDD..",
"..DDDEEEEEDDD...",
"..DDDEPPPPEDD...",
"..DDDEEEEEDDD...",
"...DDDDDDDDDD...",
"...DDDDDDDDDD...",
"....DDDDDDDD....",
"................",
"................",
"................"],
"巨盾守护者": [
"................",
"......BBBB......",
".....BLLLLB.....",
"....BLLLLLLB....",
"...BBLLLLLLBB...",
"...BBBBBBBBBB...",
"...BBEEEEEEBB...",
"...BBEPPPPPEB...",
"...BBEEEEEEBB...",
"...BBBBBBBBBB...",
"..BBBBBBBBBBBB..",
"..BBBBBBBBBBBB..",
"..BBBBBBBBBBBB..",
"..BBBBBBBBBBBB..",
"................",
"................"],
"双头龙": [
"...HH....HH.....",
"...BB....BB.....",
"..BBBB..BBBB....",
"..BEEBBBBEEB....",
"..BEPBBBBPEB....",
"..BBBBBBBBBB....",
"...BBBBBBBB.....",
"...BBDDDDBB.....",
"....BBDDBB......",
".....BBBB.......",
".....BDBB.......",
".....BDBB.......",
"......BB........",
"................",
"................",
"................"],
"诅咒之龙": [
"....HH...HH.....",
"....BB...BB.....",
"...WWB...BWW....",
"..WWWBBBBBWWW...",
"..WWBBBBBBBWW...",
"..BBBBEEBBBB....",
"..BBDEPPPEDBB...",
"..BBBBEEBBBB....",
"...BBDDDBBBB....",
"....BBDDBB......",
".....BBBB.......",
"....BBDDBB......",
"...BB....BB.....",
"..BB......BB....",
"................",
"................"],
"磁石战士": [
".......BB.......",
"......BBBB......",
".....BBBBBB.....",
".....BEEEEB.....",
".....BEEEEB.....",
"....BBBBBBBB....",
"....BBBBBBBB....",
"....BBBBBBBB....",
"...BBBDBBDBBB...",
"...BBBDBBDBBB...",
"....BBBBBBBB....",
"....BB..BB......",
"...BB....BB.....",
"................",
"................",
"................"],
"千年龙": [
".......BB.......",
"......BBBB......",
".....BBEEBB.....",
".....BEPPEB.....",
"......BBBB......",
".....BBBBBB.....",
"....BBDDBBB.....",
"...BBBDDBBB.....",
"..BBBBDDBBBB....",
"..BBBBBBBBBB....",
"...BBBBBBBB.....",
"....BBBBBB......",
".....BBBB.......",
"....BBBBBB......",
"................",
"................"],
"暗黑骑士盖亚": [
".......BB.......",
"......BBBB......",
".....BBBBBB.....",
".....BEEEEB.....",
"....BBEEEEBB....",
"...BBBBBBBBBB...",
"...BBBBBBBBBB...",
"...BBDBBDBBB....",
"...BBDBBDBBB....",
"....BBBBBBBB....",
"....BBBBBBBB....",
"....BBBBBBBB....",
"....BB..BB......",
"...BB....BB.....",
"................",
"................"],
"恶魔召唤": [
"..HHH......HHH..",
"...BBB....BBB...",
"..WWBBB..BBBWW..",
".WWBBBBBBBBBBWW.",
"..BBBBBBBBBBBB..",
"...BBBBEEBBBB...",
"...BBDPPPPDBB...",
"...BBBBEEBBBB...",
"....BBDDBBBB....",
"....BBDDBBBB....",
"....BBBBBBBB....",
".....BBBBBB.....",
".....BDBBDB.....",
".....BDBBDB.....",
"................",
"................"],
"真红眼黑龙": [
"....HH....HH....",
"....BB....BB....",
"...BBBB..BBBB...",
"..BBBBBBBBBBBB..",
"..BBBBBBBBBBBB..",
"...BBBBEEBBBB...",
"...BBDEPPPEDB...",
"...BBBBEEBBBB...",
"....BBDDBBBB....",
".....BBBBBB.....",
".....BBDDBB.....",
"....BBDDBBBB....",
"...BB....BB.....",
"..BB......BB....",
"................",
"................"],
"黑魔术师": [
".......BB.......",
"......BBBB......",
".....BBBBBB.....",
".....DDDDDD.....",
"....BDDDDDDB....",
"....BDEEEDDB....",
"....BDEPPEDB....",
"....BDEEEDDB....",
"....BDDDDDDB....",
"...BBBBBBBBBB...",
"...BBDDDDDDBB...",
"...BBDDDDDDBB...",
"...BBDDBBDDBB...",
"....BB....BB....",
"...HH......HH...",
"................"],
"青眼白龙": [
"................",
"......LL........",
".....LLLLLL.....",
"....LLEEEELL....",
"....LEPPPPPEL...",
"....LLEEEELL....",
".....LLLLLL.....",
".....LLDDLL.....",
"....LLDDDDLL....",
"...LLDDDDDDLL...",
"..LLDDDDDDDDLL..",
".LWWDDDDDDDDWWL.",
".LWWWDDDDDDWWWL.",
"..WWWWDDDDWWWW..",
"...LLL....LLL...",
"..LLL......LLL.."],
"青眼亚白龙": [
".......H........",
"......LLL.......",
".....LLLLL......",
"....LLEEEELL....",
"....LEPPPPPEL...",
"....LLEEEELL....",
".....LLLLLL.....",
"....LLDDDDLL....",
"...LLDDDDDDLL...",
"..LLDDDDDDDDLL..",
".LWDDDDDDDDDDWL.",
".LWWDDDDDDDDWWL.",
"..WWWDDDDDDWWW..",
"...LLLL....LLLL.",
"..LLL........LLL",
"................"],
"真红眼暗钢龙": [
"................",
"...HH......HH...",
"...LL......LL...",
"..LLLL....LLLL..",
"..LDDL....LDDL..",
"..LLLLLLLLLLLL..",
"..LLLEEEEELLL...",
"..LLDEPPPPEDLL..",
"..LLLEEEEELLL...",
"..LLDDDDDDDDLL..",
"...LDDDDDDDDL...",
"...LDDDLLDDDL...",
"..LLDDL..LDDLL..",
"..LL.L....L.LL..",
"................",
"................"],
"电子终结龙": [
"................",
".....LL...LL....",
"....LLLL.LLLL...",
"...LLEELLLEELL..",
"...LEPPLLLPPEL..",
"...LLEELLLEELL..",
"....LLLLLLLLL...",
".....LLLLLLL....",
"....LLDDDDDLL...",
"...LLDDDDDDDLL..",
"..LLDDDLLLDDDLL.",
"..LLL.L...L.LLL.",
"................",
"................",
"................",
"................"],
}

MONSTER_PALETTES = {
"栗子球": dict(B=(176,124,72), D=(118,78,42), L=(216,168,112), H=(118,78,42), W=(118,78,42), E=(255,255,255), P=(30,30,40)),
"宝贝龙": dict(B=(92,184,96), D=(46,112,54), L=(152,222,142), H=(240,220,120), W=(92,184,96), E=(255,255,255), P=(30,30,40)),
"圣妖精": dict(B=(242,150,192), D=(182,92,132), L=(255,214,232), H=(242,150,192), W=(160,200,242), E=(255,255,255), P=(40,40,50)),
"时间魔术师": dict(B=(150,90,200), D=(88,48,128), L=(212,172,255), H=(240,220,120), W=(150,90,200), E=(255,255,255), P=(30,30,40)),
"哈比女郎": dict(B=(70,172,150), D=(28,110,98), L=(142,232,202), H=(240,200,80), W=(80,202,172), E=(255,255,255), P=(30,30,40)),
"黑森林魔女": dict(B=(92,62,152), D=(42,26,72), L=(172,142,232), H=(240,220,120), W=(92,62,152), E=(255,255,255), P=(220,60,60)),
"岩石巨兵": dict(B=(152,150,142), D=(96,94,88), L=(212,210,202), H=(96,94,88), W=(96,94,88), E=(255,255,255), P=(40,40,44)),
"巨盾守护者": dict(B=(80,132,202), D=(40,80,142), L=(152,192,242), H=(80,132,202), W=(80,132,202), E=(255,255,255), P=(40,40,44)),
"双头龙": dict(B=(192,92,152), D=(112,42,82), L=(242,162,202), H=(240,220,120), W=(192,92,152), E=(255,255,255), P=(40,40,44)),
"诅咒之龙": dict(B=(122,42,92), D=(62,18,46), L=(202,112,162), H=(240,220,120), W=(162,62,112), E=(255,255,255), P=(230,60,60)),
"磁石战士": dict(B=(172,192,222), D=(92,112,152), L=(232,242,255), H=(172,192,222), W=(172,192,222), E=(140,230,255), P=(40,40,44)),
"千年龙": dict(B=(202,172,92), D=(132,102,52), L=(255,226,142), H=(255,242,182), W=(202,172,92), E=(255,255,255), P=(40,40,44)),
"暗黑骑士盖亚": dict(B=(72,72,92), D=(38,38,52), L=(142,142,162), H=(38,38,52), W=(72,72,92), E=(255,255,255), P=(40,40,44)),
"恶魔召唤": dict(B=(162,72,122), D=(92,32,62), L=(232,132,182), H=(240,220,120), W=(202,92,142), E=(255,255,255), P=(230,60,60)),
"真红眼黑龙": dict(B=(202,52,52), D=(112,22,22), L=(255,122,92), H=(240,220,120), W=(202,52,52), E=(255,255,255), P=(230,60,60)),
"黑魔术师": dict(B=(132,72,182), D=(72,32,112), L=(212,162,252), H=(255,255,255), W=(132,72,182), E=(255,255,255), P=(40,40,44)),
"青眼白龙": dict(B=(236,246,255), D=(152,182,208), L=(255,255,255), H=(255,255,255), W=(236,246,255), E=(255,255,255), P=(60,110,220)),
"青眼亚白龙": dict(B=(192,226,246), D=(112,162,202), L=(242,250,255), H=(255,255,255), W=(192,226,246), E=(255,255,255), P=(120,200,242)),
"真红眼暗钢龙": dict(B=(152,42,42), D=(72,18,18), L=(232,112,82), H=(202,202,212), W=(152,42,42), E=(255,255,255), P=(230,60,60)),
"电子终结龙": dict(B=(202,216,236), D=(112,132,158), L=(246,250,255), H=(222,232,246), W=(202,216,236), E=(120,240,255), P=(230,60,60)),
}

def _clamp255(v):
    return max(0, min(255, int(round(v))))

def _mix(c1, c2, t):
    """按 t(0..1) 从 c1 向 c2 线性插值"""
    return tuple(_clamp255(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

def _add_outline(surf, color, width=2):
    """在精灵外侧向外扩展 width 像素的深色描边（只填充当前透明、邻域非透明的像素）"""
    w, h = surf.get_size()
    for _ in range(width):
        src = surf.copy()
        for y in range(h):
            for x in range(w):
                if src.get_at((x, y)).a > 0:
                    continue
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 0:
                            surf.set_at((x, y), (color[0], color[1], color[2], 255))
                            break
                    else:
                        continue
                    break
    return surf

def _add_shading(surf, light_col, shadow_col):
    """顶部高光 / 底部阴影：按 y 坐标对非透明像素混入浅色(顶)与深色(底)"""
    w, h = surf.get_size()
    for y in range(h):
        t = y / float(h - 1)
        top_w = max(0.0, 1.0 - t * 3.0)          # 顶部 1/3 渐变淡出
        bot_w = max(0.0, (t - 0.55) / 0.45)     # 底部 45% 渐变加深
        for x in range(w):
            px = surf.get_at((x, y))
            if px.a == 0:
                continue
            r, g, b = px.r, px.g, px.b
            if top_w > 0:
                r, g, b = _mix((r, g, b), light_col, top_w * 0.38)
            if bot_w > 0:
                r, g, b = _mix((r, g, b), shadow_col, bot_w * 0.5)
            surf.set_at((x, y), (r, g, b, px.a))
    return surf

def _add_ground_shadow(surf):
    """底部半透明黑色椭圆底影"""
    sh = pygame.Surface((96, 96), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 95), (10, 85, 76, 9))
    surf.blit(sh, (0, 0))
    return surf

def build_monster_image(name):
    """v3 高清渲染：16x16 字符模板 -> 平滑放大 96x96 -> 深色描边 + 顶部高光/底部阴影 + 底影椭圆
    返回带逐像素 alpha 的 96x96 Surface（签名与原 v2 完全兼容，透明背景无需 colorkey）"""
    tmpl = MONSTER_TEMPLATES[name]
    pal = MONSTER_PALETTES[name]
    # 1) 16x16 像素级小图（alpha 透明背景）
    small = pygame.Surface((16, 16), pygame.SRCALPHA)
    for r, row in enumerate(tmpl):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = pal.get(ch)
            if col:
                small.set_at((c, r), col)
    # 2) 平滑放大到 96x96（消除 6 倍整数放大的像素块感）
    s = pygame.transform.smoothscale(small, (96, 96)).convert_alpha()
    # 3) 深色描边（基于调色板 D 加深）
    outline = tuple(int(v * 0.55) for v in pal.get("D", (30, 30, 40)))
    _add_outline(s, outline, width=2)
    # 4) 顶部高光 / 底部阴影
    light = pal.get("L", (255, 255, 255))
    _add_shading(s, light, (18, 18, 26))
    # 5) 底部底影椭圆
    _add_ground_shadow(s)
    return s


# ============ 魔法卡图案 ============
_SPELL_CACHE = {}

def build_spell_image(effect="draw"):
    """GBA 风魔法卡面：暗紫底 + 金色魔法阵（按效果换阵型）"""
    s = pygame.Surface((96, 96), pygame.SRCALPHA)
    bg = (34, 26, 62)
    pygame.draw.rect(s, bg, (6, 6, 84, 84))
    pygame.draw.rect(s, (78, 62, 132), (6, 6, 84, 84), 2)
    cx, cy = 48, 48
    gold = (244, 214, 120)
    dim = (154, 126, 62)
    # 外圈
    for r, col in ((34, dim), (30, gold), (22, dim)):
        pygame.draw.circle(s, col, (cx, cy), r, 2)
    if effect == "heal":
        pygame.draw.rect(s, gold, (cx - 4, cy - 18, 8, 36))
        pygame.draw.rect(s, gold, (cx - 18, cy - 4, 36, 8))
    elif effect == "damage":
        pts = [(cx + 2, cy - 26), (cx - 12, cy + 2), (cx - 2, cy + 2),
               (cx - 8, cy + 26), (cx + 14, cy - 4), (cx + 2, cy - 4)]
        pygame.draw.polygon(s, (252, 156, 96), pts)
        pygame.draw.polygon(s, (140, 40, 26), pts, 2)
    elif effect in ("destroy_all", "destroy_opp"):
        pygame.draw.circle(s, (250, 120, 90), (cx, cy), 16, 2)
        for a in range(8):
            import math
            ang = a * math.pi / 4
            x1 = cx + int(20 * math.cos(ang)); y1 = cy + int(20 * math.sin(ang))
            x2 = cx + int(28 * math.cos(ang)); y2 = cy + int(28 * math.sin(ang))
            pygame.draw.line(s, gold, (x1, y1), (x2, y2), 2)
    elif effect == "buff_atk":
        pygame.draw.polygon(s, gold, [(cx, cy - 24), (cx + 16, cy + 12), (cx - 16, cy + 12)])
        pygame.draw.polygon(s, (120, 82, 30), [(cx, cy - 24), (cx + 16, cy + 12), (cx - 16, cy + 12)], 2)
    else:  # draw
        for i in range(3):
            pygame.draw.rect(s, gold, (cx - 20 + i * 4, cy - 16 + i * 3, 24, 32), 2)
    # 六芒星装饰
    import math
    for k in range(2):
        pts = []
        for i in range(3):
            ang = (i * 2 * math.pi / 3) + (k * math.pi / 3) - math.pi / 2
            pts.append((cx + int(26 * math.cos(ang)), cy + int(26 * math.sin(ang))))
        pygame.draw.polygon(s, dim, pts, 1)
    _add_outline(s, (14, 10, 26), width=2)
    _add_shading(s, (255, 248, 220), (12, 10, 24))
    _add_ground_shadow(s)
    return s


def spell_sprite_big(effect="draw"):
    key = ("spell", effect)
    surf = _SPELL_CACHE.get(key)
    if surf is None:
        surf = build_spell_image(effect)
        _SPELL_CACHE[key] = surf
    return surf


def build_trap_image(effect="negate_attack"):
    """GBA 风陷阱卡面：暗红底 + 洋红卡框 + 效果图纹（与怪兽/魔法像素风一致）"""
    s = pygame.Surface((96, 96), pygame.SRCALPHA)
    bg = (58, 20, 38)
    pygame.draw.rect(s, bg, (6, 6, 84, 84))
    pygame.draw.rect(s, (206, 96, 150), (6, 6, 84, 84), 2)
    cx, cy = 48, 48
    hot = (250, 198, 108)
    dim = (168, 74, 116)
    for r, col in ((34, dim), (29, hot), (21, dim)):
        pygame.draw.circle(s, col, (cx, cy), r, 2)
    if effect in ("negate_attack", "no_battle_damage"):
        pts = [(cx, cy - 24), (cx + 18, cy - 14), (cx + 14, cy + 12),
               (cx, cy + 24), (cx - 14, cy + 12), (cx - 18, cy - 14)]
        pygame.draw.polygon(s, (84, 132, 216), pts)
        pygame.draw.polygon(s, (26, 44, 82), pts, 2)
        if effect == "negate_attack":
            pygame.draw.line(s, (252, 128, 120), (cx - 16, cy + 14), (cx + 16, cy - 14), 4)
        else:
            pygame.draw.line(s, (188, 228, 250), (cx - 11, cy + 3), (cx + 11, cy + 3), 3)
            pygame.draw.line(s, (188, 228, 250), (cx - 8, cy - 8), (cx + 8, cy - 8), 2)
    elif effect == "destroy_attacker":
        pygame.draw.polygon(s, (232, 108, 92), [(cx, cy - 22), (cx + 16, cy - 6),
                                               (cx + 8, cy + 20), (cx - 8, cy + 20), (cx - 16, cy - 6)])
        pygame.draw.line(s, (26, 12, 20), (cx, cy - 20), (cx - 4, cy + 6), 3)
        pygame.draw.line(s, (26, 12, 20), (cx - 4, cy + 6), (cx + 12, cy + 16), 3)
    elif effect == "destroy_all_atk":
        import math
        for a in range(8):
            ang = a * math.pi / 4
            x1 = cx + int(10 * math.cos(ang)); y1 = cy + int(10 * math.sin(ang))
            x2 = cx + int(26 * math.cos(ang)); y2 = cy + int(26 * math.sin(ang))
            pygame.draw.line(s, hot, (x1, y1), (x2, y2), 3)
        pygame.draw.circle(s, (252, 236, 180), (cx, cy), 9)
        pygame.draw.circle(s, (232, 108, 92), (cx, cy), 9, 2)
    elif effect == "reflect_damage":
        pygame.draw.lines(s, hot, False, [(cx - 20, cy + 14), (cx - 20, cy - 10),
                                          (cx + 14, cy - 10)], 3)
        pygame.draw.polygon(s, hot, [(cx + 26, cy - 10), (cx + 14, cy - 18), (cx + 14, cy - 2)])
        pygame.draw.arc(s, dim, (cx - 24, cy - 6, 48, 36), 0.4, 3.0, 2)
    elif effect == "destroy_summon":
        for i, r in enumerate((10, 16, 22)):
            pygame.draw.circle(s, dim if i % 2 else (150, 96, 168), (cx, cy + 4), r, 2)
        pygame.draw.polygon(s, (22, 10, 18), [(cx - 12, cy + 2), (cx, cy + 20), (cx + 12, cy + 2)])
    else:  # draw
        for i in range(3):
            pygame.draw.rect(s, hot, (cx - 20 + i * 5, cy - 15 + i * 4, 22, 30), 2)
        pygame.draw.rect(s, (250, 246, 214), (cx - 8, cy - 8, 6, 6))
    _add_outline(s, (16, 8, 16), width=2)
    _add_shading(s, (255, 236, 246), (10, 6, 14))
    _add_ground_shadow(s)
    return s


def trap_sprite_big(effect="negate_attack"):
    """陷阱像素图兜底（拿不到官方卡图时用）"""
    key = ("trap", effect)
    surf = _SPELL_CACHE.get(key)
    if surf is None:
        surf = build_trap_image(effect)
        _SPELL_CACHE[key] = surf
    return surf


_BIG_CACHE = {}
CARD_ART = True          # True：优先用官方卡图；False：用程序化像素图
_ART_GEN = set()

def _ensure_art(name):
    """卡池内未手绘的怪兽：按种族骨架 + 属性配色程序化生成 GBA 像素形象"""
    if name in MONSTER_TEMPLATES or name in _ART_GEN:
        return True
    try:
        import cards as _cd
        import monster_art as _ma
    except Exception:
        return False
    info = getattr(_cd, "MON_INFO", {}).get(name)
    if not info:
        return False
    try:
        tmpl, pal = _ma.generate_art(name, info.get("race", ""), info.get("attr", ""),
                                     info.get("cid", 0), info.get("star", 4))
        MONSTER_TEMPLATES[name] = tmpl
        MONSTER_PALETTES[name] = pal
        _ART_GEN.add(name)
        return True
    except Exception:
        return False

def _card_art(name):
    """取官方卡图（怪兽/魔法/陷阱同一套机制：本地缓存命中即返回，未命中后台排队下载）。"""
    try:
        import cards as _cd
        import cardart as _ca
    except Exception:
        return None
    try:
        cid = _cd.cid_of(name)
    except Exception:
        info = _cd.MON_INFO.get(name) or {}
        cid = info.get("cid") or 0
    if not cid:
        return None
    return _ca.get(cid)


def art_by_id(cid):
    """按官方卡片 ID 取卡图（本地缓存命中才返回，未命中会排队后台下载）。"""
    try:
        import cardart as _ca
        cid = int(cid or 0)
    except Exception:
        return None
    if not cid:
        return None
    return _ca.get(cid)


def card_art(name):
    """卡名 -> 官方卡图（仅官方图；取不到返回 None，由调用方回退像素图）。"""
    if not CARD_ART:
        return None
    return _card_art(name)


def use_card_art(on=True):
    """开关：True 用官方卡图，False 用程序化像素图。"""
    global CARD_ART
    CARD_ART = bool(on)
    _BIG_CACHE.clear()
    return CARD_ART


def monster_sprite_big(name):
    if CARD_ART:
        surf = _card_art(name)
        if surf is not None:
            return surf
    if name not in MONSTER_TEMPLATES and not _ensure_art(name):
        name = "栗子球"
    surf = _BIG_CACHE.get(name)
    if surf is None:
        surf = build_monster_image(name)
        _BIG_CACHE[name] = surf
    return surf


def monster_sprite_small(name):
    """小图标：卡图模式下走卡图缩略，否则用像素图缩小。"""
    if CARD_ART:
        surf = _card_art(name)
        if surf is not None:
            key = ("cs", name)
            small = _BIG_CACHE.get(key)
            if small is None:
                small = pygame.transform.smoothscale(surf, (24, 24))
                _BIG_CACHE[key] = small
            return small
    key = ("s", name)
    surf = _BIG_CACHE.get(key)
    if surf is None:
        surf = pygame.transform.smoothscale(monster_sprite_big(name), (24, 24))
        _BIG_CACHE[key] = surf
    return surf

# ============ 地图 Tile ============

def _tile_wall():
    s = pygame.Surface((32, 32)); s.fill((72, 76, 86))
    for r in range(4):
        off = 0 if r % 2 == 0 else -4
        for c in range(-1, 5):
            bx = c * 8 + off
            base = (88, 92, 102) if (r + c) % 2 == 0 else (72, 76, 86)
            _rect(s, bx, r * 8, 8, 8, base)
            _rect(s, bx, r * 8 + 6, 8, 2, (54, 58, 66))
            _px(s, bx + 7, r * 8, (54, 58, 66))
    _rect(s, 0, 0, 32, 1, (120, 128, 138))
    _dither(s, 0, 0, 32, 32, (100, 104, 114), 0.05, 5)
    for i in range(3):
        mx = random.Random(30 + i).randrange(2, 28)
        my = random.Random(40 + i).randrange(4, 28)
        _px(s, mx, my, (70, 130, 70)); _px(s, mx + 1, my, (70, 130, 70))
        _px(s, mx, my + 1, (56, 108, 56))
    return s

def _tile_floor(variant=0):
    s = pygame.Surface((32, 32)); s.fill((196, 178, 134))
    for r in range(2):
        for c in range(2):
            bx = c * 16
            by = r * 16
            base = (208, 190, 144) if (c + r) % 2 == 0 else (196, 178, 132)
            _rect(s, bx, by, 16, 16, base)
            _rect(s, bx, by + 15, 16, 1, (140, 122, 86))
            _rect(s, bx + 15, by, 1, 16, (140, 122, 86))
            _rect(s, bx + 1, by + 1, 14, 1, tuple(min(255, v + 26) for v in base))
            _rect(s, bx + 1, by + 1, 1, 14, tuple(min(255, v + 26) for v in base))
            _rect(s, bx + 2, by + 13, 13, 1, tuple(max(0, v - 22) for v in base))
            _rect(s, bx + 13, by + 2, 1, 13, tuple(max(0, v - 22) for v in base))
            _dither(s, bx + 2, by + 2, 12, 12, tuple(max(0, v - 12) for v in base), 0.10, 2000 + bx + by)
    rnd = random.Random(1500 + variant * 29)
    for i in range(3):
        x = rnd.randrange(2, 29)
        y = rnd.randrange(2, 29)
        _px(s, x, y, (180, 162, 120))
        _px(s, x + 1, y, (180, 162, 120))
    for i in range(2):
        sx = rnd.randrange(4, 26)
        sy = rnd.randrange(4, 26)
        _px(s, sx, sy, (172, 152, 110))
        _px(s, sx + 1, sy, (172, 152, 110))
        _px(s, sx, sy + 1, (158, 138, 100))
    for i in range(2):
        x = rnd.randrange(3, 27)
        y = rnd.randrange(3, 27)
        _px(s, x, y, (96, 148, 86)); _px(s, x, y + 1, (80, 128, 72))
    return s

def _tile_grass(variant=0):
    s = pygame.Surface((32, 32)); s.fill((86, 166, 82))
    base_seed = 1000 + variant * 53
    _dither(s, 0, 0, 32, 32, (62, 138, 60), 0.20, base_seed)
    _dither(s, 0, 0, 32, 32, (118, 198, 106), 0.12, base_seed + 2)
    for i in range(5 + variant % 3):
        x = random.Random(base_seed + i).randrange(1, 30)
        y = random.Random(base_seed + 30 + i).randrange(1, 30)
        _px(s, x, y, (70, 152, 66)); _px(s, x, y + 1, (70, 152, 66)); _px(s, x, y - 1, (70, 152, 66))
    for i in range(3 + variant % 2):
        x = random.Random(base_seed + 60 + i).randrange(1, 30)
        y = random.Random(base_seed + 90 + i).randrange(1, 30)
        _px(s, x, y, (128, 204, 112)); _px(s, x, y + 1, (128, 204, 112)); _px(s, x, y - 1, (128, 204, 112))
    flowers = [(250, 240, 200), (255, 220, 120), (240, 160, 170)]
    for i in range(3):
        x = random.Random(base_seed + 120 + i).randrange(2, 29)
        y = random.Random(base_seed + 150 + i).randrange(2, 29)
        col = flowers[(variant + i) % 3]
        _px(s, x, y, col); _px(s, x - 1, y, col); _px(s, x + 1, y, col); _px(s, x, y - 1, col)
        _px(s, x, y + 1, (220, 180, 60) if col == (255, 220, 120) else (230, 210, 120))
    if variant % 2 == 0:
        _dither(s, 0, 24, 32, 8, (74, 148, 70), 0.10, base_seed + 200)
    return s

def _tile_tree():
    s = pygame.Surface((32, 32)); s.fill((78, 164, 80))
    _dither(s, 0, 0, 32, 32, (58, 138, 60), 0.15, 3)
    pygame.draw.ellipse(s, (50, 120, 56), (4, 26, 24, 6))
    _rect(s, 13, 20, 6, 11, (104, 72, 42))
    _rect(s, 14, 22, 2, 9, (126, 90, 54))
    _rect(s, 2, 4, 28, 16, (44, 128, 54))
    _rect(s, 6, 0, 20, 14, (64, 158, 72))
    _rect(s, 10, -2, 12, 9, (92, 194, 100))
    _rect(s, 2, 18, 28, 3, (36, 108, 46))
    _dither(s, 6, 0, 20, 10, (150, 226, 150), 0.12, 13)
    _px(s, 11, 1, (180, 240, 180)); _px(s, 12, 0, (180, 240, 180))
    _px(s, 14, 1, (160, 230, 165)); _px(s, 13, 1, (160, 230, 165))
    _dither(s, 2, 4, 28, 14, (110, 198, 112), 0.10, 11)
    return s

def _tile_house(top, roof_light, wall, door, sign):
    s = pygame.Surface((32, 32)); s.fill((196, 178, 134))
    _rect(s, 1, 2, 30, 12, top)
    for i in range(3):
        _rect(s, 1, 2 + i * 4, 30, 1, roof_light)
    for i in range(2):
        for j in range(1, 15):
            if (i + j) % 2 == 0:
                _px(s, j * 2, 4 + i * 4, roof_light)
    _rect(s, 1, 2, 30, 2, roof_light)
    _rect(s, 0, 14, 32, 2, (38, 38, 44))
    _rect(s, 3, 16, 26, 12, wall)
    for i in range(3):
        _rect(s, 3, 16 + i * 4, 26, 1, tuple(max(0, v - 22) for v in wall))
    _dither(s, 3, 16, 26, 12, tuple(max(0, v - 16) for v in wall), 0.15, 3)
    _rect(s, 6, 18, 6, 5, (152, 202, 244))
    _rect(s, 6, 18, 6, 5, (80, 120, 170), 1)
    _px(s, 9, 19, (120, 180, 230)); _px(s, 9, 20, (120, 180, 230))
    _rect(s, 8, 19, 1, 3, (80, 120, 170))
    _rect(s, 13, 19, 6, 2, top)
    _rect(s, 14, 21, 5, 7, door)
    _rect(s, 15, 22, 1, 5, tuple(max(0, v - 30) for v in door))
    _px(s, 17, 26, (40, 30, 20))
    _rect(s, 12, 28, 9, 2, (150, 132, 100))
    _rect(s, 11, 29, 11, 1, (130, 112, 84))
    if sign:
        _rect(s, 22, 16, 6, 5, sign)
        _rect(s, 22, 16, 6, 1, tuple(min(255, v + 40) for v in sign))
    return s

def _tile_castle():
    s = pygame.Surface((32, 32)); s.fill((196, 178, 134))
    _rect(s, 5, 6, 22, 24, (92, 98, 114))
    for r in range(4):
        for c in range(4):
            bx = 5 + c * 5 + (0 if r % 2 == 0 else 2)
            _rect(s, bx, 6 + r * 6, 5, 6, (86, 92, 108))
            _rect(s, bx, 6 + r * 6 + 5, 5, 1, (60, 66, 82))
    for i in range(3):
        _rect(s, 6 + i * 7, 0, 5, 6, (92, 98, 114))
        _rect(s, 6 + i * 7, 5, 5, 1, (60, 66, 82))
    _px(s, 15, 2, (220, 60, 60))
    _px(s, 16, 2, (220, 60, 60)); _px(s, 17, 2, (220, 60, 60))
    _px(s, 18, 3, (200, 200, 210))
    _rect(s, 12, 20, 8, 10, (46, 42, 56))
    _rect(s, 13, 21, 6, 9, (30, 26, 38))
    _px(s, 14, 20, (30, 26, 38)); _px(s, 17, 20, (30, 26, 38))
    _rect(s, 8, 10, 4, 4, (150, 210, 240))
    _rect(s, 20, 10, 4, 4, (150, 210, 240))
    _px(s, 9, 11, (200, 240, 255)); _px(s, 21, 11, (200, 240, 255))
    _dither(s, 5, 6, 22, 24, (110, 118, 134), 0.08, 17)
    return s

def build_tiles():
    """地图瓦片统一由 tileset 程序化生成：草地/土路/水面/树木/栅栏/建筑立面。"""
    return tileset.build_tiles()

def _base_sheet():
    s = pygame.Surface((24, 32))
    s.set_colorkey(MAGENTA)
    s.fill(MAGENTA)
    return s

# ================= 主角形象（v4：火红叶绿式 Q 版精细像素，32x40，四向各 3 帧） =================
# 结构：脑袋约占身高 45%，1px 深描边 + 双色分层阴影 + 高光 + 决斗盘细节；
# 每个方向都有「站立 / 左脚 / 右脚」三帧，配合 main_new 的滑行补间做两拍步态。
HP_INK = (18, 14, 24)
HP_HAIR = (56, 42, 66)
HP_HAIR_D = (32, 22, 38)
HP_HAIR_H = (104, 82, 116)
HP_SPIKE = (198, 58, 92)
HP_SPIKE_D = (138, 34, 62)
HP_SPIKE_H = (222, 104, 132)
HP_BANG = (250, 208, 96)
HP_BANG_D = (204, 156, 56)
HP_SKIN = (248, 213, 172)
HP_SKIN_D = (204, 154, 118)
HP_SKIN_L = (255, 238, 214)
HP_EYE_W = (250, 250, 254)
HP_EYE = (36, 50, 96)
HP_MOUTH = (178, 92, 92)
HP_COAT = (58, 88, 190)
HP_COAT_L = (110, 148, 232)
HP_COAT_D = (32, 52, 124)
HP_SHIRT = (238, 240, 248)
HP_PANT = (44, 50, 78)
HP_PANT_D = (28, 32, 56)
HP_SHOE = (176, 62, 56)
HP_SHOE_D = (124, 40, 38)
HP_BELT = (30, 26, 36)
HP_GOLD = (255, 204, 88)
HP_DISK = (62, 66, 80)
HP_DISK_L = (128, 136, 156)

HERO_W, HERO_H = 32, 40


def _hero_sheet():
    return pygame.Surface((HERO_W, HERO_H), pygame.SRCALPHA)


def _hero_outline(surf):
    """8 邻域补 1px 深色描边：主角在草地/土路/水岸上轮廓一律清晰"""
    w, h = surf.get_size()
    src = surf.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a > 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                           (1, 1), (-1, -1), (1, -1), (-1, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 0:
                    surf.set_at((x, y), HP_INK + (255,))
                    break
    return surf


def _rows(s, spans, color):
    """按行区间铺色：用来画圆润的头部轮廓"""
    for y, x0, x1 in spans:
        _rect(s, x0, y, x1 - x0 + 1, 1, color)


def _chunk_spike(s, cx, y_top, y_base, w_base, col, tip=None, tip_col=None):
    """厚实发尖：从 3px 宽起步，每行 +1 直到 w_base，尖端只收 2~3px（不做针状天线）"""
    h = max(1, y_base - y_top)
    for i in range(h + 1):
        w = 3 + int(round((w_base - 3) * (float(i) / h)))
        w = max(3, min(w_base, w))
        x0 = int(round(cx - w / 2.0))
        c = tip_col if (tip is not None and i < tip) else col
        _rect(s, x0, y_top + i, w, 1, c)


def _hero_head_front(s):
    # —— 脸（圆下巴，逐行收窄）——
    _rows(s, ((10, 13, 19), (11, 12, 20), (12, 11, 21), (13, 10, 22)), HP_SKIN)
    _rect(s, 9, 14, 15, 6, HP_SKIN)                  # y14..19 主体
    _rows(s, ((20, 9, 23), (21, 10, 22), (22, 11, 21), (23, 13, 19)), HP_SKIN)
    _rect(s, 11, 13, 10, 1, HP_SKIN_L)               # 额头高光
    _rect(s, 21, 15, 2, 6, HP_SKIN_D)                # 右颊阴影
    _rect(s, 9, 17, 1, 3, HP_SKIN_D)                 # 左颊阴影
    # —— 头发：整块圆发 + 三束厚发尖 + 两侧鬓发 ——
    _rows(s, ((3, 13, 19), (4, 11, 21), (5, 10, 22), (6, 9, 23), (7, 8, 24)), HP_HAIR)
    _rect(s, 8, 8, 17, 5, HP_HAIR)                   # y8..12 覆盖额头
    _chunk_spike(s, 11, 2, 6, 5, HP_HAIR, 1, HP_SPIKE)
    _chunk_spike(s, 16, 0, 6, 6, HP_HAIR, 2, HP_SPIKE)
    _chunk_spike(s, 21, 2, 6, 5, HP_HAIR, 1, HP_SPIKE)
    _rect(s, 4, 10, 4, 3, HP_HAIR)                   # 左鬓外扫
    _px(s, 3, 10, HP_SPIKE_D); _px(s, 4, 9, HP_SPIKE)
    _rect(s, 24, 10, 4, 3, HP_HAIR)                  # 右鬓外扫
    _px(s, 27, 10, HP_SPIKE_D); _px(s, 26, 9, HP_SPIKE)
    # 发丝层次：顶部高光 + 侧面暗光 + 洋红发片
    _rect(s, 11, 4, 7, 1, HP_HAIR_H)
    _rect(s, 8, 7, 2, 5, HP_HAIR_D)
    _rect(s, 23, 7, 2, 5, HP_HAIR_D)
    _rect(s, 22, 9, 1, 4, HP_SPIKE_D)
    _rect(s, 9, 9, 1, 3, HP_SPIKE_D)
    # 前额锯齿刘海（露出眉与额角）
    _rect(s, 12, 13, 2, 1, HP_HAIR_D)
    _rect(s, 17, 13, 2, 1, HP_HAIR_D)
    _px(s, 15, 13, HP_HAIR_D); _px(s, 16, 13, HP_HAIR_D)
    _rect(s, 8, 13, 2, 4, HP_HAIR)                   # 左右鬓角垂发
    _rect(s, 23, 13, 2, 4, HP_HAIR)
    # —— 金色垂发（游戏王标志性刘海）——
    _rect(s, 10, 14, 2, 5, HP_BANG)
    _px(s, 10, 19, HP_BANG_D); _px(s, 11, 18, HP_BANG_D)
    _rect(s, 21, 14, 2, 5, HP_BANG)
    _px(s, 21, 19, HP_BANG_D); _px(s, 20, 18, HP_BANG_D)
    # —— 眉 / 眼 / 鼻 / 嘴 ——
    _rect(s, 11, 14, 3, 1, HP_HAIR_D)
    _rect(s, 18, 14, 3, 1, HP_HAIR_D)
    _rect(s, 11, 15, 4, 4, HP_EYE_W)
    _rect(s, 12, 16, 2, 3, HP_EYE)
    _px(s, 12, 16, (255, 255, 255))
    _px(s, 13, 18, (140, 190, 250))
    _rect(s, 17, 15, 4, 4, HP_EYE_W)
    _rect(s, 18, 16, 2, 3, HP_EYE)
    _px(s, 18, 16, (255, 255, 255))
    _px(s, 19, 18, (140, 190, 250))
    _px(s, 15, 19, HP_SKIN_D); _px(s, 16, 19, HP_SKIN_D)
    _rect(s, 14, 21, 4, 1, HP_MOUTH)


def _hero_head_back(s):
    # 后脑：头发盖到颈根，只露一小块颈后皮肤
    _rect(s, 15, 19, 2, 3, HP_SKIN_D)
    _rows(s, ((3, 13, 19), (4, 11, 21), (5, 10, 22), (6, 9, 23), (7, 8, 24)), HP_HAIR)
    _rect(s, 8, 8, 17, 9, HP_HAIR)                   # y8..16 后脑大块
    _rows(s, ((17, 9, 23), (18, 10, 22), (19, 11, 21)), HP_HAIR)
    _chunk_spike(s, 11, 2, 6, 5, HP_HAIR, 1, HP_SPIKE)
    _chunk_spike(s, 16, 0, 6, 6, HP_HAIR, 2, HP_SPIKE)
    _chunk_spike(s, 21, 2, 6, 5, HP_HAIR, 1, HP_SPIKE)
    _rect(s, 4, 10, 4, 3, HP_HAIR)
    _rect(s, 24, 10, 4, 3, HP_HAIR)
    _px(s, 3, 10, HP_SPIKE_D); _px(s, 27, 10, HP_SPIKE_D)
    # 发流：两道高光 + 中缝 + 洋红发片
    _rect(s, 11, 5, 7, 1, HP_HAIR_H)
    _rect(s, 12, 9, 6, 1, HP_HAIR_H)
    _rect(s, 15, 7, 1, 8, HP_HAIR_D)
    _rect(s, 10, 12, 2, 4, HP_SPIKE_D)
    _rect(s, 20, 12, 2, 4, HP_SPIKE_D)
    _rect(s, 12, 16, 8, 2, HP_HAIR_D)                # 发尾


def _hero_head_side(s):
    """朝右半侧脸：后脑厚发 + 单眼 + 前额金刘海（脸放大，发在后，轮廓干净）"""
    # 1) 后脑头发（只占后半颗头）
    _rows(s, ((4, 14, 19), (5, 12, 20), (6, 10, 21), (7, 9, 21), (8, 9, 21),
              (9, 8, 21), (10, 8, 21), (11, 8, 20), (12, 8, 19), (13, 8, 18),
              (14, 9, 17)), HP_HAIR)
    _chunk_spike(s, 12, 0, 5, 6, HP_HAIR, 2, HP_SPIKE)
    _chunk_spike(s, 17, 2, 6, 5, HP_HAIR, 1, HP_SPIKE)
    _rect(s, 5, 9, 4, 3, HP_HAIR)                    # 后脑外扫
    _px(s, 4, 9, HP_SPIKE_D); _px(s, 5, 8, HP_SPIKE)
    _rect(s, 11, 5, 6, 1, HP_HAIR_H)                 # 顶部高光
    _rect(s, 8, 8, 2, 4, HP_HAIR_D)                  # 后脑暗部
    # 2) 侧脸：压在头发前面，额、鼻、颌都清晰
    _rows(s, ((11, 17, 22), (12, 15, 23), (13, 14, 23), (14, 13, 23),
              (15, 13, 23), (16, 13, 23), (17, 13, 23), (18, 13, 23),
              (19, 13, 23), (20, 13, 23), (21, 14, 22), (22, 16, 20)), HP_SKIN)
    _rect(s, 18, 12, 4, 1, HP_SKIN_L)                # 额角高光
    _rect(s, 21, 19, 2, 3, HP_SKIN_D)                # 下颌阴影
    _px(s, 24, 17, HP_SKIN_D); _px(s, 25, 17, HP_SKIN_D)   # 鼻尖
    _px(s, 24, 18, HP_SKIN_D)
    _rect(s, 14, 18, 1, 3, HP_SKIN_D)                # 耳
    # 3) 发际线压边 + 金色碎发（只压前额一窄条）
    _rows(s, ((12, 14, 19), (13, 14, 17), (14, 15, 16)), HP_HAIR)
    _rect(s, 19, 12, 3, 1, HP_BANG)
    _rect(s, 21, 13, 2, 5, HP_BANG)                  # 脸前缘金发
    _px(s, 21, 18, HP_BANG_D); _px(s, 22, 17, HP_BANG_D)
    _px(s, 20, 14, HP_BANG_D)
    # 4) 眉 / 单眼 / 嘴
    _rect(s, 17, 14, 4, 1, HP_HAIR_D)
    _rect(s, 18, 15, 4, 4, HP_EYE_W)
    _rect(s, 19, 16, 2, 3, HP_EYE)
    _px(s, 19, 16, (255, 255, 255))
    _px(s, 20, 18, (140, 190, 250))
    _rect(s, 20, 21, 2, 1, HP_MOUTH)


def _hero_legs_front(s, step):
    lx, rx, lo, ro = 11, 17, 0, 0
    if step == 1:
        lx, rx, lo, ro = 10, 18, 0, 1
    elif step == 2:
        lx, rx, lo, ro = 12, 16, 1, 0
    _rect(s, lx, 34, 4, 3 - lo, HP_PANT)
    _rect(s, rx, 34, 4, 3 - ro, HP_PANT)
    _rect(s, lx, 36 - lo, 6, 2, HP_SHOE)
    _rect(s, rx, 36 - ro, 6, 2, HP_SHOE)
    _rect(s, lx, 36 - lo, 6, 1, (216, 96, 88))
    _rect(s, rx, 36 - ro, 6, 1, (216, 96, 88))
    _rect(s, lx, 38 - lo, 6, 1, HP_SHOE_D)
    _rect(s, rx, 38 - ro, 6, 1, HP_SHOE_D)


def _hero_body_front(s, step):
    """正面躯干：外套 + 白衬 + 决斗盘 + 千年积木吊坠 + 腰带 + 双腿两拍"""
    _rect(s, 14, 23, 4, 2, HP_SKIN_D)                # 脖子
    _rect(s, 9, 24, 14, 9, HP_COAT)
    _rect(s, 10, 24, 12, 1, HP_COAT_L)               # 肩线
    _rect(s, 9, 25, 1, 7, HP_COAT_D)
    _rect(s, 22, 25, 1, 7, HP_COAT_D)
    _rect(s, 12, 24, 8, 2, HP_COAT_D)                # 翻领
    _rect(s, 14, 24, 4, 1, HP_SHIRT)
    _rect(s, 15, 25, 2, 6, HP_SHIRT)                 # 内衬
    _rect(s, 15, 26, 1, 4, (210, 214, 228))
    # 千年积木：倒三角金坠 + 深色内凹
    _rect(s, 14, 25, 4, 1, HP_GOLD)
    _rect(s, 14, 26, 4, 1, HP_BANG_D)
    _rect(s, 15, 27, 2, 1, HP_GOLD)
    _px(s, 15, 28, HP_GOLD)
    al = 1 if step == 1 else 0
    ar = 1 if step == 2 else 0
    _rect(s, 6, 25 - al, 3, 7, HP_COAT)              # 手臂
    _rect(s, 6, 25 - al, 1, 7, HP_COAT_D)
    _rect(s, 7, 31 - al, 2, 1, HP_SKIN)
    _rect(s, 23, 25 - ar, 3, 7, HP_COAT)
    _rect(s, 25, 25 - ar, 1, 7, HP_COAT_D)
    _rect(s, 24, 31 - ar, 2, 1, HP_SKIN)
    # 决斗盘（左前臂）：深灰主体 + 金边指示灯
    _rect(s, 4, 27, 3, 5, HP_DISK)
    _rect(s, 4, 27, 3, 1, HP_DISK_L)
    _px(s, 5, 29, HP_GOLD); _px(s, 6, 30, HP_GOLD)
    _rect(s, 9, 31, 14, 2, HP_BELT)                  # 腰带
    _rect(s, 15, 31, 2, 2, HP_GOLD)                  # 带扣
    _rect(s, 9, 33, 14, 1, HP_COAT_D)                # 下摆
    _hero_legs_front(s, step)


def _hero_body_back(s, step):
    _rect(s, 14, 23, 4, 2, HP_SKIN_D)
    _rect(s, 9, 24, 14, 9, HP_COAT)
    _rect(s, 10, 24, 12, 1, HP_COAT_L)
    _rect(s, 9, 25, 1, 7, HP_COAT_D)
    _rect(s, 22, 25, 1, 7, HP_COAT_D)
    _rect(s, 15, 25, 2, 6, HP_COAT_D)                # 背缝
    _rect(s, 11, 26, 8, 1, HP_COAT_L)
    _rect(s, 12, 24, 8, 1, HP_COAT_D)                # 后领
    al = 1 if step == 1 else 0
    ar = 1 if step == 2 else 0
    _rect(s, 6, 25 - al, 3, 7, HP_COAT_D)
    _rect(s, 23, 25 - ar, 3, 7, HP_COAT_D)
    _rect(s, 7, 31 - al, 2, 1, HP_SKIN_D)
    _rect(s, 24, 31 - ar, 2, 1, HP_SKIN_D)
    _rect(s, 3, 27, 3, 5, HP_DISK)                   # 决斗盘背面
    _rect(s, 3, 27, 3, 1, HP_DISK_L)
    _rect(s, 9, 31, 14, 2, HP_BELT)
    _rect(s, 9, 33, 14, 1, HP_COAT_D)
    lx, rx, lo, ro = 11, 17, 0, 0
    if step == 1:
        lx, rx, lo, ro = 10, 18, 0, 1
    elif step == 2:
        lx, rx, lo, ro = 12, 16, 1, 0
    _rect(s, lx, 34, 4, 3 - lo, HP_PANT_D)
    _rect(s, rx, 34, 4, 3 - ro, HP_PANT_D)
    _rect(s, lx, 36 - lo, 6, 2, HP_SHOE_D)
    _rect(s, rx, 36 - ro, 6, 2, HP_SHOE_D)
    _rect(s, lx, 38 - lo, 6, 1, HP_BELT)
    _rect(s, rx, 38 - ro, 6, 1, HP_BELT)


def _hero_body_side(s, step):
    _rect(s, 13, 23, 4, 2, HP_SKIN_D)
    _rect(s, 10, 24, 11, 9, HP_COAT)
    _rect(s, 10, 24, 11, 1, HP_COAT_L)
    _rect(s, 10, 25, 1, 7, HP_COAT_D)
    _rect(s, 20, 25, 1, 7, HP_COAT_L)
    _rect(s, 14, 25, 2, 6, HP_SHIRT)                 # 前襟
    _px(s, 14, 25, HP_GOLD)                          # 积木一角
    ao = 1 if step == 1 else 0
    _rect(s, 16, 25 - ao, 3, 7, HP_COAT)             # 近侧手臂
    _rect(s, 16, 25 - ao, 3, 1, HP_COAT_L)
    _rect(s, 17, 31 - ao, 2, 1, HP_SKIN)
    _rect(s, 14, 28, 4, 3, HP_DISK)                  # 决斗盘
    _rect(s, 14, 28, 4, 1, HP_DISK_L)
    _px(s, 15, 29, HP_GOLD)
    _rect(s, 10, 31, 11, 2, HP_BELT)
    _px(s, 14, 31, HP_GOLD)
    _rect(s, 10, 33, 11, 1, HP_COAT_D)
    if step == 1:
        nx, fx, no, fo = 17, 10, 0, 1
    elif step == 2:
        nx, fx, no, fo = 15, 11, 1, 0
    else:
        nx, fx, no, fo = 16, 11, 0, 0
    _rect(s, fx, 34, 4, 3 - fo, HP_PANT_D)
    _rect(s, nx, 34, 4, 3 - no, HP_PANT)
    _rect(s, fx, 36 - fo, 5, 2, HP_SHOE_D)
    _rect(s, nx, 36 - no, 6, 2, HP_SHOE)
    _rect(s, nx, 36 - no, 6, 1, (216, 96, 88))
    _rect(s, fx, 38 - fo, 5, 1, HP_BELT)
    _rect(s, nx, 38 - no, 6, 1, HP_SHOE_D)


def _player_down(step, hair=HP_HAIR, shirt=HP_COAT, pants=HP_PANT, skin=HP_SKIN):
    s = _hero_sheet()
    _hero_head_front(s)
    _hero_body_front(s, step)
    return _hero_outline(s)


def _player_up(step, hair=HP_HAIR, shirt=HP_COAT, pants=HP_PANT, skin=HP_SKIN):
    s = _hero_sheet()
    _hero_head_back(s)
    _hero_body_back(s, step)
    return _hero_outline(s)


def _player_side(step, hair=HP_HAIR, shirt=HP_COAT, pants=HP_PANT, skin=HP_SKIN):
    s = _hero_sheet()
    _hero_head_side(s)
    _hero_body_side(s, step)
    return _hero_outline(s)


_RAYE_CACHE = {}


def _raye_frames():
    """主角贴图：内嵌 32x48 精灵表（银发战斗少女，3 列帧 x 3 行 down/up/side）。"""
    if "f" in _RAYE_CACHE:
        return _RAYE_CACHE["f"]
    try:
        raw = base64.b64decode("".join(hero_raye_data.HERO_RAYE_PNG))
        sheet = pygame.image.load(io.BytesIO(raw), "hero.png")
        try:
            sheet = sheet.convert_alpha()
        except Exception:
            pass
        fw = sheet.get_width() // 3
        fh = sheet.get_height() // 3
        out = {}
        for r, name in enumerate(("down", "up", "side")):
            frames = []
            for c in range(3):
                frames.append(sheet.subsurface(pygame.Rect(c * fw, r * fh, fw, fh)).copy())
            out[name] = frames
        out["right"] = out["side"]
        out["left"] = [pygame.transform.flip(f, True, False) for f in out["side"]]
        out.pop("side")
        _RAYE_CACHE["f"] = out
        return out
    except Exception:
        _RAYE_CACHE["f"] = None
        return None


def build_player_frames():
    """四向 × 3 帧：0 站立，1 左脚，2 右脚。左向由右向水平翻转，细节完全对称。"""
    rf = _raye_frames()
    if rf:
        return rf
    right = [_player_side(0), _player_side(1), _player_side(2)]
    return {
        "down": [_player_down(0), _player_down(1), _player_down(2)],
        "up": [_player_up(0), _player_up(1), _player_up(2)],
        "left": [pygame.transform.flip(f, True, False) for f in right],
        "right": right,
    }


# ================= NPC 外观（v2：按身份配色 + 发型 / 帽饰 / 围裙 / 斗笠 / 背包 / 胡须 / 法杖） =================
# 24x32 画布（SRCALPHA），三向各两帧（站立 / 换气），8 邻域描边。


def _shade(c, d):
    return tuple(max(0, min(255, v + d)) for v in c[:3])


def _npc_canvas():
    return pygame.Surface((24, 32), pygame.SRCALPHA)


# -*- coding: utf-8 -*-
"""NPC 外观库：按身份配色 + 发型/帽子/围裙/斗笠/背包/胡须/法杖组合，
三向（正/背/侧）各两帧（站立 / 换气）。所有 NPC 不再共用同一张脸。"""

NPC_LOOKS = {
    "hero": dict(hair=(120, 74, 48), hair_h=(160, 110, 70), hair_d=(84, 48, 32),
                 shirt=(206, 74, 70), shirt_h=(238, 122, 108), shirt_d=(150, 46, 46),
                 pants=(62, 66, 92), shoe=(58, 40, 34), skin=(247, 214, 176),
                 skin_d=(206, 164, 128), style="short", hat=None, acc=(250, 214, 120)),
    "boy": dict(hair=(52, 44, 44), hair_h=(92, 78, 72), hair_d=(30, 26, 28),
                shirt=(246, 246, 240), shirt_h=(255, 255, 252), shirt_d=(198, 198, 192),
                pants=(58, 100, 186), shoe=(220, 76, 68), skin=(248, 216, 180),
                skin_d=(208, 168, 132), style="short", hat="cap",
                acc=(214, 66, 62)),
    "girl": dict(hair=(190, 88, 132), hair_h=(232, 138, 176), hair_d=(146, 58, 98),
                 shirt=(246, 168, 190), shirt_h=(255, 202, 218), shirt_d=(196, 116, 142),
                 pants=(96, 96, 138), shoe=(196, 90, 104), skin=(250, 220, 188),
                 skin_d=(212, 172, 140), style="twin", hat=None, acc=(250, 226, 150),
                 skirt=(206, 118, 148)),
    "trainer": dict(hair=(38, 34, 46), hair_h=(74, 68, 84), hair_d=(22, 20, 28),
                    shirt=(48, 66, 132), shirt_h=(84, 108, 180), shirt_d=(30, 42, 92),
                    pants=(36, 38, 52), shoe=(70, 52, 44), skin=(244, 208, 170),
                    skin_d=(202, 158, 122), style="spike", hat=None, acc=(214, 70, 70)),
    "clerk": dict(hair=(74, 52, 40), hair_h=(112, 84, 64), hair_d=(48, 32, 24),
                  shirt=(226, 228, 236), shirt_h=(248, 250, 254), shirt_d=(184, 186, 198),
                  pants=(72, 62, 58), shoe=(56, 42, 36), skin=(246, 212, 176),
                  skin_d=(206, 162, 126), style="short", hat=None, apron=(96, 140, 96),
                  acc=(240, 206, 132)),
    "innkeeper": dict(hair=(86, 58, 46), hair_h=(124, 90, 68), hair_d=(58, 36, 28),
                      shirt=(244, 232, 210), shirt_h=(255, 248, 232), shirt_d=(200, 186, 164),
                      pants=(120, 84, 62), shoe=(84, 56, 40), skin=(248, 216, 182),
                      skin_d=(208, 164, 128), style="bun", hat=None,
                      apron=(196, 92, 84), acc=(250, 224, 150)),
    "elder": dict(hair=(206, 206, 208), hair_h=(238, 238, 240), hair_d=(158, 158, 162),
                  shirt=(150, 116, 84), shirt_h=(186, 148, 110), shirt_d=(112, 84, 60),
                  pants=(110, 84, 62), shoe=(78, 56, 42), skin=(238, 198, 162),
                  skin_d=(196, 152, 118), style="bald", hat=None, beard=True,
                  staff=True, acc=(198, 158, 96)),
    "fisher": dict(hair=(80, 66, 56), hair_h=(118, 98, 82), hair_d=(54, 44, 38),
                   shirt=(126, 150, 120), shirt_h=(160, 184, 148), shirt_d=(94, 116, 92),
                   pants=(86, 78, 66), shoe=(62, 50, 40), skin=(232, 190, 152),
                   skin_d=(190, 146, 112), style="short", hat="straw", beard=True,
                   acc=(216, 186, 122)),
    "miner": dict(hair=(60, 52, 50), hair_h=(96, 84, 78), hair_d=(38, 32, 32),
                  shirt=(196, 154, 96), shirt_h=(224, 186, 126), shirt_d=(152, 116, 68),
                  pants=(78, 80, 92), shoe=(52, 46, 42), skin=(230, 186, 148),
                  skin_d=(188, 142, 108), style="short", hat="helmet",
                  acc=(250, 232, 130)),
    "hiker": dict(hair=(52, 40, 34), hair_h=(86, 70, 58), hair_d=(32, 24, 20),
                  shirt=(88, 132, 96), shirt_h=(126, 172, 128), shirt_d=(60, 98, 70),
                  pants=(104, 92, 78), shoe=(66, 52, 42), skin=(246, 206, 166),
                  skin_d=(202, 158, 120), style="short", hat="band", backpack=True,
                  acc=(238, 146, 70)),
    "guard": dict(hair=(58, 60, 74), hair_h=(92, 96, 114), hair_d=(36, 38, 48),
                  shirt=(96, 106, 140), shirt_h=(132, 144, 180), shirt_d=(66, 74, 104),
                  pants=(52, 56, 74), shoe=(44, 40, 40), skin=(240, 200, 164),
                  skin_d=(198, 154, 118), style="short", hat="helmet",
                  acc=(206, 208, 216)),
    "kid": dict(hair=(96, 62, 40), hair_h=(136, 96, 66), hair_d=(66, 40, 26),
                shirt=(252, 214, 96), shirt_h=(255, 236, 158), shirt_d=(208, 170, 62),
                pants=(76, 120, 90), shoe=(204, 96, 84), skin=(250, 222, 190),
                skin_d=(212, 176, 142), style="bob", hat=None, acc=(246, 130, 150)),
    "warden": dict(hair=(30, 34, 52), hair_h=(64, 70, 96), hair_d=(18, 20, 34),
                   shirt=(58, 44, 92), shirt_h=(94, 76, 136), shirt_d=(38, 28, 64),
                   pants=(34, 30, 48), shoe=(28, 24, 34), skin=(238, 202, 172),
                   skin_d=(196, 156, 122), style="long", hat=None, beard=True,
                   staff=True, acc=(168, 128, 216)),
}
DEFAULT_LOOK = "hero"


def _npc_pal(look):
    return NPC_LOOKS.get(look) or NPC_LOOKS[DEFAULT_LOOK]


def _npc_hair_front(s, p, rng=None):
    hair, hi, dk = p["hair"], p["hair_h"], p["hair_d"]
    st = p.get("style", "short")
    if st == "bald":
        _rect(s, 6, 5, 12, 4, hi)
        _rect(s, 5, 8, 2, 2, hair)
        _rect(s, 17, 8, 2, 2, hair)
        return
    # 头顶
    _rect(s, 5, 3, 14, 5, hair)
    _rect(s, 6, 2, 12, 2, hi)
    _rect(s, 7, 1, 10, 2, hi)
    # 鬓角与额发
    _rect(s, 4, 7, 3, 5, hair)
    _rect(s, 17, 7, 3, 5, hair)
    _rect(s, 5, 7, 3, 2, hi)
    _rect(s, 16, 7, 3, 2, hi)
    _rect(s, 7, 7, 4, 2, hair)
    _rect(s, 13, 7, 4, 2, hair)
    _rect(s, 11, 6, 3, 2, hi)
    if st == "spike":
        _rect(s, 9, 1, 3, 3, hair)
        _rect(s, 10, 0, 2, 2, hi)
        _px(s, 6, 2, hi)
        _px(s, 18, 2, hi)
        _rect(s, 3, 6, 2, 4, hair)
        _rect(s, 19, 6, 2, 4, hair)
    elif st == "twin":
        _rect(s, 2, 6, 3, 8, hair)
        _rect(s, 19, 6, 3, 8, hair)
        _rect(s, 2, 13, 3, 3, hi)
        _rect(s, 19, 13, 3, 3, hi)
        _px(s, 3, 16, p["acc"])
        _px(s, 20, 16, p["acc"])
        _rect(s, 8, 2, 8, 1, hi)
    elif st == "long":
        _rect(s, 3, 6, 3, 12, hair)
        _rect(s, 18, 6, 3, 12, hair)
        _rect(s, 4, 8, 1, 9, hi)
        _rect(s, 19, 8, 1, 9, hi)
        _rect(s, 3, 17, 3, 2, dk)
        _rect(s, 18, 17, 3, 2, dk)
    elif st == "bob":
        _rect(s, 3, 6, 3, 8, hair)
        _rect(s, 18, 6, 3, 8, hair)
        _rect(s, 4, 6, 2, 6, hi)
        _rect(s, 18, 6, 2, 6, hi)
        _rect(s, 3, 13, 18, 2, dk)
    elif st == "bun":
        _rect(s, 9, 0, 6, 2, hair)
        _rect(s, 10, 0, 4, 1, hi)
        _rect(s, 4, 6, 2, 6, hair)
        _rect(s, 18, 6, 2, 6, hair)


def _npc_headwear(s, p):
    hat = p.get("hat")
    if hat == "cap":
        _rect(s, 4, 2, 16, 4, p["acc"])
        _rect(s, 4, 2, 16, 1, _mix(p["acc"], (255, 255, 255), 0.4))
        _rect(s, 3, 6, 18, 2, _shade(p["acc"], -40))
        _rect(s, 18, 7, 5, 1, _shade(p["acc"], -50))
        _px(s, 11, 1, (255, 255, 255))
    elif hat == "straw":
        _rect(s, 2, 4, 20, 3, (216, 184, 118))
        _rect(s, 3, 3, 18, 2, (238, 208, 144))
        _rect(s, 6, 1, 12, 3, (206, 172, 108))
        _rect(s, 7, 0, 10, 2, (232, 200, 134))
        _rect(s, 2, 7, 20, 1, (176, 144, 88))
        for x in range(4, 20, 5):
            _px(s, x, 5, (176, 144, 88))
    elif hat == "helmet":
        _rect(s, 4, 1, 16, 5, (176, 180, 192))
        _rect(s, 5, 0, 14, 2, (208, 212, 222))
        _rect(s, 3, 5, 18, 2, (146, 150, 164))
        _rect(s, 11, 0, 2, 6, p["acc"])
        _px(s, 11, 2, (255, 255, 255))
    elif hat == "band":
        _rect(s, 4, 4, 16, 3, p["acc"])
        _rect(s, 4, 4, 16, 1, _mix(p["acc"], (255, 255, 255), 0.35))
        _rect(s, 3, 6, 2, 6, p["acc"])
        _px(s, 2, 11, _shade(p["acc"], -30))


def _npc_face(s, p, d):
    skin, skd = p["skin"], p["skin_d"]
    ink = (30, 26, 34)
    _rect(s, 5, 9, 14, 8, skin)
    _rect(s, 5, 9, 14, 1, _mix(skin, (255, 255, 255), 0.3))
    _rect(s, 5, 16, 14, 1, skd)
    if d == "up":
        return
    # 眼
    _rect(s, 7, 11, 4, 4, (250, 250, 252))
    _rect(s, 13, 11, 4, 4, (250, 250, 252))
    _rect(s, 8, 12, 2, 2, ink)
    _rect(s, 14, 12, 2, 2, ink)
    _px(s, 8, 12, (255, 255, 255))
    _px(s, 14, 12, (255, 255, 255))
    _rect(s, 7, 10, 4, 1, p["hair_d"])
    _rect(s, 13, 10, 4, 1, p["hair_d"])
    _px(s, 11, 15, _shade(skin, -34))
    if p.get("beard"):
        _rect(s, 6, 15, 12, 3, (228, 228, 230))
        _rect(s, 5, 14, 2, 3, (228, 228, 230))
        _rect(s, 17, 14, 2, 3, (228, 228, 230))
        _rect(s, 9, 16, 6, 1, (196, 196, 200))
        _px(s, 11, 15, (150, 96, 92))
    else:
        _px(s, 11, 15, (168, 96, 92))
        _px(s, 12, 15, (168, 96, 92))
    if p.get("style") == "bald":
        _rect(s, 6, 13, 2, 1, (222, 222, 224))
        _rect(s, 16, 13, 2, 1, (222, 222, 224))


def _npc_body(s, p, d, step):
    shirt, hi, dk = p["shirt"], p["shirt_h"], p["shirt_d"]
    pants, shoe = p["pants"], p["shoe"]
    y0 = 18 + (1 if step else 0)
    # 脖子
    _rect(s, 9, 17, 6, 2, p["skin_d"])
    # 躯干
    _rect(s, 5, y0, 14, 8, shirt)
    _rect(s, 5, y0, 14, 1, hi)
    _rect(s, 5, y0 + 7, 14, 1, dk)
    _rect(s, 4, y0 + 1, 1, 6, dk)
    _rect(s, 19, y0 + 1, 1, 6, dk)
    if d == "up":
        # 背面：领口与背包
        _rect(s, 8, y0, 8, 2, dk)
        if p.get("backpack"):
            _rect(s, 7, y0 + 1, 10, 7, (150, 108, 68))
            _rect(s, 7, y0 + 1, 10, 1, (188, 142, 96))
            _rect(s, 8, y0 + 4, 8, 1, (120, 84, 52))
            _px(s, 9, y0 + 3, p["acc"])
    else:
        # 正面：领口 + 拉链/纽扣 + 手臂
        _rect(s, 9, y0, 6, 2, (246, 246, 248))
        _px(s, 11, y0 + 3, p["acc"])
        _px(s, 11, y0 + 5, p["acc"])
        if p.get("apron"):
            _rect(s, 8, y0 + 2, 8, 6, p["apron"])
            _rect(s, 8, y0 + 2, 8, 1, _mix(p["apron"], (255, 255, 255), 0.35))
            _px(s, 11, y0 + 4, _shade(p["apron"], -30))
    # 手臂
    _rect(s, 3, y0 + 1, 2, 6, shirt)
    _rect(s, 19, y0 + 1, 2, 6, shirt)
    _rect(s, 3, y0 + 6, 2, 2, p["skin"])
    _rect(s, 19, y0 + 6, 2, 2, p["skin"])
    # 下装
    ly = y0 + 8
    if p.get("skirt"):
        _rect(s, 4, ly, 16, 5, p["skirt"])
        _rect(s, 4, ly, 16, 1, _mix(p["skirt"], (255, 255, 255), 0.3))
        _rect(s, 4, ly + 4, 16, 1, _shade(p["skirt"], -34))
        _rect(s, 7, ly + 5, 4, 4, p["skin"])
        _rect(s, 13, ly + 5, 4, 4, p["skin"])
        _rect(s, 6, ly + 9, 5, 2, shoe)
        _rect(s, 13, ly + 9, 5, 2, shoe)
        return
    _rect(s, 6, ly, 12, 4, pants)
    _rect(s, 6, ly, 12, 1, _mix(pants, (255, 255, 255), 0.2))
    if step:
        _rect(s, 5, ly + 3, 5, 5, pants)
        _rect(s, 14, ly + 3, 5, 5, pants)
        _rect(s, 4, ly + 8, 6, 2, shoe)
        _rect(s, 14, ly + 8, 6, 2, shoe)
    else:
        _rect(s, 7, ly + 3, 4, 5, pants)
        _rect(s, 13, ly + 3, 4, 5, pants)
        _rect(s, 6, ly + 8, 5, 2, shoe)
        _rect(s, 13, ly + 8, 5, 2, shoe)
    if p.get("staff") and d in ("down", "up"):
        _rect(s, 20, y0 - 4, 2, 22, (150, 108, 66))
        _rect(s, 20, y0 - 4, 1, 22, (188, 146, 96))
        _rect(s, 19, y0 - 6, 4, 3, p["acc"])


def _npc_side(s, p, step):
    hair, hi, dk = p["hair"], p["hair_h"], p["hair_d"]
    skin, shirt, pants = p["skin"], p["shirt"], p["pants"]
    y0 = 18 + (1 if step else 0)
    # 侧脸头
    _rect(s, 6, 3, 13, 6, hair)
    _rect(s, 7, 2, 11, 2, hi)
    _rect(s, 6, 8, 12, 1, hair)
    _rect(s, 8, 9, 11, 7, skin)
    _rect(s, 8, 9, 11, 1, _mix(skin, (255, 255, 255), 0.3))
    _rect(s, 5, 8, 3, 8, hair)
    _rect(s, 18, 8, 2, 6, hair)
    _rect(s, 6, 9, 2, 2, hi)
    if p.get("style") in ("long", "twin"):
        _rect(s, 4, 9, 3, 10, hair)
        _rect(s, 5, 11, 1, 7, hi)
    # 侧眼
    _rect(s, 13, 11, 3, 3, (250, 250, 252))
    _rect(s, 14, 12, 2, 2, (30, 26, 34))
    _px(s, 14, 12, (255, 255, 255))
    _px(s, 17, 14, _shade(skin, -30))
    if p.get("beard"):
        _rect(s, 11, 15, 8, 3, (228, 228, 230))
        _rect(s, 9, 14, 2, 3, (228, 228, 230))
    if p.get("hat") == "cap":
        _rect(s, 5, 2, 15, 4, p["acc"])
        _rect(s, 4, 6, 17, 2, _shade(p["acc"], -40))
        _rect(s, 19, 7, 4, 1, _shade(p["acc"], -50))
    elif p.get("hat") == "straw":
        _rect(s, 2, 4, 21, 3, (216, 184, 118))
        _rect(s, 4, 2, 16, 3, (238, 208, 144))
        _rect(s, 2, 7, 21, 1, (176, 144, 88))
    elif p.get("hat") == "helmet":
        _rect(s, 5, 1, 15, 5, (176, 180, 192))
        _rect(s, 6, 0, 13, 2, (208, 212, 222))
        _rect(s, 4, 5, 17, 2, (146, 150, 164))
    elif p.get("hat") == "band":
        _rect(s, 5, 4, 15, 3, p["acc"])
        _rect(s, 4, 6, 2, 6, p["acc"])
    # 身体侧影
    _rect(s, 8, 17, 5, 2, p["skin_d"])
    _rect(s, 6, y0, 11, 8, shirt)
    _rect(s, 6, y0, 11, 1, p["shirt_h"])
    _rect(s, 6, y0 + 7, 11, 1, p["shirt_d"])
    _rect(s, 11, y0 + 1, 3, 6, p["shirt_d"])        # 手臂在前
    _rect(s, 11, y0 + 6, 3, 2, p["skin"])
    if p.get("apron"):
        _rect(s, 7, y0 + 2, 6, 6, p["apron"])
    ly = y0 + 8
    if p.get("skirt"):
        _rect(s, 5, ly, 13, 5, p["skirt"])
        _rect(s, 5, ly, 13, 1, _mix(p["skirt"], (255, 255, 255), 0.3))
        _rect(s, 8, ly + 5, 4, 4, p["skin"])
        _rect(s, 9, ly + 9, 6, 2, p["shoe"])
    else:
        _rect(s, 7, ly, 8, 4, pants)
        if step:
            _rect(s, 6, ly + 3, 4, 5, pants)
            _rect(s, 13, ly + 3, 4, 5, pants)
            _rect(s, 5, ly + 8, 6, 2, p["shoe"])
            _rect(s, 13, ly + 8, 6, 2, p["shoe"])
        else:
            _rect(s, 8, ly + 3, 4, 5, pants)
            _rect(s, 12, ly + 3, 4, 5, pants)
            _rect(s, 7, ly + 8, 5, 2, p["shoe"])
            _rect(s, 12, ly + 8, 5, 2, p["shoe"])
    if p.get("staff"):
        _rect(s, 19, y0 - 4, 2, 22, (150, 108, 66))
        _rect(s, 19, y0 - 4, 1, 22, (188, 146, 96))
        _rect(s, 18, y0 - 6, 4, 3, p["acc"])
    if p.get("backpack"):
        _rect(s, 3, y0 + 1, 4, 7, (150, 108, 68))
        _rect(s, 3, y0 + 1, 4, 1, (188, 142, 96))


def npc_sprite(look, d, step):
    p = _npc_pal(look)
    s = _npc_canvas()
    if d == "side":
        _npc_side(s, p, step)
        surf = _add_npc_outline(s)
        return surf
    _npc_hair_front(s, p)
    _npc_headwear(s, p)
    _npc_face(s, p, d)
    if d == "up":
        # 背面：盖住脸，画后脑发
        _rect(s, 5, 9, 14, 8, p["hair"])
        _rect(s, 6, 9, 12, 2, p["hair_h"])
        _rect(s, 5, 15, 14, 2, p["hair_d"])
        if p.get("style") in ("long", "twin"):
            _rect(s, 4, 10, 3, 10, p["hair"])
            _rect(s, 18, 10, 3, 10, p["hair"])
        if p.get("hat"):
            _npc_headwear(s, p)
    _npc_body(s, p, d, step)
    return _add_npc_outline(s)


def _add_npc_outline(s):
    """8 邻域深色描边：让 NPC 从草地/木地板上跳出来。"""
    w, h = s.get_size()
    src = pygame.Surface((w, h), pygame.SRCALPHA)
    src.blit(s, (0, 0))
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    ink = (26, 22, 30, 255)
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a > 40:
                continue
            near = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 120:
                    near = True
                    break
            if near:
                out.set_at((x, y), ink)
    out.blit(src, (0, 0))
    return out


def build_npc_frames():
    """{look: {方向: [站立帧, 换气帧]}}，右向由左向水平翻转。"""
    out = {}
    for look in NPC_LOOKS:
        down = [npc_sprite(look, "down", 0), npc_sprite(look, "down", 1)]
        up = [npc_sprite(look, "up", 0), npc_sprite(look, "up", 1)]
        left = [npc_sprite(look, "side", 0), npc_sprite(look, "side", 1)]
        right = [pygame.transform.flip(f, True, False) for f in left]
        out[look] = {"down": down, "up": up, "left": left, "right": right}
    return out


# ============ UI 面板 ============

def draw_panel_bg(surf, x, y, w, h):
    _rect(surf, x, y, w, h, (12, 18, 36))
    _rect(surf, x, y, w, h, (70, 90, 130), 2)
    _rect(surf, x + 4, y + 4, w - 8, h - 8, (210, 225, 245), 1)
    for i in range(3):
        _rect(surf, x + 6 + i * 4, y + 8 + i * 4, w - 12 - i * 8, 2, (40, 58, 92))

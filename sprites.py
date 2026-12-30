# -*- coding: utf-8 -*-
"""GBA 风格像素素材生成器 v2（宝可梦绿宝石画面 + 游戏王怪兽形象）
- 逻辑分辨率 480x320，tile=32px
- 每只怪兽用 16x16 字符模板放大为 96x96 像素精灵，眼睛/角/翅膀/配色可辨识
- 地图 tile：砖墙、木地板、草花、树冠层次、精致房屋、城堡
"""
import random
import pygame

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
    tiles = {
        '#': _tile_wall(),
        '.': [_tile_floor(v) for v in range(4)],
        'G': [_tile_grass(v) for v in range(4)],
        'T': _tile_tree(),
        'S': _tile_house((70, 140, 220), (238, 228, 210), (120, 180, 250), (150, 100, 60), (240, 220, 120)),
        'H': _tile_house((216, 96, 96), (240, 220, 190), (255, 160, 140), (110, 80, 60), (255, 230, 150)),
        'N': _tile_house((140, 90, 190), (210, 205, 215), (170, 130, 220), (80, 70, 90), (150, 220, 255)),
        'B': _tile_castle(),
        'F': [_tile_grass(v) for v in range(2)],
    }
    return tiles

def _base_sheet():
    s = pygame.Surface((24, 32))
    s.set_colorkey(MAGENTA)
    s.fill(MAGENTA)
    return s

# ================= 主角形象（v3 重绘：干净轮廓 + 明暗分层 + 服装细节） =================
H_SKIN = (246, 209, 168)
H_SKIN_D = (204, 156, 122)
H_HAIR = (158, 54, 88)
H_HAIR_D = (104, 30, 58)
H_HAIR_H = (208, 96, 128)
H_COAT = (46, 64, 134)
H_COAT_D = (26, 38, 92)
H_COAT_L = (82, 108, 180)
H_SHIRT = (238, 240, 246)
H_PANT = (46, 52, 80)
H_PANT_D = (32, 36, 58)
H_SHOE = (50, 42, 58)
H_SHOE_L = (86, 76, 96)
H_BELT = (28, 26, 36)
H_GOLD = (255, 206, 92)
H_INK = (24, 18, 32)


def _hero_sheet():
    return pygame.Surface((24, 32), pygame.SRCALPHA)


def _hero_outline(surf):
    """补 1px 深色描边：让主角在草地图上轮廓清晰、不糊成一团"""
    w, h = surf.get_size()
    src = surf.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a > 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 0:
                    surf.set_at((x, y), (H_INK[0], H_INK[1], H_INK[2], 255))
                    break
    return surf


def _hero_hair(s, cx_shift=0):
    """尖刺发：深色底 → 主色 → 高光，三段层次"""
    # 后脑发团
    _rect(s, 4 + cx_shift, 6, 16, 8, H_HAIR_D)
    _rect(s, 3 + cx_shift, 10, 2, 5, H_HAIR_D)
    _rect(s, 19 + cx_shift, 10, 2, 5, H_HAIR_D)
    # 尖刺（深色描边层）
    for (x, y, w, h) in ((10, 0, 4, 5), (6, 2, 3, 4), (15, 2, 3, 4), (3, 4, 3, 4), (18, 4, 3, 4)):
        _rect(s, x + cx_shift, y, w, h, H_HAIR_D)
    # 主色发块
    _rect(s, 5 + cx_shift, 4, 14, 6, H_HAIR)
    _rect(s, 4 + cx_shift, 7, 16, 3, H_HAIR)
    # 顶部高光
    _rect(s, 8 + cx_shift, 3, 5, 1, H_HAIR_H)
    _rect(s, 6 + cx_shift, 4, 2, 2, H_HAIR_H)
    _px(s, 14 + cx_shift, 4, H_HAIR_H)
    # 金色发饰（游戏王元素，克制到 2px）
    _px(s, 4 + cx_shift, 8, H_GOLD)
    _px(s, 19 + cx_shift, 8, H_GOLD)


def _hero_body(s, step, back=False):
    """身体：外套 + 内衬 + 腰带 + 长裤 + 皮鞋；走路帧手臂与腿交替"""
    # 脖子
    _rect(s, 10, 15, 4, 2, H_SKIN_D)
    # 外套主体
    _rect(s, 5, 17, 14, 7, H_COAT)
    _rect(s, 5, 17, 14, 2, H_COAT_L)                 # 肩线高光
    _rect(s, 4, 18, 1, 5, H_COAT_D)                  # 左侧暗部
    _rect(s, 19, 18, 1, 5, H_COAT_D)                 # 右侧暗部
    if not back:
        # 前襟：白色内衬 + 领口
        _rect(s, 9, 17, 2, 3, H_COAT_L)
        _rect(s, 13, 17, 2, 3, H_COAT_L)
        _rect(s, 11, 18, 2, 4, H_SHIRT)
        _rect(s, 11, 18, 2, 1, (206, 210, 220))
    else:
        # 背面：中缝 + 后领
        _rect(s, 11, 17, 2, 7, H_COAT_D)
        _rect(s, 9, 17, 6, 1, H_COAT_D)
    # 手臂（走路摆幅）
    off = 0 if step == 0 else 1
    _rect(s, 3, 18 - off, 2, 5, H_COAT_D)
    _rect(s, 19, 18 + off // 1, 2, 5, H_COAT_D)
    _px(s, 3, 23 - off, H_SKIN)                      # 左手
    _px(s, 20, 23 + (0 if step == 0 else 0), H_SKIN)  # 右手
    # 腰带
    _rect(s, 5, 24, 14, 2, H_BELT)
    _rect(s, 11, 24, 2, 2, H_GOLD)
    # 下摆与长裤
    _rect(s, 6, 26, 12, 2, H_COAT_D)
    # 腿与鞋
    if step == 0:
        _rect(s, 7, 28, 4, 3, H_PANT)
        _rect(s, 13, 28, 4, 3, H_PANT)
        _rect(s, 6, 30, 5, 2, H_SHOE)
        _rect(s, 13, 30, 5, 2, H_SHOE)
        _rect(s, 6, 30, 5, 1, H_SHOE_L)
        _rect(s, 13, 30, 5, 1, H_SHOE_L)
    else:
        _rect(s, 5, 28, 4, 3, H_PANT)
        _rect(s, 15, 28, 4, 3, H_PANT)
        _rect(s, 4, 30, 5, 2, H_SHOE)
        _rect(s, 15, 30, 5, 2, H_SHOE)
        _rect(s, 4, 30, 5, 1, H_SHOE_L)
        _rect(s, 15, 30, 5, 1, H_SHOE_L)
        _px(s, 9, 27, H_PANT_D)
    return s


def _player_down(step, hair=H_HAIR, shirt=H_COAT, pants=H_PANT, skin=H_SKIN):
    """主角·正面：尖刺发 + 大眼睛 + 外套内衬腰带，Q 版但轮廓干净"""
    s = _hero_sheet()
    _hero_hair(s)
    # 脸（含下颌阴影）
    _rect(s, 6, 9, 12, 7, H_SKIN)
    _rect(s, 6, 13, 2, 3, H_SKIN_D)
    _rect(s, 16, 13, 2, 3, H_SKIN_D)
    _rect(s, 8, 15, 8, 1, H_SKIN)
    _px(s, 5, 11, H_SKIN); _px(s, 5, 12, H_SKIN_D)
    _px(s, 18, 11, H_SKIN); _px(s, 18, 12, H_SKIN_D)
    # 眉毛
    _rect(s, 7, 10, 3, 1, H_HAIR_D)
    _rect(s, 14, 10, 3, 1, H_HAIR_D)
    # 眼睛（白眼球 + 深蓝瞳孔 + 高光）
    _rect(s, 7, 11, 4, 3, (246, 246, 250))
    _rect(s, 8, 12, 2, 2, (34, 46, 92))
    _px(s, 9, 12, (255, 255, 255))
    _rect(s, 13, 11, 4, 3, (246, 246, 250))
    _rect(s, 14, 12, 2, 2, (34, 46, 92))
    _px(s, 15, 12, (255, 255, 255))
    # 鼻子与嘴
    _px(s, 11, 13, H_SKIN_D)
    _rect(s, 10, 14, 3, 1, (188, 96, 96))
    s = _hero_body(s, step, back=False)
    return _hero_outline(s)


def _player_up(step, hair=H_HAIR, shirt=H_COAT, pants=H_PANT, skin=H_SKIN):
    """主角·背面：整头尖刺发 + 外套背缝"""
    s = _hero_sheet()
    _hero_hair(s)
    _rect(s, 5, 9, 14, 6, H_HAIR)                    # 后脑发
    _rect(s, 6, 13, 12, 3, H_HAIR)
    _rect(s, 4, 12, 2, 5, H_HAIR_D)                  # 两侧翘发
    _rect(s, 18, 12, 2, 5, H_HAIR_D)
    _rect(s, 9, 9, 6, 1, H_HAIR_H)                   # 后脑高光
    _px(s, 7, 11, H_HAIR_H); _px(s, 16, 12, H_HAIR_H)
    s = _hero_body(s, step, back=True)
    return _hero_outline(s)


def _player_side(step, hair=H_HAIR, shirt=H_COAT, pants=H_PANT, skin=H_SKIN):
    """主角·侧面（朝右）：后脑发块贴近头部，侧脸占满右半，单眼清晰"""
    s = _hero_sheet()
    # 头发：后脑发块为主，头顶覆盖后 2/3，前额只留一撮刘海
    _rect(s, 2, 5, 8, 10, H_HAIR)                    # 后脑发块
    _rect(s, 3, 4, 11, 4, H_HAIR)                    # 头顶
    _rect(s, 1, 8, 2, 6, H_HAIR)                     # 后侧翘发
    _rect(s, 5, 1, 5, 3, H_HAIR)                     # 顶刺
    _rect(s, 10, 2, 3, 2, H_HAIR)
    _rect(s, 4, 5, 5, 1, H_HAIR_H)                   # 顶部高光
    _px(s, 11, 5, H_HAIR_H)
    _rect(s, 3, 13, 7, 2, H_HAIR_D)                  # 发梢暗部
    _px(s, 5, 8, H_GOLD)                             # 金色发饰
    # 侧脸：x10..21
    _rect(s, 10, 8, 12, 9, H_SKIN)
    _rect(s, 10, 8, 2, 5, H_HAIR)                    # 鬓角
    _rect(s, 18, 7, 3, 2, H_HAIR)                    # 额前刘海（贴近脸前缘）
    _rect(s, 18, 14, 4, 3, H_SKIN_D)                 # 下颌阴影
    _px(s, 21, 11, H_SKIN_D)                         # 鼻尖
    _px(s, 20, 16, H_SKIN)                           # 下巴
    # 单眼 + 眉
    _rect(s, 15, 10, 4, 3, (246, 246, 250))
    _rect(s, 16, 11, 2, 2, (34, 46, 92))
    _px(s, 17, 11, (255, 255, 255))
    _rect(s, 14, 9, 4, 1, H_HAIR_D)
    _rect(s, 18, 15, 2, 1, (188, 96, 96))            # 嘴
    # 身体（侧身略窄）
    _rect(s, 11, 16, 5, 2, H_SKIN_D)                 # 脖子
    _rect(s, 9, 17, 11, 7, H_COAT)
    _rect(s, 9, 17, 11, 2, H_COAT_L)
    _rect(s, 9, 17, 1, 7, H_COAT_D)
    _rect(s, 13, 18, 2, 4, H_SHIRT)                  # 前襟
    off = 0 if step == 0 else 1
    _rect(s, 9 - off, 19, 2, 5, H_COAT_D)            # 手臂
    _px(s, 9 - off, 24, H_SKIN)
    _rect(s, 9, 24, 11, 2, H_BELT)
    _rect(s, 13, 24, 2, 2, H_GOLD)
    _rect(s, 10, 26, 9, 2, H_COAT_D)
    if step == 0:
        _rect(s, 11, 28, 3, 3, H_PANT)
        _rect(s, 16, 28, 3, 3, H_PANT)
        _rect(s, 10, 30, 4, 2, H_SHOE)
        _rect(s, 16, 30, 4, 2, H_SHOE)
        _rect(s, 10, 30, 4, 1, H_SHOE_L)
        _rect(s, 16, 30, 4, 1, H_SHOE_L)
    else:
        _rect(s, 9, 28, 4, 3, H_PANT)
        _rect(s, 16, 28, 4, 3, H_PANT)
        _rect(s, 8, 30, 4, 2, H_SHOE)
        _rect(s, 16, 30, 5, 2, H_SHOE)
        _rect(s, 8, 30, 4, 1, H_SHOE_L)
        _rect(s, 16, 30, 5, 1, H_SHOE_L)
        _px(s, 14, 27, H_PANT_D)
    return _hero_outline(s)


def build_player_frames():
    right = [_player_side(0), _player_side(1)]
    return {
        "down": [_player_down(0), _player_down(1)],
        "up": [_player_up(0), _player_up(1)],
        "left": [pygame.transform.flip(f, True, False) for f in right],
        "right": right,
    }

def _npc_down(step, hair=(235, 105, 160), shirt=(150, 200, 235), pants=(70, 70, 90), skin=(235, 205, 165)):
    """Q版NPC（游戏王初代风）·正面：粉红三尖刺发+两侧长发+大眼+小身体"""
    s = _base_sheet()
    hi = tuple(min(255, v + 40) for v in hair)
    dark = tuple(max(0, v - 30) for v in shirt)
    light = tuple(min(255, v + 30) for v in shirt)
    gold = (255, 210, 90)
    # —— 大脑袋（头高16px，粉红三尖刺）——
    _px(s, 11, 0, hi)
    _rect(s, 10, 1, 4, 2, hi)
    _px(s, 5, 2, hi); _rect(s, 10, 2, 4, 2, hi); _px(s, 18, 2, hi)
    _rect(s, 4, 3, 3, 2, hi); _rect(s, 9, 3, 6, 2, hi); _rect(s, 17, 3, 3, 2, hi)
    _rect(s, 3, 5, 5, 2, hair); _rect(s, 8, 4, 8, 4, hi); _rect(s, 16, 5, 5, 2, hair)
    _rect(s, 2, 7, 8, 2, hair); _rect(s, 14, 7, 8, 2, hair)
    _rect(s, 2, 9, 8, 2, hair); _rect(s, 14, 9, 8, 2, hair)
    _px(s, 5, 8, hi); _px(s, 18, 8, hi)
    # 金色发饰
    _px(s, 10, 8, gold); _px(s, 14, 8, gold)
    # 额头与圆脸
    _px(s, 11, 9, skin); _px(s, 12, 9, skin)
    _rect(s, 4, 11, 16, 6, skin)
    # 大眼（游戏王风 4x4）
    _rect(s, 7, 11, 4, 4, (245, 245, 250))
    _rect(s, 8, 12, 2, 2, (25, 25, 35))
    _rect(s, 14, 11, 4, 4, (245, 245, 250))
    _rect(s, 15, 12, 2, 2, (25, 25, 35))
    _rect(s, 7, 14, 4, 1, (120, 90, 70)); _rect(s, 14, 14, 4, 1, (120, 90, 70))
    _rect(s, 11, 16, 2, 1, (150, 80, 80))
    _rect(s, 5, 17, 14, 1, skin)
    # 两肩粉红长发
    _rect(s, 3, 14, 2, 4, hair); _rect(s, 19, 14, 2, 4, hair)
    _rect(s, 2, 18, 2, 3, hair); _rect(s, 20, 18, 2, 3, hair)
    # —— 小身体 ——
    _rect(s, 6, 18, 12, 2, skin)                        # 脖子
    _rect(s, 5, 20, 14, 5, shirt)
    _rect(s, 8, 21, 8, 2, light)                        # 领口
    _rect(s, 10, 22, 4, 2, gold)                        # 领带/胸饰
    _rect(s, 5, 25, 14, 2, (24, 24, 32)); _px(s, 11, 25, gold)
    _rect(s, 6, 27, 12, 2, dark)                        # 下摆
    _rect(s, 6, 29, 12, 3, pants)
    if step == 0:
        _rect(s, 7, 29, 4, 3, pants); _rect(s, 13, 29, 4, 3, pants)
        _rect(s, 6, 30, 5, 2, (58, 50, 60)); _rect(s, 13, 30, 5, 2, (58, 50, 60))
    else:
        _rect(s, 5, 29, 4, 3, pants); _rect(s, 15, 29, 4, 3, pants)
        _rect(s, 4, 30, 5, 2, (70, 62, 72)); _rect(s, 15, 30, 5, 2, (58, 50, 60))
        _px(s, 9, 28, (80, 80, 90))
    return s

def build_npc_frames():
    return {"down": [_npc_down(0), _npc_down(1)]}

# ============ UI 面板 ============

def draw_panel_bg(surf, x, y, w, h):
    _rect(surf, x, y, w, h, (12, 18, 36))
    _rect(surf, x, y, w, h, (70, 90, 130), 2)
    _rect(surf, x + 4, y + 4, w - 8, h - 8, (210, 225, 245), 1)
    for i in range(3):
        _rect(surf, x + 6 + i * 4, y + 8 + i * 4, w - 12 - i * 8, 2, (40, 58, 92))

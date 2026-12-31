# -*- coding: utf-8 -*-
"""启动封面：零一（Raye）站在六边形光阵前的标题画面。

只用 pygame 绘制，不依赖外部素材文件；立绘取自 hero_raye_data 的像素精灵，
保证封面和游戏里是同一个人。绘制结果按逻辑分辨率缓存。
"""
import base64
import io
import os
import random

import pygame

import hero_raye_data

_W, _H = 480, 320
_cache = {}


def _font(size, bold=True):
    path = None
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\Deng.ttf"):
        if os.path.exists(p):
            path = p
            break
    if path:
        f = pygame.font.Font(path, size)
    else:
        f = pygame.font.Font(None, size)
    f.set_bold(bold)
    return f


def hero_frame():
    """拆出朝下的静止帧（32x48）。"""
    if "frame" in _cache:
        return _cache["frame"]
    raw = base64.b64decode("".join(hero_raye_data.HERO_RAYE_PNG))
    sheet = pygame.image.load(io.BytesIO(raw), "hero.png").convert_alpha()
    fr = pygame.Surface((32, 48), pygame.SRCALPHA)
    fr.blit(sheet, (0, 0), pygame.Rect(0, 0, 32, 48))
    _cache["frame"] = fr
    return fr


def _hexagon(surf, cx, cy, r, color, width=1):
    pts = []
    for i in range(6):
        a = 3.14159265 / 3.0 * i + 3.14159265 / 6.0
        pts.append((cx + r * __import__("math").cos(a),
                    cy + r * __import__("math").sin(a)))
    pygame.draw.polygon(surf, color, pts, width)


def _backdrop(surf):
    # 深蓝到青的竖向渐变
    for y in range(_H):
        t = y / float(_H - 1)
        r = int(8 + 26 * t)
        g = int(20 + 78 * t * t)
        b = int(46 + 96 * t)
        pygame.draw.line(surf, (r, g, b), (0, y), (_W, y))
    # 远景六边形光阵
    rnd = random.Random(20261231)
    for row in range(7):
        for col in range(11):
            cx = 20 + col * 46 + (23 if row % 2 else 0)
            cy = 26 + row * 40
            d = ((cx - 240) ** 2 + (cy - 150) ** 2) ** 0.5
            if d > 250:
                continue
            alpha = int(max(0, 90 - d * 0.28))
            if alpha <= 4:
                continue
            lay = pygame.Surface((60, 60), pygame.SRCALPHA)
            _hexagon(lay, 30, 30, 21, (96, 226, 255, alpha), 1)
            _hexagon(lay, 30, 30, 13, (60, 150, 220, alpha // 2), 1)
            surf.blit(lay, (cx - 30, cy - 30))
    # 悬浮光点
    for _ in range(70):
        x = rnd.randint(0, _W - 1)
        y = rnd.randint(0, _H - 1)
        a = rnd.randint(40, 170)
        lay = pygame.Surface((3, 3), pygame.SRCALPHA)
        pygame.draw.circle(lay, (170, 240, 255, a), (1, 1), 1)
        surf.blit(lay, (x, y))
    # 中心光柱
    for i in range(150):
        w = 150 - i
        a = int(26 * (1 - i / 150.0))
        if w <= 0 or a <= 0:
            continue
        lay = pygame.Surface((w, 1), pygame.SRCALPHA)
        lay.fill((120, 210, 255, a))
        surf.blit(lay, (240 - w // 2, 120 + i))


def _ground_glow(surf, cx, cy):
    for r, a in ((120, 26), (88, 34), (60, 44), (34, 60)):
        lay = pygame.Surface((r * 2, r), pygame.SRCALPHA)
        pygame.draw.ellipse(lay, (130, 225, 255, a), lay.get_rect())
        surf.blit(lay, (cx - r, cy - r // 2))
    # 脚下六边形光圈
    lay = pygame.Surface((150, 60), pygame.SRCALPHA)
    _hexagon(lay, 75, 30, 30, (150, 245, 255, 120), 1)
    surf.blit(lay, (cx - 75, cy - 26))


def _scaled_blit(dst, src, scale, pos):
    w = src.get_width() * scale
    h = src.get_height() * scale
    big = pygame.transform.scale(src, (w, h))
    # 脚下柔和的接触阴影
    sh = pygame.Surface((w, max(4, h // 6)), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (6, 18, 40, 110), sh.get_rect())
    dst.blit(sh, (pos[0], pos[1] + h - sh.get_height() // 2))
    dst.blit(big, pos)
    return big


def build(w=_W, h=_H):
    key = (w, h)
    if key in _cache:
        return _cache[key]
    base = pygame.Surface((_W, _H)).convert_alpha()
    _backdrop(base)
    # 立绘：脚下光晕 + 人物（放大 4 倍，靠右下站）
    cx = 340
    _ground_glow(base, cx, 300)
    fr = hero_frame()
    scale = 4
    pw, ph = fr.get_width() * scale, fr.get_height() * scale
    _scaled_blit(base, fr, scale, (cx - pw // 2, 302 - ph))
    # 斜向红色刀光（呼应角色佩刀，压得很淡）
    lay = pygame.Surface((_W, _H), pygame.SRCALPHA)
    for i in range(200):
        x = 20 + i
        y = 250 - int(i * 0.55)
        pygame.draw.circle(lay, (240, 76, 76, 20), (x, y), 1)
    base.blit(lay, (0, 0))
    # 标题
    f_big = _font(42, True)
    f_sub = _font(15, True)
    f_tip = _font(12, True)
    t1 = f_big.render("YGO RPG", True, (252, 252, 255))
    shadow = f_big.render("YGO RPG", True, (18, 46, 92))
    base.blit(shadow, (20 + 2, 20 + 2))
    base.blit(t1, (20, 20))
    t2 = f_sub.render("零一 · 决斗者的旅途", True, (172, 232, 255))
    base.blit(t2, (22, 74))
    t3 = f_tip.render("按任意键开始", True, (226, 240, 255))
    base.blit(t3, (22, 292))
    # 边框
    pygame.draw.rect(base, (110, 200, 240), base.get_rect(), 1)
    if (w, h) != (_W, _H):
        base = pygame.transform.smoothscale(base, (w, h))
    _cache[key] = base
    return base


def icon_surface(size=256):
    """Q 版头像图标：专门绘制的大头特写（不是把游戏精灵放大），
    六边形暗蓝底 + 银白长发 + 大眼高光 + 白领红领结。按 256 基准画完再缩放。"""
    B = 256
    s = pygame.Surface((B, B), pygame.SRCALPHA)
    r = B // 5
    for y in range(B):
        t = y / float(B - 1)
        pygame.draw.line(s, (int(9 + 14 * t), int(22 + 56 * t), int(48 + 70 * t)),
                         (0, y), (B, y))
    mask = pygame.Surface((B, B), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), pygame.Rect(0, 0, B, B), 0, r)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    # 背后柔光 + 六边形
    glow = pygame.Surface((B, B), pygame.SRCALPHA)
    for rad, a in ((104, 30), (78, 34), (52, 40)):
        pygame.draw.circle(glow, (112, 202, 255, a), (B // 2, 120), rad)
    s.blit(glow, (0, 0))
    _hexagon(s, B // 2, 116, 108, (104, 230, 255), 2)
    _hexagon(s, B // 2, 116, 88, (56, 150, 220), 1)

    hair_d = (206, 216, 240)
    hair_m = (232, 239, 252)
    hair_l = (252, 253, 255)
    skin = (255, 228, 212)
    skin_d = (238, 198, 180)
    line = (72, 78, 108)

    # 后发：大圆 + 两侧垂发
    pygame.draw.circle(s, hair_d, (128, 112), 88)
    pygame.draw.rect(s, hair_d, pygame.Rect(42, 104, 32, 118), border_radius=15)
    pygame.draw.rect(s, hair_d, pygame.Rect(182, 104, 32, 118), border_radius=15)
    pygame.draw.rect(s, hair_m, pygame.Rect(46, 106, 25, 112), border_radius=12)
    pygame.draw.rect(s, hair_m, pygame.Rect(185, 106, 25, 112), border_radius=12)

    # 脸
    pygame.draw.ellipse(s, skin, pygame.Rect(68, 74, 120, 132))

    # 刘海：两片弧盖住额头，中间留一道小分缝
    pygame.draw.ellipse(s, hair_m, pygame.Rect(52, 26, 108, 104))
    pygame.draw.ellipse(s, hair_m, pygame.Rect(98, 26, 108, 104))
    pygame.draw.ellipse(s, hair_l, pygame.Rect(60, 30, 92, 88))
    pygame.draw.ellipse(s, hair_l, pygame.Rect(104, 30, 92, 88))

    # 大眼
    for cx in (102, 156):
        pygame.draw.ellipse(s, (255, 255, 255), pygame.Rect(cx - 20, 120, 40, 46))
        pygame.draw.ellipse(s, (30, 74, 152), pygame.Rect(cx - 16, 124, 32, 38))
        pygame.draw.ellipse(s, (86, 164, 246), pygame.Rect(cx - 13, 132, 26, 26))
        pygame.draw.circle(s, (18, 40, 96), (cx, 146), 11)
        pygame.draw.circle(s, (255, 255, 255), (cx - 6, 132), 6)
        pygame.draw.circle(s, (255, 255, 255), (cx + 6, 152), 3)
        # 睫毛贴着上眼缘，不做成"眉毛"
        pygame.draw.arc(s, line, pygame.Rect(cx - 20, 120, 40, 46), 3.30, 6.00, 5)

    # 腮红 + 小嘴
    blush = pygame.Surface((B, B), pygame.SRCALPHA)
    pygame.draw.ellipse(blush, (255, 168, 168, 120), pygame.Rect(62, 158, 34, 18))
    pygame.draw.ellipse(blush, (255, 168, 168, 120), pygame.Rect(160, 158, 34, 18))
    s.blit(blush, (0, 0))
    pygame.draw.arc(s, (214, 112, 112), pygame.Rect(114, 162, 28, 22), 3.45, 5.90, 3)

    # 衣领（白外套）+ 红领结
    pygame.draw.polygon(s, (222, 226, 238), [(56, 256), (88, 202), (128, 224),
                                             (168, 202), (200, 256)])
    pygame.draw.polygon(s, (52, 54, 70), [(104, 256), (128, 224), (152, 256)])
    pygame.draw.polygon(s, (206, 52, 56), [(110, 216), (128, 206), (146, 216),
                                           (128, 234)])
    pygame.draw.circle(s, (236, 96, 90), (122, 214), 5)

    if size != B:
        s = pygame.transform.smoothscale(s, (size, size))
    pygame.draw.rect(s, (156, 234, 255), pygame.Rect(0, 0, size, size),
                     max(1, size // 64), size // 5)
    return s


def play_cover(screen, clock, seconds=2.4):
    """在主循环前播一小段封面，按键可提前进入。"""
    try:
        img = build(screen.get_width(), screen.get_height())
    except Exception:
        return
    screen.blit(img, (0, 0))
    pygame.display.flip()
    t = 0.0
    dt = 1.0 / 60.0
    while t < seconds:
        for ev in pygame.event.get():
            if ev.type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                return
        clock.tick(60)
        t += dt
        screen.blit(img, (0, 0))
        pygame.display.flip()

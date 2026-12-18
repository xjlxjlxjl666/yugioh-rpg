# -*- coding: utf-8 -*-
"""决斗引擎 v4 —— Master Duel 式战斗布局 + GBA（绿宝石）像素画风

布局参考 Master Duel：
  顶栏（对手 LP / 阶段指示） → 对手场地（斜视卡阵） → 中央消息+指令区
  → 玩家场地 → 玩家 LP → 手牌横排
画风遵循 GBA：480x320 逻辑分辨率、有限色板、硬边像素、无抗锯齿、抖动渐变。

操作：
  方向键 移动光标 / 1-9 直选 / 回车确认 / 0 或 ESC 取消
  空格 查看光标所指卡牌详情（MD 卡详情面板）
  任意键 跳过动画
"""
import os
import random
import pygame

import cards as cd
import sprites

LOGIC_W, LOGIC_H = 480, 320
SCALE = 2
WIN_W, WIN_H = LOGIC_W * SCALE, LOGIC_H * SCALE
MAX_FIELD = 3
LP_MAX = 8000

# ---------- GBA 色板 ----------
C_SKY_1 = (46, 74, 128)
C_SKY_2 = (72, 104, 158)
C_SKY_3 = (100, 136, 182)
C_GROUND_R_1 = (104, 74, 112)
C_GROUND_R_2 = (84, 58, 96)
C_GROUND_P_1 = (58, 104, 128)
C_GROUND_P_2 = (42, 80, 104)
C_PANEL = (14, 20, 38)
C_PANEL_2 = (26, 36, 60)
C_FRAME = (168, 192, 220)
C_FRAME_DARK = (72, 92, 124)
C_WHITE = (248, 250, 252)
C_GOLD = (250, 214, 92)
C_RED = (232, 88, 76)
C_GREEN = (108, 208, 132)
C_BLUE = (108, 176, 244)
C_GREY = (140, 148, 164)

C_MON_FRAME = (198, 126, 58)
C_MON_FRAME_2 = (140, 84, 34)
C_SPELL_FRAME = (60, 170, 122)
C_SPELL_FRAME_2 = (34, 110, 82)
C_DEF_FRAME = (86, 138, 210)

PHASES = ("DP", "SP", "M1", "BP", "M2", "EP")
PHASE_NAME = {
    "DP": "抽卡阶段", "SP": "准备阶段", "M1": "主要阶段1",
    "BP": "战斗阶段", "M2": "主要阶段2", "EP": "结束阶段",
}

# ---------- 版面 ----------
TOP_H = 22
RIVAL_INFO_Y = 24
RIVAL_MON_Y = 44
CARD_W, CARD_H = 52, 60
SLOT_GAP = 12
SLOT_X0 = (LOGIC_W - (CARD_W * 3 + SLOT_GAP * 2)) // 2
MID_Y = 106
MID_H = 80
MSG_X, MSG_W = 6, 294
MENU_X, MENU_W = 304, 170
PLR_MON_Y = 188
PLR_INFO_Y = 249
HP_Y = 264
HAND_Y = 279
HAND_CARD_W, HAND_CARD_H = 42, 40


class _QuitGame(Exception):
    pass


# ---------- 基础 ----------
_FONTS = {}
_SPR_CACHE = {}


def get_fonts():
    if "f" in _FONTS:
        return _FONTS["f"]
    path = None
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\Deng.ttf"):
        if os.path.exists(p):
            path = p
            break

    def mk(size, bold=False):
        if path:
            f = pygame.font.Font(path, size)
        else:
            f = pygame.font.Font(None, size)
        f.set_bold(bold)
        return f

    fonts = (mk(17, True), mk(13, True), mk(10))
    _FONTS["f"] = fonts
    return fonts


def _present(surf, shake=(0, 0)):
    disp = pygame.display.get_surface()
    if disp is None:
        try:
            pygame.display.flip()
        except Exception:
            pass
        return
    scaled = pygame.transform.scale(surf, (WIN_W, WIN_H))
    if shake != (0, 0):
        tmp = pygame.Surface((WIN_W, WIN_H))
        tmp.fill((0, 0, 0))
        tmp.blit(scaled, (int(shake[0]) * SCALE, int(shake[1]) * SCALE))
        disp.blit(tmp, (0, 0))
    else:
        disp.blit(scaled, (0, 0))
    pygame.display.flip()


def _pump():
    """消费事件队列；QUIT 抛异常，返回是否发生按键（用于跳过动画）"""
    hit = False
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            raise _QuitGame()
        if ev.type == pygame.KEYDOWN:
            hit = True
    return hit


def _wait(ms, skippable=True):
    """等待；期间按键即跳过（按键被消费，不会穿透到后续菜单）"""
    if not skippable:
        t_end = pygame.time.get_ticks() + ms
        while pygame.time.get_ticks() < t_end:
            _pump()
            pygame.time.wait(8)
        return False
    t_end = pygame.time.get_ticks() + ms
    while pygame.time.get_ticks() < t_end:
        if _pump():
            pygame.event.clear(pygame.KEYDOWN)
            return True
        pygame.time.wait(8)
    return False


def _sprite_scaled(name, w, h):
    key = (name, w, h)
    img = _SPR_CACHE.get(key)
    if img is None:
        img = pygame.transform.scale(sprites.monster_sprite_big(name), (w, h))
        _SPR_CACHE[key] = img
    return img


def _chamfer(x, y, w, h, c=4):
    return [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c),
            (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]


def _dither_band(screen, x, y, w, h, c1, c2, step=4):
    """像素抖动过渡：GBA 惯用手法，避免大面积纯色"""
    screen.fill(c1, (x, y, w, h))
    for row in range(0, h, step):
        for col in range(0, w, step):
            if ((row // step) + (col // step)) % 2 == 0:
                screen.fill(c2, (x + col, y + row, step // 2, step // 2))


def _fit(surf_font, txt, max_w):
    if not max_w or surf_font.size(txt)[0] <= max_w:
        return txt
    out = ""
    for ch in txt:
        if surf_font.size(out + ch + ".")[0] > max_w:
            break
        out += ch
    return (out + ".") if out else ""

def _text(screen, surf_font, txt, x, y, color=C_WHITE, shadow=True, max_w=None):
    if max_w:
        txt = _fit(surf_font, txt, max_w)
    if shadow:
        screen.blit(surf_font.render(txt, True, (0, 0, 0)), (x + 1, y + 1))
    img = surf_font.render(txt, True, color)
    screen.blit(img, (x, y))
    return img.get_width()
def _wrap(txt, font, max_w):
    lines, cur = [], ""
    for ch in txt:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if font.size(cur + ch)[0] > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


# ---------- 数据 ----------
class Duelist(object):
    def __init__(self, name, deck, ai=False):
        self.name = name
        self.deck = deck
        self.lp = LP_MAX
        self.hand = []
        self.field = []
        self.grave = []
        self.ai = ai
        self.summoned = False
        self.mode_changed = False

    def draw(self, n=1):
        got = []
        for _ in range(n):
            if self.deck:
                got.append(self.deck.pop())
        self.hand.extend(got)
        return got

    def shuffle(self):
        random.shuffle(self.deck)

    def reset_turn(self):
        self.summoned = False
        self.mode_changed = False
        for m in self.field:
            m.attacked = False

    def lose_reason(self):
        if self.lp <= 0:
            return "LP 归零"
        if not self.deck and not self.field and all(c.kind != "怪兽" for c in self.hand):
            return "卡组耗尽，无怪兽可战"
        return None


# ---------- 视图 ----------
class DuelView(object):
    def __init__(self, screen, fonts, player, rival):
        self.screen = screen
        self.fonts = fonts
        self.player = player
        self.rival = rival
        self.turn_no = 1
        self.phase = "M1"
        self.items = []          # [(label, enabled, reason)]
        self.cursor = -1
        self.hand_cursor = -1
        self.detail = None       # Card
        self.msg_log = []
        self.hl_side = None      # "player"/"rival"
        self.hl_index = -1
        self.flash = 0

    # --- 背景 ---
    def _bg(self):
        s = self.screen
        # 天空（对手后方）
        _dither_band(s, 0, 0, LOGIC_W, 40, C_SKY_1, C_SKY_2, 4)
        _dither_band(s, 0, 40, LOGIC_W, 64, C_SKY_2, C_SKY_3, 4)
        # 斜向竞技台面：对手侧
        _dither_band(s, 0, 104, LOGIC_W, 4, C_SKY_3, C_FRAME_DARK, 4)
        _dither_band(s, 0, 108, LOGIC_W, 60, C_GROUND_R_2, C_GROUND_R_1, 4)
        # 中央分隔光带
        s.fill(C_FRAME_DARK, (0, 108, LOGIC_W, 1))
        s.fill((54, 70, 100), (0, 166, LOGIC_W, 2))
        # 玩家侧台面
        _dither_band(s, 0, 168, LOGIC_W, 84, C_GROUND_P_1, C_GROUND_P_2, 4)
        # 透视斜纹（像素阶梯，营造 MD 斜视角）
        for i in range(0, 26):
            x = i * 20
            pygame.draw.line(s, (34, 54, 76), (x, 168), (x + 14, 252))
        for i in range(0, 26):
            x = i * 20
            pygame.draw.line(s, (58, 44, 68), (x + 10, 108), (x + 24, 168))
        # 底部面板
        s.fill(C_PANEL, (0, 252, LOGIC_W, LOGIC_H - 252))
        s.fill(C_FRAME_DARK, (0, 252, LOGIC_W, 1))

    # --- 顶栏 / 阶段 ---
    def _top(self):
        s = self.screen
        f0, f1, f2 = self.fonts
        s.fill(C_PANEL, (0, 0, LOGIC_W, TOP_H))
        s.fill(C_FRAME_DARK, (0, TOP_H - 1, LOGIC_W, 1))
        s.fill(C_PANEL, (0, 0, 118, TOP_H))
        _text(s, f2, self.rival.name, 6, 1, C_GREY, max_w=106)
        _text(s, f2, "LP %d" % self.rival.lp, 6, 11,
              C_GOLD if self.rival.lp > 2000 else C_RED, max_w=106)
        x = 122
        for ph in PHASES:
            w = 27
            on = (ph == self.phase)
            col = C_GOLD if on else (46, 58, 84)
            s.fill(col, (x, 4, w, 15))
            s.fill(C_FRAME_DARK, (x, 4, w, 15), 1)
            tw = f2.size(ph)[0]
            _text(s, f2, ph, x + (w - tw) // 2, 6,
                  (24, 22, 18) if on else C_GREY, shadow=not on)
            x += w + 2
        _text(s, f2, "T%d" % self.turn_no, 300, 6, C_WHITE, max_w=32)
        _text(s, f2, "手牌 %d" % len(self.rival.hand), 338, 6, C_GREY, max_w=60)
        _text(s, f2, "卡组 %d" % len(self.rival.deck), 404, 6, C_GREY, max_w=70)
    # --- 卡槽 ---
    def _slot(self, x, y, w, h, selected=False, owner="p"):
        s = self.screen
        base = (30, 42, 62) if owner == "r" else (24, 44, 62)
        pygame.draw.polygon(s, base, _chamfer(x, y, w, h, 5))
        edge = C_GOLD if selected else (70, 96, 128)
        pygame.draw.polygon(s, edge, _chamfer(x, y, w, h, 5), 1)
        # 内层斜纹示意空槽
        for i in range(3):
            pygame.draw.line(s, (44, 62, 88), (x + 8, y + 14 + i * 12), (x + w - 8, y + 8 + i * 12))
        if selected:
            self._cursor_frame(x, y, w, h)

    def _cursor_frame(self, x, y, w, h):
        s = self.screen
        col = C_GOLD if (pygame.time.get_ticks() // 180) % 2 == 0 else C_WHITE
        for (cx, cy, sx, sy) in ((x - 2, y - 2, 1, 1), (x + w + 2, y - 2, -1, 1),
                                 (x - 2, y + h + 2, 1, -1), (x + w + 2, y + h + 2, -1, -1)):
            for i in range(7):
                s.fill(col, (cx + i * sx, cy, 1, 1))
                s.fill(col, (cx, cy + i * sy, 1, 1))

    # --- 单张卡 ---
    def _card(self, card, x, y, w, h, selected=False, face_up=True, dim=False,
              mode="atk", owner="p", compact=False):
        s = self.screen
        f0, f1, f2 = self.fonts
        if not face_up:
            pygame.draw.polygon(s, (58, 74, 108), _chamfer(x, y, w, h, 4))
            for i in range(0, w + h, 8):
                pygame.draw.line(s, (72, 92, 130), (x + 3, y + i), (x + 3 + i // 2, y + 3), 1)
            pygame.draw.polygon(s, C_FRAME_DARK, _chamfer(x, y, w, h, 4), 1)
            return
        if card.kind == "怪兽":
            fr, fr2 = (C_DEF_FRAME, C_SPELL_FRAME_2) if mode == "def" else (C_MON_FRAME, C_MON_FRAME_2)
        else:
            fr, fr2 = C_SPELL_FRAME, C_SPELL_FRAME_2
        pygame.draw.polygon(s, fr2, _chamfer(x, y, w, h, 4))
        inner = (x + 2, y + 2, w - 4, h - 4)
        pygame.draw.polygon(s, (22, 28, 44), _chamfer(inner[0], inner[1], inner[2], inner[3], 3))
        # 卡内一律裁剪，任何文字/立绘都不越出内框
        old_clip = s.get_clip()
        s.set_clip(pygame.Rect(inner[0], inner[1], inner[2], inner[3]))
        lh = f2.get_height()
        name_y = y + h - lh * 2 - 1
        val_y = y + h - lh - 1
        pad = 3
        art_h = max(8, name_y - (y + 4) - 1)
        if card.kind == "怪兽":
            img = _sprite_scaled(card.name, w - 10 if not compact else w - 14, art_h)
            if mode == "def":
                rot = pygame.transform.rotate(img, 90)
                ax = x + (w - rot.get_width()) // 2
                ay = y + 3 + max(0, (art_h - rot.get_height()) // 2)
                s.blit(rot, (ax, ay))
                # 防御标记：左上角双横条（GBA 像素符号）
                s.fill(C_DEF_FRAME, (x + 3, y + 4, 9, 2))
                s.fill(C_DEF_FRAME, (x + 3, y + 8, 6, 2))
            else:
                s.blit(img, (x + 5 if not compact else x + 7, y + 4))
        else:
            cx = x + w // 2
            cy = y + 4 + art_h // 2
            r = max(5, min(w - 12, art_h) // 2)
            pygame.draw.circle(s, fr, (cx, cy), r, 2)
            pygame.draw.line(s, fr, (cx - r // 2, cy), (cx + r // 2, cy), 1)
            pygame.draw.line(s, fr, (cx, cy - r // 2), (cx, cy + r // 2), 1)
        _text(s, f2, card.name, x + pad, name_y, C_WHITE, max_w=w - pad * 2)
        if card.kind == "怪兽":
            if mode == "def":
                _text(s, f2, "防%d" % card.df, x + pad, val_y, C_GREEN, max_w=w - pad * 2)
            else:
                _text(s, f2, "攻%d" % card.atk, x + pad, val_y,
                      C_RED if owner == "r" else C_GOLD, max_w=w - pad * 2)
        else:
            _text(s, f2, card.effect_text(), x + pad, val_y, C_GREEN, max_w=w - pad * 2)
        s.set_clip(old_clip)
        pygame.draw.polygon(s, fr, _chamfer(x, y, w, h, 4), 2)
        if getattr(card, "attacked", False):
            veil = pygame.Surface((w, h), pygame.SRCALPHA)
            veil.fill((10, 12, 20, 120))
            s.blit(veil, (x, y))
            _text(s, f2, "已攻", x + w - 21, y + 3, C_WHITE, max_w=18)
        if dim:
            veil = pygame.Surface((w, h), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 90))
            s.blit(veil, (x, y))
        if selected:
            self._cursor_frame(x, y, w, h)
    # --- 场地 ---
    def _field(self):
        s = self.screen
        f0, f1, f2 = self.fonts
        _text(s, f2, "对手场地 %d/%d" % (len(self.rival.field), MAX_FIELD),
              SLOT_X0, RIVAL_INFO_Y, C_GREY, max_w=110)
        _text(s, f2, "墓地 %d" % len(self.rival.grave), SLOT_X0 + 116, RIVAL_INFO_Y, C_GREY, max_w=80)
        for i in range(MAX_FIELD):
            x = SLOT_X0 + i * (CARD_W + SLOT_GAP)
            sel = self.hl_side == "rival" and self.hl_index == i
            if i < len(self.rival.field):
                self._card(self.rival.field[i], x, RIVAL_MON_Y, CARD_W, CARD_H,
                           selected=sel, owner="r",
                           face_up=not getattr(self.rival.field[i], "face_down", False),
                           mode=getattr(self.rival.field[i], "mode", "atk"))
            else:
                self._slot(x, RIVAL_MON_Y, CARD_W, CARD_H, selected=sel, owner="r")
        # 中央消息区
        pygame.draw.polygon(s, C_PANEL, _chamfer(MSG_X, MID_Y, MSG_W, MID_H, 5))
        pygame.draw.polygon(s, C_FRAME_DARK, _chamfer(MSG_X, MID_Y, MSG_W, MID_H, 5), 1)
        lines = self.msg_log[-3:]
        yy = MID_Y + 6
        for ln in lines:
            _text(s, f2, ln, MSG_X + 7, yy, C_WHITE, max_w=MSG_W - 14)
            yy += f2.get_height() + 3
        if not lines:
            _text(s, f2, "……", MSG_X + 7, MID_Y + 6, C_GREY)
        for i in range(MAX_FIELD):
            x = SLOT_X0 + i * (CARD_W + SLOT_GAP)
            sel = self.hl_side == "player" and self.hl_index == i
            if i < len(self.player.field):
                self._card(self.player.field[i], x, PLR_MON_Y, CARD_W, CARD_H,
                           selected=sel, owner="p",
                           face_up=not getattr(self.player.field[i], "face_down", False),
                           mode=getattr(self.player.field[i], "mode", "atk"))
            else:
                self._slot(x, PLR_MON_Y, CARD_W, CARD_H, selected=sel, owner="p")
        _text(s, f2, "你的场地 %d/%d" % (len(self.player.field), MAX_FIELD),
              SLOT_X0, PLR_INFO_Y, C_GREY, max_w=110)
        _text(s, f2, "墓地 %d" % len(self.player.grave), SLOT_X0 + 116, PLR_INFO_Y, C_GREY, max_w=80)
    # --- 菜单 ---
    def _menu(self):
        s = self.screen
        f0, f1, f2 = self.fonts
        pygame.draw.polygon(s, C_PANEL, _chamfer(MENU_X, MID_Y, MENU_W, MID_H, 5))
        pygame.draw.polygon(s, C_FRAME_DARK, _chamfer(MENU_X, MID_Y, MENU_W, MID_H, 5), 1)
        if not self.items:
            _text(s, f2, PHASE_NAME.get(self.phase, self.phase), MENU_X + 8, MID_Y + 8,
                  C_GOLD, max_w=MENU_W - 16)
            return
        y = MID_Y + 4
        lh = f2.get_height()
        row_h = lh + 2
        for i, (label, ok, reason) in enumerate(self.items):
            on = (i == self.cursor)
            if on:
                s.fill((44, 66, 104), (MENU_X + 6, y, MENU_W - 12, row_h))
                s.fill(C_GOLD, (MENU_X + 6, y, MENU_W - 12, row_h), 1)
            col = C_WHITE if ok else (108, 116, 132)
            if on and ok:
                col = C_GOLD
            _text(s, f2, "%d.%s" % (i + 1, label), MENU_X + 11, y + 1, col, max_w=74)
            if not ok and reason:
                _text(s, f2, reason, MENU_X + MENU_W - 69, y + 1, (124, 124, 136), max_w=58)
            y += row_h
    # --- 玩家 LP / 手牌 ---
    def _hud(self):
        s = self.screen
        f0, f1, f2 = self.fonts
        # LP 条
        s.fill(C_PANEL_2, (6, HP_Y, LOGIC_W - 12, 14))
        s.fill(C_FRAME_DARK, (6, HP_Y, LOGIC_W - 12, 14), 1)
        ratio = max(0.0, min(1.0, self.player.lp / float(LP_MAX)))
        bar_w = int((LOGIC_W - 24) * ratio)
        col = C_GREEN if ratio > 0.5 else (C_GOLD if ratio > 0.2 else C_RED)
        if bar_w > 0:
            s.fill(col, (12, HP_Y + 4, bar_w, 6))
            s.fill((min(255, col[0] + 30), min(255, col[1] + 30), min(255, col[2] + 30)),
                   (12, HP_Y + 4, bar_w, 2))
        _text(s, f2, "你 %s" % self.player.name, 12, HP_Y - 1, C_WHITE, max_w=146)
        _text(s, f2, "LP %d" % self.player.lp, 164, HP_Y - 1, C_GOLD, max_w=64)
        _text(s, f2, "卡组 %d 手牌 %d" % (len(self.player.deck), len(self.player.hand)),
              LOGIC_W - 120, HP_Y - 1, C_GREY, max_w=110)
        # 手牌
        n = len(self.player.hand)
        show = min(n, 8)
        total = show * (HAND_CARD_W + 4) - 4
        x0 = (LOGIC_W - total) // 2
        for i in range(show):
            c = self.player.hand[i]
            x = x0 + i * (HAND_CARD_W + 4)
            y = HAND_Y - (3 if i == self.hand_cursor else 0)
            self._card(c, x, y, HAND_CARD_W, HAND_CARD_H,
                       selected=(i == self.hand_cursor), owner="p", mode="atk", compact=True)
        if n > show:
            _text(s, f2, "+%d" % (n - show), min(LOGIC_W - 26, x0 + total + 6), HAND_Y + 16, C_GOLD)
    def draw(self):
        self._bg()
        self._top()
        self._field()
        self._menu()
        self._hud()
        if self.detail is not None:
            self._draw_detail(self.detail)

    # --- 卡详情（MD 式大卡）---
    def _draw_detail(self, card):
        s = self.screen
        f0, f1, f2 = self.fonts
        veil = pygame.Surface((LOGIC_W, LOGIC_H), pygame.SRCALPHA)
        veil.fill((4, 6, 14, 200))
        s.blit(veil, (0, 0))
        w, h = 250, 268
        x, y = (LOGIC_W - w) // 2, (LOGIC_H - h) // 2
        fr = C_MON_FRAME if card.kind == "怪兽" else C_SPELL_FRAME
        pygame.draw.polygon(s, (16, 22, 38), _chamfer(x, y, w, h, 8))
        pygame.draw.polygon(s, fr, _chamfer(x, y, w, h, 8), 2)
        img = _sprite_scaled(card.name, 96, 96) if card.kind == "怪兽" else None
        if img is not None:
            s.blit(img, (x + (w - 96) // 2, y + 8))
            pygame.draw.rect(s, fr, (x + (w - 96) // 2, y + 8, 96, 96), 1)
        else:
            pygame.draw.rect(s, fr, (x + (w - 96) // 2, y + 8, 96, 96), 1)
            cx, cy = x + w // 2, y + 56
            pygame.draw.circle(s, fr, (cx, cy), 26, 2)
            pygame.draw.line(s, fr, (cx - 14, cy), (cx + 14, cy), 2)
            pygame.draw.line(s, fr, (cx, cy - 14), (cx, cy + 14), 2)
        _text(s, f1, card.name, x + 10, y + 110, C_GOLD)
        if card.kind == "怪兽":
            _text(s, f2, "★%d  %s" % (card.star, "攻击表示" if card.mode == "atk" else "防御表示"),
                  x + 10, y + 130, C_GREY)
            _text(s, f1, "ATK %d" % card.atk, x + 10, y + 148, C_RED)
            _text(s, f1, "DEF %d" % card.df, x + 130, y + 148, C_GREEN)
        else:
            _text(s, f2, "[魔法] %s" % card.effect_text(), x + 10, y + 130, C_GREEN)
        pygame.draw.line(s, C_FRAME_DARK, (x + 10, y + 172), (x + w - 10, y + 172), 1)
        yy = y + 180
        for ln in _wrap(card.desc, f2, w - 22)[:5]:
            _text(s, f2, ln, x + 10, yy, C_WHITE)
            yy += 14
        _text(s, f2, "空格/回车 关闭", x + 10, y + h - 16, C_GREY)


# ---------- 动画 ----------
def _float_text(view, txt, x, y, color=C_RED, frames=24, shake=(0, 0)):
    f0 = view.fonts[0]
    for i in range(frames):
        view.draw()
        img = f0.render(txt, True, color)
        sh = f0.render(txt, True, (0, 0, 0))
        px = x - img.get_width() // 2
        py = y - i
        view.screen.blit(sh, (px + 1, py + 1))
        view.screen.blit(img, (px, py))
        _present(view.screen, shake)
        if _wait(20):
            break


def _particles(view, cx, cy, color, n=14, frames=12, spread=26):
    s = view.screen
    ps = []
    for _ in range(n):
        a = random.uniform(0, 6.283)
        sp = random.uniform(0.4, 1.0) * spread / frames
        ps.append([cx, cy, sp * __import__("math").cos(a), sp * __import__("math").sin(a)])
    for _ in range(frames):
        view.draw()
        for p in ps:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.15
            s.fill(color, (int(p[0]), int(p[1]), 2, 2))
        _present(s)
        if _wait(22):
            break


def _turn_banner(view, text, color=C_GOLD):
    f0 = view.fonts[0]
    for f in range(9):
        view.draw()
        w = f0.size(text)[0]
        x = LOGIC_W // 2 - w // 2
        y = 120 - 6 * f if f < 5 else 96 + 6 * (f - 5)
        pygame.draw.rect(view.screen, (8, 12, 24), (x - 20, y - 4, w + 40, 26))
        pygame.draw.rect(view.screen, color, (x - 20, y - 4, w + 40, 26), 2)
        _text(view.screen, f0, text, x, y, color)
        _present(view.screen)
        if _wait(18):
            break
    _wait(240)


def _anim_summon(view, monster, is_player, slot):
    """召唤：卡片从手牌区飞入卡槽 + 光柱 + 像素环"""
    s = view.screen
    base_y = PLR_MON_Y if is_player else RIVAL_MON_Y
    tx = SLOT_X0 + slot * (CARD_W + SLOT_GAP)
    sx, sy = LOGIC_W // 2 - CARD_W // 2, HAND_Y + 6
    if not is_player:
        sx, sy = LOGIC_W // 2 - CARD_W // 2, -CARD_H
    frames = 12
    for f in range(frames):
        view.draw()
        t = (f + 1) / float(frames)
        cx = int(sx + (tx - sx) * t)
        cy = int(sy + (base_y - sy) * (t * t))
        glow = 4 + (f % 3) * 3
        pygame.draw.rect(s, (250, 244, 190), (tx - glow, base_y - glow, CARD_W + glow * 2, CARD_H + glow * 2), 1)
        view._card(monster, cx, cy, CARD_W, CARD_H, owner="p" if is_player else "r",
                   mode=getattr(monster, "mode", "atk"))
        _present(s)
        if _wait(22):
            break
    for i in range(4):
        view.draw()
        pygame.draw.rect(s, (255, 255, 224), (tx - 6 + i * 3, base_y - 8 + i * 2, CARD_W + 12 - i * 6, CARD_H + 16 - i * 4), 1)
        _present(s)
        if _wait(26):
            break
    _particles(view, tx + CARD_W // 2, base_y + CARD_H // 2, (250, 240, 170), n=12, frames=8)


def _anim_attack(view, atk_card, is_player, slot, tgt_slot, direct):
    s = view.screen
    src_y = PLR_MON_Y if is_player else RIVAL_MON_Y
    sx = SLOT_X0 + slot * (CARD_W + SLOT_GAP)
    tgt_y = RIVAL_MON_Y if is_player else PLR_MON_Y
    tx = SLOT_X0 + (tgt_slot if tgt_slot is not None else 1) * (CARD_W + SLOT_GAP)
    step = 26 if is_player else -26
    for f in range(9):
        view.draw()
        off = int(step * (f / 8.0))
        view._card(atk_card, sx, src_y + off, CARD_W, CARD_H, owner="p" if is_player else "r",
                   mode="atk")
        if f > 3:
            for k in range(3):
                pygame.draw.line(s, C_GOLD,
                                 (sx + CARD_W // 2, src_y + off),
                                 (sx + CARD_W // 2 + random.randint(-24, 24), src_y + off + step * 2), 1)
        _present(s)
        if _wait(18):
            break
    # 命中
    hit_x = tx + CARD_W // 2 if tgt_slot is not None else LOGIC_W // 2
    hit_y = tgt_y + CARD_H // 2 if tgt_slot is not None else (RIVAL_MON_Y if is_player else PLR_MON_Y) + 20
    _particles(view, hit_x, hit_y, (255, 226, 120), n=18, frames=10, spread=34)
    # 回位
    for f in range(6):
        view.draw()
        off = int(step * (1 - f / 5.0))
        view._card(atk_card, sx, src_y + off, CARD_W, CARD_H, owner="p" if is_player else "r",
                   mode="atk")
        _present(s)
        if _wait(18):
            break


def _anim_spell(view, effect, amount, is_player):
    s = view.screen
    color = {"heal": C_GREEN, "damage": C_RED, "draw": C_BLUE}.get(effect, C_GOLD)
    cy = (RIVAL_MON_Y if is_player else PLR_MON_Y) + CARD_H // 2
    for f in range(12):
        view.draw()
        r = 10 + f * 9
        if effect == "heal":
            pygame.draw.circle(s, color, (LOGIC_W // 2, HP_Y + 7), r, 2)
            pygame.draw.rect(s, color, (LOGIC_W // 2 - 2, HP_Y - 8, 4, 20))
            pygame.draw.rect(s, color, (LOGIC_W // 2 - 10, HP_Y, 20, 4))
        elif effect == "damage":
            pygame.draw.circle(s, color, (LOGIC_W // 2, cy), r, 2)
            for _ in range(6):
                px, py = LOGIC_W // 2 + random.randint(-r, r), cy + random.randint(-r, r)
                s.fill(color, (px, py, 3, 3))
        else:
            for i in range(6):
                bx = LOGIC_W // 2 - 40 + i * 14
                pygame.draw.rect(s, color, (bx, HAND_Y - f * 3, 6, 14))
        _present(s)
        if _wait(24):
            break
    if effect == "damage":
        _shake_flash(view, is_player)
    _particles(view, LOGIC_W // 2, cy, color, n=16, frames=10)


def _shake_flash(view, is_player):
    s = view.screen
    for f in range(6):
        view.draw()
        if f % 2 == 0:
            s.fill((180, 60, 60), (0, RIVAL_MON_Y if is_player else PLR_MON_Y, LOGIC_W, CARD_H),
                   special_flags=pygame.BLEND_RGB_ADD)
        _present(s, shake=(3 - f // 2, 0))
        if _wait(30):
            break


# ---------- 交互 ----------
def _read_key_blocking(view, allow_space=False):
    """阻塞取一个键；方向键与确认/取消由调用方解释。返回 (key, card_detail_request)"""
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                raise _QuitGame()
            if ev.type != pygame.KEYDOWN:
                continue
            if ev.key == pygame.K_SPACE and allow_space:
                return "detail"
            return ev.key
        pygame.time.wait(12)


def _menu(view, items, phase, hand_cursor=-1, hl_side=None):
    """
    菜单交互：返回动作序号(0-based)；None 表示取消/无动作；"detail" 表示查看手牌卡详情
    """
    view.items = items
    view.phase = phase
    view.cursor = 0
    view.hand_cursor = hand_cursor
    view.hl_side = hl_side
    while True:
        view.draw()
        _present(view.screen)
        key = _read_key_blocking(view, allow_space=hand_cursor >= 0)
        if key == "detail":
            if 0 <= hand_cursor < len(view.player.hand):
                _show_detail(view, view.player.hand[hand_cursor])
            continue
        if key in (pygame.K_UP, pygame.K_w):
            view.cursor = (view.cursor - 1) % len(items) if items else 0
        elif key in (pygame.K_DOWN, pygame.K_s):
            view.cursor = (view.cursor + 1) % len(items) if items else 0
        elif key in (pygame.K_LEFT, pygame.K_a):
            if hand_cursor >= 0 and view.player.hand:
                hand_cursor = (hand_cursor - 1) % len(view.player.hand)
                view.hand_cursor = hand_cursor
        elif key in (pygame.K_RIGHT, pygame.K_d):
            if hand_cursor >= 0 and view.player.hand:
                hand_cursor = (hand_cursor + 1) % len(view.player.hand)
                view.hand_cursor = hand_cursor
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not items:
                return None
            if not items[view.cursor][1]:
                view.msg_log.append("不能：%s" % (items[view.cursor][2] or "条件不足"))
                continue
            return view.cursor
        elif key in (pygame.K_0, pygame.K_ESCAPE):
            return None
        elif pygame.K_1 <= key <= pygame.K_9:
            n = key - pygame.K_0 - 1
            if 0 <= n < len(items) and items[n][1]:
                return n
            if 0 <= n < len(items) and not items[n][1]:
                view.msg_log.append("不能：%s" % (items[n][2] or "条件不足"))


def _show_detail(view, card):
    view.detail = card
    view.draw()
    _present(view.screen)
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                raise _QuitGame()
            if ev.type == pygame.KEYDOWN:
                view.detail = None
                return


def _pick_hand(view, kind, title):
    """选一张手牌：左右移动、回车确认、0 取消、空格看详情。返回 (idx, card) 或 None"""
    view.msg_log.append(title)
    idxs = [i for i, c in enumerate(view.player.hand) if c.kind == kind]
    if not idxs:
        return None
    cur = 0
    while True:
        view.hand_cursor = idxs[cur]
        view.items = []
        view.draw()
        _present(view.screen)
        key = _read_key_blocking(view, allow_space=True)
        if key == "detail":
            _show_detail(view, view.player.hand[idxs[cur]])
            continue
        if key in (pygame.K_LEFT, pygame.K_a):
            cur = (cur - 1) % len(idxs)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            cur = (cur + 1) % len(idxs)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            i = idxs[cur]
            view.hand_cursor = -1
            return i, view.player.hand[i]
        elif key in (pygame.K_0, pygame.K_ESCAPE):
            view.hand_cursor = -1
            return None


def _pick_field(view, title, monsters):
    """选场上怪兽：左右移动、回车确认、0 取消"""
    if not monsters:
        return None
    cur = 0
    while True:
        view.hl_side = "player"
        view.hl_index = view.player.field.index(monsters[cur])
        view.items = []
        view.msg_log.append(title)
        view.draw()
        _present(view.screen)
        key = _read_key_blocking(view)
        if key in (pygame.K_LEFT, pygame.K_a):
            cur = (cur - 1) % len(monsters)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            cur = (cur + 1) % len(monsters)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            view.hl_side = None
            return monsters[cur]
        elif key in (pygame.K_0, pygame.K_ESCAPE):
            view.hl_side = None
            return None


def _pick_target(view, atk):
    """选攻击目标。返回 ("direct"=直接攻击) / (对手怪兽) / None=取消"""
    view.msg_log.append("选择攻击目标")
    labels = [("直接攻击", len(view.rival.field) == 0)]
    for m in view.rival.field:
        labels.append((m.name, True))
    cur = 0
    while True:
        if cur == 0:
            view.hl_side = None
            view.hl_index = -1
        else:
            view.hl_side = "rival"
            view.hl_index = cur - 1
        view.items = [(t[0], t[1], "" if t[1] else "需对手空场") for t in labels]
        view.cursor = cur
        view.msg_log = view.msg_log[-3:]
        view.draw()
        _present(view.screen)
        key = _read_key_blocking(view)
        if key in (pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
            cur = (cur - 1) % len(labels)
        elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
            cur = (cur + 1) % len(labels)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if cur == 0:
                if view.rival.field:
                    view.msg_log.append("对手场上有怪兽，不能直接攻击")
                    continue
                view.hl_side = None
                return "direct"
            view.hl_side = None
            return view.rival.field[cur - 1]
        elif key in (pygame.K_0, pygame.K_ESCAPE):
            view.hl_side = None
            return None


def _tribute_need(card):
    """MD 式上级召唤：星 5-6 需 1 只祭品，星 7 以上需 2 只"""
    st = getattr(card, "star", 0)
    if st >= 7:
        return 2
    if st >= 5:
        return 1
    return 0


def _can_summon(player, card):
    return _tribute_need(card) <= len(player.field)


def _pick_tribute(view, need):
    """连续选择祭品；取消返回 None"""
    chosen = []
    for k in range(need):
        pool = [m for m in view.player.field if m not in chosen]
        if not pool:
            return None
        m = _pick_field(view, "解放：选择祭品 %d/%d" % (k + 1, need), pool)
        if m is None:
            return None
        chosen.append(m)
    return chosen


def _choose_mode(view, monster):
    """出场方式：攻击表示 / 防御表示 / 里侧盖放（MD 的 Normal Summon 与 Set）"""
    view.msg_log.append("%s 的出场方式？" % monster.name)
    view.items = [("攻击表示 攻%d" % monster.atk, True, ""),
                  ("防御表示 防%d" % monster.df, True, ""),
                  ("盖放（里侧）", True, "")]
    view.hand_cursor = -1
    r = _menu(view, view.items, view.phase)
    if r is None:
        return None
    return ("atk", "def", "set")[r]


def _do_change_mode(view):
    """主阶段表示形式变更（每回合一次，MD 的 Change Position）"""
    player = view.player
    if not player.field:
        view.msg_log.append("场上没有怪兽")
        return
    m = _pick_field(view, "变更表示：选择怪兽", list(player.field))
    if m is None:
        return
    if getattr(m, "face_down", False):
        m.face_down = False
        m.mode = "def"
        view.msg_log.append("%s 翻开（守备表示）" % m.name)
    else:
        m.mode = "def" if m.mode == "atk" else "atk"
        view.msg_log.append("%s 转为%s表示" % (m.name, "攻击" if m.mode == "atk" else "防御"))
    player.mode_changed = True
    _draw(view)
    _wait(160)


def _resolve_attack(view, atk, tgt):
    """攻守结算：攻击表示对比 ATK；防御表示对比 DEF。"""
    player, rival = view.player, view.rival
    if tgt is None:
        dmg = atk.atk
        rival.lp -= dmg
        view.msg_log.append("%s 直接攻击！对手 LP -%d" % (atk.name, dmg))
        _float_text(view, "-%d" % dmg, LOGIC_W // 2, RIVAL_MON_Y + 10, C_RED)
        _shake_flash(view, True)
        return
    if getattr(tgt, "face_down", False):
        tgt.face_down = False
        view.msg_log.append("%s 被翻开！" % tgt.name)
    tgt_mode = getattr(tgt, "mode", "atk")
    if tgt_mode == "atk":
        diff = atk.atk - tgt.atk
        if diff > 0:
            rival.field.remove(tgt)
            rival.grave.append(tgt)
            rival.lp -= diff
            view.msg_log.append("%s 击破 %s，对手 LP -%d" % (atk.name, tgt.name, diff))
            _float_text(view, "-%d" % diff, LOGIC_W // 2, RIVAL_MON_Y + 10, C_RED)
        elif diff < 0:
            player.field.remove(atk)
            player.grave.append(atk)
            player.lp -= -diff
            view.msg_log.append("%s 被 %s 击破，你 LP -%d" % (atk.name, tgt.name, -diff))
            _float_text(view, "-%d" % (-diff), LOGIC_W // 2, PLR_MON_Y + 10, C_RED)
            _shake_flash(view, False)
        else:
            rival.field.remove(tgt)
            rival.grave.append(tgt)
            player.field.remove(atk)
            player.grave.append(atk)
            view.msg_log.append("%s 与 %s 同归于尽" % (atk.name, tgt.name))
    else:
        # 目标防御表示
        if atk.atk > tgt.df:
            rival.field.remove(tgt)
            rival.grave.append(tgt)
            dmg = atk.atk - tgt.df
            rival.lp -= dmg
            view.msg_log.append("%s 贯穿防御 %s，对手 LP -%d" % (atk.name, tgt.name, dmg))
            _float_text(view, "-%d" % dmg, LOGIC_W // 2, RIVAL_MON_Y + 10, C_RED)
        elif atk.atk < tgt.df:
            dmg = tgt.df - atk.atk
            player.lp -= dmg
            view.msg_log.append("%s 未突破 %s 防御，你 LP -%d" % (atk.name, tgt.name, dmg))
            _float_text(view, "-%d" % dmg, LOGIC_W // 2, PLR_MON_Y + 10, C_RED)
            _shake_flash(view, False)
        else:
            view.msg_log.append("%s 与 %s 对峙，未分胜负" % (atk.name, tgt.name))


# ---------- 玩家动作 ----------
def _do_summon(view):
    """通常召唤 / 上级召唤 / 盖放"""
    player = view.player
    got = _pick_hand(view, "怪兽", "召唤：选择怪兽")
    if got is None:
        return
    idx, card = got
    need = _tribute_need(card)
    tributes = []
    if need:
        if len(player.field) < need:
            view.msg_log.append("需要 %d 只祭品，场上不足" % need)
            return
        tributes = _pick_tribute(view, need)
        if tributes is None:
            return
    mode = _choose_mode(view, card)
    if mode is None:
        return
    for t in tributes:
        if t in player.field:
            player.field.remove(t)
            player.grave.append(t)
    player.hand.pop(idx)
    card.mode = "atk" if mode == "atk" else "def"
    card.face_down = (mode == "set")
    card.attacked = False
    player.field.append(card)
    player.summoned = True
    if tributes:
        view.msg_log.append("解放 %s" % "、".join(t.name for t in tributes))
    if card.face_down:
        view.msg_log.append("盖放怪兽（里侧守备）")
        view.items = []
        _draw(view)
        _wait(200)
    else:
        view.msg_log.append("召唤 %s（%s）" % (card.name, "攻击" if card.mode == "atk" else "防御"))
        _anim_summon(view, card, True, len(player.field) - 1)


def _do_spell(view, card, idx):
    player, rival = view.player, view.rival
    player.hand.pop(idx)
    player.grave.append(card)
    view.msg_log.append("发动魔法 %s" % card.name)
    _anim_spell(view, card.effect, card.amount, True)
    if card.effect == "heal":
        player.lp = min(LP_MAX, player.lp + card.amount)
        view.msg_log.append("你 LP +%d" % card.amount)
        _float_text(view, "+%d" % card.amount, LOGIC_W // 2, HP_Y - 12, C_GREEN)
    elif card.effect == "damage":
        rival.lp -= card.amount
        view.msg_log.append("对手 LP -%d" % card.amount)
        _float_text(view, "-%d" % card.amount, LOGIC_W // 2, RIVAL_MON_Y, C_RED)
    elif card.effect == "draw":
        got = player.draw(card.amount)
        view.msg_log.append("抽了 %d 张卡" % len(got))


def _do_attack(view):
    player = view.player
    if not player.field:
        view.msg_log.append("场上没有怪兽")
        return
    atk = _pick_field(view, "攻击：选择攻击怪兽", [m for m in player.field if m.mode == "atk"])
    if atk is None:
        return
    tgt_slot = None
    tgt = _pick_target(view, atk)
    if tgt is None:
        return
    direct = (tgt == "direct")
    if direct:
        tgt = None
    atk.attacked = True
    slot = player.field.index(atk)
    if tgt is not None:
        tgt_slot = view.rival.field.index(tgt)
    _anim_attack(view, atk, True, slot, tgt_slot, direct)
    _resolve_attack(view, atk, tgt)


# ---------- AI ----------
def _ai_turn(view):
    rival, player = view.rival, view.player
    # 主阶段：通召 / 上级召唤
    if not rival.summoned and len(rival.field) < MAX_FIELD:
        mons = [c for c in rival.hand if c.kind == "怪兽"]
        if mons:
            top = max([m.atk for m in player.field], default=0)
            best = max(mons, key=lambda c: c.atk)
            pick, tribs = None, []
            need = _tribute_need(best)
            if need and len(rival.field) >= need:
                cand = sorted(rival.field, key=lambda m: m.atk)[:need]
                gain = best.atk - sum(m.atk for m in cand)
                if gain > 0 and best.atk >= top:
                    pick, tribs = best, cand
            if pick is None:
                free = [c for c in mons if _tribute_need(c) == 0]
                pick = max(free, key=lambda c: c.atk) if free else None
                tribs = []
            if pick is not None:
                for t in tribs:
                    if t in rival.field:
                        rival.field.remove(t)
                        rival.grave.append(t)
                if tribs:
                    view.msg_log.append("对手解放 %s" % "、".join(t.name for t in tribs))
                rival.hand.remove(pick)
                pick.mode = "atk" if pick.atk >= top else "def"
                pick.face_down = False
                pick.attacked = False
                rival.field.append(pick)
                rival.summoned = True
                view.msg_log.append("对手召唤 %s（%s）" % (pick.name, "攻击" if pick.mode == "atk" else "防御"))
                _anim_summon(view, pick, False, len(rival.field) - 1)
                _wait(120)
    # 魔法
    for spell in [c for c in list(rival.hand) if c.kind == "魔法"]:
        if spell.effect == "heal" and rival.lp > 5000:
            continue
        rival.hand.remove(spell)
        rival.grave.append(spell)
        view.msg_log.append("对手发动 %s" % spell.name)
        _anim_spell(view, spell.effect, spell.amount, False)
        if spell.effect == "heal":
            rival.lp = min(LP_MAX, rival.lp + spell.amount)
        elif spell.effect == "damage":
            player.lp -= spell.amount
            _float_text(view, "-%d" % spell.amount, LOGIC_W // 2, PLR_MON_Y, C_RED)
        else:
            rival.draw(spell.amount)
        _wait(80)
        break
    # 战斗阶段
    if view.turn_no > 1:
        for m in [x for x in list(rival.field) if x.mode == "atk" and not x.attacked]:
            if not m in rival.field:
                continue
            m.attacked = True
            if player.field:
                # 优先打能赢的
                tgt = None
                for t in player.field:
                    if m.atk > (t.atk if t.mode == "atk" else t.df):
                        tgt = t
                        break
                if tgt is None:
                    tgt = max(player.field, key=lambda t: 0 if t.mode == "def" else t.atk)
                slot = rival.field.index(m)
                _anim_attack(view, m, False, slot, player.field.index(tgt), False)
                if getattr(tgt, "face_down", False):
                    tgt.face_down = False
                    view.msg_log.append("%s 被翻开" % tgt.name)
                dmg = 0
                if tgt.mode == "atk":
                    diff = m.atk - tgt.atk
                    if diff > 0:
                        player.field.remove(tgt)
                        player.grave.append(tgt)
                        dmg = diff
                    elif diff < 0:
                        rival.field.remove(m)
                        rival.grave.append(m)
                        dmg = -diff
                        m = None
                    else:
                        player.field.remove(tgt)
                        player.grave.append(tgt)
                        rival.field.remove(m)
                        rival.grave.append(m)
                        m = None
                else:
                    if m.atk > tgt.df:
                        player.field.remove(tgt)
                        player.grave.append(tgt)
                        dmg = m.atk - tgt.df
                    elif m.atk < tgt.df:
                        dmg = tgt.df - m.atk
                        if m in rival.field:
                            rival.field.remove(m)
                            rival.grave.append(m)
                        m = None
                if dmg:
                    view.player.lp -= dmg
                    view.msg_log.append("你 LP -%d" % dmg)
                    _float_text(view, "-%d" % dmg, LOGIC_W // 2, PLR_MON_Y, C_RED)
                if player.lose_reason():
                    return
                if m is None:
                    continue
            else:
                slot = rival.field.index(m)
                _anim_attack(view, m, False, slot, None, True)
                view.player.lp -= m.atk
                view.msg_log.append("%s 直接攻击！你 LP -%d" % (m.name, m.atk))
                _float_text(view, "-%d" % m.atk, LOGIC_W // 2, PLR_MON_Y, C_RED)
                _shake_flash(view, False)
                if player.lose_reason():
                    return
            _wait(100)


# ---------- 主流程 ----------
def run_duel(screen, fonts, player_deck, rival_name, rival_deck):
    """返回 True=胜利 / False=失败 / None=退出游戏"""
    view = DuelView(screen, fonts, Duelist("你", player_deck), Duelist(rival_name, rival_deck, True))
    try:
        return _run(view)
    except _QuitGame:
        return None


def _draw(view):
    view.draw()
    _present(view.screen)


def _run(view):
    player, rival = view.player, view.rival
    player.shuffle()
    rival.shuffle()
    player.draw(5)
    rival.draw(5)
    view.msg_log = ["决斗开始！", "%s 向你发起挑战" % rival.name]
    _turn_banner(view, "DUEL START")

    turn = 1
    while True:
        view.turn_no = turn
        player.reset_turn()
        rival.reset_turn()
        # DP
        view.phase = "DP"
        got = player.draw(1)
        view.msg_log.append("抽卡：%s" % (got[0].brief() if got else "卡组已空"))
        _draw(view)
        _wait(320)
        # SP
        view.phase = "SP"
        _draw(view)
        _wait(120)
        # M1 / M2
        while True:
            view.phase = "M1"
            items = _main_items(player, turn, with_battle=True)
            r = _menu(view, items, "M1", hand_cursor=0 if player.hand else -1)
            if r is None:
                continue
            if r == 0:
                _do_summon(view)
            elif r == 1:
                got = _pick_hand(view, "魔法", "发动魔法：选择")
                if got:
                    _do_spell(view, got[1], got[0])
            elif r == 2:
                _do_change_mode(view)
            elif r == 3:
                # BP
                while True:
                    view.phase = "BP"
                    atkers = [m for m in player.field
                              if m.mode == "atk" and not getattr(m, "face_down", False) and not m.attacked]
                    bitems = [("攻击", bool(atkers), "" if atkers else "无可攻击怪兽"), ("结束战斗", True, "")]
                    br = _menu(view, bitems, "BP")
                    if br == 0:
                        _do_attack(view)
                        if rival.lose_reason():
                            return _finish(view, True, rival.lose_reason())
                    elif br == 1:
                        break
                    view.msg_log = view.msg_log[-3:]
                view.msg_log.append("进入主要阶段2")
            elif r == 4:
                break
            view.msg_log = view.msg_log[-3:]
        # EP
        view.phase = "EP"
        view.items = []
        _draw(view)
        _wait(160)
        if rival.lose_reason():
            return _finish(view, True, rival.lose_reason())
        # 对手回合
        view.phase = "DP"
        got = rival.draw(1)
        view.msg_log.append("对手抽卡 %d 张" % len(got))
        _turn_banner(view, "对手回合", C_RED)
        _ai_turn(view)
        if player.lose_reason():
            return _finish(view, False, player.lose_reason())
        if rival.lose_reason():
            return _finish(view, True, rival.lose_reason())
        turn += 1


def _main_items(player, turn, with_battle=True):
    mons = [c for c in player.hand if c.kind == "怪兽"]
    has_spl = any(c.kind == "魔法" for c in player.hand)
    if player.summoned:
        s_reason = "本回合已通召"
    elif not mons:
        s_reason = "手牌无怪兽"
    elif not any(_can_summon(player, c) for c in mons):
        s_reason = "祭品不足"
    else:
        s_reason = ""
    if not player.field:
        ch_ok, ch_reason = False, "场上无怪兽"
    elif getattr(player, "mode_changed", False):
        ch_ok, ch_reason = False, "本回合已变更"
    else:
        ch_ok, ch_reason = True, ""
    if turn == 1:
        b_ok, b_reason = False, "先攻不能战斗"
    elif not [m for m in player.field if m.mode == "atk" and not getattr(m, "face_down", False)]:
        b_ok, b_reason = False, "无攻击表示"
    else:
        b_ok, b_reason = True, ""
    items = [("召唤/盖放", not s_reason, s_reason),
             ("发动魔法", has_spl, "" if has_spl else "手牌无魔法"),
             ("变更表示", ch_ok, ch_reason)]
    if with_battle:
        items.append(("战斗阶段", b_ok, b_reason))
    items.append(("结束回合", True, ""))
    return items


def _finish(view, win, reason):
    txt = "决斗胜利！" if win else "决斗失败…"
    view.items = []
    view.detail = None
    view.hl_side = None
    view.msg_log.append("%s（%s）" % (txt, reason))
    _turn_banner(view, txt, C_GOLD if win else C_RED)
    view.draw()
    _present(view.screen)
    _wait(600)
    return win

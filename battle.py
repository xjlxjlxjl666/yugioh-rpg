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
  逃跑 自己回合指令菜单最后一条，二次确认后退出决斗（不算胜也不算负，不动存档）
"""
import os
import random
import pygame

import cards as cd
import sprites

LOGIC_W, LOGIC_H = 480, 320
SCALE = 2
WIN_W, WIN_H = LOGIC_W * SCALE, LOGIC_H * SCALE
MAX_FIELD = 5
MAX_TRAP_SET = 3                 # 盖放（陷阱）区上限
LP_MAX = 8000
ESCAPE = "escape"                # run_duel 返回值：玩家主动逃跑（既非胜利也非失败）
ESCAPE_LABEL = "逃跑"            # 指令菜单最后一条
DRAW = "draw"                    # run_duel 返回值：双方同时归零，判为平局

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
C_TRAP_FRAME = (208, 96, 150)      # 陷阱：洋红系卡框
C_TRAP_FRAME_2 = (126, 44, 90)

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
SLOT_X0 = (LOGIC_W - (CARD_W * MAX_FIELD + SLOT_GAP * (MAX_FIELD - 1))) // 2
MID_Y = 106
MID_H = 80
MSG_X, MSG_W = 6, 294
MENU_X, MENU_W = 304, 170
PLR_MON_Y = 188
PLR_INFO_Y = 249
HP_Y = 264
HAND_Y = 279
HAND_CARD_W, HAND_CARD_H = 42, 40

# 盖放（陷阱）区：贴在双方信息行右侧，红色系卡背与怪兽/魔法卡框区分开
TRAP_X = 306
TRAP_W, TRAP_H = 13, 16
RIVAL_TRAP_Y = 23
PLR_TRAP_Y = 246


class _QuitGame(Exception):
    pass


class _DuelOver(Exception):
    """结算过程中出现胜负条件时抛出，用于立刻终止整场决斗。

    win 取 True / False / DRAW，reason 是给玩家看的判定原因。
    由 run_duel 统一接住并走 _finish 收尾，因此无论伤害来自魔法、陷阱反弹、
    贯穿还是直接攻击，只要 LP 归零就会当场结束，不会出现负数 LP 继续打。
    """

    def __init__(self, win, reason):
        Exception.__init__(self, "%s:%s" % (win, reason))
        self.win = win
        self.reason = reason


def judge_duel(view):
    """统一胜负判定：任何 LP / 卡组变化结算完成后都必须调用一次。

    顺序：先看双方是否同时达成必败条件（按规则记为平局，不会既算赢又算输），
    再依次判定玩家失败、对手失败。命中条件时抛 _DuelOver 立即结束决斗。
    """
    p_why = view.player.lose_reason()
    r_why = view.rival.lose_reason()
    if p_why and r_why:
        raise _DuelOver(DRAW, "双方同时倒下（你：%s／对手：%s）" % (p_why, r_why))
    if p_why:
        raise _DuelOver(False, p_why)
    if r_why:
        raise _DuelOver(True, r_why)


_judge = judge_duel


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
    """等比缩放：卡图是 3:4 的竖图，拉伸会压扁，这里按短边适配。"""
    key = (name, w, h)
    img = _SPR_CACHE.get(key)
    if img is None:
        src = sprites.monster_sprite_big(name)
        sw, sh = src.get_size()
        k = min(w / float(sw), h / float(sh))
        nw, nh = max(1, int(sw * k)), max(1, int(sh * k))
        img = pygame.transform.smoothscale(src, (nw, nh))
        _SPR_CACHE[key] = img
    return img


_COVER = {}


def _blit_cover(dest, src, rect, key=None):
    """把 src 按「覆盖裁切」画进 rect：填满不留白，超出部分居中裁掉。
    卡图是 3:4 竖图，等比适配会缩成小图，这里保证卡面铺满卡框。"""
    x, y, w, h = rect
    if src is None or w <= 0 or h <= 0:
        return False
    ck = (key if key is not None else id(src), w, h)
    ent = _COVER.get(ck)
    if ent is None or ent[0] is not src:
        try:
            sw, sh = src.get_size()
        except Exception:
            return False
        if sw <= 0 or sh <= 0:
            return False
        k = max(w / float(sw), h / float(sh))
        nw, nh = max(w, int(sw * k + 0.5)), max(h, int(sh * k + 0.5))
        scaled = pygame.transform.smoothscale(src, (nw, nh))
        img = scaled.subsurface(pygame.Rect((nw - w) // 2, (nh - h) // 2, w, h)).copy()
        ent = (src, img)
        _COVER[ck] = ent
    dest.blit(ent[1], (x, y))
    return True


def _card_art_surface(card):
    """卡面素材：怪兽/魔法/陷阱都优先官方卡图（同一套 cache/cardimg 机制，
    未命中时由 cardart 后台按需下载），实在取不到才回退各自的程序化像素图。"""
    try:
        if card.kind == "怪兽":
            return sprites.monster_sprite_big(card.name)
        cid = int(getattr(card, "cid", 0) or 0)
        if getattr(sprites, "CARD_ART", True) and cid:
            surf = sprites.art_by_id(cid)
            if surf is not None:
                return surf
        if card.kind == "陷阱":
            return sprites.trap_sprite_big(getattr(card, "effect", None) or "draw")
        return sprites.spell_sprite_big(getattr(card, "effect", None) or "draw")
    except Exception:
        return None


def _card_img(card, w, h):
    """卡面素材等比缩放到 w×h 内（官方卡图 210×280 能在详情页原尺寸铺满）"""
    src = _card_art_surface(card)
    if src is None:
        return None
    try:
        sw, sh = src.get_size()
    except Exception:
        return None
    if sw <= 0 or sh <= 0:
        return None
    k = min(w / float(sw), h / float(sh))
    return pygame.transform.smoothscale(src, (max(1, int(sw * k)), max(1, int(sh * k))))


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
def _float_text(view, txt, x, y, color=C_RED):
    """伤害/回复数字飘字：直接叠加在战斗画面上，居中显示。"""
    try:
        f0 = view.fonts[0]
    except Exception:
        return
    img = f0.render(txt, True, color)
    sh = f0.render(txt, True, (0, 0, 0))
    px = int(x) - img.get_width() // 2
    py = int(y)
    view.screen.blit(sh, (px + 1, py + 1))
    view.screen.blit(img, (px, py))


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
        self.traps = []          # 场上盖放的陷阱（面朝下）
        self.shield_turn = -1    # 和睦的使者：该回合自己怪兽不被战破、战斗伤害 0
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
        self.turn_seq = 0        # 半回合序号：陷阱「盖放当回合不能发动」判断用
        self.my_turn = False     # 是否处于玩家自己回合的指令阶段（逃跑可用性判据）
        self.busy = False        # 结算/动画中：逃跑一律不响应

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
        elif card.kind == "陷阱":
            fr, fr2 = C_TRAP_FRAME, C_TRAP_FRAME_2
        else:
            fr, fr2 = C_SPELL_FRAME, C_SPELL_FRAME_2
        pygame.draw.polygon(s, fr2, _chamfer(x, y, w, h, 4))
        inner = (x + 2, y + 2, w - 4, h - 4)
        pygame.draw.polygon(s, (22, 28, 44), _chamfer(inner[0], inner[1], inner[2], inner[3], 3))
        # 卡内一律裁剪，任何文字/立绘都不越出内框
        old_clip = s.get_clip()
        s.set_clip(pygame.Rect(inner[0], inner[1], inner[2], inner[3]))
        lh = f2.get_height()
        rows = 1 if compact else 2      # 手牌小卡只留一行文字，把空间让给卡图
        name_y = y + h - lh * rows - 1
        val_y = y + h - lh - 1
        pad = 3
        # 卡面：铺满整个内框（官方卡图按覆盖裁切），不再缩成一个小方块
        art_rect = (x + 2, y + 2, w - 4, h - 4)
        src = _card_art_surface(card)
        if src is not None and card.kind == "怪兽" and mode == "def":
            try:
                src = pygame.transform.rotate(src, 90)
            except Exception:
                pass
        drawn = _blit_cover(s, src, art_rect,
                            key=("card", card.kind, card.name, mode == "def"))
        if not drawn:
            # 无任何图像资源时的兜底卡面：抖动底色 + 首字提示
            _dither_band(s, art_rect[0], art_rect[1], art_rect[2], art_rect[3],
                         (30, 40, 62), (46, 60, 88), 4)
            _text(s, f1, card.name[:1], x + w // 2 - 7, y + 5, fr)
        # 底部文字压条：半透明深底，保证卡名 / 数值压在卡图上依然清晰
        bar_h = min(h - 4, lh * rows + 3)
        bar = pygame.Surface((w - 4, bar_h), pygame.SRCALPHA)
        bar.fill((8, 12, 24, 214))
        s.blit(bar, (x + 2, y + h - 2 - bar_h))
        s.fill((0, 0, 0), (x + 2, y + h - 2 - bar_h, w - 4, 1))
        if card.kind == "怪兽" and mode == "def":
            # 防御标记：左上角双横条（GBA 像素符号）
            s.fill(C_DEF_FRAME, (x + 3, y + 4, 9, 2))
            s.fill(C_DEF_FRAME, (x + 3, y + 8, 6, 2))
        if compact:
            # 手牌：卡名占底部一行，攻/防做成左上角小标签，卡面留足可见面积
            _text(s, f2, card.name, x + pad, name_y, C_WHITE, max_w=w - pad * 2)
            if card.kind == "怪兽":
                if mode == "def":
                    vtxt, vcol = "防%d" % card.df, C_GREEN
                else:
                    vtxt = "%d" % card.atk
                    vcol = C_RED if owner == "r" else C_GOLD
                tw = f2.size(vtxt)[0]
                tag = pygame.Surface((min(w - 4, tw + 4), lh), pygame.SRCALPHA)
                tag.fill((8, 12, 24, 205))
                s.blit(tag, (x + 2, y + 2))
                _text(s, f2, vtxt, x + 4, y + 1, vcol)
            else:
                s.fill((8, 12, 24), (x + 2, y + 2, 11, lh - 2))
                if card.kind == "陷阱":
                    _text(s, f2, "陷", x + 4, y + 1, (246, 156, 196))
                else:
                    _text(s, f2, "魔", x + 4, y + 1, C_GREEN)
        else:
            _text(s, f2, card.name, x + pad, name_y, C_WHITE, max_w=w - pad * 2)
            if card.kind == "怪兽":
                if mode == "def":
                    _text(s, f2, "防%d" % card.df, x + pad, val_y, C_GREEN, max_w=w - pad * 2)
                else:
                    _text(s, f2, "攻%d" % card.atk, x + pad, val_y,
                          C_RED if owner == "r" else C_GOLD, max_w=w - pad * 2)
            else:
                _text(s, f2, card.effect_text(), x + pad, val_y,
                      (246, 156, 196) if card.kind == "陷阱" else C_GREEN, max_w=w - pad * 2)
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
        self._trap_row(self.rival, RIVAL_TRAP_Y)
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
        self._trap_row(self.player, PLR_TRAP_Y)
    # --- 盖放（陷阱）区 ---
    def _trap_row(self, side, y):
        """盖放的陷阱卡背：洋红卡框 + 斜纹，3 格位，一眼看出是陷阱不是怪兽"""
        s = self.screen
        f2 = self.fonts[2]
        _text(s, f2, "陷", TRAP_X - 12, y + 1, (214, 130, 172))
        x = TRAP_X
        traps = getattr(side, "traps", [])
        for i in range(MAX_TRAP_SET):
            rect = (x, y, TRAP_W, TRAP_H)
            if i < len(traps):
                t = traps[i]
                pygame.draw.rect(s, C_TRAP_FRAME_2, rect)
                for k in range(2, TRAP_H, 4):
                    pygame.draw.line(s, C_TRAP_FRAME, (x + 1, y + k), (x + TRAP_W - 2, y + k + 2), 1)
                pygame.draw.rect(s, (246, 176, 208), rect, 1)
                if getattr(t, "set_seq", 0) >= self.turn_seq:
                    # 刚落下的卡：右上角暗点表示「本回合还不能发动」
                    s.fill((24, 8, 18), (x + TRAP_W - 4, y + 1, 3, 3))
            else:
                pygame.draw.rect(s, (26, 36, 56), rect)
                pygame.draw.rect(s, (66, 88, 118), rect, 1)
            x += TRAP_W + 3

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
        y = MID_Y + 2
        lh = f2.get_height()
        n = max(1, len(self.items))
        # 行高按条数自适应：5 条指令 + 逃跑共 6 条也必须完整落在菜单面板内，
        # 菜单底边不能越出面板下沿，更不能压到玩家怪兽区（PLR_MON_Y）。
        row_h = max(11, min(lh + 2, (MID_H - 4) // n))
        for i, (label, ok, reason) in enumerate(self.items):
            on = (i == self.cursor)
            if on:
                s.fill((44, 66, 104), (MENU_X + 6, y, MENU_W - 12, row_h))
                s.fill(C_GOLD, (MENU_X + 6, y, MENU_W - 12, row_h), 1)
            col = C_WHITE if ok else (108, 116, 132)
            if on and ok:
                col = C_GOLD
            elif label == ESCAPE_LABEL:
                col = C_BLUE          # 逃跑用蓝色系单列，一眼就能看到
            _text(s, f2, "%d.%s" % (i + 1, label), MENU_X + 11, y, col, max_w=74)
            if not ok and reason:
                _text(s, f2, reason, MENU_X + MENU_W - 69, y, (124, 124, 136), max_w=58)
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
        """全屏卡详情：左侧官方卡图原尺寸展开，右侧数值与描述"""
        s = self.screen
        f0, f1, f2 = self.fonts
        veil = pygame.Surface((LOGIC_W, LOGIC_H), pygame.SRCALPHA)
        veil.fill((4, 6, 14, 228))
        s.blit(veil, (0, 0))
        fr = (C_MON_FRAME if card.kind == "怪兽"
              else (C_TRAP_FRAME if card.kind == "陷阱" else C_SPELL_FRAME))
        # 外框
        pygame.draw.polygon(s, (16, 22, 38), _chamfer(6, 6, LOGIC_W - 12, LOGIC_H - 12, 8))
        pygame.draw.polygon(s, fr, _chamfer(6, 6, LOGIC_W - 12, LOGIC_H - 12, 8), 2)

        # 左侧大卡图（3:4 原尺寸）
        AW, AH = 210, 280
        ax, ay = 16, 20
        img = _card_img(card, AW, AH)
        if img is not None:
            aw, ah = img.get_size()
            ax = 16 + (AW - aw) // 2
            ay = 20 + (AH - ah) // 2
            pygame.draw.rect(s, (0, 0, 0), (ax - 2, ay - 2, aw + 4, ah + 4))
            s.blit(img, (ax, ay))
            pygame.draw.rect(s, fr, (ax - 2, ay - 2, aw + 4, ah + 4), 1)
        else:
            # 魔法卡（无官方卡图）：用效果图标铺满卡位，不再只有一个十字占位
            pygame.draw.rect(s, (18, 24, 40), (16, 20, AW, AH))
            src = _card_art_surface(card)
            if not _blit_cover(s, src, (16, 20, AW, AH),
                               key=("detail", getattr(card, "effect", ""), card.kind)):
                cx, cy = 16 + AW // 2, 20 + AH // 2
                pygame.draw.circle(s, fr, (cx, cy), 56, 3)
                pygame.draw.line(s, fr, (cx - 30, cy), (cx + 30, cy), 3)
                pygame.draw.line(s, fr, (cx, cy - 30), (cx, cy + 30), 3)
            pygame.draw.rect(s, fr, (16, 20, AW, AH), 1)

        # 右侧信息
        tx = 240
        tw = LOGIC_W - tx - 18
        _text(s, f1, card.name, tx, 20, C_GOLD, max_w=tw)
        if card.kind == "怪兽":
            _text(s, f2, "★%d  %s" % (card.star, "攻击表示" if card.mode == "atk" else "防御表示"),
                  tx, 42, C_GREY)
            _text(s, f2, "%s / %s" % (card.race or "-", card.attr or "-"), tx, 58, C_GREY)
            _text(s, f1, "ATK %d" % card.atk, tx, 80, C_RED)
            _text(s, f1, "DEF %d" % card.df, tx, 98, C_GREEN)
            _text(s, f2, "通常怪兽" if card.normal else "效果怪兽", tx, 122, C_GREY)
        else:
            _text(s, f2, "[%s] %s" % (card.kind, card.effect_text()), tx, 48,
                  (246, 156, 196) if card.kind == "陷阱" else C_GREEN)
        pygame.draw.line(s, C_FRAME_DARK, (tx, 144), (tx + tw, 144), 1)
        yy = 152
        for ln in _wrap(card.desc, f2, tw)[:9]:
            _text(s, f2, ln, tx, yy, C_WHITE)
            yy += 15
        _text(s, f2, "空格/回车 关闭", tx, LOGIC_H - 28, C_GOLD)

# ---------- 交互 / 演出 ----------
def _read_key_blocking(view, allow_space=False):
    """阻塞读一个按键；allow_space 时空格返回 "detail"（看详情）。QUIT 抛 _QuitGame。"""
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                raise _QuitGame()
            if ev.type == pygame.KEYDOWN:
                if allow_space and ev.key == pygame.K_SPACE:
                    return "detail"
                return ev.key
        pygame.time.wait(10)


def _show_detail(view, card):
    """整屏展示卡详情，任一键关闭。打开期间标记 busy：任何键（含数字键）只用来关闭面板，
    不会顺带触发菜单指令，逃跑当然也不会被误触发。"""
    view.busy = True
    try:
        view._draw_detail(card)
        _present(view.screen)
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    raise _QuitGame()
                if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    return
            pygame.time.wait(12)
    finally:
        view.busy = False


def _slot_center(is_player, index):
    x = SLOT_X0 + index * (CARD_W + SLOT_GAP)
    y = PLR_MON_Y if is_player else RIVAL_MON_Y
    return x + CARD_W // 2, y + CARD_H // 2


def _shake_flash(view, on_player=True):
    """受击反馈：红闪 + 画面抖动。"""
    s = view.screen
    ov = pygame.Surface((LOGIC_W, LOGIC_H))
    ov.fill(C_RED)
    ov.set_alpha(60)
    s.blit(ov, (0, 0))
    for i in range(5):
        dx = 2 if i % 2 == 0 else -2
        _present(s, (dx, 0))
        pygame.time.wait(26)
        if _pump():
            break
    _present(s)


def _anim_summon(view, card, is_player, slot):
    """召唤演出：目标卡槽金色扩散环。"""
    try:
        cx, cy = _slot_center(is_player, max(0, slot))
    except Exception:
        cx, cy = LOGIC_W // 2, PLR_MON_Y
    for i in range(4):
        view.draw()
        pygame.draw.circle(view.screen, C_GOLD, (cx, cy), 8 + i * 9, 1)
        _present(view.screen)
        pygame.time.wait(38)
    view.draw()
    _present(view.screen)


def _anim_spell(view, effect, amount, is_player):
    """魔法演出：全屏色调闪烁（回复绿 / 伤害红 / 抽卡蓝）。"""
    color = C_GREEN if effect == "heal" else (C_RED if effect == "damage" else C_BLUE)
    for i in range(3):
        view.draw()
        ov = pygame.Surface((LOGIC_W, LOGIC_H))
        ov.fill(color)
        ov.set_alpha(40 + i * 20)
        view.screen.blit(ov, (0, 0))
        _present(view.screen)
        pygame.time.wait(42)
    view.draw()
    _present(view.screen)


def _anim_trap(view):
    """陷阱发动演出：洋红全屏闪烁（与魔法的蓝/绿/红区分）"""
    for i in range(3):
        view.draw()
        ov = pygame.Surface((LOGIC_W, LOGIC_H))
        ov.fill(C_TRAP_FRAME)
        ov.set_alpha(46 + i * 24)
        view.screen.blit(ov, (0, 0))
        _present(view.screen)
        pygame.time.wait(40)
    view.draw()
    _present(view.screen)


def _anim_attack(view, card, is_player, slot, tgt_slot, direct):
    """攻击演出：卡图朝目标滑动再回落。"""
    x0 = SLOT_X0 + max(0, slot) * (CARD_W + SLOT_GAP)
    y0 = PLR_MON_Y if is_player else RIVAL_MON_Y
    if direct or tgt_slot is None:
        tx, ty = LOGIC_W // 2, MID_Y + MID_H // 2 - CARD_H // 2
    else:
        tx = SLOT_X0 + tgt_slot * (CARD_W + SLOT_GAP)
        ty = RIVAL_MON_Y if is_player else PLR_MON_Y
    face_up = not getattr(card, "face_down", False)
    for i in range(1, 5):
        k = i / 4.0
        view.draw()
        view._card(card, int(x0 + (tx - x0) * k), int(y0 + (ty - y0) * k),
                   CARD_W, CARD_H, selected=True, face_up=face_up)
        _present(view.screen)
        pygame.time.wait(32)
    view.draw()
    _present(view.screen)


def _turn_banner(view, text, color=C_GOLD):
    """回合 / 胜负横幅。"""
    for _ in range(2):
        view.draw()
        s = view.screen
        f0 = view.fonts[0]
        img = f0.render(text, True, color)
        bw = min(LOGIC_W - 40, img.get_width() + 36)
        bx = (LOGIC_W - bw) // 2
        by = MID_Y + 18
        band = pygame.Surface((bw, 44))
        band.fill((10, 16, 30))
        band.set_alpha(215)
        s.blit(band, (bx, by))
        pygame.draw.rect(s, color, (bx, by, bw, 44), 1)
        s.blit(img, ((LOGIC_W - img.get_width()) // 2, by + 22 - img.get_height() // 2))
        _present(s)
        pygame.time.wait(280)
        _pump()


def _next_enabled(items, cur, step):
    """沿 step 方向找下一个可用项（含环绕）。全不可用时返回原位置。
    旧实现是「落到禁用项就跳回第一条可用项」，导致上下键在前后项之间来回弹、
    永远选不到排在最后的「结束回合」；这里必须按方向推进。"""
    n = len(items)
    if n == 0:
        return cur
    for k in range(1, n + 1):
        i = (cur + step * k) % n
        if items[i][1]:
            return i
    return cur


def _menu(view, items, phase, hand_cursor=-1):
    """指令菜单：上下/数字选择、回车确认、空格看详情、0/ESC 取消。返回索引或 None。"""
    view.items = list(items)
    view.phase = phase
    view.hand_cursor = hand_cursor
    n = len(view.items)
    if n == 0:
        return None
    cur = 0
    for i in range(n):
        if view.items[i][1]:
            cur = i
            break
    while True:
        view.cursor = cur
        view.draw()
        _present(view.screen)
        key = _read_key_blocking(view, allow_space=True)
        if key == "detail":
            card = None
            if 0 <= view.hand_cursor < len(view.player.hand):
                card = view.player.hand[view.hand_cursor]
            elif view.hl_side == "player" and 0 <= view.hl_index < len(view.player.field):
                card = view.player.field[view.hl_index]
            elif view.hl_side == "rival" and 0 <= view.hl_index < len(view.rival.field):
                card = view.rival.field[view.hl_index]
            if card is not None:
                _show_detail(view, card)
            continue
        if key in (pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
            cur = _next_enabled(view.items, cur, -1)
        elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
            cur = _next_enabled(view.items, cur, 1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if view.items[cur][1]:
                view.cursor = -1
                view.hand_cursor = -1
                return cur
            view.msg_log.append(view.items[cur][2] or "现在不能选择")
            view.msg_log = view.msg_log[-3:]
        elif key in (pygame.K_0, pygame.K_ESCAPE):
            view.cursor = -1
            view.hand_cursor = -1
            return None
        elif pygame.K_1 <= key <= pygame.K_9:
            i = key - pygame.K_1
            if 0 <= i < n:
                cur = i
                if view.items[i][1]:
                    view.cursor = -1
                    view.hand_cursor = -1
                    return i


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
    # 和睦的使者：本回合对手怪兽不被战斗破坏、战斗伤害为 0
    if getattr(rival, "shield_turn", -1) == view.turn_no:
        if tgt is not None and getattr(tgt, "face_down", False):
            tgt.face_down = False
            view.msg_log.append("%s 被翻开！" % tgt.name)
        view.msg_log.append("和睦的使者：对手怪兽不被战斗破坏，战斗伤害为 0")
        return
    if tgt is None:
        dmg = atk.atk
        rival.lp -= dmg
        view.msg_log.append("%s 直接攻击！对手 LP -%d" % (atk.name, dmg))
        _float_text(view, "-%d" % dmg, LOGIC_W // 2, RIVAL_MON_Y + 10, C_RED)
        _shake_flash(view, True)
        _judge(view)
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
            _judge(view)
        elif diff < 0:
            player.field.remove(atk)
            player.grave.append(atk)
            player.lp -= -diff
            view.msg_log.append("%s 被 %s 击破，你 LP -%d" % (atk.name, tgt.name, -diff))
            _float_text(view, "-%d" % (-diff), LOGIC_W // 2, PLR_MON_Y + 10, C_RED)
            _shake_flash(view, False)
            _judge(view)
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
            _judge(view)
        elif atk.atk < tgt.df:
            dmg = tgt.df - atk.atk
            player.lp -= dmg
            view.msg_log.append("%s 未突破 %s 防御，你 LP -%d" % (atk.name, tgt.name, dmg))
            _float_text(view, "-%d" % dmg, LOGIC_W // 2, PLR_MON_Y + 10, C_RED)
            _shake_flash(view, False)
            _judge(view)
        else:
            view.msg_log.append("%s 与 %s 对峙，未分胜负" % (atk.name, tgt.name))


# ---------- 陷阱（盖放 / 时点触发 / 结算） ----------
def _trap_usable(trap, view):
    """盖放的陷阱当回合不能发动，之后每个时点都可以选择发动。"""
    return getattr(trap, "set_seq", 0) < getattr(view, "turn_seq", 0)


def _traps_ready(side, view, timing):
    """该方在场且可发动、时点匹配的陷阱列表"""
    out = []
    for t in getattr(side, "traps", []):
        if _trap_usable(t, view) and cd.TRAP_TIMING.get(t.effect) == timing:
            out.append(t)
    return out


def _to_grave(side, card):
    """把场上的卡（怪兽区/盖放区）送去墓地"""
    if card in side.field:
        side.field.remove(card)
    if card in getattr(side, "traps", []):
        side.traps.remove(card)
    side.grave.append(card)


def _trap_settle_tick(view):
    _draw(view)
    _wait(120)


def _activate_trap(view, owner, trap, attacker=None):
    """发动并结算一张陷阱（一次性、无连锁、无歧义）。返回 negate/destroyed/shield/done。"""
    if trap in getattr(owner, "traps", []):
        owner.traps.remove(trap)
    owner.grave.append(trap)
    other = view.rival if owner is view.player else view.player
    view.msg_log.append("发动陷阱 %s" % trap.name)
    _anim_trap(view)
    eff = trap.effect
    if eff == "negate_attack":
        if attacker is not None:
            attacker.attacked = True
            view.msg_log.append("%s 的攻击被无效，本回合不能再攻击" % attacker.name)
        _trap_settle_tick(view)
        return "negate"
    if eff == "reflect_damage":
        if attacker is not None:
            attacker.attacked = True
            other.lp -= attacker.atk
            view.msg_log.append("攻击无效，反弹 %d 伤害给对手" % attacker.atk)
            _float_text(view, "-%d" % attacker.atk, LOGIC_W // 2,
                        RIVAL_MON_Y if owner is view.player else PLR_MON_Y, C_RED)
            _shake_flash(view, owner is view.player)
            _judge(view)
        _trap_settle_tick(view)
        return "negate"
    if eff == "destroy_attacker":
        if attacker is not None:
            _to_grave(other, attacker)
            view.msg_log.append("%s 破坏了攻击的 %s" % (trap.name, attacker.name))
            _shake_flash(view, owner is view.player)
        _trap_settle_tick(view)
        return "destroyed"
    if eff == "destroy_all_atk":
        n = 0
        for m in list(other.field):
            if getattr(m, "mode", "atk") == "atk":
                _to_grave(other, m)
                n += 1
        view.msg_log.append("%s 破坏了对手 %d 只攻击表示怪兽" % (trap.name, n))
        _shake_flash(view, owner is view.player)
        _trap_settle_tick(view)
        return "negate" if n else "done"
    if eff == "no_battle_damage":
        owner.shield_turn = view.turn_no
        view.msg_log.append("%s：本回合自己怪兽不会被战斗破坏，战斗伤害为 0" % trap.name)
        _trap_settle_tick(view)
        return "shield"
    if eff == "destroy_summon":
        if attacker is not None:
            _to_grave(other, attacker)
            view.msg_log.append("%s 破坏了刚召唤的 %s" % (trap.name, attacker.name))
            _shake_flash(view, owner is view.player)
        _trap_settle_tick(view)
        return "destroyed"
    if eff == "draw":
        got = owner.draw(int(trap.amount or 1))
        view.msg_log.append("%s：抽了 %d 张卡" % (trap.name, len(got)))
        _trap_settle_tick(view)
        _judge(view)
        return "done"
    return "done"


def _ai_pick_trap(view, side, timing):
    """AI 选该时点最划算的一张陷阱；效果不划算就不发动"""
    cands = _traps_ready(side, view, timing)
    if not cands:
        return None
    other = view.rival if side is view.player else view.player
    atk_pos = [m for m in other.field if getattr(m, "mode", "atk") == "atk"]
    if timing == "summon":
        order = ["destroy_summon"]
    else:
        order = ["destroy_all_atk", "destroy_attacker", "reflect_damage",
                 "negate_attack", "no_battle_damage"]
    for eff in order:
        for t in cands:
            if t.effect != eff:
                continue
            if eff == "destroy_all_atk" and len(atk_pos) < 2:
                continue
            if eff == "no_battle_damage" and not side.field:
                continue
            return t
    return None


def _trap_response(view, side, timing, attacker=None, ai=True):
    """时点询问：AI 自动决定，玩家弹菜单选择。返回结算结果或 None（不发动）。"""
    cands = _traps_ready(side, view, timing)
    if timing == "summon":
        cands = [t for t in cands
                 if attacker is not None and attacker.atk >= int(t.amount or 0)]
    if not cands:
        return None
    if ai:
        trap = _ai_pick_trap(view, side, timing)
    else:
        labels = [("%s %s" % (t.name[:5], t.effect_text()), True, "") for t in cands]
        labels.append(("不发动", True, ""))
        view.msg_log.append("时点：对手%s，是否发动陷阱？"
                            % ("召唤怪兽" if timing == "summon" else "攻击宣言"))
        view.msg_log = view.msg_log[-3:]
        r = _menu(view, labels, view.phase)
        if r is None or r >= len(cands):
            return None
        trap = cands[r]
    if trap is None:
        return None
    return _activate_trap(view, side, trap, attacker=attacker)


def _do_set_trap(view):
    """盖放陷阱：进场上盖放区，当回合不能发动"""
    player = view.player
    if len(getattr(player, "traps", [])) >= MAX_TRAP_SET:
        view.msg_log.append("盖放区已满（%d 张）" % MAX_TRAP_SET)
        return
    got = _pick_hand(view, "陷阱", "盖放陷阱：选择")
    if got is None:
        return
    idx, card = got
    player.hand.pop(idx)
    card.face_down = True
    card.set_seq = view.turn_seq
    player.traps.append(card)
    view.msg_log.append("盖放陷阱 %s（本回合不能发动）" % card.name)
    view.items = []
    _draw(view)
    _wait(200)


# ---------- 玩家动作 ----------
def _do_summon(view):
    """通常召唤 / 上级召唤 / 里侧盖放 / 盖放陷阱（同一个入口，保持 5 条主指令）"""
    player = view.player
    traps = [c for c in player.hand if c.kind == "陷阱"]
    if traps and len(getattr(player, "traps", [])) < MAX_TRAP_SET:
        r = _menu(view, [("召唤怪兽", True, ""), ("盖放陷阱", True, ""), ("取消", True, "")],
                  view.phase)
        if r is None or r == 2:
            return
        if r == 1:
            _do_set_trap(view)
            return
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
    # 陷阱时点：对手的「落穴」类可以在召唤成功时破坏该怪兽
    if card.atk >= 1000:
        _trap_response(view, view.rival, "summon", card, ai=True)
        if card not in player.field:
            view.items = []
            _draw(view)
            _wait(160)
            return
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
        _judge(view)
    elif card.effect == "draw":
        got = player.draw(card.amount)
        view.msg_log.append("抽了 %d 张卡" % len(got))
        _judge(view)
    elif card.effect == "destroy_all":
        n = len(player.field) + len(rival.field)
        for side in (player, rival):
            for m in list(side.field):
                side.field.remove(m)
                side.grave.append(m)
        view.msg_log.append("黑洞吞没全场，双方 %d 只怪兽被破坏" % n)
        _shake_flash(view, False)
        _draw(view)
        _wait(160)
    elif card.effect == "destroy_opp":
        n = len(rival.field)
        for m in list(rival.field):
            rival.field.remove(m)
            rival.grave.append(m)
        view.msg_log.append("雷击落下，对手 %d 只怪兽被破坏" % n)
        _shake_flash(view, True)
        _draw(view)
        _wait(160)
    elif card.effect == "buff_atk":
        mons = [m for m in player.field if m.mode == "atk"]
        if not mons:
            view.msg_log.append("没有攻击表示的怪兽，强化未生效")
        else:
            tgt = max(mons, key=lambda m: m.atk)
            tgt.atk += card.amount
            view.msg_log.append("%s 攻击力 +%d（现 %d）" % (tgt.name, card.amount, tgt.atk))
            _float_text(view, "+%d" % card.amount, LOGIC_W // 2, PLR_MON_Y + 10, C_GREEN)
            _draw(view)
            _wait(160)


def _do_attack(view):
    player = view.player
    if not player.field:
        view.msg_log.append("场上没有怪兽")
        return
    # 规则：一只怪兽一回合只能攻击一次。已攻击（attacked=True）的怪兽不再进入选择列表，
    # 避免「打完对手怪兽后同一只怪兽还能再打决斗者」的重复攻击。
    pool = [m for m in player.field
            if m.mode == "atk" and not getattr(m, "attacked", False)]
    if not pool:
        view.msg_log.append("本回合已无可攻击怪兽（每只怪兽每回合只能攻击1次）")
        _draw(view)
        _wait(200)
        return
    atk = _pick_field(view, "攻击：选择攻击怪兽", pool)
    if atk is None:
        return
    if getattr(atk, "attacked", False):
        view.msg_log.append("%s 本回合已经攻击过" % atk.name)
        return

    tgt_slot = None
    tgt = _pick_target(view, atk)
    if tgt is None:
        return
    direct = (tgt == "direct")
    if direct:
        tgt = None
    # 陷阱时点：对手在攻击宣言时发动陷阱（AI 自动决定）
    res = _trap_response(view, view.rival, "attack", atk, ai=True)
    if res in ("negate", "destroyed"):
        atk.attacked = True
        if atk in player.field:
            view.msg_log.append("%s 的攻击没有成立" % atk.name)
        view.items = []
        _draw(view)
        _wait(160)
        return
    atk.attacked = True
    slot = player.field.index(atk)
    if tgt is not None:
        tgt_slot = view.rival.field.index(tgt)
    _anim_attack(view, atk, True, slot, tgt_slot, direct)
    _resolve_attack(view, atk, tgt)


# ---------- AI ----------
def _ai_turn(view):
    rival, player = view.rival, view.player
    # 主阶段：先盖放陷阱、发动可自主发动的盖卡（MD 式顺序）
    for t in [c for c in list(rival.hand) if c.kind == "陷阱"]:
        if len(rival.traps) >= MAX_TRAP_SET:
            break
        rival.hand.remove(t)
        t.face_down = True
        t.set_seq = view.turn_seq
        rival.traps.append(t)
        view.msg_log.append("对手盖放了一张卡")
        view.msg_log = view.msg_log[-3:]
        _draw(view)
        _wait(140)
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
                # 陷阱时点：玩家可在对手召唤成功时发动「落穴」类
                if pick.atk >= 1000:
                    _trap_response(view, player, "summon", pick, ai=False)
                if pick in rival.field:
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
            _judge(view)
        elif spell.effect == "destroy_opp":
            for m in list(player.field):
                player.field.remove(m)
                player.grave.append(m)
            view.msg_log.append("对手的雷击破坏了你的怪兽")
            _shake_flash(view, False)
        elif spell.effect == "destroy_all":
            for side in (player, rival):
                for m in list(side.field):
                    side.field.remove(m)
                    side.grave.append(m)
            view.msg_log.append("对手的黑洞破坏了全场怪兽")
            _shake_flash(view, False)
        elif spell.effect == "buff_atk":
            mons = [m for m in rival.field if m.mode == "atk"]
            if mons:
                tgt = max(mons, key=lambda m: m.atk)
                tgt.atk += spell.amount
                view.msg_log.append("%s 攻击力 +%d" % (tgt.name, spell.amount))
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
                # 陷阱时点：玩家在对手攻击宣言时可以发动陷阱
                res = _trap_response(view, player, "attack", m, ai=False)
                if res in ("negate", "destroyed"):
                    if m in rival.field:
                        _anim_attack(view, m, False, slot, player.field.index(tgt), False)
                        view.msg_log.append("%s 的攻击被陷阱阻止" % m.name)
                    _draw(view)
                    _wait(120)
                    continue
                _anim_attack(view, m, False, slot, player.field.index(tgt), False)
                if getattr(tgt, "face_down", False):
                    tgt.face_down = False
                    view.msg_log.append("%s 被翻开" % tgt.name)
                if getattr(player, "shield_turn", -1) == view.turn_no:
                    view.msg_log.append("和睦的使者：%s 未能破坏你的怪兽，也无战斗伤害" % m.name)
                    _draw(view)
                    _wait(120)
                    continue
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
                    _judge(view)
                if player.lose_reason():
                    return
                if m is None:
                    continue
            else:
                slot = rival.field.index(m)
                res = _trap_response(view, player, "attack", m, ai=False)
                _anim_attack(view, m, False, slot, None, True)
                if res in ("negate", "destroyed"):
                    view.msg_log.append("%s 的直接攻击被陷阱阻止" % m.name)
                    _draw(view)
                    _wait(120)
                    continue
                if getattr(player, "shield_turn", -1) == view.turn_no:
                    view.msg_log.append("和睦的使者：战斗伤害为 0")
                    _draw(view)
                    _wait(120)
                    continue
                view.player.lp -= m.atk
                view.msg_log.append("%s 直接攻击！你 LP -%d" % (m.name, m.atk))
                _float_text(view, "-%d" % m.atk, LOGIC_W // 2, PLR_MON_Y, C_RED)
                _shake_flash(view, False)
                _judge(view)
                if player.lose_reason():
                    return
            _wait(100)


# ---------- 主流程 ----------
def run_duel(screen, fonts, player_deck, rival_name, rival_deck):
    """返回 True=胜利 / False=失败 / DRAW=平局 / ESCAPE=玩家逃跑 / None=退出游戏"""
    view = DuelView(screen, fonts, Duelist("你", player_deck), Duelist(rival_name, rival_deck, True))
    try:
        return _run(view)
    except _DuelOver as over:
        # 任何结算点判定出的胜负都在这里统一收尾，保证 LP≤0 立刻结束、不留残局
        return _finish(view, over.win, over.reason)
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
        view.turn_seq += 1          # 新的半回合：上次盖放的陷阱从此刻起可发动
        view.my_turn = False        # 逃跑只在玩家指令阶段可用
        player.reset_turn()
        rival.reset_turn()
        # DP
        view.phase = "DP"
        got = player.draw(1)
        view.msg_log.append("抽卡：%s" % (got[0].brief() if got else "卡组已空"))
        _draw(view)
        _wait(320)
        _judge(view)                # 抽卡后卡组耗尽且已无战力 → 立刻判定
        # 盖放的强欲之瓶：自己的抽卡阶段自动发动（效果明确、无需选择）
        for t in list(getattr(player, "traps", [])):
            if _trap_usable(t, view) and cd.TRAP_TIMING.get(t.effect) == "own_main":
                _activate_trap(view, player, t)
        # SP
        view.phase = "SP"
        _draw(view)
        _wait(120)
        # M1 / M2
        while True:
            view.phase = "M1"
            view.my_turn = True
            items = _main_items(player, turn, with_battle=True)
            r = _menu(view, items, "M1", hand_cursor=0 if player.hand else -1)
            if r is None:
                continue
            # 按指令名分发：菜单条数固定，但这样写以后加指令也不会错位
            label = items[r][0] if 0 <= r < len(items) else ""
            if label == "召唤/盖放":
                _do_summon(view)
            elif label == "发动魔法":
                got = _pick_hand(view, "魔法", "发动魔法：选择")
                if got:
                    _do_spell(view, got[1], got[0])
            elif label == "变更表示":
                _do_change_mode(view)
            elif label == "战斗阶段":
                # BP：进入战斗阶段后指令菜单不在，逃跑此刻也不可用
                view.my_turn = False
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
            elif label == "结束回合":
                break
            elif label == ESCAPE_LABEL:
                if _confirm_escape(view):
                    return _abort_duel(view)
            view.msg_log = view.msg_log[-3:]
        # EP
        view.phase = "EP"
        view.my_turn = False
        view.items = []
        _draw(view)
        _wait(160)
        if rival.lose_reason():
            return _finish(view, True, rival.lose_reason())
        # 对手回合
        view.turn_seq += 1
        view.phase = "DP"
        got = rival.draw(1)
        view.msg_log.append("对手抽卡 %d 张" % len(got))
        _judge(view)                # 对手抽卡后若无战力可战，同样立刻判定
        for t in list(getattr(rival, "traps", [])):
            if _trap_usable(t, view) and cd.TRAP_TIMING.get(t.effect) == "own_main":
                _activate_trap(view, rival, t)
        _turn_banner(view, "对手回合", C_RED)
        _ai_turn(view)
        if player.lose_reason():
            return _finish(view, False, player.lose_reason())
        if rival.lose_reason():
            return _finish(view, True, rival.lose_reason())
        turn += 1


def _main_items(player, turn, with_battle=True):
    """主指令 5 条（MD 式）+ 末尾固定「逃跑」：盖放陷阱并入「召唤/盖放」子菜单，
    避免菜单条数继续增长把面板撑出边界、压到怪兽区。"""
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
    atk_ready = [m for m in player.field
                 if m.mode == "atk" and not getattr(m, "face_down", False)
                 and not getattr(m, "attacked", False)]
    if turn == 1:
        b_ok, b_reason = False, "先攻不能战斗"
    elif not [m for m in player.field if m.mode == "atk" and not getattr(m, "face_down", False)]:
        b_ok, b_reason = False, "无攻击表示"
    elif not atk_ready:
        b_ok, b_reason = False, "本回合已攻击过"
    else:
        b_ok, b_reason = True, ""
    items = [("召唤/盖放", not s_reason, s_reason),
             ("发动魔法", has_spl, "" if has_spl else "手牌无魔法"),
             ("变更表示", ch_ok, ch_reason)]
    if with_battle:
        items.append(("战斗阶段", b_ok, b_reason))
    items.append(("结束回合", True, ""))
    items.append((ESCAPE_LABEL, True, ""))   # 逃跑：恒可选，确认后回到地图
    return items


# ---------- 逃跑 ----------
def _escape_allowed(view):
    """只有在「玩家自己回合的主要阶段指令菜单」里才能逃跑。
    对手回合、陷阱响应、结算/动画中（busy）、卡详情面板打开（detail）一律不成立。"""
    if not getattr(view, "my_turn", False):
        return False
    if view.phase != "M1":
        return False
    if view.detail is not None or getattr(view, "busy", False):
        return False
    return True


def _confirm_escape(view):
    """逃跑二次确认：光标默认停在「继续决斗」，避免手滑退出。返回 True=确认逃跑。"""
    if not _escape_allowed(view):
        view.msg_log.append("现在不能逃跑")
        view.msg_log = view.msg_log[-3:]
        return False
    view.msg_log.append("要放弃这场决斗吗？")
    view.msg_log = view.msg_log[-3:]
    dlg = [("继续决斗", True, ""), ("确认逃跑", True, "")]
    r = _menu(view, dlg, "M1")
    return r == 1


def _abort_duel(view):
    """逃跑收尾：不算胜利也不算失败，不写存档，回到进战斗前的地图场景。"""
    view.items = []
    view.detail = None
    view.hl_side = None
    view.my_turn = False
    view.busy = False
    view.msg_log = ["你逃离了决斗，返回原来的地方", "胜负与进度不受影响"]
    view.draw()
    _present(view.screen)
    _turn_banner(view, "逃跑了…", C_BLUE)
    _wait(400)
    return ESCAPE


def _finish(view, win, reason):
    if win == DRAW:
        txt, col = "决斗平局", C_BLUE
    else:
        txt, col = ("决斗胜利！" if win else "决斗失败…"), (C_GOLD if win else C_RED)
    view.items = []
    view.detail = None
    view.hl_side = None
    view.msg_log.append("%s（%s）" % (txt, reason))
    _turn_banner(view, txt, col)
    view.draw()
    _present(view.screen)
    _wait(600)
    return win

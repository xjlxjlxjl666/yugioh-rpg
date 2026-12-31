# -*- coding: utf-8 -*-
"""游戏王单机 RPG —— 主程序（GBA 绿宝石风格探索 + Master Duel 式战斗）

操作：
  方向键 / WASD  移动
  回车 / 空格    对话确认
  ESC            打开菜单（卡组 / 存读档 / 离开）
"""
import os
import sys
import json
import random

import pygame

import cards as cd
import cardart
import sprites
import battle
import world
import gfx

LOGIC_W, LOGIC_H = 480, 320
SCALE = 2
WIN_W, WIN_H = LOGIC_W * SCALE, LOGIC_H * SCALE
TILE = 32
VIEW_COLS = LOGIC_W // TILE      # 15
VIEW_ROWS = LOGIC_H // TILE      # 10

C_TEXT = (248, 250, 252)
C_GOLD = (250, 214, 92)
C_DARK = (14, 20, 38)
C_BORDER = (168, 192, 220)

MAP_W, MAP_H = world.AREA_W, world.AREA_H

SOLID = world.SOLID
ENCOUNTER_RATE = 0.09

AREA_ID = world.START_AREA
MAP_ROWS = world.rows_of(AREA_ID)
EVENTS = world.events_of(AREA_ID)
NPCS = world.npcs_of(AREA_ID)


def current_badges(data):
    """已获得的徽章 id 列表（只保留合法的 1..8）"""
    out = []
    for b in (data.get("badges") or []):
        try:
            b = int(b)
        except Exception:
            continue
        if b in world.GYM_BY_ID and b not in out:
            out.append(b)
    return sorted(out)


def set_area(data, aid, spawn=None):
    """切换当前区域：同步模块级地图镜像，并把玩家放到目标格。"""
    global AREA_ID, MAP_ROWS, EVENTS, NPCS, MAP_W, MAP_H
    if aid not in world.AREAS:
        aid = world.START_AREA
    AREA_ID = aid
    info = world.area(aid)
    MAP_ROWS = info["rows"]
    EVENTS = info["events"]
    NPCS = info["npcs"]
    MAP_H = len(MAP_ROWS)
    MAP_W = len(MAP_ROWS[0]) if MAP_ROWS else 0
    data["area"] = aid
    if spawn is not None:
        data["x"], data["y"] = int(spawn[0]), int(spawn[1])
        return aid
    x, y = int(data.get("x", 0)), int(data.get("y", 0))
    if not (0 <= y < MAP_H and 0 <= x < MAP_W) or MAP_ROWS[y][x] in SOLID:
        data["x"], data["y"] = 20, 8
    return aid


def _opponent_deck(power):
    """对手卡组按强度递增：路人 < 道馆 < 训练师 < 冠军"""
    power = int(power or 1)
    rival = cd.RIVAL_DECK()
    boss = cd.BOSS_DECK()
    if power <= 2:
        return rival
    if power <= 5:
        strong = [c for c in boss if c.kind == "怪兽" and c.atk >= 2400]
        k = min(len(strong), power)
        return strong[:k] + rival[:40 - k]
    deck = list(boss)
    if power >= 9:
        for nm in ("青眼白龙", "混沌战士", "黑魔术师", "真红眼黑龙"):
            try:
                deck.append(cd.Card(nm))
            except Exception:
                pass
    return deck


# 常驻在售基础卡（其余货架每次进店从全卡池刷新）
# 常驻在售基础卡（其余货架每次进店从全卡池刷新）
MAX_DECK = 60        # 卡组张数上限
MAX_SAME = 3         # 同名卡上限
POOL_REPAIR_V = 2    # 卡池判据修复版本（2 = 改为「官方卡图源是否存在」后，回填曾被误删的卡）

SHOP_BASE = ["强欲之壶", "治疗之神 迪安·凯特", "火球", "黑洞", "天使的施舍",
             "攻击无力化", "炸裂装甲"]


def save_path():
    base = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
    return os.path.join(base, "save.json")


def _known(name):
    return name in cd.MON_INFO or name in cd.SPELLS or name in cd.TRAPS


def _counts(names):
    out = {}
    for n in names:
        out[n] = out.get(n, 0) + 1
    return out


def _card_sort_key(name):
    """卡组/卡仓排序：星级高的在前，其次攻击力，最后按名字"""
    c = cd.Card(name)
    if c.kind == "怪兽":
        return (-c.star, -c.atk, name)
    return (-1, -1, name)


def _cap_deck(names):
    """卡组校验：只保留已知卡，同名最多 3 张，总数最多 60 张（保序）"""
    out, seen = [], {}
    for n in names:
        if not _known(n):
            continue
        if seen.get(n, 0) >= MAX_SAME:
            continue
        if len(out) >= MAX_DECK:
            break
        seen[n] = seen.get(n, 0) + 1
        out.append(n)
    return out


def _sanitize(data):
    """存档整理：补齐 deck（当前卡组）与 collection（卡仓），兼容旧档的 extra 字段"""
    extra = [n for n in (data.get("extra") or []) if _known(n)]
    deck = [n for n in (data.get("deck") or []) if _known(n)]
    col = [n for n in (data.get("collection") or []) if _known(n)]
    starter = [c.name for c in cd.STARTER_DECK()]
    if not deck:
        deck = starter + extra
    if not col:
        col = starter + extra
    # 卡仓至少包含卡组里的卡，避免出现「卡组有卡但仓库没有」的错位
    have = _counts(col)
    need = _counts(deck)
    for n, k in need.items():
        if have.get(n, 0) < k:
            col.extend([n] * (k - have.get(n, 0)))
    data["extra"] = extra
    data["deck"] = _cap_deck(deck)
    data["collection"] = col
    # 多区域世界 / 徽章：老存档缺字段时补默认值，已有徽章绝不丢
    if data.get("area") not in world.AREAS:
        data["area"] = world.START_AREA
    data["badges"] = current_badges(data)
    data.setdefault("champion_clear", False)
    return _repair_lost_cards(data)


def _repair_lost_cards(data):
    """一次性修复：上一版卡池把「本地未缓存官方卡图」的卡当成无图卡删掉了，
    玩家存档里的卡组/卡仓因此被清掉了一部分。卡池恢复后：
      · 卡仓补齐标准卡（同一张卡至少 1 张，保证这些卡重新可用）；
      · 卡组若被削到 30 张以下（明显不是玩家自己组的），补回标准卡到 40 张。
    玩家自己组的正常卡组不动。"""
    if int(data.get("pool_v") or 1) >= POOL_REPAIR_V:
        return data
    starter = [c.name for c in cd.STARTER_DECK() if _known(c.name)]
    deck = [n for n in (data.get("deck") or []) if _known(n)]
    col = [n for n in (data.get("collection") or []) if _known(n)]
    dc, cc = _counts(deck), _counts(col)
    if len(deck) < 30:
        for n in starter:
            if len(deck) >= 40:
                break
            if dc.get(n, 0) >= MAX_SAME:
                continue
            deck.append(n)
            dc[n] = dc.get(n, 0) + 1
    for n in starter:
        need = max(1, dc.get(n, 0))
        while cc.get(n, 0) < need:
            col.append(n)
            cc[n] = cc.get(n, 0) + 1
    data["deck"] = _cap_deck(deck)
    data["collection"] = col
    data["pool_v"] = POOL_REPAIR_V
    return data


def load_save():
    p = save_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            d.setdefault("x", 20)
            d.setdefault("y", 8)
            d.setdefault("wins", 0)
            d.setdefault("coins", 300)
            d.setdefault("extra", [])
            d.setdefault("area", world.START_AREA)
            d.setdefault("badges", [])
            d.setdefault("champion_clear", False)
            return _sanitize(d)
        except Exception:
            pass
    return _sanitize({"x": 20, "y": 8, "wins": 0, "coins": 300, "extra": []})


def write_save(data):
    try:
        with open(save_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return True
    except Exception:
        return False


def why_cannot_add(data, name):
    """返回不能加入卡组的原因；可以加入时返回空串"""
    deck = data.get("deck") or []
    if not _known(name):
        return "未知卡片"
    if len(deck) >= MAX_DECK:
        return "卡组已满 %d 张" % MAX_DECK
    if _counts(deck).get(name, 0) >= MAX_SAME:
        return "同名卡已达 %d 张" % MAX_SAME
    return ""


def try_add_to_deck(data, name):
    """把一张卡加入卡组（受上限与同名限制），成功返回 True"""
    if why_cannot_add(data, name):
        return False
    data.setdefault("deck", []).append(name)
    return True


def try_remove_from_deck(data, name):
    """从卡组移除一张同名卡，成功返回 True"""
    deck = data.setdefault("deck", [])
    if name in deck:
        deck.remove(name)
        return True
    return False


def build_deck(data, boss=False):
    """按当前卡组构造牌堆；存档异常时退回初始卡组。
    注意：卡组编辑必须对所有对决生效（含城堡 BOSS 战），否则玩家改了卡组却打不出来。"""
    names = data.get("deck")
    if not names:
        names = [c.name for c in cd.STARTER_DECK()] + list(data.get("extra", []))
    out = []
    for name in names:
        try:
            out.append(cd.Card(name))
        except KeyError:
            pass
    if not out:
        out = cd.STARTER_DECK()
    return out


class Game(object):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Yu-Gi-Oh! RPG - GBA Style")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.logic = pygame.Surface((LOGIC_W, LOGIC_H))
        self.fonts = battle.get_fonts()
        self.tiles = gfx.build_ground()
        self.blend = gfx.build_blend()
        self.objects = gfx.build_objects()
        self.noise = gfx.build_noise()
        self.player_frames = sprites.build_player_frames()
        self.npc_frames = sprites.build_npc_frames()
        self.data = load_save()
        set_area(self.data, self.data.get("area") or world.START_AREA)
        self.px = self.data["x"]
        self.py = self.data["y"]
        self.facing = "down"
        self.step = 0
        self.walk_timer = 0
        self.msg = None
        self.msg_queue = []
        self.running = True
        self.flash = 0
        self.steps_since_enc = 0
        self.menu_open = False
        self.menu_cur = 0
        self.menu_items = ["卡组编辑", "卡牌图鉴", "徽章", "更新卡池", "卡图开关",
                           "保存进度", "关闭"]

    # ---------- 绘制 ----------
    def cam(self):
        cx = self.px * TILE + TILE // 2 - LOGIC_W // 2
        cy = self.py * TILE + TILE // 2 - LOGIC_H // 2
        max_x = len(MAP_ROWS[0]) * TILE - LOGIC_W
        max_y = len(MAP_ROWS) * TILE - LOGIC_H
        cx = max(0, min(max_x, cx))
        cy = max(0, min(max_y, cy))
        return cx, cy

    def tile_at(self, mx, my):
        if 0 <= my < len(MAP_ROWS) and 0 <= mx < len(MAP_ROWS[0]):
            return MAP_ROWS[my][mx]
        return "#"

    def draw_map(self):
        # 兼容外部构造的 Game 对象（自检脚本用 __new__ 手填字段）：缺层时懒补
        for _attr, _builder in (("blend", gfx.build_blend),
                                ("objects", gfx.build_objects),
                                ("noise", gfx.build_noise),
                                ("rails", gfx.build_rails)):
            if not hasattr(self, _attr):
                setattr(self, _attr, _builder())
        s = self.logic
        cx, cy = self.cam()
        rows = MAP_ROWS
        ncol = len(rows[0]) if rows else 0
        nrow = len(rows)
        c0 = max(0, cx // TILE)
        r0 = max(0, cy // TILE)
        c1 = min(ncol, c0 + VIEW_COLS + 2)
        r1 = min(nrow, r0 + VIEW_ROWS + 3)
        wf = (pygame.time.get_ticks() // 320) % 4          # 水面波纹动画
        # 1) 地表层 + 草地/土路/石板/水面的交界过渡
        for r in range(r0, r1):
            for c in range(c0, c1):
                ch = rows[r][c]
                lst = self.tiles.get(ch) or self.tiles["."]
                base = gfx.base_of(ch)
                img = lst[wf if base == "~" else (r * 7 + c * 3) % len(lst)]
                ox, oy = c * TILE - cx, r * TILE - cy
                s.blit(img, (ox, oy))
                wm, hm = gfx.masks_at(rows, c, r)
                if hm:
                    e = self.blend.get(("h", base, hm))
                    if e is not None:
                        s.blit(e, (ox, oy))
                if wm:
                    e = self.blend.get(("w", base, wm))
                    if e is not None:
                        s.blit(e, (ox, oy))
        # 2) 低频噪声层：跨格明暗起伏，压掉大面积纯色
        nz = self.noise
        ny = -(cy % 128)
        while ny < LOGIC_H:
            nx = -(cx % 128)
            while nx < LOGIC_W:
                s.blit(nz, (nx, ny))
                nx += 128
            ny += 128
        # 3) 立体对象层：屋顶与树冠向上溢出一部分，压住上一格形成层次
        for r in range(r0, r1):
            for c in range(c0, c1):
                ch = rows[r][c]
                info = self.objects.get(ch)
                if info is None:
                    continue
                # 双格宽立面只在最左格绘制一次，避免相邻两格各画一栋
                if ch in gfx.BUILDINGS and c > 0 and rows[r][c - 1] in gfx.BUILDINGS:
                    continue
                vs = info["v"]
                surf = vs[(r * 5 + c * 3) % len(vs)]
                # 道馆：按门口位置查徽章 id，换用对应属性配色与图腾的立面
                gv = info.get("gym_v")
                if gv:
                    gm = (world.gym_at_door(AREA_ID, c, r + 1)
                          or world.gym_at_door(AREA_ID, c, r + 2))
                    if gm:
                        surf = gv.get(gm.get("id")) or surf
                if surf is None:
                    continue
                s.blit(surf, (c * TILE - cx + info["ox"], r * TILE - cy + info["oy"]))
                # 木桥：临水那一侧补上栏杆，桥面本身保持连续
                if ch == "=":
                    for side, (dx, dy) in (("t", (0, -1)), ("b", (0, 1)),
                                           ("l", (-1, 0)), ("r", (1, 0))):
                        nx, ny = c + dx, r + dy
                        nb = rows[ny][nx] if (0 <= ny < len(rows) and
                                              0 <= nx < len(rows[0])) else "~"
                        if nb in ("~", "s"):
                            rail = self.rails.get(side)
                            if rail is not None:
                                s.blit(rail, (c * TILE - cx, r * TILE - cy))
        # 4) 事件格上的闪烁箭头（门牌位置）
        ph = (pygame.time.get_ticks() // 400) % 2
        for (ex, ey) in EVENTS:
            x, y = ex * TILE - cx, ey * TILE - cy
            col = C_GOLD if ph else (140, 110, 40)
            pygame.draw.polygon(s, col, [(x + 12, y + 8), (x + 20, y + 8), (x + 16, y + 14)])
        # 5) NPC
        for n in NPCS:
            img = self.npc_frames["down"][(pygame.time.get_ticks() // 500) % 2]
            s.blit(img, (n["x"] * TILE - cx + 4, n["y"] * TILE - cy - 2))
        # 6) 玩家：落影 + 草地/土路上的踩踏碎屑
        pxs = self.px * TILE - cx
        pys = self.py * TILE - cy
        shadow = pygame.Surface((22, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (18, 34, 22, 96), pygame.Rect(0, 0, 22, 8))
        s.blit(shadow, (pxs + 5, pys + 25))
        stand = gfx.base_of(self.tile_at(self.px, self.py))
        if stand in (",", ".", "G"):
            t_now = pygame.time.get_ticks()
            dust = (226, 212, 172) if stand == "." else ((112, 182, 104) if stand == "," else (72, 138, 76))
            for i in range(3):
                if (t_now // 150 + i) % 3 == 0:
                    pygame.draw.rect(s, dust, pygame.Rect(pxs + 8 + i * 6, pys + 28 + (i % 2), 2, 1))
        frames = self.player_frames.get(self.facing, self.player_frames["down"])
        img = frames[self.step % 2]
        s.blit(img, (pxs + 4, pys - 2))
        # 7) 顶部 HUD：徽章 / 金币 / 胜场 / 当前区域
        s.fill(C_DARK, (0, 0, LOGIC_W, 18))
        s.fill((72, 92, 124), (0, 17, LOGIC_W, 1))
        badges = current_badges(self.data)
        battle._text(s, self.fonts[2], "徽章 %d/8" % len(badges), 6, 3, C_GOLD)
        battle._text(s, self.fonts[2], "金币 %d" % self.data["coins"], 74, 3, C_GOLD)
        battle._text(s, self.fonts[2], "胜场 %d" % self.data["wins"], 146, 3, C_GOLD)
        battle._text(s, self.fonts[2], world.area(AREA_ID)["name"], 218, 3, (198, 226, 250))
        battle._text(s, self.fonts[2], "ESC 菜单", LOGIC_W - 68, 3, (170, 180, 200))
        if self.flash > 0:
            veil = pygame.Surface((LOGIC_W, LOGIC_H), pygame.SRCALPHA)
            veil.fill((255, 255, 255, min(180, self.flash * 14)))
            s.blit(veil, (0, 0))

    def draw_msg(self):
        if not self.msg:
            return
        s = self.logic
        f1, f2 = self.fonts[1], self.fonts[2]
        h = 66
        y = LOGIC_H - h - 6
        pygame.draw.polygon(s, C_DARK, battle._chamfer(6, y, LOGIC_W - 12, h, 6))
        pygame.draw.polygon(s, C_BORDER, battle._chamfer(6, y, LOGIC_W - 12, h, 6), 2)
        yy = y + 8
        for ln in battle._wrap(self.msg, f2, LOGIC_W - 40)[:4]:
            battle._text(s, f2, ln, 18, yy, C_TEXT)
            yy += 14
        battle._text(s, f2, "▼ 回车继续", LOGIC_W - 92, y + h - 14, C_GOLD)

    def draw_menu(self):
        s = self.logic
        veil = pygame.Surface((LOGIC_W, LOGIC_H), pygame.SRCALPHA)
        veil.fill((4, 6, 14, 170))
        s.blit(veil, (0, 0))
        w = 220
        h = 44 + len(self.menu_items) * 24 + 10     # 面板高度随条目自适应，条目不会被挤出边框
        x, y = (LOGIC_W - w) // 2, (LOGIC_H - h) // 2
        pygame.draw.polygon(s, C_DARK, battle._chamfer(x, y, w, h, 6))
        pygame.draw.polygon(s, C_GOLD, battle._chamfer(x, y, w, h, 6), 2)
        battle._text(s, self.fonts[0], "菜单", x + 12, y + 10, C_GOLD)
        yy = y + 44
        for i, it in enumerate(self.menu_items):
            on = i == self.menu_cur
            if on:
                s.fill((44, 66, 104), (x + 10, yy - 2, w - 20, 18))
                s.fill(C_GOLD, (x + 10, yy - 2, w - 20, 18), 1)
            battle._text(s, self.fonts[1], ("▶ " if on else "   ") + it, x + 16, yy, C_TEXT if not on else C_GOLD)
            yy += 24

    def present(self):
        disp = pygame.display.get_surface()
        disp.blit(pygame.transform.scale(self.logic, (WIN_W, WIN_H)), (0, 0))
        pygame.display.flip()

    def render(self):
        self.draw_map()
        self.draw_msg()
        if self.menu_open:
            self.draw_menu()
        self.present()

    # ---------- 交互 ----------
    def say(self, text):
        self.msg = text

    def wait_confirm(self):
        self.render()
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return False
                if ev.type == pygame.KEYDOWN:
                    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        return True
                    if ev.key == pygame.K_ESCAPE:
                        return True
            pygame.time.wait(14)

    def show_text(self, text):
        self.say(text)
        self.wait_confirm()
        self.msg = None

    def npc_here(self):
        for n in NPCS:
            if n["x"] == self.px and n["y"] == self.py:
                return n
        return None

    def npc_facing(self):
        """面朝的那一格如果有 NPC，也能对话（NPC 本身站在不可通行的位置）"""
        d = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}
        dx, dy = d.get(self.facing, (0, 1))
        for n in NPCS:
            if n["x"] == self.px + dx and n["y"] == self.py + dy:
                return n
        return None

    def try_move(self, dx, dy):
        self.facing = "down" if dy > 0 else ("up" if dy < 0 else ("left" if dx < 0 else "right"))
        nx, ny = self.px + dx, self.py + dy
        ch = self.tile_at(nx, ny)
        if ch in SOLID:
            return False
        if any(n["x"] == nx and n["y"] == ny for n in NPCS):
            return False
        link = world.exit_at(AREA_ID, nx, ny)
        if link is not None:
            to_area, tx, ty, need = link
            have = len(current_badges(self.data))
            if need and have < need:
                self.say(world.need_text(need, have))
                return False
            set_area(self.data, to_area, (tx, ty))
            self.px, self.py = self.data["x"], self.data["y"]
            self.step += 1
            self.steps_since_enc = 0
            write_save(self.data)
            self.say(world.enter_text(to_area))
            return True
        self.px, self.py = nx, ny
        self.step += 1
        self.data["x"], self.data["y"] = self.px, self.py
        return True

    def check_encounter(self):
        if self.tile_at(self.px, self.py) != "G":
            self.steps_since_enc = 0
            return
        self.steps_since_enc += 1
        if self.steps_since_enc < 3:
            return
        rate = world.area(AREA_ID).get("enc", ENCOUNTER_RATE)
        if rate and random.random() < rate:
            self.steps_since_enc = 0
            self.start_duel("野性决斗者", "RIVAL", False)

    def start_duel(self, name, deck_key, boss, gym=None, champion=False):
        self.flash = 6
        self.render()
        pygame.time.wait(220)
        self.flash = 0
        power = world.opponent_power(deck_key)
        if boss:
            power = max(power, 6)
        deck = _opponent_deck(power)
        mine = build_deck(self.data, boss)
        try:
            cardart.prefetch([c.name for c in mine] + [c.name for c in deck], limit=80)
        except Exception:
            pass
        result = battle.run_duel(self.logic, self.fonts, mine, name, deck)
        if result is None:
            self.running = False
            return
        if result == battle.ESCAPE:
            # 逃跑：既不算胜利也不算失败，胜场/金币/卡组/存档一律不动，直接回地图
            self.show_text("你逃离了决斗……回到原来的地方。胜负、金币与卡组都没有变化。")
            return
        if result == battle.DRAW:
            # 平局：双方同时归零，胜负都不计，徽章/胜场/金币一律不动，可立刻重来
            self.show_text("决斗以平局收场……双方同时倒下。\n胜负未分，金币、胜场与徽章都没有变化。")
            return
        if result:
            gain = 500 if boss else (200 + random.randint(0, 100))
            self.data["wins"] += 1
            self.data["coins"] += gain
            write_save(self.data)
            if gym:
                self._award_badge(gym, gain)
            elif champion:
                self._champion_settlement(gain)
            elif boss:
                self.show_text("击败了决斗王！获得 %d 金币。你就是新的传说！" % gain)
            else:
                self.show_text("决斗胜利！获得 %d 金币。" % gain)
        else:
            if gym:
                g = world.gym_by_id(gym)
                self.show_text("决斗失败……「%s」还在%s手里，调整卡组再来一次。"
                               % (g["badge"], g["leader"]))
            elif champion:
                self.show_text("冠军 光 收起卡组：\"再来吧。冠军的门，永远为挑战者开着。\"")
            else:
                self.show_text("决斗失败……调整卡组再来一次吧。")

    # ---------- 道馆 / 徽章 / 冠军之路 ----------
    def _enter_gym(self, gid):
        g = world.gym_by_id(gid)
        if not g:
            return
        if gid in current_badges(self.data):
            self.show_text("%s道馆。%s 点点头：\"徽章已经属于你了，随时再来切磋。\"" % (g["badge"], g["leader"]))
            return
        self.show_text("%s道馆。馆主 %s：\"%s\"" % (g["badge"], g["leader"], g["line"]))
        self.start_duel(g["leader"], "GYM%d" % gid, False, gym=gid)

    def _award_badge(self, gid, gain):
        g = world.gym_by_id(gid)
        badges = current_badges(self.data)
        if gid not in badges:
            badges.append(gid)
        self.data["badges"] = sorted(badges)
        write_save(self.data)
        n = len(self.data["badges"])
        tail = ("\n八枚徽章齐了！关卡镇北侧的冠军之门已经打开。" if n >= 8
                else "\n徽章进度 %d/8。" % n)
        self.show_text("战胜了%s！\n获得「%s」！（决斗奖励 %d 金币）%s"
                       % (g["leader"], g["badge"], gain, tail))

    def _challenge_champion(self):
        if self.data.get("champion_clear"):
            self.show_text("冠军 光 笑了：\"你已经是冠军了。想再来一场，我随时奉陪。\"")
        self.start_duel("冠军 光", "CHAMP", True, champion=True)

    def _champion_settlement(self, gain):
        self.data["champion_clear"] = True
        write_save(self.data)
        self.show_text("冠军 光 收起最后一张卡：\"是我输了。\"\n"
                       "—— 你成为了新的决斗冠军 ——\n"
                       "徽章 %d/8　胜场 %d　金币 %d（冠军奖励 %d）"
                       % (len(current_badges(self.data)), self.data["wins"],
                          self.data["coins"], gain))

    def open_badges(self):
        """徽章一览：8 个道馆徽章的获得状态 + 冠军之路解锁条件"""
        while True:
            s = self.logic
            badges = current_badges(self.data)
            s.fill((16, 22, 40))
            battle._text(s, self.fonts[1], "徽章一览", 16, 8, C_GOLD)
            battle._text(s, self.fonts[2], "已获得 %d / 8" % len(badges), 108, 12, (198, 226, 250))
            battle._text(s, self.fonts[2], "赢下道馆战获得徽章；集齐 8 枚即可进入冠军之路。",
                         16, 30, (148, 168, 198))
            cw, chh, gap = 104, 60, 8
            x0, y0 = 16, 48
            for i, g in enumerate(world.GYMS):
                bx = x0 + (i % 4) * (cw + gap)
                by = y0 + (i // 4) * (chh + gap)
                got = g["id"] in badges
                pygame.draw.polygon(s, (32, 46, 74) if got else (24, 28, 40),
                                    battle._chamfer(bx, by, cw, chh, 5))
                pygame.draw.polygon(s, (96, 132, 180) if got else (56, 64, 86),
                                    battle._chamfer(bx, by, cw, chh, 5), 1)
                cx_, cy_ = bx + 20, by + 22
                if got:
                    pygame.draw.circle(s, g["color"], (cx_, cy_), 11)
                    pygame.draw.circle(s, tuple(min(255, v + 54) for v in g["color"]), (cx_, cy_), 8)
                    pygame.draw.circle(s, (44, 40, 52), (cx_, cy_), 3)
                else:
                    pygame.draw.circle(s, (46, 50, 64), (cx_, cy_), 11)
                    pygame.draw.circle(s, (66, 72, 90), (cx_, cy_), 8)
                    battle._text(s, self.fonts[2], "?", cx_ - 3, cy_ - 7, (92, 100, 118))
                battle._text(s, self.fonts[2], g["badge"], bx + 36, by + 10,
                             C_TEXT if got else (118, 126, 146))
                battle._text(s, self.fonts[2], g["leader"], bx + 36, by + 24,
                             (160, 178, 202) if got else (86, 92, 110))
                battle._text(s, self.fonts[2], "已获得" if got else "未获得", bx + 36, by + 38,
                             (134, 216, 162) if got else (108, 114, 132))
            yb = y0 + 2 * (chh + gap) + 4
            ok = len(badges) >= 8
            pygame.draw.polygon(s, (34, 50, 58) if ok else (26, 30, 40),
                                battle._chamfer(16, yb, 448, 40, 6))
            pygame.draw.polygon(s, (240, 200, 96) if ok else (70, 78, 96),
                                battle._chamfer(16, yb, 448, 40, 6), 1)
            battle._text(s, self.fonts[2],
                         "冠军之路：%s" % ("已开启 —— 去关卡镇北侧的冠军之门" if ok
                                          else "需集齐 8 枚徽章（当前 %d 枚）" % len(badges)),
                         28, yb + 6, (250, 226, 150) if ok else (142, 150, 170))
            battle._text(s, self.fonts[2],
                         "8 枚徽章 = 道馆全通，才能挑战冠军之路尽头的冠军",
                         28, yb + 22, (140, 152, 176))
            battle._text(s, self.fonts[2], "回车 / ESC 返回", LOGIC_W - 132, LOGIC_H - 18,
                         (150, 160, 180))
            self.present()
            key = self.wait_key()
            if key is None:
                return
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE,
                       pygame.K_0, pygame.K_SPACE):
                return

    def shop_stock(self):
        """货架：基础卡常驻 + 按胜场解锁星级从全卡池随机"""
        tier = min(12, 4 + self.data.get("wins", 0) // 2)
        pool = [n for n in cd.MONSTER_LIST if cd.MON_INFO[n]["star"] <= tier]
        rng = random.Random()
        picks = rng.sample(pool, min(6, len(pool))) if pool else []
        trap_pool = [n for n in cd.TRAPS]
        picks_t = rng.sample(trap_pool, min(3, len(trap_pool))) if trap_pool else []
        names = SHOP_BASE + picks + picks_t
        out = []
        for n in names:
            try:
                out.append(cd.Card(n))
            except KeyError:
                continue
        return out

    def open_shop(self):
        cur = 0
        stock = self.shop_stock()
        while True:
            self.logic.fill(C_DARK)
            battle._text(self.logic, self.fonts[0], "卡店  金币 %d" % self.data["coins"], 18, 10, C_GOLD)
            battle._text(self.logic, self.fonts[2], "↑↓选择  回车买下  R换货  ESC离开", 18, 32, (170, 180, 200))
            y = 52
            for i, c in enumerate(stock):
                on = (i == cur)
                if on:
                    self.logic.fill((44, 66, 104), (10, y - 2, 286, 20))
                price = cd.price_of(c)
                if c.kind == "怪兽":
                    txt = "%s %d/%d" % (c.name[:8], c.atk, c.df)
                else:
                    txt = "%s [%s]" % (c.name[:8], c.kind)
                if on:
                    col = C_GOLD
                elif self.data["coins"] < price:
                    col = (120, 122, 134)
                else:
                    col = C_TEXT
                battle._text(self.logic, self.fonts[2], txt, 20, y, col)
                battle._text(self.logic, self.fonts[2], "%dG" % price, 268, y, col)
                y += 21
            # 右侧大图预览
            sel = stock[cur]
            try:
                cardart.prefetch([c.name for c in stock], limit=12)
            except Exception:
                pass
            try:
                if sel.kind == "怪兽":
                    pic = sprites.monster_sprite_big(sel.name)
                else:
                    pic = sprites.card_art(sel.name)
                    if pic is None:
                        pic = (sprites.trap_sprite_big(sel.effect) if sel.kind == "陷阱"
                               else sprites.spell_sprite_big(sel.effect))
                self.logic.blit(pygame.transform.scale(pic, (80, 80)), (LOGIC_W - 104, 92))
            except Exception:
                pass
            battle._text(self.logic, self.fonts[2], "持有 %dG" % self.data["coins"], LOGIC_W - 110, 200, C_GOLD)
            self.present()
            key = self.wait_key()
            if key is None:
                return
            if key in (pygame.K_UP, pygame.K_w):
                cur = (cur - 1) % len(stock)
            elif key in (pygame.K_DOWN, pygame.K_s):
                cur = (cur + 1) % len(stock)
            elif key == pygame.K_r:
                stock = self.shop_stock()
                cur = 0
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                c = stock[cur]
                price = cd.price_of(c)
                if self.data["coins"] < price:
                    self.show_text("金币不足，还差 %d。" % (price - self.data["coins"]))
                    continue
                self.data["coins"] -= price
                # 买到的卡先进卡仓（仓库），卡组有空位就顺手加入，随时可在卡组编辑里调整
                self.data.setdefault("collection", []).append(c.name)
                why = why_cannot_add(self.data, c.name)
                if not why:
                    try_add_to_deck(self.data, c.name)
                    msg = "买下 %s，已放入卡仓并加入卡组。" % c.name
                else:
                    msg = "买下 %s，已放入卡仓（%s，去「卡组编辑」调整）。" % (c.name, why)
                write_save(self.data)
                self.show_text(msg)
            elif key in (pygame.K_ESCAPE, pygame.K_0):
                return

    def open_inn(self):
        cost = 100
        if self.data["coins"] < cost:
            self.show_text("旅馆：住一晚 100 金币。你的金币不够。")
            return
        self.data["coins"] -= cost
        write_save(self.data)
        self.show_text("旅馆：好好睡了一觉，金币 -100。卡组状态焕然一新！")

    def open_deck_editor(self):
        """卡组编辑：左栏当前卡组，右栏卡仓剩余；回车在两栏之间搬卡。
        规则：卡组最多 MAX_DECK 张、同名最多 MAX_SAME 张；改动立刻写档，退出即生效。"""
        self.data.setdefault("deck", [])
        self.data.setdefault("collection", [])
        panel = 0
        cur = [0, 0]
        top = [0, 0]
        rows = 13
        msg = "选一张卡按回车：卡组↔卡仓 互搬"
        while True:
            deck = self.data["deck"]
            col = self.data["collection"]
            dcount = _counts(deck)
            # 卡仓可用 = 持有 - 已编入卡组
            left = {}
            for n, k in _counts(col).items():
                r = k - dcount.get(n, 0)
                if r > 0:
                    left[n] = r
            dlist = sorted(dcount.items(), key=lambda kv: _card_sort_key(kv[0]))
            clist = sorted(left.items(), key=lambda kv: _card_sort_key(kv[0]))
            lists = (dlist, clist)
            titles = ("当前卡组", "卡仓（未编入）")
            for pi in range(2):
                if lists[pi]:
                    cur[pi] = max(0, min(cur[pi], len(lists[pi]) - 1))
                else:
                    cur[pi] = 0
            s = self.logic
            s.fill(C_DARK)
            f0, f1, f2 = self.fonts
            battle._text(s, f0, "卡组编辑", 8, 0, C_GOLD)
            battle._text(s, f2, "卡组 %d/%d   卡仓 %d 张" % (len(deck), MAX_DECK, len(col)),
                         LOGIC_W - 160, 5, (180, 190, 210))
            for pi in range(2):
                px, pw = 6 + pi * 240, 228
                pygame.draw.polygon(s, (16, 22, 38), battle._chamfer(px, 22, pw, 230, 5))
                pygame.draw.polygon(s, C_GOLD if panel == pi else (72, 92, 124),
                                    battle._chamfer(px, 22, pw, 230, 5), 1)
                battle._text(s, f2, "%s %d种" % (titles[pi], len(lists[pi])), px + 8, 24,
                             C_GOLD if panel == pi else (170, 180, 200))
                if cur[pi] < top[pi]:
                    top[pi] = cur[pi]
                if cur[pi] >= top[pi] + rows:
                    top[pi] = cur[pi] - rows + 1
                y = 40
                for k in range(top[pi], min(len(lists[pi]), top[pi] + rows)):
                    name, cnt = lists[pi][k]
                    sel = (panel == pi and k == cur[pi])
                    if sel:
                        s.fill((44, 66, 104), (px + 4, y - 1, pw - 8, 15))
                    c = cd.Card(name)
                    tag = ("攻%d" % c.atk) if c.kind == "怪兽" else c.kind
                    battle._text(s, f2, "%s x%d" % (name, cnt), px + 8, y,
                                 C_GOLD if sel else C_TEXT, max_w=150)
                    battle._text(s, f2, tag, px + pw - 48, y,
                                 C_GOLD if sel else (150, 168, 196))
                    y += 16
                if not lists[pi]:
                    battle._text(s, f2, "（空）", px + 10, 42, (120, 130, 150))
            # 选中卡信息 + 操作提示
            info = ""
            if lists[panel]:
                name = lists[panel][cur[panel]][0]
                c = cd.Card(name)
                if c.kind == "怪兽":
                    info = "%s  ★%d  %s·%s  攻%d/防%d" % (name, c.star, c.race, c.attr, c.atk, c.df)
                else:
                    info = "%s  [%s] %s" % (name, c.kind, c.effect_text())
            battle._text(s, f2, info, 10, 256, C_TEXT, max_w=LOGIC_W - 20)
            battle._text(s, f2, msg, 10, 272, C_GOLD, max_w=LOGIC_W - 20)
            battle._text(s, f2, "↑↓选择  ←→换栏  回车 加入/移除  S保存  ESC返回",
                         10, 290, (168, 180, 200), max_w=LOGIC_W - 20)
            self.present()
            key = self.wait_key()
            if key is None:
                write_save(self.data)
                return
            lst = lists[panel]
            if key == pygame.K_UP:
                if lst:
                    cur[panel] = (cur[panel] - 1) % len(lst)
            elif key == pygame.K_DOWN:
                if lst:
                    cur[panel] = (cur[panel] + 1) % len(lst)
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                panel = 1 - panel
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if not lst:
                    msg = "这一栏还没有卡片"
                else:
                    name = lst[cur[panel]][0]
                    if panel == 0:
                        try_remove_from_deck(self.data, name)
                        msg = "已从卡组移除 %s，回到卡仓" % name
                    else:
                        why = why_cannot_add(self.data, name)
                        if why:
                            msg = "%s：%s" % (name, why)
                        else:
                            try_add_to_deck(self.data, name)
                            msg = "%s 已加入卡组" % name
                    write_save(self.data)
            elif key == pygame.K_s:
                write_save(self.data)
                msg = "已保存"
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                write_save(self.data)
                return

    def open_deck(self):
        deck = build_deck(self.data)
        self.logic.fill(C_DARK)
        battle._text(self.logic, self.fonts[0], "我的卡组（%d 张）" % len(deck), 16, 10, C_GOLD)
        y = 34
        counts = {}
        for c in deck:
            counts[c.name] = counts.get(c.name, 0) + 1
        for name, n in sorted(counts.items(), key=lambda kv: -cd.Card(kv[0]).atk):
            if y > LOGIC_H - 30:
                break
            c = cd.Card(name)
            battle._text(self.logic, self.fonts[2], "%-8s x%d   %s" % (name, n,
                        ("攻%d/防%d" % (c.atk, c.df)) if c.kind == "怪兽" else "[%s]" % c.kind),
                        20, y, C_TEXT)
            y += 15
        battle._text(self.logic, self.fonts[2], "任意键返回", 20, LOGIC_H - 20, C_GOLD)
        self.present()
        self.wait_key()

    def open_codex(self):
        """全卡池图鉴：按种族筛选浏览，选中卡显示形象与详情"""
        races = ["全部"]
        for n in cd.MONSTER_LIST:
            r = cd.MON_INFO[n]["race"]
            if r not in races:
                races.append(r)
        # 图鉴分组：怪兽按种族，外加魔法卡 / 陷阱卡两组
        races.append("魔法卡")
        races.append("陷阱卡")
        cache = {}
        ri = 0
        idx = 0
        while True:
            race = races[ri]
            if race not in cache:
                if race == "魔法卡":
                    cache[race] = list(cd.SPELLS.keys())
                elif race == "陷阱卡":
                    cache[race] = list(cd.TRAPS.keys())
                else:
                    cache[race] = [n for n in cd.MONSTER_LIST
                                   if race == "全部" or cd.MON_INFO[n]["race"] == race]
            pool = cache[race]
            total = len(pool)
            if total == 0:
                idx = 0
            per = 10
            pages = max(1, (total + per - 1) // per)
            page = idx // per if total else 0
            self.logic.fill(C_DARK)
            battle._text(self.logic, self.fonts[0], "图鉴  %s  %d种" % (race, total), 16, 8, C_GOLD)
            battle._text(self.logic, self.fonts[2], "←→种族  ↑↓翻看  ESC返回", 16, 30, (170, 180, 200))
            y = 50
            start = page * per
            for i in range(start, min(start + per, total)):
                n = pool[i]
                card = cd.Card(n)
                on = (i == idx)
                if on:
                    self.logic.fill((44, 66, 104), (10, y - 2, 296, 18))
                if card.kind == "怪兽":
                    txt = "%s %d/%d %s·%s" % (n[:9], card.atk, card.df, card.star, card.attr)
                else:
                    txt = "%s [%s] %s" % (n[:10], card.kind, card.effect_text())
                battle._text(self.logic, self.fonts[2], txt, 16, y, C_GOLD if on else C_TEXT)
                y += 18
            battle._text(self.logic, self.fonts[2], "%d/%d 第%d/%d页" % (idx + 1 if total else 0, total, page + 1, pages),
                         16, LOGIC_H - 16, (150, 158, 176))
            if total:
                try:
                    cardart.prefetch(pool[start:start + per] + [pool[idx]], limit=12)
                except Exception:
                    pass
                sel = pool[idx]
                selcard = cd.Card(sel)
                try:
                    # 官方卡图优先（怪兽/魔法/陷阱同一套），取不到回退像素图
                    pic = sprites.card_art(sel)
                    if pic is None:
                        if selcard.kind == "怪兽":
                            pic = sprites.monster_sprite_big(sel)
                        elif selcard.kind == "陷阱":
                            pic = sprites.trap_sprite_big(selcard.effect)
                        else:
                            pic = sprites.spell_sprite_big(selcard.effect)
                    self.logic.blit(pygame.transform.scale(pic, (96, 96)), (LOGIC_W - 118, 54))
                except Exception:
                    pass
                battle._text(self.logic, self.fonts[1], sel[:8], LOGIC_W - 128, 158, C_GOLD)
                if selcard.kind == "怪兽":
                    battle._text(self.logic, self.fonts[2],
                                 "%s %s %d星" % (selcard.race, selcard.attr, selcard.star),
                                 LOGIC_W - 128, 178, (200, 208, 224))
                    battle._text(self.logic, self.fonts[2], "攻%d 防%d" % (selcard.atk, selcard.df),
                                 LOGIC_W - 128, 194, C_TEXT)
                else:
                    battle._text(self.logic, self.fonts[2], "[%s] %s" % (selcard.kind, selcard.effect_text()),
                                 LOGIC_W - 128, 178,
                                 (246, 156, 196) if selcard.kind == "陷阱" else (150, 226, 184))
                    battle._text(self.logic, self.fonts[2], "售价 %dG" % cd.price_of(selcard),
                                 LOGIC_W - 128, 194, C_TEXT)
                desc = selcard.desc
                yy = 212
                for k in range(0, min(len(desc), 48), 12):
                    battle._text(self.logic, self.fonts[2], desc[k:k + 12], LOGIC_W - 128, yy, (168, 176, 196))
                    yy += 14
            self.present()
            key = self.wait_key()
            if key is None:
                return
            if key in (pygame.K_ESCAPE, pygame.K_0):
                return
            if key in (pygame.K_UP, pygame.K_w) and total:
                idx = (idx - 1) % total
            elif key in (pygame.K_DOWN, pygame.K_s) and total:
                idx = (idx + 1) % total
            elif key in (pygame.K_LEFT, pygame.K_a):
                ri = (ri - 1) % len(races)
                idx = 0
            elif key in (pygame.K_RIGHT, pygame.K_d):
                ri = (ri + 1) % len(races)
                idx = 0

    def wait_key(self):
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return None
                if ev.type == pygame.KEYDOWN:
                    return ev.key
            pygame.time.wait(14)

    def run(self):
        clock = pygame.time.Clock()
        move_delay = 150
        last_move = 0
        while self.running:
            now = pygame.time.get_ticks()
            events = pygame.event.get()
            for ev in events:
                if ev.type == pygame.QUIT:
                    self.running = False
                elif ev.type == pygame.KEYDOWN:
                    if self.msg:
                        self.msg = None
                        continue
                    if self.menu_open:
                        if ev.key in (pygame.K_UP, pygame.K_w):
                            self.menu_cur = (self.menu_cur - 1) % len(self.menu_items)
                        elif ev.key in (pygame.K_DOWN, pygame.K_s):
                            self.menu_cur = (self.menu_cur + 1) % len(self.menu_items)
                        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            sel = self.menu_items[self.menu_cur]
                            self.menu_open = False
                            if sel in ("卡组编辑", "查看卡组"):
                                self.open_deck_editor()
                            elif sel == "卡牌图鉴":
                                self.open_codex()
                            elif sel == "徽章":
                                self.open_badges()
                            elif sel == "卡图开关":
                                on = sprites.use_card_art(not sprites.CARD_ART)
                                self.show_text("卡图已切换为：%s" % ("官方卡图" if on else "像素风"))
                            elif sel == "更新卡池":
                                self.say("正在从百鸽(ygocdb.com)更新卡池……")
                                self.present()
                                n = cd.sync(allow_network=True)
                                write_save(self.data)
                                self.show_text("卡池已更新，共 %d 种怪兽。" % n)
                            elif sel == "保存进度":
                                write_save(self.data)
                                self.show_text("进度已保存。")
                        elif ev.key == pygame.K_ESCAPE:
                            self.menu_open = False
                        continue
                    if ev.key == pygame.K_ESCAPE:
                        self.menu_open = True
                        self.menu_cur = 0
                        continue
                    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        n = self.npc_here() or self.npc_facing()
                        if n:
                            self.show_text("%s：%s" % (n["name"], n["line"]))
                            if n.get("deck"):
                                self.start_duel(n["name"], n["deck"], False)
                        else:
                            ev_name = EVENTS.get((self.px, self.py))
                            if ev_name == "shop":
                                self.open_shop()
                            elif ev_name == "inn":
                                self.open_inn()
                            elif ev_name and ev_name.startswith("house:"):
                                self.show_text("屋里飘出饭菜的香气。主人笑着说：\n\"旅行者，路上小心。\"")
                            elif ev_name and ev_name.startswith("gym:"):
                                self._enter_gym(int(ev_name.split(":")[1]))
                            elif ev_name == "champion":
                                self._challenge_champion()
                            elif ev_name == "boss":
                                self.show_text("决斗王的城堡。挑战最强决斗者，准备好了吗？")
                                self.start_duel("决斗王", "BOSS", True)
                            else:
                                self.show_text(self.tile_hint())
            if not self.running or self.msg or self.menu_open:
                self.render()
                clock.tick(30)
                continue
            keys = pygame.key.get_pressed()
            dx = dy = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -1
            elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = 1
            elif keys[pygame.K_UP] or keys[pygame.K_w]:
                dy = -1
            elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy = 1
            if (dx or dy) and now - last_move > move_delay:
                last_move = now
                if self.try_move(dx, dy):
                    self.check_encounter()
            self.render()
            clock.tick(60)
        write_save(self.data)
        pygame.quit()


    def tile_hint(self):
        ch = self.tile_at(self.px, self.py)
        if ch in world.EXIT_CHARS:
            return "路口立着木牌：走出去就是相邻区域。"
        hints = {
            "G": "深草丛沙沙作响……随时会跳出决斗者。",
            "T": "一棵大树，树影很重。",
            "#": "岩壁，过不去。",
            "~": "水面泛着波纹，游不过去。",
            "F": "木栅栏，挡住了去路。",
            "f": "野花在风里点着头。",
            "P": "石板路，踩上去很稳。",
            "R": "冠军之路的岩地，脚步声会回响。",
            "S": "卡店，门前按回车进入。",
            "H": "旅馆，门前按回车休息。",
            "M": "民居，门前按回车看看。",
            "Y": "道馆，门前按回车挑战馆主。",
            "C": "冠军之门，集齐 8 枚徽章才会打开。",
            "o": "石灯静静地亮着。",
        }
        return hints.get(ch, "这里是%s。" % world.area(AREA_ID)["name"])


_INSTANCE_LOCK = None
_INSTANCE_MUTEX = "Local\\YGO_RPG_SINGLE_INSTANCE_V1"


def _acquire_single_instance():
    """单实例保护：同一时间只允许一个游戏进程，重复启动立即退出。
    Windows 用命名互斥量（进程结束由系统自动释放，不会残留死锁）；
    其它平台退回非阻塞文件锁。任何异常都不阻塞正常启动。"""
    global _INSTANCE_LOCK
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateMutexW.restype = wintypes.HANDLE
            k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
            handle = k32.CreateMutexW(None, False, _INSTANCE_MUTEX)
            err = ctypes.get_last_error()
            if not handle:
                return True
            if err == 183:                 # ERROR_ALREADY_EXISTS
                k32.CloseHandle(handle)
                return False
            _INSTANCE_LOCK = handle
            return True
        except Exception:
            pass
    try:
        import tempfile
        path = os.path.join(tempfile.gettempdir(), "ygo_rpg_instance.lock")
        fp = open(path, "wb")
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception:
            fp.close()
            return False
        _INSTANCE_LOCK = fp
        return True
    except Exception:
        return True


def _focus_existing_window():
    """已有实例在跑：把它的窗口提到前台，重复启动的进程直接退出（不再开新窗口）。"""
    print("游戏已经在运行，已切换到已有窗口。")
    if os.name != "nt":
        return
    try:
        import ctypes
        u32 = ctypes.windll.user32
        hwnd = u32.FindWindowW(None, "Yu-Gi-Oh! RPG - GBA Style")
        if hwnd:
            if u32.IsIconic(hwnd):
                u32.ShowWindow(hwnd, 9)          # SW_RESTORE
            u32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def main():
    game = Game()
    if len(cd.MONSTER_LIST) < 100:
        game.say("首次启动，正在从网络下载卡池……")
        game.present()
        cd.sync(allow_network=True)
    try:
        cardart.prefetch([c.name for c in build_deck(game.data)], limit=60)
    except Exception:
        pass
    game.show_text("欢迎来到决斗之镇！方向键移动、回车对话或进门、ESC 打开菜单。\n"
                   "沿东边的一号道路可以走到湖畔镇，镇上各有道馆。\n"
                   "集齐 8 枚徽章，才能推开关卡镇北侧的冠军之门。")
    game.run()


if __name__ == "__main__":
    if not _acquire_single_instance():
        _focus_existing_window()
        sys.exit(0)
    main()

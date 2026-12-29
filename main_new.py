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

MAP_W, MAP_H = 40, 20


def _build_map():
    """程序化生成地图，避免手数字符出错
    # 墙 / . 地面 / G 草地(遇敌) / T 树 / S 卡店 / H 旅馆 / B 城堡
    """
    g = [["." for _ in range(MAP_W)] for _ in range(MAP_H)]
    for x in range(MAP_W):
        g[0][x] = "#"
        g[MAP_H - 1][x] = "#"
    for y in range(MAP_H):
        g[y][0] = "#"
        g[y][MAP_W - 1] = "#"
    # 装饰树
    for (x, y) in [(2, 2), (5, 2), (2, 3), (5, 3), (33, 2), (36, 2), (33, 3), (36, 3)]:
        g[y][x] = "T"
    # 卡店（单格蓝顶房）与旅馆（单格红顶房）
    g[2][15] = "S"
    g[2][23] = "H"
    # 中央草原
    for y in range(7, 14):
        for x in range(5, 33):
            g[y][x] = "G"
    # 草地中的树丛
    for (x, y) in [(9, 9), (10, 9), (9, 10), (10, 10), (21, 9), (22, 9), (21, 10), (22, 10)]:
        g[y][x] = "T"
    # 通往城堡的土路
    for y in range(7, 14):
        for x in range(18, 21):
            g[y][x] = "."
    # 决斗王城堡（一排城墙）
    for y in (15, 16, 17):
        for x in range(18, 24):
            g[y][x] = "B"
    return ["".join(r) for r in g]


MAP_ROWS = _build_map()

SOLID = set("#TSHB")
ENCOUNTER_RATE = 0.09

# 事件格：(x, y) -> 事件名
EVENTS = {
    (15, 3): "shop",      # 卡店门前
    (23, 3): "inn",       # 旅馆门前
    (20, 18): "boss",     # 城堡正门
}

NPCS = [
    {"x": 9, "y": 12, "name": "见习决斗者", "deck": "RIVAL", "line": "新人？来一场吧！"},
    {"x": 28, "y": 11, "name": "流浪决斗者", "deck": "RIVAL", "line": "打赢我，金币归你。"},
    {"x": 33, "y": 8, "name": "牌商", "deck": "RIVAL", "line": "卡，我用决斗换的。"},
]

# 常驻在售基础卡（其余货架每次进店从全卡池刷新）
MAX_DECK = 60

SHOP_BASE = ["强欲之壶", "治疗之神 迪安·凯特", "火球", "黑洞", "天使的施舍"]


def save_path():
    base = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
    return os.path.join(base, "save.json")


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
            return d
        except Exception:
            pass
    return {"x": 20, "y": 8, "wins": 0, "coins": 300, "extra": []}


def write_save(data):
    try:
        with open(save_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return True
    except Exception:
        return False


def build_deck(data, boss=False):
    if boss:
        d = cd.BOSS_DECK()
    else:
        d = cd.STARTER_DECK()
    for name in data.get("extra", []):
        try:
            d.append(cd.Card(name))
        except KeyError:
            pass
    return d


class Game(object):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Yu-Gi-Oh! RPG - GBA Style")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.logic = pygame.Surface((LOGIC_W, LOGIC_H))
        self.fonts = battle.get_fonts()
        self.tiles = sprites.build_tiles()
        self.player_frames = sprites.build_player_frames()
        self.npc_frames = sprites.build_npc_frames()
        self.data = load_save()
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
        self.menu_items = ["查看卡组", "卡牌图鉴", "更新卡池", "卡图开关", "保存进度", "关闭"]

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
        s = self.logic
        cx, cy = self.cam()
        c0 = max(0, cx // TILE)
        r0 = max(0, cy // TILE)
        for r in range(r0, min(len(MAP_ROWS), r0 + VIEW_ROWS + 2)):
            for c in range(c0, min(len(MAP_ROWS[0]), c0 + VIEW_COLS + 2)):
                ch = MAP_ROWS[r][c]
                img_list = self.tiles.get(ch)
                if img_list is None:
                    img_list = self.tiles["."]
                if isinstance(img_list, list):
                    img = img_list[(r * 7 + c * 3) % len(img_list)]
                else:
                    img = img_list
                s.blit(img, (c * TILE - cx, r * TILE - cy))
        # 事件格标记（像素箭头，GBA 惯用的闪烁提示）
        ph = (pygame.time.get_ticks() // 400) % 2
        for (ex, ey), name in EVENTS.items():
            x, y = ex * TILE - cx, ey * TILE - cy
            col = C_GOLD if ph else (140, 110, 40)
            pygame.draw.polygon(s, col, [(x + 12, y + 8), (x + 20, y + 8), (x + 16, y + 14)])
        # NPC
        for n in NPCS:
            img = self.npc_frames["down"][(pygame.time.get_ticks() // 500) % 2]
            s.blit(img, (n["x"] * TILE - cx + 4, n["y"] * TILE - cy - 2))
        # 玩家
        frames = self.player_frames.get(self.facing, self.player_frames["down"])
        img = frames[self.step % 2]
        s.blit(img, (self.px * TILE - cx + 4, self.py * TILE - cy - 2))
        # 顶部 HUD
        s.fill(C_DARK, (0, 0, LOGIC_W, 18))
        s.fill((72, 92, 124), (0, 17, LOGIC_W, 1))
        battle._text(s, self.fonts[2], "胜利 %d" % self.data["wins"], 6, 3, C_GOLD)
        battle._text(s, self.fonts[2], "金币 %d" % self.data["coins"], 90, 3, C_GOLD)
        battle._text(s, self.fonts[2], "ESC 菜单  回车 对话", LOGIC_W - 130, 3, (170, 180, 200))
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
        w, h = 220, 150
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

    def try_move(self, dx, dy):
        self.facing = "down" if dy > 0 else ("up" if dy < 0 else ("left" if dx < 0 else "right"))
        nx, ny = self.px + dx, self.py + dy
        ch = self.tile_at(nx, ny)
        if ch in SOLID:
            return False
        if any(n["x"] == nx and n["y"] == ny for n in NPCS):
            return False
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
        if random.random() < ENCOUNTER_RATE:
            self.steps_since_enc = 0
            self.start_duel("野性决斗者", "RIVAL", False)

    def start_duel(self, name, deck_key, boss):
        self.flash = 6
        self.render()
        pygame.time.wait(220)
        self.flash = 0
        deck = cd.BOSS_DECK() if boss else cd.RIVAL_DECK()
        mine = build_deck(self.data, boss)
        try:
            cardart.prefetch([c.name for c in mine] + [c.name for c in deck], limit=80)
        except Exception:
            pass
        result = battle.run_duel(self.logic, self.fonts, mine, name, deck)
        if result is None:
            self.running = False
            return
        if result:
            gain = 500 if boss else (200 + random.randint(0, 100))
            self.data["wins"] += 1
            self.data["coins"] += gain
            write_save(self.data)
            if boss:
                self.show_text("击败了决斗王！获得 %d 金币。你就是新的传说！" % gain)
            else:
                self.show_text("决斗胜利！获得 %d 金币。" % gain)
        else:
            self.show_text("决斗失败……调整卡组再来一次吧。")

    def shop_stock(self):
        """货架：基础卡常驻 + 按胜场解锁星级从全卡池随机"""
        tier = min(12, 4 + self.data.get("wins", 0) // 2)
        pool = [n for n in cd.MONSTER_LIST if cd.MON_INFO[n]["star"] <= tier]
        rng = random.Random()
        picks = rng.sample(pool, min(6, len(pool))) if pool else []
        names = SHOP_BASE + picks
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
                    txt = "%s [魔法]" % c.name[:8]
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
                    pic = sprites.spell_sprite_big(sel.effect)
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
                deck_now = build_deck(self.data)
                if len(deck_now) >= MAX_DECK:
                    self.show_text("卡组已满 %d 张，先精简再加卡。" % MAX_DECK)
                    continue
                same = sum(1 for x in deck_now if x.name == c.name)
                if same >= 3:
                    self.show_text("%s 已达 3 张上限。" % c.name)
                    continue
                if self.data["coins"] >= price:
                    self.data["coins"] -= price
                    self.data["extra"].append(c.name)
                    write_save(self.data)
                    self.show_text("买下 %s，已加入卡组。" % c.name)
                else:
                    self.show_text("金币不足，还差 %d。" % (price - self.data["coins"]))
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
                        ("攻%d/防%d" % (c.atk, c.df)) if c.kind == "怪兽" else "[魔法]"),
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
        cache = {}
        ri = 0
        idx = 0
        while True:
            race = races[ri]
            if race not in cache:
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
                info = cd.MON_INFO[n]
                on = (i == idx)
                if on:
                    self.logic.fill((44, 66, 104), (10, y - 2, 296, 18))
                txt = "%s %d/%d %s·%s" % (n[:9], info["atk"], info["df"], info["star"], info["attr"])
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
                info = cd.MON_INFO[sel]
                try:
                    img = pygame.transform.scale(sprites.monster_sprite_big(sel), (96, 96))
                    self.logic.blit(img, (LOGIC_W - 118, 54))
                except Exception:
                    pass
                battle._text(self.logic, self.fonts[1], sel[:8], LOGIC_W - 128, 158, C_GOLD)
                battle._text(self.logic, self.fonts[2], "%s %s %d星" % (info["race"], info["attr"], info["star"]),
                             LOGIC_W - 128, 178, (200, 208, 224))
                battle._text(self.logic, self.fonts[2], "攻%d 防%d" % (info["atk"], info["df"]),
                             LOGIC_W - 128, 194, C_TEXT)
                desc = info["desc"]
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
                            if sel == "查看卡组":
                                self.open_deck()
                            elif sel == "卡牌图鉴":
                                self.open_codex()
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
                        n = self.npc_here()
                        if n:
                            self.show_text("%s：%s" % (n["name"], n["line"]))
                            self.start_duel(n["name"], n["deck"], False)
                        else:
                            ev_name = EVENTS.get((self.px, self.py))
                            if ev_name == "shop":
                                self.open_shop()
                            elif ev_name == "inn":
                                self.open_inn()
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
        return {
            "G": "草丛沙沙作响……随时可能遇到决斗者。",
            "T": "一棵大树。",
            "#": "墙壁。",
            "S": "卡店，门口按回车进入。",
            "H": "旅馆，门口按回车进入。",
            "B": "决斗王的城堡。",
        }.get(ch, "空旷的广场。往草地走走吧。")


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
    game.show_text("欢迎来到决斗之镇！方向键移动，到蓝顶房子前按回车进卡店，"
                   "红顶房子是旅馆，草地会遇到决斗者，城堡里是决斗王。")
    game.run()


if __name__ == "__main__":
    main()

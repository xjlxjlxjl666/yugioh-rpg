# -*- coding: utf-8 -*-
"""游戏王单机 RPG —— 主程序（GBA 绿宝石风格探索 + Master Duel 式战斗）

操作：
  方向键 / WASD  移动
  回车 / 空格    对话确认
  ESC            打开菜单（卡组 / 存读档 / 离开）
"""
import math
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
import cover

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

# 走路手感：一格滑行时长（毫秒）。匀速补间 + 帧间时间结转，速度恒定不断线：
# 一格走完后，这一帧多出来的时间会结转进下一格，不会每格一顿；
# 起步也没有加速斜坡，按住方向键就是一条均匀的滑行。
MOVE_MS = 138.0
ACCEL_MS = 90.0          # 起步加速斜坡：约 0.09 秒内到全速
NPC_MS = 340.0           # NPC 走一格的时间


def _ease(t):
    """软缓动曲线（smoothstep）。仅在需要"起步/收尾"过渡的地方使用；
    逐格移动主路径已改为匀速，避免每格一次加减速造成的顿挫。"""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return t * t * (3.0 - 2.0 * t)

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
        try:
            pygame.display.set_icon(cover.icon_surface(64))
        except Exception:
            pass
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
        # ---- 平滑移动（火红叶绿式补间） ----
        self.mv = None          # {"tx","ty"} 当前正在滑向的目标格
        self.fx = self.px * TILE   # 连续像素坐标：跨格累积，取整只在绘制时做一次
        self.fy = self.py * TILE
        self.hold = (0, 0)      # 当前按住的方向，供同帧接手下一格
        self.walk_phase = 0     # 0 站立 / 1 左脚 / 2 右脚
        self.footstep = 0.0     # 走路动画累计时间（毫秒），用于选帧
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
    def pixel_pos(self):
        """主角在本区域的连续像素坐标。

        关键：这是"跨格累积"的连续坐标，不是每格重新插值。
        每帧位移恒为 dt*TILE/MOVE_MS（60fps 下 4.04px），只在最后取整一次，
        所以位移序列是 4,4,4,4,4,4,4,5 这种均匀分布，
        不会出现旧实现的 1px→7px 突跳（那正是顿挫感的来源）。
        """
        if getattr(self, "mv", None) is None:
            # 静止时严格锁定在格位，镜头一像素都不动
            self.fx = self.px * TILE
            self.fy = self.py * TILE
        return int(round(self.fx)), int(round(self.fy))

    def cam(self):
        """镜头：只跟着"真实的位移"走。

        pixel_pos() 在静止时就是格位、滑行时是匀速插值，所以站着不动时镜头
        一动都不动；走路时镜头与脚步同速平移，不会被人物的换气/起伏带得发抖。
        """
        ppx, ppy = self.pixel_pos()
        cx = ppx + TILE // 2 - LOGIC_W // 2
        cy = ppy + TILE // 2 - LOGIC_H // 2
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
        # 4) 门口标识：悬一块小牌子 + 地面呼吸光，按用途换图案（卡店/旅馆/民居/道馆/门槛）
        self.draw_gate_marks(s, cx, cy)
        # 5) NPC：按身份取外观包，按 face 取方向，脚下软影 + 两帧换气
        now_ms = pygame.time.get_ticks()
        for n in NPCS:
            pack = self.npc_frames.get(n.get("look") or "hero")
            if not pack:
                pack = self.npc_frames.get("hero") or {}
            st = n.get("st")
            face = (st or {}).get("face") or n.get("face") or "down"
            frames = pack.get(face) or pack.get("down") or []
            if not frames:
                continue
            ox = oy = 0.0
            if st:
                t = max(0.0, min(1.0, st["t"]))
                ox = (st["tx"] - st["fx"]) * TILE * t
                oy = (st["ty"] - st["fy"]) * TILE * t
                idx = 1 if int(t * 4) % 2 == 0 else 0
                img = frames[min(idx, len(frames) - 1)]
            else:
                img = frames[(now_ms // 620) % len(frames)]
            nx = int(round(n["x"] * TILE + ox)) - cx
            ny = int(round(n["y"] * TILE + oy)) - cy
            sh_w = 16
            shd = pygame.Surface((sh_w, 6), pygame.SRCALPHA)
            pygame.draw.ellipse(shd, (16, 30, 20, 98), pygame.Rect(0, 0, sh_w, 6))
            s.blit(shd, (nx + (TILE - sh_w) // 2, ny + TILE - 5))
            iw, ih = img.get_size()
            s.blit(img, (nx + (TILE - iw) // 2, ny + TILE - ih + 2))
        # 6) 玩家：脚下软影 + 站立/行走帧（火红叶绿式两拍步态，滑行中随时插值）
        ppx, ppy = self.pixel_pos()
        pxs = ppx - cx
        pys = ppy - cy
        frames = self.player_frames.get(self.facing) or self.player_frames["down"]
        mv_state = getattr(self, "mv", None)
        phase = getattr(self, "walk_phase", 0)
        moving = mv_state is not None
        idx = 0
        if moving:
            idx = 1 if phase != 2 else 2
        idx = min(idx, len(frames) - 1)
        img = frames[idx]
        sh_w = 20 if not moving else 18
        shadow = pygame.Surface((sh_w, 7), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (16, 30, 20, 104), pygame.Rect(0, 0, sh_w, 7))
        s.blit(shadow, (pxs + (TILE - sh_w) // 2, pys + TILE - 6))
        stand = gfx.base_of(self.tile_at(self.px, self.py))
        if stand in (",", ".", "G") and moving:
            t_now = pygame.time.get_ticks()
            dust = (226, 212, 172) if stand == "." else ((112, 182, 104) if stand == "," else (72, 138, 76))
            for i in range(3):
                if (t_now // 150 + i) % 3 == 0:
                    pygame.draw.rect(s, dust, pygame.Rect(pxs + 8 + i * 6, pys + 28 + (i % 2), 2, 1))
        # 人物本身不再整像素上下跳：抬脚交给帧里的腿部动作，
        # 否则人会相对地面一上一下，看起来像镜头在抖。
        sw, sh = img.get_size()
        s.blit(img, (pxs + (TILE - sw) // 2, pys + TILE - sh + 2))
        # 6.5) 室内光影：墙根压暗 + 窗口洒在地上的暖光 + 屏幕四角环境暗
        if world.area(AREA_ID).get("indoor"):
            s.blit(self.indoor_overlay(), (-cx, -cy))
            s.blit(self.indoor_light(), (0, 0))
        # 7) 顶部 HUD：GBA 风渐变条 + 双线边框 + 8 枚徽章指示灯 + 阴影字
        s.fill((8, 12, 24), (0, 0, LOGIC_W, 20))
        for i in range(18):
            s.fill((12 + i, 18 + i, 36 + int(i * 1.6)), (0, i, LOGIC_W, 1))
        s.fill((96, 124, 168), (0, 17, LOGIC_W, 1))
        s.fill(C_GOLD, (0, 18, LOGIC_W, 1))
        s.fill((40, 52, 78), (0, 19, LOGIC_W, 1))
        badges = current_badges(self.data)
        for i in range(8):
            bx = 7 + i * 9
            by = 9
            if i < len(badges):
                pygame.draw.polygon(s, C_GOLD, ((bx, by - 4), (bx + 4, by), (bx, by + 4), (bx - 4, by)))
                pygame.draw.polygon(s, (255, 246, 196), ((bx, by - 3), (bx + 2, by), (bx, by + 1), (bx - 2, by)))
                pygame.draw.polygon(s, (168, 122, 30), ((bx, by - 4), (bx + 4, by), (bx, by + 4), (bx - 4, by)), 1)
            else:
                pygame.draw.polygon(s, (52, 62, 88), ((bx, by - 4), (bx + 4, by), (bx, by + 4), (bx - 4, by)))
                pygame.draw.polygon(s, (78, 92, 122), ((bx, by - 4), (bx + 4, by), (bx, by + 4), (bx - 4, by)), 1)
        hud = [("徽章 %d/8" % len(badges), 84, C_GOLD),
               ("金币 %d" % self.data["coins"], 148, (255, 232, 150)),
               ("胜场 %d" % self.data["wins"], 214, (198, 236, 255)),
               (world.area(AREA_ID)["name"], 272, (206, 230, 250)),
               ("ESC 菜单", LOGIC_W - 66, (156, 170, 194))]
        for txt, tx, col in hud:
            battle._text(s, self.fonts[2], txt, tx + 1, 4, (6, 8, 16))
            battle._text(s, self.fonts[2], txt, tx, 3, col)
        if self.flash > 0:
            veil = pygame.Surface((LOGIC_W, LOGIC_H), pygame.SRCALPHA)
            veil.fill((255, 255, 255, min(180, self.flash * 14)))
            s.blit(veil, (0, 0))

    def indoor_overlay(self):
        """室内光影层（世界尺寸）：沿墙根压暗交代纵深，窗外光斜着落在地板上。"""
        cache = getattr(self, "_ovl_cache", None)
        if cache is not None and cache[0] == AREA_ID:
            return cache[1]
        rows = MAP_ROWS
        h, w = len(rows), len(rows[0])
        surf = pygame.Surface((w * TILE, h * TILE), pygame.SRCALPHA)
        walls = set("WNIJ") | set("#TFSHMYCB")
        floors = set("uKUR")
        for r in range(h):
            for c in range(w):
                ch = rows[r][c]
                if ch == "I":
                    for k in range(3):
                        a = 44 - k * 14
                        if a <= 0:
                            continue
                        wd = 26 - k * 7
                        gx = c * TILE + (TILE - wd) // 2
                        gy = (r + 1 + k) * TILE
                        for yy in range(TILE):
                            aa = int(a * (1 - yy / float(TILE)) ** 1.6)
                            if aa > 0:
                                surf.fill((255, 240, 198, aa), (gx, gy + yy, wd, 1))
                    continue
                if ch not in floors:
                    continue
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    nr, nc = r + dy, c + dx
                    if not (0 <= nr < h and 0 <= nc < w):
                        continue
                    if rows[nr][nc] not in walls:
                        continue
                    # 墙根阴影：八层渐隐，最外两层隔点填充，边界化开不生硬
                    for d, aa in enumerate((46, 40, 33, 26, 19, 13, 8, 4)):
                        if aa <= 0:
                            continue
                        if dy == -1:
                            box = pygame.Rect(c * TILE, r * TILE + d, TILE, 1)
                        elif dy == 1:
                            box = pygame.Rect(c * TILE, r * TILE + TILE - 1 - d, TILE, 1)
                        elif dx == -1:
                            box = pygame.Rect(c * TILE + d, r * TILE, 1, TILE)
                        else:
                            box = pygame.Rect(c * TILE + TILE - 1 - d, r * TILE, 1, TILE)
                        if d < 6:
                            surf.fill((24, 18, 12, aa), box)
                        elif box.w == 1:
                            for yy in range(box.y, box.y + box.h, 2):
                                surf.fill((24, 18, 12, aa), pygame.Rect(box.x, yy, 1, 1))
                        else:
                            for xx in range(box.x, box.x + box.w, 2):
                                surf.fill((24, 18, 12, aa), pygame.Rect(xx, box.y, 1, 1))
        self._ovl_cache = (AREA_ID, surf)
        return surf

    def indoor_light(self):
        """室内光层：中心偏上的暖光 + 四周渐暗，模拟窗口洒进来的光。"""
        cache = getattr(self, "_light_cache", None)
        if cache is not None:
            return cache
        w, h = LOGIC_W, LOGIC_H
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        cx, cy = w * 0.5, h * 0.40
        for y in range(0, h, 2):
            for x in range(0, w, 2):
                d = (((x - cx) / (w * 0.62)) ** 2 + ((y - cy) / (h * 0.72)) ** 2) ** 0.5
                k = max(0.0, min(1.0, (d - 0.55) / 0.90))
                a = int(k * k * 46)
                if a > 0:
                    pygame.draw.rect(surf, (16, 14, 26, a), pygame.Rect(x, y, 2, 2))
                if d < 0.55:
                    glm = int((0.55 - d) * 20)
                    if glm > 0:
                        pygame.draw.rect(surf, (255, 240, 198, glm), pygame.Rect(x, y, 2, 2))
        self._light_cache = surf
        return surf

    DOOR_ICON = (("shop", "card"), ("inn", "bed"), ("house", "door"),
                 ("gym", "badge"), ("champion", "crown"), ("boss", "star"))

    def draw_gate_marks(self, s, cx, cy):
        now = pygame.time.get_ticks()
        pulse = 0.5 + 0.5 * math.sin(now / 430.0)
        for (ex, ey), ev in EVENTS.items():
            name = str(ev)
            if name.startswith("look:"):
                continue
            x, y = ex * TILE - cx, ey * TILE - cy
            if x < -TILE or y < -TILE or x > LOGIC_W or y > LOGIC_H:
                continue
            icon = "door"
            for key, ic in self.DOOR_ICON:
                if name.startswith(key):
                    icon = ic
                    break
            self._door_plate(s, x, y, icon, pulse)
        for e in (world.area(AREA_ID).get("exits") or []):
            if e.get("door"):
                continue                     # 屋门已由门牌表示
            if e["to"] in world.INDOOR:
                continue
            ex, ey = e["at"]
            x, y = ex * TILE - cx, ey * TILE - cy
            if -TILE < x < LOGIC_W and -TILE < y < LOGIC_H:
                self._door_plate(s, x, y, "exit", pulse)

    def _door_plate(self, s, x, y, icon, pulse):
        """一格门口的小牌子：底光 + 圆角牌 + 图案"""
        warm = icon != "exit"
        base_col = (255, 226, 140) if warm else (130, 214, 250)
        # 门口光柱：从门里往上散开，隔着半个屏幕也看得见这儿有门
        beam = pygame.Surface((TILE, 24), pygame.SRCALPHA)
        ba = int(46 + 34 * pulse)
        for i in range(24):
            ww = int(16 + i * 0.6)
            a = ba - i
            if a > 0:
                beam.fill(base_col + (a,), (TILE // 2 - ww // 2, 23 - i, ww, 1))
        s.blit(beam, (x, y - 16))
        # 地面光环 + 门前台阶
        glow = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        rw = int(11 + 2 * pulse)
        rh = int(5 + 1.6 * pulse)
        ga = int(96 + 60 * pulse)
        pygame.draw.ellipse(glow, base_col + (ga,),
                            pygame.Rect(TILE // 2 - rw, TILE - 9 - rh, rw * 2, rh * 2))
        pygame.draw.ellipse(glow, base_col + (max(0, ga - 26),),
                            pygame.Rect(TILE // 2 - rw + 3, TILE - 9 - rh + 2, (rw - 3) * 2, (rh - 1) * 2))
        s.blit(glow, (x, y))
        pw, ph = 15, 12
        bx, by = x + (TILE - pw) // 2, y - 7
        sh = pygame.Surface((pw + 3, ph + 3), pygame.SRCALPHA)
        pygame.draw.rect(sh, (8, 12, 22, 110), pygame.Rect(0, 0, pw + 3, ph + 3), border_radius=4)
        s.blit(sh, (bx - 1, by))
        pygame.draw.rect(s, (26, 34, 54), pygame.Rect(bx, by, pw, ph), border_radius=3)
        pygame.draw.rect(s, (92, 112, 148), pygame.Rect(bx, by, pw, ph), 1, border_radius=3)
        edge = (238, 206, 122) if warm else (146, 216, 250)
        pygame.draw.rect(s, edge, pygame.Rect(bx + 1, by + 1, pw - 2, ph - 2), 1, border_radius=2)
        if pulse > 0.62:                     # 呼吸高光：牌子自己会亮一下
            hi = (255, 246, 200) if warm else (206, 244, 255)
            pygame.draw.rect(s, hi, pygame.Rect(bx + 2, by + 2, pw - 4, 1))
        if icon == "card":
            pygame.draw.rect(s, (240, 246, 255), pygame.Rect(bx + 4, by + 3, 7, 7))
            pygame.draw.rect(s, (86, 128, 190), pygame.Rect(bx + 5, by + 4, 5, 2))
            pygame.draw.rect(s, (150, 190, 230), pygame.Rect(bx + 5, by + 7, 3, 2))
        elif icon == "bed":
            pygame.draw.rect(s, (232, 240, 252), pygame.Rect(bx + 3, by + 6, 9, 3))
            pygame.draw.rect(s, (150, 186, 228), pygame.Rect(bx + 3, by + 4, 4, 2))
            pygame.draw.rect(s, (238, 206, 122), pygame.Rect(bx + 3, by + 9, 9, 1))
        elif icon == "door":
            pygame.draw.rect(s, (206, 154, 96), pygame.Rect(bx + 5, by + 3, 6, 7))
            pygame.draw.rect(s, (128, 86, 48), pygame.Rect(bx + 5, by + 3, 6, 7), 1)
            pygame.draw.rect(s, (248, 226, 150), pygame.Rect(bx + 9, by + 6, 1, 1))
        elif icon == "badge":
            pygame.draw.polygon(s, (250, 220, 130), [(bx + 7, by + 2), (bx + 11, by + 6),
                                                     (bx + 7, by + 10), (bx + 3, by + 6)])
            pygame.draw.polygon(s, (150, 110, 40), [(bx + 7, by + 3), (bx + 10, by + 6),
                                                    (bx + 7, by + 9), (bx + 4, by + 6)], 1)
        elif icon == "crown":
            pygame.draw.polygon(s, (250, 214, 110), [(bx + 3, by + 9), (bx + 3, by + 4),
                                                     (bx + 6, by + 7), (bx + 7, by + 3),
                                                     (bx + 9, by + 7), (bx + 12, by + 4),
                                                     (bx + 12, by + 9)])
        elif icon == "star":
            pygame.draw.polygon(s, (250, 226, 140), [(bx + 7, by + 2), (bx + 9, by + 5),
                                                     (bx + 12, by + 6), (bx + 9, by + 8),
                                                     (bx + 10, by + 11), (bx + 7, by + 9),
                                                     (bx + 4, by + 11), (bx + 5, by + 8),
                                                     (bx + 2, by + 6), (bx + 5, by + 5)])
        else:   # exit：向下的门洞箭头
            pygame.draw.rect(s, (20, 30, 48), pygame.Rect(bx + 4, by + 2, 7, 3))
            pygame.draw.polygon(s, (150, 220, 252), [(bx + 4, by + 6), (bx + 11, by + 6),
                                                     (bx + 7.5, by + 10)])

    def draw_door_hint(self):
        """站在门口时的底部提示条"""
        if self.msg or self.menu_open:
            return
        dl = self.door_link()
        if not dl:
            return
        s = self.logic
        f2 = self.fonts[2]
        txt = "%s：%s" % ("回车 出屋" if world.area(AREA_ID).get("indoor") else "回车 进屋", dl["name"])
        tw, th = f2.size(txt)
        w, h = tw + 40, 24
        x, y = (LOGIC_W - w) // 2, LOGIC_H - h - 8
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 380.0)
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (12, 18, 32, 214), pygame.Rect(0, 0, w, h), border_radius=6)
        s.blit(panel, (x, y))
        pygame.draw.rect(s, (110, 132, 170), pygame.Rect(x, y, w, h), 1, border_radius=6)
        pygame.draw.rect(s, (int(150 + 90 * pulse), int(198 + 50 * pulse), 252),
                         pygame.Rect(x + 1, y + 1, w - 2, 1))
        pygame.draw.rect(s, (206, 156, 98), pygame.Rect(x + 10, y + 7, 11, 11), border_radius=2)
        pygame.draw.rect(s, (128, 84, 46), pygame.Rect(x + 10, y + 7, 11, 11), 1, border_radius=2)
        pygame.draw.rect(s, (250, 228, 154), pygame.Rect(x + 18, y + 12, 2, 2))
        battle._text(s, f2, txt, x + 27, y + 6, (250, 242, 212))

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
        battle._text(s, f2, "回车继续", LOGIC_W - 70, y + h - 14, C_GOLD)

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
                pygame.draw.rect(s, C_GOLD, (x + 10, yy - 2, w - 20, 18), 1)
            battle._text(s, self.fonts[1], ("> " if on else "  ") + it, x + 16, yy, C_TEXT if not on else C_GOLD)
            yy += 24

    def present(self):
        disp = pygame.display.get_surface()
        disp.blit(pygame.transform.scale(self.logic, (WIN_W, WIN_H)), (0, 0))
        pygame.display.flip()

    def render(self):
        self.draw_map()
        self.draw_door_hint()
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

    def door_link(self):
        """脚下或面朝一格若是可进入的门，返回 {to,x,y,need,name}"""
        d = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}
        dx, dy = d.get(self.facing, (0, 1))
        for qx, qy in ((self.px, self.py), (self.px + dx, self.py + dy)):
            hit = world.door_at(AREA_ID, qx, qy)
            if hit:
                lk = world.exit_at(AREA_ID, qx, qy)
                need = lk[3] if lk else 0
                return {"to": hit[0], "x": hit[1], "y": hit[2],
                        "need": need, "name": world.door_name(hit[0])}
        return None

    def event_here(self):
        """先看脚下，再看面朝的那一格：柜台、货架、招牌都可以"对着"看。"""
        name = EVENTS.get((self.px, self.py))
        if name:
            return name
        d = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}
        dx, dy = d.get(self.facing, (0, 1))
        return EVENTS.get((self.px + dx, self.py + dy))

    def do_event(self, ev_name):
        """事件分发：观察类事件给一段文字，功能类事件开对应界面。"""
        if not ev_name:
            self.show_text(self.tile_hint())
            return
        if ev_name.startswith("look:"):
            self.show_text(world.look_text(ev_name.split(":", 1)[1]))
            return
        if ev_name == "shop":
            self.open_shop()
            return
        if ev_name == "inn":
            self.open_inn()
            return
        if ev_name.startswith("house:"):
            self.show_text("门是虚掩着的，屋里有说话声。站到门口按回车推门进去。")
            return
        if ev_name.startswith("gym:"):
            self._enter_gym(int(ev_name.split(":")[1]))
            return
        if ev_name == "champion":
            self._challenge_champion()
            return
        if ev_name == "boss":
            self.show_text("决斗王的城堡。挑战最强决斗者，准备好了吗？")
            self.start_duel("决斗王", "BOSS", True)
            return
        self.show_text(self.tile_hint())

    def can_step(self, dx, dy):
        """目标格能不能踏入：返回 (ok, 地形字符, 出口链接)。"""
        nx, ny = self.px + dx, self.py + dy
        ch = self.tile_at(nx, ny)
        if ch in SOLID:
            return False, ch, None
        for n in NPCS:
            if n["x"] == nx and n["y"] == ny:
                return False, ch, None
            st = n.get("st")
            if st and st["tx"] == nx and st["ty"] == ny:
                return False, ch, None
        return True, ch, world.exit_at(AREA_ID, nx, ny)

    def enter_area(self, to_area, tx, ty):
        """跨区域：不做滑行，直接落到新区域出生点（避免滑过地图边缘）。"""
        set_area(self.data, to_area, (tx, ty))
        self.gate = None
        self.px, self.py = self.data["x"], self.data["y"]
        self.mv = None
        self.fx, self.fy = self.px * TILE, self.py * TILE
        self.walk_phase = 0
        self.step += 1
        self.steps_since_enc = 0
        write_save(self.data)
        self.say(world.enter_text(to_area))

    def start_step(self, dx, dy):
        """开始一格的滑行（真机主循环调用）。返回是否成功起步。"""
        self.facing = "down" if dy > 0 else ("up" if dy < 0 else ("left" if dx < 0 else "right"))
        ok, ch, link = self.can_step(dx, dy)
        if not ok:
            return False
        if link is not None:
            to_area, tx, ty, need = link[0], link[1], link[2], link[3]
            is_door = bool(link[4]) if len(link) > 4 else False
            have = len(current_badges(self.data))
            if need and have < need:
                self.say(world.need_text(need, have))
                return False
            if is_door:
                # 屋子不是踩上去就进：先站到门口的台阶，按回车才推门
                self.gate = (to_area, tx, ty)
            else:
                self.enter_area(to_area, tx, ty)
                return True
        # 连续坐标以当前实际像素位置为基准：跨格时不停顿、不重置
        if getattr(self, "fx", None) is None:
            self.fx, self.fy = self.px * TILE, self.py * TILE
        self.mv = {"tx": self.px + dx, "ty": self.py + dy}
        self.walk_phase = 1
        return True

    def finish_step(self):
        """一格滑行结束：落位、写存档坐标、步数 +1（遇敌由主循环判定）。"""
        mv = getattr(self, "mv", None)
        self.mv = None
        if not mv:
            return
        self.px, self.py = mv["tx"], mv["ty"]
        self.fx, self.fy = self.px * TILE, self.py * TILE
        self.data["x"], self.data["y"] = self.px, self.py
        self.step += 1
        self.walk_phase = 0

    def update_movement(self, dt_ms, hold=None):
        """每帧按"距离"推进，而不是每格重新计时。

        budget 是本帧可走的像素数（dt*TILE/MOVE_MS）。走完一格还有剩，就在同一帧
        接着走下一格，所以连续行走时速度恒定、格子边界没有停顿。
        返回 True 表示这一帧至少走完了一格（主循环据此判定遇敌）。
        """
        if hold is None:
            hold = getattr(self, "hold", (0, 0))
        if dt_ms > 60:                 # 卡帧兜底：不要因为掉帧一下滑好几格
            dt_ms = 60
        dt_ms = float(dt_ms)
        speed = TILE / MOVE_MS         # 像素/毫秒
        # 起步给一段极短的加速斜坡：按住方向键的第一格从 45% 速度平滑升到全速，
        # 之后连续走时不再有速度变化，所以既没有"顿一下"，也不会一按就窜出去。
        holding = bool(hold[0] or hold[1])
        if holding and getattr(self, "mv", None) is None:
            self.spd = min(speed, getattr(self, "spd", speed) +
                           speed * dt_ms / ACCEL_MS)
        else:
            self.spd = speed
        budget = dt_ms * self.spd
        done_any = False
        guard = 0
        while budget > 0.0001 and guard < 4:
            guard += 1
            if getattr(self, "mv", None) is None:
                dx, dy = hold
                if not (dx or dy):
                    break
                if not self.start_step(dx, dy):
                    break
                if getattr(self, "mv", None) is None:   # 跨区域了，本帧到此为止
                    break
                self.walk_phase = 1
            mv = self.mv
            gx, gy = mv["tx"] * TILE, mv["ty"] * TILE
            rem_x, rem_y = gx - self.fx, gy - self.fy
            need = abs(rem_x) + abs(rem_y)
            if need <= budget:
                self.fx, self.fy = float(gx), float(gy)
                budget -= need
                self.finish_step()
                done_any = True
                continue
            # 本帧走不完：按剩余距离推进（同一轴，不会斜走）
            if rem_x > 0:
                self.fx += min(budget, rem_x)
            elif rem_x < 0:
                self.fx -= min(budget, -rem_x)
            if rem_y > 0:
                self.fy += min(budget, rem_y)
            elif rem_y < 0:
                self.fy -= min(budget, -rem_y)
            budget = 0.0
        self.footstep += dt_ms
        mv = getattr(self, "mv", None)
        if mv is not None:
            # 两拍步态：直接由"格内进度"决定换脚，和位移严格同步，
            # 不会因为掉帧或加速斜坡把步子和脚步错开。
            need = (abs(mv["tx"] * TILE - self.fx) +
                    abs(mv["ty"] * TILE - self.fy))
            t = max(0.0, min(1.0, 1.0 - need / float(TILE)))
            self.walk_phase = 1 if t < 0.5 else 2
        else:
            self.walk_phase = 0
            self.spd = TILE / MOVE_MS
        return done_any

    def try_move(self, dx, dy):
        """兼容接口：立刻走完一整格（自检脚本与事件逻辑都直接调它）。
        真机走的是 start_step + update_movement 的补间路径。"""
        if not self.start_step(dx, dy):
            return False
        if getattr(self, "mv", None) is not None:
            self.finish_step()
        return True

    def update_npcs(self, dt_ms):
        """NPC 自主行动：想一会儿，然后换个方向或走一格（最多离出生点两格）。
        走位时长 NPC_MS，和玩家的补间一样是连续的，看起来像在溜达而不是瞬移。"""
        if dt_ms > 60:
            dt_ms = 60
        dt_ms = float(dt_ms)
        px, py = self.px, self.py
        for n in NPCS:
            st = n.get("st")
            if st:
                st["t"] += dt_ms / NPC_MS
                if st["t"] >= 1.0:
                    n["x"], n["y"] = st["tx"], st["ty"]
                    n["face"] = st["face"]
                    n["st"] = None
                    n["think"] = 700 + random.randrange(1500)
                continue
            n["think"] = n.get("think", 600 + random.randrange(1800)) - dt_ms
            if n["think"] > 0:
                continue
            hx = n.get("hx", n["x"])
            hy = n.get("hy", n["y"])
            n["hx"], n["hy"] = hx, hy
            away = abs(n["x"] - hx) + abs(n["y"] - hy)
            if away >= 2 or random.random() < 0.45:
                # 站一会儿，顺便换个朝向
                n["face"] = random.choice(("down", "up", "left", "right"))
                n["think"] = 800 + random.randrange(1700)
                continue
            dirs = [("down", 0, 1), ("up", 0, -1), ("left", -1, 0), ("right", 1, 0)]
            random.shuffle(dirs)
            moved = False
            for face, dx, dy in dirs:
                tx, ty = n["x"] + dx, n["y"] + dy
                if tx < 1 or ty < 1 or tx >= MAP_W - 1 or ty >= MAP_H - 1:
                    continue
                ch = self.tile_at(tx, ty)
                if ch in SOLID:
                    continue
                if (tx, ty) == (px, py) or EVENTS.get((tx, ty)):
                    continue
                busy = False
                for o in NPCS:
                    if o is n:
                        continue
                    if (o["x"], o["y"]) == (tx, ty):
                        busy = True
                        break
                    ost = o.get("st")
                    if ost and (ost["tx"], ost["ty"]) == (tx, ty):
                        busy = True
                        break
                if busy:
                    continue
                n["st"] = {"fx": n["x"], "fy": n["y"], "tx": tx, "ty": ty,
                           "t": 0.0, "face": face}
                n["face"] = face
                moved = True
                break
            if not moved:
                n["face"] = random.choice(("down", "up", "left", "right"))
                n["think"] = 900 + random.randrange(1600)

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
            battle._text(self.logic, self.fonts[2], "上下选择  回车买下  R换货  ESC离开", 18, 32, (170, 180, 200))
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
        msg = "选一张卡按回车：卡组和卡仓 互搬"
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
            battle._text(s, f2, "上下选择  左右换栏  回车 加入/移除  S保存  ESC返回",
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
            battle._text(self.logic, self.fonts[2], "左右种族  上下翻看  ESC返回", 16, 30, (170, 180, 200))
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
        while self.running:
            dt = clock.tick(60)
            now = pygame.time.get_ticks()
            # 先采样方向键，再把"按住的方向"交给补间推进：
            # 走完一格当场在同一帧接手下一格，格子边界不留空帧
            keys = pygame.key.get_pressed()
            hx = hy = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                hx = -1
            elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                hx = 1
            elif keys[pygame.K_UP] or keys[pygame.K_w]:
                hy = -1
            elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
                hy = 1
            self.hold = (hx, hy) if not (self.msg or self.menu_open) else (0, 0)
            # 每帧推进滑行补间；走到位才结算这一步（遇敌、事件都在到位后判定）
            if not (self.msg or self.menu_open):
                if self.update_movement(dt, self.hold):
                    self.check_encounter()
                self.update_npcs(dt)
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
                        dl = self.door_link()
                        if n:
                            self.show_text("%s：%s" % (n["name"], n["line"]))
                            if n.get("deck"):
                                self.start_duel(n["name"], n["deck"], False)
                        elif dl:
                            have = len(current_badges(self.data))
                            if dl["need"] and have < dl["need"]:
                                self.show_text(world.need_text(dl["need"], have))
                            else:
                                self.enter_area(dl["to"], dl["x"], dl["y"])
                        else:
                            self.do_event(self.event_here())
            if not self.running or self.msg or self.menu_open:
                self.render()
                continue
            # 起步与接手都在 update_movement 里完成，这里只管画
            self.render()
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
            # ---- 室内
            "u": "木地板，走起来有一点吱呀声。",
            "K": "石砖地，扫得很干净。",
            "y": "门槛，跨过去就回到街上。",
            "W": "墙，靠着很凉。",
            "U": "地毯，脚感很软。",
            "t": "桌上摆着盘子、杯子和一支蜡烛。",
            "c": "一把木椅子，坐面被磨得发亮。",
            "V": "书架上塞满了卡册和图鉴。",
            "z": "床铺整理得很整齐，被子是蓝格子的。",
            "Z": "灶上的锅还热着，柴火噼啪响。",
            "Q": "柜台，台面上摆着卡包和收银盒。",
            "X": "抽屉柜，铜拉手上有一点灰。",
            "b": "木桶，桶盖上有水痕。",
            "x": "木箱，钉子有点生锈。",
            "i": "木牌上的字被雨水洗得发白。",
            "l": "长椅，坐一会儿再走吧。",
            "p": "路灯亮着暖黄的光。",
            "j": "一块大石头，爬不上去。",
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
    try:
        cover.play_cover(game.screen, pygame.time.Clock())
    except Exception:
        pass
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

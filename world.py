# -*- coding: utf-8 -*-

import random
"""多区域世界数据（绿宝石风格）：城镇 / 道路 / 森林 / 洞窟 / 冠军之路。

地图字符
    #  岩壁 / 边界（不可走）
    ,  草地
    G  深草（进草丛会遇敌）
    .  土路
    P  石板广场
    f  花丛（可走）
    =  木桥（可走）
    ~  水面（不可走）
    T  树（不可走）
    F  栅栏（不可走）
    S  卡店      H  旅馆      M  民居      Y  道馆
    C  冠军之门  B  旧城堡
    R  岩地（冠军之路）
    d  木栈道 / 码头（可走）
    o  石灯（不可走）  p 路灯  l 长椅  b 木桶  x 木箱  i 路牌  j 大石（均不可走）
    q  花丛  w  碎石  e  苔痕  h  草簇  m  蘑菇  n  碎瓦（均可走装饰）
    <  >  ^  v   区域出口（可走，踩上去即换区）

所有区域都由程序化绘制生成（见 tileset.py），不引入任何外部图片。
"""

AREA_W, AREA_H = 40, 20
START_AREA = "town_home"

SOLID = set("#TFSHMYCB~o") | set("blxjip")
EXIT_CHARS = ("<", ">", "^", "v")
GROUND_CHARS = set(",.GPf=Rd") | set(EXIT_CHARS)

# ---------------------------------------------------------------- 8 个道馆
GYMS = [
    {"id": 1, "badge": "岩石徽章", "leader": "岩壁的洛克", "area": "town_home",
     "door": (11, 10), "power": 1, "color": (176, 132, 88),
     "line": "我的怪兽硬得像岩层，你挖得动吗？"},
    {"id": 2, "badge": "水纹徽章", "leader": "湖心的美奈", "area": "town_lake",
     "door": (22, 10), "power": 2, "color": (96, 168, 232),
     "line": "湖水会吞掉所有轻率的挑战者。"},
    {"id": 3, "badge": "森罗徽章", "leader": "林间的千岁", "area": "forest",
     "door": (26, 12), "power": 3, "color": (104, 192, 120),
     "line": "森林的每一步都在我的计算里。"},
    {"id": 4, "badge": "岩窟徽章", "leader": "洞窟的加罗", "area": "cave",
     "door": (30, 10), "power": 4, "color": (154, 138, 116),
     "line": "洞里没有退路，只有胜负。"},
    {"id": 5, "badge": "疾风徽章", "leader": "山风的隼", "area": "town_peak",
     "door": (10, 10), "power": 5, "color": (150, 214, 240),
     "line": "追得上我的速度再说吧！"},
    {"id": 6, "badge": "烈焰徽章", "leader": "熔岩的炎司", "area": "town_peak",
     "door": (28, 10), "power": 6, "color": (232, 120, 88),
     "line": "烧起来吧，别让我失望。"},
    {"id": 7, "badge": "幻影徽章", "leader": "幻惑的夜见", "area": "gate",
     "door": (10, 10), "power": 7, "color": (168, 124, 216),
     "line": "你确定你看到的，是我的真身？"},
    {"id": 8, "badge": "王者徽章", "leader": "关卡的皋月", "area": "gate",
     "door": (28, 10), "power": 8, "color": (240, 200, 96),
     "line": "最后一枚徽章，就在我手里。"},
]
GYM_BY_ID = {g["id"]: g for g in GYMS}
GYM_BY_DOOR = {(g["area"], g["door"][0], g["door"][1]): g for g in GYMS}
BADGE_NAMES = [g["badge"] for g in GYMS]

# 区域解锁门槛：进入某区域需要几枚徽章
GATE_RULES = {
    "cave": 3,             # 洞窟：3 枚
    "town_peak": 4,        # 山顶镇：4 枚
    "gate": 6,             # 关卡镇：6 枚
    "champion_road": 8,    # 冠军之路：8 枚
}


# ---------------------------------------------------------------- 基础绘制工具
def _canvas(w, h, fill=","):
    return [[fill for _ in range(w)] for _ in range(h)]


def _border(g, ch="#"):
    h, w = len(g), len(g[0])
    for x in range(w):
        g[0][x] = ch
        g[h - 1][x] = ch
    for y in range(h):
        g[y][0] = ch
        g[y][w - 1] = ch


def _rect(g, x0, y0, x1, y1, ch):
    h, w = len(g), len(g[0])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            g[y][x] = ch


def _put(g, cells, ch):
    h, w = len(g), len(g[0])
    for (x, y) in cells:
        if 0 <= y < h and 0 <= x < w:
            g[y][x] = ch


def _rows(g):
    return ["".join(r) for r in g]


def _exits(items):
    """items: [(x, y, to_area, tx, ty, need), ...]"""
    out = []
    for it in items:
        x, y, to_area, tx, ty = it[0], it[1], it[2], it[3], it[4]
        need = it[5] if len(it) > 5 else 0
        out.append({"at": (x, y), "to": to_area, "pos": (tx, ty), "need": need})
    return out


def _clear_water_objs(g):
    """清理误落在水面中央的树/花（四邻皆水），恢复成水面"""
    h, w = len(g), len(g[0])
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if g[y][x] not in ("T", "f"):
                continue
            n = (g[y - 1][x], g[y + 1][x], g[y][x - 1], g[y][x + 1])
            if all(c == "~" for c in n):
                g[y][x] = "~"


def _prune_orphans(g):
    """连通性兜底：若新撒的不可走道具切断了草地，把挡路的那件道具换回可走装饰。"""
    h, w = len(g), len(g[0])
    DECO_ANY = set("blxjip")
    REPL = {"b": "w", "x": "w", "l": "e", "p": "e", "i": "w", "j": "n"}

    def walk(x, y):
        return g[y][x] not in SOLID

    def comps():
        seen = set()
        out = []
        for y in range(h):
            for x in range(w):
                if (x, y) in seen or not walk(x, y):
                    continue
                comp = set()
                q = [(x, y)]
                seen.add((x, y))
                while q:
                    cx, cy = q.pop()
                    comp.add((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                                and walk(nx, ny):
                            seen.add((nx, ny))
                            q.append((nx, ny))
                out.append(comp)
        return out

    for _ in range(80):
        cs = comps()
        if len(cs) <= 1:
            return
        cs.sort(key=len, reverse=True)
        opened = False
        for comp in cs[1:]:
            for (x, y) in comp:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and g[ny][nx] in DECO_ANY:
                        g[ny][nx] = REPL.get(g[ny][nx], ",")
                        opened = True
                        break
                if opened:
                    break
            if opened:
                break
        if not opened:
            for comp in cs[1:]:
                for (x, y) in comp:
                    g[y][x] = "#"
            return


def _decorate(g, name, events, npcs, exits):
    """在可走地面上撒装饰、在草地与广场周边布置物件：
    草簇 / 花丛 / 碎石 / 苔痕 / 蘑菇（可走），树 / 栅栏 / 路灯 / 长椅 / 木桶 / 木箱 /
    路牌 / 大石（不可走）。全部靠程序化规则生成，最后做连通性兜底，保证不挡路。"""
    h, w = len(g), len(g[0])
    rng = random.Random(sum(ord(c) for c in name) * 7919 + 13)
    keep = set(events.keys())
    for n in npcs:
        keep.add((n["x"], n["y"]))
    for e in exits:
        keep.add(e["at"])
    guard = set()
    for (x, y) in list(keep):
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                guard.add((x + dx, y + dy))
    rock_floor = sum(r.count("R") for r in g) > 140          # 岩窟 / 冠军之路这类石地场景
    deep_only = name in ("冠军之路", "冠军之厅")

    def is_grass(x, y):
        return 1 <= x < w - 1 and 1 <= y < h - 1 and g[y][x] == ","

    def free(x, y):
        return is_grass(x, y) and (x, y) not in guard

    # ---- 可走装饰：成簇生长（花丛 / 草簇 / 苔痕各自成片），而不是整屏均匀噪点
    def cluster(ch, centers, rad, prob):
        for _ in range(centers):
            cx = rng.randrange(2, w - 2)
            cy = rng.randrange(2, h - 2)
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    x, y = cx + dx, cy + dy
                    if not (1 <= x < w - 1 and 1 <= y < h - 1):
                        continue
                    if g[y][x] != "," or (x, y) in guard:
                        continue
                    if abs(dx) == rad and abs(dy) == rad:
                        continue
                    if rng.random() < prob:
                        g[y][x] = ch

    cluster("h", w * h // 34, 2, 0.58)        # 草簇成片
    cluster("q", w * h // 50, 1, 0.52)        # 花丛成片
    cluster("e", w * h // 80, 1, 0.38)        # 苔痕成片（少而浅）
    cluster("m", w * h // 150, 1, 0.45)       # 蘑菇零星成双
    # 碎石与碎瓦：散落但常两颗一组
    for _ in range(w * h // 22):
        x, y = rng.randrange(2, w - 2), rng.randrange(2, h - 2)
        if g[y][x] == "," and (x, y) not in guard:
            g[y][x] = "w" if rng.random() < 0.7 else "n"
            if rng.random() < 0.4:
                nx = x + rng.choice((-1, 1))
                if 1 <= nx < w - 1 and g[y][nx] == "," and (nx, y) not in guard:
                    g[y][nx] = "w"

    if rock_floor:
        # 石地场景：只撒碎瓦与大石，保持洞窟的冷硬感
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if g[y][x] != "R":
                    continue
                r = rng.random()
                if r < 0.05:
                    g[y][x] = "n"
                elif r < 0.075 and not deep_only:
                    g[y][x] = "j"
        _prune_orphans(g)
        return

    # ---- 边界树墙：让区域看起来是"被林子围住的通道"，不再是空旷大草地
    for x in range(1, w - 1):
        for y in (1, h - 2):
            if (x, y) in guard or g[y][x] != ",":
                continue
            if any((x, yy) in keep for yy in (0, 1, h - 2, h - 1)):
                continue
            if rng.random() < 0.68:
                g[y][x] = "T"
    for y in range(2, h - 2):
        for x in (1, w - 2):
            if (x, y) in guard or g[y][x] != ",":
                continue
            if any((xx, y) in keep for xx in (0, 1, w - 2, w - 1)):
                continue
            if rng.random() < 0.5:
                g[y][x] = "T"

    # ---- 林间树丛：成片生长，中间留缺口
    for _ in range(max(3, w * h // 210)):
        cx = rng.randrange(2, w - 2)
        cy = rng.randrange(2, h - 2)
        for _ in range(rng.randrange(2, 5)):
            x = cx + rng.randrange(-1, 2)
            y = cy + rng.randrange(-1, 2)
            if free(x, y):
                g[y][x] = "T"
    # ---- 灌木与花丛点缀
    for _ in range(w * h // 40):
        x, y = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        if free(x, y):
            g[y][x] = "f" if rng.random() < 0.55 else "q"

    # ---- 栅栏：沿草地边缘成段，做出"围起来的院子"的感觉
    for _ in range(3):
        y = rng.randrange(2, h - 3)
        x0 = rng.randrange(2, w - 8)
        if g[y][x0] != ",":
            continue
        for k in range(3 + rng.randrange(4)):
            if free(x0 + k, y):
                g[y][x0 + k] = "F"

    # ---- 广场与建筑周边的生活道具
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if g[y][x] not in ("P", ".", "S", "H", "M", "Y"):
                continue
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not free(nx, ny):
                    continue
                r = rng.random()
                if g[y][x] == "P" and r < 0.17:
                    g[ny][nx] = "p" if r < 0.10 else "l"
                elif g[y][x] in ("S", "H") and r < 0.16:
                    g[ny][nx] = "b" if r < 0.09 else "x"
                elif g[y][x] == "Y" and r < 0.14:
                    g[ny][nx] = "p"
                elif g[y][x] == "." and r < 0.035:
                    g[ny][nx] = "n"

    # ---- 出口旁的路牌
    for e in exits:
        ex, ey = e["at"]
        cands = []
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)):
            cands.append((ex + dx * 2, ey + dy * 2))
            cands.append((ex + dx, ey + dy))
        for (cx, cy) in cands:
            if free(cx, cy):
                g[cy][cx] = "i"
                break

    # ---- 大石：草地上零星的粗块，打散大面积草色
    for _ in range(w * h // 90):
        x, y = rng.randrange(2, w - 2), rng.randrange(2, h - 2)
        if free(x, y):
            g[y][x] = "j"

    _doorsteps(g, events)
    _prune_orphans(g)


def _doorsteps(g, events):
    """建筑门口正下方铺一块石质踏步，再往下接一段石板/土路，
    让入口不是"草地上一块孤零零的灰砖"。只改可走格，不改事件格本身。"""
    h, w = len(g), len(g[0])
    walk = set(",qwehmnf") | {"."}
    for (x, y) in events:
        if not (0 <= x < w and 0 <= y + 1 < h):
            continue
        if g[y + 1][x] in walk:
            g[y + 1][x] = "."
        if y + 2 < h and g[y + 2][x] in walk:
            g[y + 2][x] = "." if g[y + 2][x] in ",qwehmnf" else g[y + 2][x]


def _area(name, g, events, npcs, exits, enc=0.09):
    _clear_water_objs(g)
    _decorate(g, name, events, npcs, exits)
    return {"name": name, "rows": _rows(g), "events": events,
            "npcs": npcs, "exits": exits, "enc": enc}


# ---------------------------------------------------------------- 1 决斗之镇
def _town_home():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 1, 10, 38, 11, ".")          # 东西主路
    _rect(g, 19, 5, 20, 18, ".")          # 南北支路
    _rect(g, 14, 8, 26, 12, "P")          # 中央石板广场
    _rect(g, 34, 10, 38, 11, "P")
    # 三栋房：卡店 / 旅馆 / 民居
    _put(g, [(15, 4)], "S")
    _put(g, [(19, 4)], "H")
    _put(g, [(23, 4)], "M")
    _put(g, [(15, 5), (19, 5), (23, 5)], "P")   # 门前石板
    # 道馆（1 号）
    _put(g, [(11, 9)], "Y")
    _put(g, [(11, 10), (11, 11)], "P")
    # 树、花、栅栏、水塘
    _put(g, [(3, 3), (4, 3), (3, 4), (36, 3), (37, 3), (36, 4),
             (6, 16), (7, 16), (33, 17)], "T")
    _put(g, [(8, 7), (9, 7), (30, 7), (31, 7), (7, 13), (32, 13)], "f")
    _put(g, [(5, 14), (6, 14), (7, 14), (8, 14)], "F")
    _rect(g, 30, 15, 34, 17, "~")
    _put(g, [(29, 15), (35, 15), (29, 17), (35, 17)], "P")
    _rect(g, 30, 12, 31, 14, ".")      # 广场通往池塘的小径
    _put(g, [(31, 12)], "P")
    # 东出口
    _put(g, [(39, 10)], ">")
    events = {(15, 5): "shop", (19, 5): "inn", (23, 5): "house:1", (11, 10): "gym:1"}
    npcs = [
        {"x": 24, "y": 11, "name": "见习决斗者 阿透", "deck": "RIVAL", "power": 1,
         "line": "新人？先过我这关！"},
        {"x": 6, "y": 9, "name": "散步的老人", "deck": None, "power": 0,
         "line": "往东走就是一号道路。记住：草丛里随时会跳出决斗者。"},
    ]
    exits = _exits([(39, 10, "route1", 2, 10)])
    return _area("决斗之镇", g, events, npcs, exits, enc=0.06)


# ---------------------------------------------------------------- 2 一号道路
def _route1():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 1, 10, 38, 11, ".")                  # 东西主路
    _rect(g, 14, 9, 19, 14, "~")                  # 途中小湖
    _rect(g, 14, 10, 19, 11, "=")                 # 木桥跨过
    _rect(g, 4, 3, 10, 6, "G")                    # 深草区
    _rect(g, 26, 13, 34, 17, "G")
    _put(g, [(2, 3), (3, 3), (2, 4), (36, 2), (37, 3), (36, 6), (30, 5),
             (10, 16), (11, 16), (21, 3), (22, 3), (21, 4)], "T")
    _put(g, [(6, 8), (7, 8), (25, 8), (26, 8), (33, 13), (12, 12)], "f")
    _put(g, [(21, 15), (22, 15), (23, 15), (24, 15)], "F")
    # 南侧绕湖的岔路：有转折、有宽窄变化，不是一条纯色直条
    _rect(g, 6, 12, 7, 16, ".")
    _rect(g, 6, 16, 11, 17, ".")
    _rect(g, 25, 14, 30, 16, ".")
    _rect(g, 30, 12, 31, 16, ".")
    _put(g, [(6, 12), (10, 17), (30, 12)], "P")
    _put(g, [(0, 10), (39, 10)], " ")
    _put(g, [(0, 10)], "<")
    _put(g, [(39, 10)], ">")
    events = {}
    npcs = [
        {"x": 8, "y": 9, "name": "捕虫少年 阿武", "deck": "RIVAL", "power": 1,
         "line": "草丛里我最快！"},
        {"x": 28, "y": 12, "name": "短裤小子 健", "deck": "RIVAL", "power": 2,
         "line": "走这条路的人，都得跟我打一场。"},
    ]
    exits = _exits([(0, 10, "town_home", 37, 10), (39, 10, "town_lake", 2, 10)])
    return _area("一号道路", g, events, npcs, exits, enc=0.12)


# ---------------------------------------------------------------- 3 湖畔镇
def _town_lake():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 1, 10, 28, 11, ".")          # 东西主路
    _rect(g, 20, 1, 21, 10, ".")          # 北上小路
    _rect(g, 8, 8, 16, 12, "P")           # 广场
    _put(g, [(8, 4)], "S")
    _put(g, [(12, 4)], "H")
    _put(g, [(16, 4)], "M")
    _put(g, [(8, 5), (12, 5), (16, 5)], "P")
    _put(g, [(22, 9)], "Y")               # 2 号道馆
    _put(g, [(22, 10)], "P")
    # 湖与岸
    _rect(g, 30, 3, 38, 16, "~")
    _rect(g, 29, 3, 29, 16, "P")
    _rect(g, 30, 2, 38, 2, "P")
    _rect(g, 30, 17, 38, 17, "P")
    # 湖上木栈桥与钓鱼平台
    _put(g, [(30, 10), (31, 10), (32, 10), (33, 10)], "d")
    _put(g, [(33, 9), (33, 11), (34, 10)], "d")
    _put(g, [(3, 3), (4, 3), (3, 4), (6, 16), (7, 16), (29, 13)], "T")
    _put(g, [(4, 8), (5, 8), (6, 8), (25, 5), (26, 5)], "f")
    _put(g, [(20, 0)], "^")
    _put(g, [(0, 10)], "<")
    events = {(8, 5): "shop", (12, 5): "inn", (16, 5): "house:2", (22, 10): "gym:2"}
    npcs = [
        {"x": 26, "y": 8, "name": "钓翁 平八", "deck": None, "power": 0,
         "line": "湖里没有鱼，只有倒映的云。"},
        {"x": 14, "y": 12, "name": "游泳的少年 悠", "deck": "RIVAL", "power": 2,
         "line": "下水前先陪我打一场！"},
    ]
    exits = _exits([(0, 10, "route1", 37, 10), (20, 0, "forest", 20, 18)])
    return _area("湖畔镇", g, events, npcs, exits, enc=0.08)


# ---------------------------------------------------------------- 4 森之镇
def _forest():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 19, 1, 21, 18, ".")          # 南北主径
    _rect(g, 8, 10, 31, 12, ".")          # 东西横径
    _rect(g, 26, 9, 26, 11, "P")
    _put(g, [(26, 11)], "Y")              # 3 号道馆（门在其下方）
    _put(g, [(26, 12)], "P")
    _put(g, [(12, 6)], "S")               # 林中卡店
    _put(g, [(12, 7)], "P")
    # 密林
    forest_cells = []
    for (x0, y0, x1, y1) in [(2, 2, 7, 8), (23, 2, 31, 6), (2, 13, 16, 17),
                             (24, 14, 37, 18), (33, 2, 38, 9)]:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                forest_cells.append((x, y))
    _put(g, forest_cells, "T")
    # 深草带（打开通道）
    _rect(g, 8, 4, 17, 8, "G")
    _rect(g, 22, 7, 31, 8, "G")
    _rect(g, 4, 9, 17, 9, "G")
    _put(g, [(17, 6), (18, 6), (17, 7), (22, 11), (23, 11)], "f")
    _put(g, [(20, 0)], "^")
    _put(g, [(20, 19)], "v")
    events = {(26, 12): "gym:3", (12, 7): "shop"}
    npcs = [
        {"x": 10, "y": 6, "name": "森林守卫 森下", "deck": "RIVAL", "power": 3,
         "line": "这片林子认得我，不认得你。"},
        {"x": 24, "y": 8, "name": "迷路的旅人", "deck": None, "power": 0,
         "line": "往北是洞窟，没三枚徽章进不去。"},
    ]
    exits = _exits([(20, 19, "town_lake", 20, 2), (20, 0, "cave", 20, 17, 3)])
    return _area("森之镇", g, events, npcs, exits, enc=0.14)


# ---------------------------------------------------------------- 5 岩窟镇
def _cave():
    g = _canvas(AREA_W, AREA_H, "#")
    _rect(g, 2, 2, 38, 17, "R")           # 洞窟主厅
    _rect(g, 18, 18, 21, 19, ".")
    _rect(g, 18, 1, 21, 1, ".")
    # 岩柱
    _put(g, [(6, 4), (7, 4), (6, 5), (12, 14), (13, 14), (31, 4), (32, 4),
             (34, 15), (9, 8), (26, 6)], "#")
    _rect(g, 24, 8, 33, 12, "R")
    _put(g, [(30, 9)], "Y")               # 4 号道馆
    _put(g, [(30, 10)], "P")
    _rect(g, 3, 9, 5, 11, "~")            # 地下水
    _put(g, [(20, 18)], "v")
    _put(g, [(20, 0)], "^")
    _put(g, [(39, 10)], ">")
    events = {(30, 10): "gym:4"}
    npcs = [
        {"x": 16, "y": 10, "name": "矿工 铁爷", "deck": None, "power": 0,
         "line": "洞里回声大，别乱喊。"},
        {"x": 25, "y": 14, "name": "洞窟训练师 窟王", "deck": "RIVAL", "power": 4,
         "line": "想出去？先打赢我。"},
    ]
    exits = _exits([(20, 18, "forest", 20, 1), (39, 10, "town_peak", 2, 10, 4)])
    return _area("岩窟镇", g, events, npcs, exits, enc=0.10)


# ---------------------------------------------------------------- 6 山顶镇
def _town_peak():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 1, 10, 38, 11, ".")          # 东西主路
    _rect(g, 19, 1, 20, 10, ".")
    _rect(g, 6, 8, 14, 12, "P")           # 西广场
    _rect(g, 24, 8, 32, 12, "P")          # 东广场
    _put(g, [(10, 9)], "Y")               # 5 号道馆
    _put(g, [(10, 10)], "P")
    _put(g, [(28, 9)], "Y")               # 6 号道馆
    _put(g, [(28, 10)], "P")
    _put(g, [(16, 4)], "S")
    _put(g, [(20, 4)], "H")
    _put(g, [(16, 5), (20, 5)], "P")
    # 雪线岩地
    _rect(g, 2, 2, 8, 6, "R")
    _rect(g, 32, 2, 38, 6, "R")
    _put(g, [(4, 3), (5, 3), (35, 3), (36, 3), (3, 15), (4, 15)], "T")
    _put(g, [(11, 13), (12, 13), (27, 13), (28, 13)], "f")
    _put(g, [(19, 0)], "^")
    _put(g, [(0, 10)], "<")
    events = {(10, 10): "gym:5", (28, 10): "gym:6", (16, 5): "shop", (20, 5): "inn"}
    npcs = [
        {"x": 14, "y": 6, "name": "登山者 峰子", "deck": "RIVAL", "power": 5,
         "line": "山顶的空气，最适合决斗。"},
        {"x": 24, "y": 6, "name": "炉边的老婆婆", "deck": None, "power": 0,
         "line": "北边的关卡镇，要六枚徽章才让过。"},
    ]
    exits = _exits([(0, 10, "cave", 37, 10), (19, 0, "gate", 20, 17, 6)])
    return _area("山顶镇", g, events, npcs, exits, enc=0.07)


# ---------------------------------------------------------------- 7 关卡镇
def _gate():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _rect(g, 1, 10, 38, 11, ".")
    _rect(g, 19, 4, 20, 18, ".")
    _rect(g, 5, 8, 15, 12, "P")
    _rect(g, 24, 8, 34, 12, "P")
    _put(g, [(10, 9)], "Y")               # 7 号道馆
    _put(g, [(10, 10)], "P")
    _put(g, [(28, 9)], "Y")               # 8 号道馆
    _put(g, [(28, 10)], "P")
    _put(g, [(16, 4)], "S")
    _put(g, [(20, 4)], "H")
    _put(g, [(16, 5), (20, 5)], "P")
    # 冠军之门
    _put(g, [(19, 2), (20, 2)], "C")
    _put(g, [(19, 3), (20, 3)], "P")
    _put(g, [(20, 3)], "^")           # 冠军之门前的通道口
    _put(g, [(3, 3), (4, 3), (35, 3), (36, 3), (3, 16), (4, 16), (35, 16)], "T")
    _put(g, [(7, 13), (8, 13), (31, 13), (32, 13)], "f")
    _put(g, [(19, 19)], "v")
    events = {(10, 10): "gym:7", (28, 10): "gym:8", (16, 5): "shop",
              (20, 5): "inn"}
    npcs = [
        {"x": 16, "y": 13, "name": "关卡守卫", "deck": None, "power": 0,
         "line": "集齐八枚徽章，冠军之门才会打开。"},
    ]
    exits = _exits([(19, 19, "town_peak", 19, 2),
                    (20, 3, "champion_road", 22, 26, 8)])
    return _area("关卡镇", g, events, npcs, exits, enc=0.05)


# ---------------------------------------------------------------- 8 冠军之路
def _champion_road():
    g = _canvas(44, 28, "#")
    rows = (4, 8, 12, 16, 20, 24)
    for y in rows:                                    # 横向长廊
        _rect(g, 2, y, 41, y + 1, "R")
    # 竖向连接：交替左右，形成蛇形
    for i, y in enumerate(rows[:-1]):
        cx = 41 if i % 2 == 0 else 2
        _rect(g, cx, y, cx + 1, rows[i + 1] + 1, "R")
    _rect(g, 21, 24, 23, 27, "R")                     # 入口竖井
    _rect(g, 2, 0, 3, 4, "R")                         # 终点竖井
    _put(g, [(43 - 1, 4), (42, 5)], "#")
    _put(g, [(8, 6), (9, 6), (9, 7), (30, 10), (31, 10), (14, 18), (15, 18),
             (36, 22), (37, 22)], "#")
    _put(g, [(2, 0)], "^")
    _put(g, [(22, 27)], "v")
    npcs = [
        {"x": 12, "y": 4, "name": "冠军之路 训练师 一", "deck": "RIVAL", "power": 4,
         "line": "这里每一步都是试炼。"},
        {"x": 30, "y": 9, "name": "冠军之路 训练师 二", "deck": "RIVAL", "power": 5,
         "line": "能走到这里，算你有点本事。"},
        {"x": 10, "y": 13, "name": "冠军之路 训练师 三", "deck": "BOSS", "power": 6,
         "line": "别再往前了。"},
        {"x": 34, "y": 17, "name": "冠军之路 训练师 四", "deck": "BOSS", "power": 7,
         "line": "冠军的门槛，比你想的高。"},
        {"x": 12, "y": 21, "name": "冠军之路 训练师 五", "deck": "BOSS", "power": 8,
         "line": "最后一道试炼，来吧！"},
    ]
    exits = _exits([(22, 27, "gate", 20, 7), (2, 0, "champion_hall", 12, 11)])
    return _area("冠军之路", g, {}, npcs, exits, enc=0.0)


# ---------------------------------------------------------------- 9 冠军之厅
def _champion_hall():
    g = _canvas(24, 14, "#")
    _rect(g, 1, 1, 22, 12, "R")
    _rect(g, 8, 3, 15, 7, "P")
    _rect(g, 11, 8, 12, 12, "R")
    _put(g, [(2, 2), (21, 2), (2, 10), (21, 10)], "o")
    _put(g, [(12, 13)], "v")
    events = {(12, 8): "champion"}
    npcs = [
        {"x": 12, "y": 5, "name": "冠军 光", "deck": "CHAMP", "power": 9,
         "line": "走到这里的人，只有你。让我看看你能走多远。"},
    ]
    exits = _exits([(12, 13, "champion_road", 2, 2)])
    return _area("冠军之厅", g, events, npcs, exits, enc=0.0)


def _build():
    out = {}
    for fn in (_town_home, _route1, _town_lake, _forest, _cave, _town_peak,
               _gate, _champion_road, _champion_hall):
        a = fn()
        out[fn.__name__[1:]] = a
    # 区域名与函数名对齐
    alias = {"town_home": "town_home", "route1": "route1", "town_lake": "town_lake",
             "forest": "forest", "cave": "cave", "town_peak": "town_peak",
             "gate": "gate", "champion_road": "champion_road",
             "champion_hall": "champion_hall"}
    fixed = {}
    for k, v in out.items():
        fixed[alias.get(k, k)] = v
    return fixed


AREAS = _build()
ORDER = ["town_home", "route1", "town_lake", "forest", "cave", "town_peak",
         "gate", "champion_road", "champion_hall"]


def area(aid):
    return AREAS.get(aid) or AREAS[START_AREA]


def rows_of(aid):
    return area(aid)["rows"]


def events_of(aid):
    return area(aid)["events"]


def npcs_of(aid):
    return area(aid)["npcs"]


def exit_at(aid, x, y):
    """返回 (to_area, tx, ty, need)；不是出口返回 None"""
    for e in area(aid)["exits"]:
        if e["at"] == (x, y):
            return e["to"], e["pos"][0], e["pos"][1], e["need"]
    return None


def gym_at_door(aid, x, y):
    return GYM_BY_DOOR.get((aid, x, y))


def gym_by_id(gid):
    return GYM_BY_ID.get(int(gid))


def badge_count(data):
    return len([b for b in (data.get("badges") or []) if b in GYM_BY_ID])


def has_badge(data, gid):
    return int(gid) in (data.get("badges") or [])


def area_need(aid):
    return GATE_RULES.get(aid, 0)


def need_text(need, have):
    if need >= 8:
        return ("冠军之门纹丝不动。门上刻着一行字：集齐八枚徽章者方可通行。"
                "（你现在 %d 枚）" % have)
    return "这里需要 %d 枚徽章才能通过（你现在 %d 枚）。" % (need, have)


ENTER_TEXT = {
    "town_home": "来到了决斗之镇。红顶是旅馆，蓝顶是卡店，正中的道馆等着挑战者。",
    "route1": "来到一号道路。深草沙沙作响，路边的木牌指向东边的湖畔镇。",
    "town_lake": "来到了湖畔镇。水面泛着粼光，水纹道馆就在栈桥尽头。",
    "forest": "来到了森之镇。林间小径一直通向北边的洞窟，没三枚徽章进不去。",
    "cave": "来到了岩窟。石壁回响着脚步声，岩窟道馆在北侧的平台上。",
    "town_peak": "来到了山风镇。风从山口灌下来，两座道馆分列街道东西。",
    "gate": "来到了关卡镇。冠军之门就在正北，八枚徽章是唯一的钥匙。",
    "champion_road": "踏上了冠军之路。训练师一个比一个强，尽头是冠军 光。",
    "champion_hall": "走进冠军之厅。冠军 光 已经在等你了。",
}


def enter_text(aid):
    return ENTER_TEXT.get(aid) or "来到了%s。" % area(aid)["name"]


def champion_ready(data):
    return badge_count(data) >= 8


# ---------------------------------------------------------------- 对手卡组强度
def opponent_power(key):
    """把 NPC 的 deck 键换算成强度：RIVAL=1..3、BOSS=5..7、CHAMP=9"""
    key = (key or "RIVAL").upper()
    if key.startswith("GYM"):
        try:
            return int(key[3:])
        except Exception:
            return 3
    if key == "CHAMP":
        return 9
    if key == "BOSS":
        return 6
    return 2

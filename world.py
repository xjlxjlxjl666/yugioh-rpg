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

SOLID = set("#TFSHMYCB~o") | set("blxjipJ") | set("WtcVzZQX") | set("N") | set("I")
EXIT_CHARS = ("<", ">", "^", "v")
GROUND_CHARS = set(",.GPf=Rd") | set(EXIT_CHARS) | set("uKyU")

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
# ---------------------------------------------------------------- 环境路人语录
CROWD = {
    "决斗之镇": [
        ("遛弯的老爷子", "elder", "这条街我走了六十年，卡店换了三任老板喽。"),
        ("卖号外的少年", "boy", "号外号外！冠军之路又有人闯关啦！"),
        ("闲聊的主妇", "innkeeper", "听说湖畔镇的水纹道馆换人了，不好对付。"),
        ("数卡的小孩", "kid", "我这套就差一张真红眼，就差一张！"),
    ],
    "一号道路": [
        ("赶路的旅人", "hiker", "这条路我闭着眼都能走，就是下雨天全是泥。"),
        ("修桥的工头", "miner", "前面桥板松了，踩中间走。"),
        ("背包客", "boy", "草里会蹿出野生决斗者，别掉以轻心。"),
        ("歇脚的猎人", "guard", "往东走是湖畔镇，水边风大。"),
    ],
    "湖畔镇": [
        ("钓鱼的老头", "fisher", "今儿水清，能看见底下的旧桥桩。"),
        ("洗菜的阿婆", "elder", "湖里的鱼比卡便宜多了，哈哈。"),
        ("栈桥上的姑娘", "girl", "站在这里能看见对岸的道馆。"),
        ("划船的小伙", "trainer", "要不要搭一段？我这船不打牌。"),
    ],
    "森之镇": [
        ("采药的老太", "elder", "林子深，别贪黑往里走。"),
        ("樵夫", "miner", "这些树比我岁数都大。"),
        ("摘浆果的孩子", "kid", "红的是甜的，紫的可别吃。"),
        ("巡林人", "guard", "再往里是崖边，脚下留神。"),
    ],
    "岩窟镇": [
        ("矿工", "miner", "矿灯别灭，路就看不清了。"),
        ("看洞人", "guard", "这洞里的岔道，走错能绕一天。"),
        ("搬石头的汉子", "trainer", "让让，让让，这车沉。"),
        ("卖水的小贩", "boy", "洞里头干，来一壶？"),
    ],
    "山顶镇": [
        ("瞭望员", "guard", "天晴的时候，能从这儿看见冠军之门。"),
        ("牧羊人", "hiker", "山上风硬，披上点。"),
        ("烤火的老汉", "elder", "炉子边坐会儿，暖和。"),
        ("跑腿的学徒", "kid", "师父让我送信去关卡镇，好远啊。"),
    ],
    "关卡镇": [
        ("守门的卫兵", "guard", "徽章不够，这道门不开。"),
        ("摆摊的商贩", "clerk", "过路的都在这儿歇脚，来点热的？"),
        ("等人的旅人", "hiker", "我同伴进去三天了，还没出来。"),
        ("练牌的新人", "boy", "大哥，给我讲讲上级召唤呗？"),
    ],
}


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




def _roughen_grass(g):
    """把矩形高草块啃成自然的草丛：边界按坐标哈希做不规则腐蚀，
    凹进去的地方再长出来几格，成片的深草不再是拿方块刷的。"""
    h, w = len(g), len(g[0])
    snap = [row[:] for row in g]

    def noise(x, y):
        v = (x * 73.156 + y * 179.31 + x * y * 0.731)
        v = v % 97.0
        return v / 97.0

    def is_g(x, y):
        return 0 <= x < w and 0 <= y < h and snap[y][x] == "G"

    for y in range(1, h - 1):
        for x in range(1, w - 1):
            ch = snap[y][x]
            if ch == "G":
                n8 = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                                          (1, 1), (-1, -1), (1, -1), (-1, 1))
                         if is_g(x + dx, y + dy))
                nv = noise(x, y)
                if n8 <= 3:
                    g[y][x] = "," if nv < 0.75 else ch
                elif n8 == 4:
                    g[y][x] = "," if nv < 0.45 else ch
                elif n8 == 5:
                    g[y][x] = "," if nv < 0.20 else ch
            elif ch == ",":
                n8 = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                                          (1, 1), (-1, -1), (1, -1), (-1, 1))
                         if is_g(x + dx, y + dy))
                nv = noise(x + 31, y + 17)
                if n8 >= 6 and nv > 0.55:
                    g[y][x] = "G"
                elif n8 >= 4 and nv > 0.82:
                    g[y][x] = "G"

def _shore_pass(g):
    """水陆交界自动补沙岸：紧贴水面的自然地面换成 s，四邻皆水的 s 收回成水面。
    这样不论水块怎么画，边上都是一圈沙滩，不会出现"草地直接切进水里"。"""
    h, w = len(g), len(g[0])
    snapshot = [row[:] for row in g]

    def is_water(x, y):
        return 0 <= x < w and 0 <= y < h and snapshot[y][x] == "~"

    land = set(",.GPR")      # 不含 d：栈桥木板要保留，不能被沙岸吞掉
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            c = snapshot[y][x]
            if c == "s":
                near8 = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                                             (1, 1), (-1, -1), (1, -1), (-1, 1))
                            if is_water(x + dx, y + dy))
                if near8 == 0:
                    g[y][x] = ","
                elif near8 >= 6:            # 被水包住的孤立沙点：还回水面
                    g[y][x] = "~"
                continue
            if c not in land:
                continue
            if any(is_water(x + dx, y + dy) for dx, dy in
                   ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "s"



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
    DECO_ANY = set("blxjipJ")
    REPL = {"b": "w", "x": "w", "l": "e", "p": "e", "i": "w", "j": "n", "J": "k"}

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

    cluster("h", w * h // 42, 2, 0.55)        # 草簇成片
    cluster("q", w * h // 62, 1, 0.50)        # 花丛成片
    cluster("e", w * h // 120, 1, 0.34)        # 苔痕成片（少而浅）
    cluster("m", w * h // 220, 1, 0.45)       # 蘑菇零星成双
    # 碎石与碎瓦：散落但常两颗一组
    for _ in range(w * h // 72):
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
                if r < 0.10:
                    g[y][x] = "k"        # 岩苔：岩石底的苔藓，不会露出草色
                elif r < 0.13 and not deep_only:
                    g[y][x] = "J"       # 岩地大石：底图是岩石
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
    for _ in range(w * h // 68):
        x, y = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        if free(x, y):
            g[y][x] = "f" if rng.random() < 0.55 else "q"

    # ---- 栅栏：沿草地边缘成段，做出"围起来的院子"的感觉
    for _ in range(2):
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
                if g[y][x] == "P" and r < 0.13:
                    g[ny][nx] = "p" if r < 0.10 else "l"
                elif g[y][x] in ("S", "H") and r < 0.16:
                    g[ny][nx] = "b" if r < 0.09 else "x"
                elif g[y][x] == "Y" and r < 0.14:
                    g[ny][nx] = "p"
                elif g[y][x] == "." and r < 0.05:
                    g[ny][nx] = "w"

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
    for _ in range(w * h // 130):
        x, y = rng.randrange(2, w - 2), rng.randrange(2, h - 2)
        if free(x, y):
            g[y][x] = "j"

    # ---- 深草丛边缘锯齿化：成片的深草不再是规整矩形块，边缘散成碎草丛
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if g[y][x] != "G":
                continue
            if (g[y - 1][x] == "," or g[y + 1][x] == "," or
                    g[y][x - 1] == "," or g[y][x + 1] == ","):
                if rng.random() < 0.45:
                    g[y][x] = ","

    # ---- 环境路人：撒在空草地上，让镇子与路上有人气（不挡通道，只占草地）
    crowd = CROWD.get(name) or []
    if crowd:
        spots = []
        for _ in range(500):
            if len(spots) >= 3:
                break
            cx = rng.randrange(2, w - 2)
            cy = rng.randrange(2, h - 2)
            if g[cy][cx] != "," or (cx, cy) in guard:
                continue
            if any(abs(cx - sx) + abs(cy - sy) < 5 for (sx, sy) in spots):
                continue
            spots.append((cx, cy))
        for (k, (cx, cy)) in enumerate(spots):
            nm, look, line = crowd[k % len(crowd)]
            npcs.append({"x": cx, "y": cy, "name": nm, "deck": None, "power": 0,
                         "line": line, "look": look,
                         "face": rng.choice(("down", "left", "right"))})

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
    _roughen_grass(g)
    _shore_pass(g)
    _clear_water_objs(g)
    _decorate(g, name, events, npcs, exits)
    return {"name": name, "rows": _rows(g), "events": events,
            "npcs": npcs, "exits": exits, "enc": enc}


# ---------------------------------------------------------------- 1 决斗之镇
def _path(g, pts, ch="."):
    """沿折线铺路（横平竖直），折点处自动补角，保证整条路连通。"""
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 == x1:
            _rect(g, x0, min(y0, y1), x0, max(y0, y1), ch)
        elif y0 == y1:
            _rect(g, min(x0, x1), y0, max(x0, x1), y0, ch)
        else:                       # 斜线：先横后竖，保证 L 形连通
            _rect(g, min(x0, x1), y0, max(x0, x1), y0, ch)
            _rect(g, x1, min(y0, y1), x1, max(y0, y1), ch)


def _block(g, x0, y0, x1, y1, ch):
    _rect(g, x0, y0, x1, y1, ch)


# ---------------------------------------------------------------- 1 决斗之镇
def _town_home():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    # 主街：东门 → 中央广场，两侧各带一个岔口
    _path(g, [(38, 10), (28, 10), (28, 11), (14, 11), (14, 10), (2, 10)])
    _block(g, 14, 7, 26, 12, "P")                 # 中央石板广场
    _block(g, 27, 10, 31, 11, "P")                # 广场东侧的铺装延伸
    _path(g, [(19, 9), (19, 5)], ".")             # 北侧店面支路
    _path(g, [(20, 9), (20, 5)], ".")
    _block(g, 14, 5, 25, 5, "P")                  # 店面前的一整排铺装
    # 西侧：花园小径（两段折线，绕开花坛）
    _path(g, [(9, 10), (9, 7), (4, 7), (4, 13), (11, 13), (11, 16)])
    _block(g, 2, 6, 6, 8, "P")
    _block(g, 10, 12, 13, 14, "P")
    # 东侧：喷泉庭院 + 南向果园林
    _path(g, [(29, 10), (29, 7), (32, 7), (35, 7), (35, 14), (33, 14)])
    _block(g, 31, 4, 37, 8, "P")
    _path(g, [(22, 12), (22, 17)])
    # 喷泉
    _block(g, 33, 5, 35, 6, "~")
    _put(g, [(32, 5), (36, 5), (32, 6), (36, 6), (33, 4), (34, 4), (35, 4)], "P")
    # 西北小池塘 + 沙岸
    _block(g, 5, 15, 10, 17, "~")
    _put(g, [(4, 15), (11, 15), (4, 16), (11, 16), (4, 17), (11, 17),
             (5, 14), (6, 14), (7, 14), (8, 14), (9, 14), (10, 14),
             (5, 18), (6, 18), (7, 18), (8, 18), (9, 18), (10, 18)], "s")
    _put(g, [(5, 18), (10, 18)], "P")
    # 建筑：卡店 / 旅馆 / 民居 / 道馆
    _put(g, [(15, 4)], "S")
    _put(g, [(19, 4)], "H")
    _put(g, [(23, 4)], "M")
    _put(g, [(11, 9)], "Y")
    _put(g, [(11, 10), (11, 11)], "P")
    # 树、灌木、栅栏、路灯
    _put(g, [(3, 3), (4, 3), (3, 4), (36, 2), (37, 3), (36, 3), (6, 16), (7, 16),
             (28, 16), (29, 16), (17, 3), (21, 3), (25, 3), (33, 12), (34, 12)], "T")
    _put(g, [(8, 7), (9, 8), (30, 7), (31, 8), (7, 13), (12, 13), (26, 16), (31, 4)], "f")
    _put(g, [(5, 13), (6, 13), (7, 13), (8, 13)], "F")
    _put(g, [(16, 6), (24, 6), (29, 9), (13, 11)], "l")
    _put(g, [(14, 9), (26, 9), (20, 12), (2, 9)], "p")
    _put(g, [(16, 5), (24, 5)], "b")
    _put(g, [(22, 5)], "x")
    _put(g, [(38, 9)], "i")
    _put(g, [(39, 10)], ">")
    events = {(15, 5): "shop", (19, 5): "inn", (23, 5): "house:1", (11, 10): "gym:1",
              (20, 11): "look:fountain", (7, 12): "look:garden",
              (33, 9): "look:well"}
    npcs = [
        {"x": 24, "y": 11, "name": "见习决斗者 阿透", "deck": "RIVAL", "power": 1,
         "line": "新人？先过我这关！", "look": "boy", "face": "down"},
        {"x": 6, "y": 9, "name": "散步的老人", "deck": None, "power": 0,
         "line": "往东走就是一号道路。草丛里随时会跳出决斗者。",
         "look": "elder", "face": "right"},
        {"x": 34, "y": 11, "name": "卖花的小姑娘", "deck": None, "power": 0,
         "line": "喷泉边的花是我种的，闻起来像雨后。", "look": "girl", "face": "left"},
    ]
    exits = _exits([(39, 10, "route1", 2, 10)])
    return _area("决斗之镇", g, events, npcs, exits, enc=0.06)


# ---------------------------------------------------------------- 2 一号道路
def _route1():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    # 溪流纵贯，木桥跨过；主路绕成 S 形
    _block(g, 15, 1, 19, 18, "~")
    _put(g, [(14, 1), (14, 18), (20, 1), (20, 18)], "s")
    _path(g, [(1, 10), (10, 10), (10, 7), (14, 7), (20, 7), (22, 7), (22, 10),
              (29, 10), (29, 13), (34, 13), (34, 10), (38, 10)])
    _block(g, 15, 7, 19, 7, "=")                  # 木桥
    _put(g, [(12, 6), (12, 8), (21, 6), (21, 8)], "P")
    # 北侧高地草场（浅滩踏石过河）
    _path(g, [(10, 7), (10, 3), (16, 3), (17, 3), (18, 3), (22, 3), (26, 3), (26, 6)])
    _put(g, [(16, 3), (17, 3), (18, 3)], "d")
    _block(g, 4, 3, 9, 5, "G")
    _block(g, 27, 2, 33, 5, "G")
    # 南侧：过溪后折向南的岔路，尽头是一小片林子
    _path(g, [(34, 13), (34, 17), (21, 17), (21, 15), (22, 15), (22, 14)])
    _block(g, 22, 15, 27, 17, "G")
    _block(g, 4, 12, 12, 16, "G")
    _path(g, [(4, 12), (4, 17), (11, 17), (11, 14)])
    _put(g, [(13, 12)], "P")
    # 树与灌木
    _put(g, [(2, 3), (3, 3), (2, 4), (36, 2), (37, 3), (37, 6), (30, 6), (31, 6),
             (10, 16), (11, 15), (24, 3), (25, 3), (24, 4), (6, 8), (7, 8), (32, 16),
             (35, 15), (36, 16), (2, 14), (2, 15)], "T")
    _put(g, [(8, 9), (9, 9), (23, 11), (27, 11), (33, 12), (12, 13), (5, 16)], "f")
    _put(g, [(21, 12), (22, 12), (23, 12)], "F")
    _put(g, [(4, 8), (7, 11), (30, 9)], "l")
    _put(g, [(1, 9), (28, 12), (26, 4)], "i")
    _put(g, [(0, 10)], "<")
    _put(g, [(39, 10)], ">")
    events = {(13, 7): "look:bridge", (26, 16): "look:grove",
              (4, 13): "look:field"}
    npcs = [
        {"x": 8, "y": 9, "name": "捕虫少年 阿武", "deck": "RIVAL", "power": 1,
         "line": "草丛里我最快！", "look": "kid", "face": "down"},
        {"x": 28, "y": 12, "name": "短裤小子 健", "deck": "RIVAL", "power": 2,
         "line": "走这条路的人，都得跟我打一场。", "look": "boy", "face": "left"},
        {"x": 24, "y": 4, "name": "垂钓的少女", "deck": None, "power": 0,
         "line": "溪水里有一张卡在漂……不，是落叶。", "look": "girl", "face": "down"},
    ]
    exits = _exits([(0, 10, "town_home", 37, 10), (39, 10, "town_lake", 2, 10)])
    return _area("一号道路", g, events, npcs, exits, enc=0.12)


# ---------------------------------------------------------------- 3 湖畔镇
def _town_lake():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _path(g, [(1, 10), (9, 10), (9, 8), (16, 8), (16, 10), (28, 10), (28, 11)])
    _block(g, 8, 8, 16, 12, "P")
    _path(g, [(20, 9), (20, 1)], ".")              # 北上小路
    _block(g, 19, 8, 21, 9, "P")
    _block(g, 8, 5, 17, 5, "P")
    _put(g, [(8, 4)], "S")
    _put(g, [(12, 4)], "H")
    _put(g, [(16, 4)], "M")
    _put(g, [(22, 9)], "Y")                        # 2 号道馆
    _put(g, [(22, 10)], "P")
    # 湖与岸 + 两段栈桥
    _block(g, 30, 3, 38, 16, "~")
    _put(g, [(29, 3), (29, 16), (30, 2), (38, 2), (30, 17), (38, 17)], "s")
    _block(g, 28, 3, 28, 16, "P")
    _path(g, [(28, 10), (33, 10)], "d")
    _path(g, [(33, 10), (33, 6), (36, 6)], "d")
    _put(g, [(36, 5), (36, 7)], "d")
    # 北岸花园与喷泉
    _path(g, [(20, 3), (14, 3), (14, 1), (6, 1), (6, 4), (3, 4), (3, 9), (9, 9)])
    _put(g, [(10, 2), (11, 2), (10, 3), (11, 3)], "~")
    _put(g, [(9, 2), (12, 2), (9, 3), (12, 3)], "P")
    _put(g, [(3, 3), (4, 3), (3, 4), (6, 16), (7, 16), (29, 13), (25, 4), (26, 4),
             (18, 2), (24, 2)], "T")
    _put(g, [(4, 8), (5, 8), (6, 8), (25, 5), (26, 5), (13, 5), (18, 6)], "f")
    _put(g, [(10, 9), (14, 11), (26, 8)], "l")
    _put(g, [(11, 7), (18, 9)], "p")
    _put(g, [(27, 9), (2, 9)], "i")
    _put(g, [(20, 0)], "^")
    _put(g, [(0, 10)], "<")
    events = {(8, 5): "shop", (12, 5): "inn", (16, 5): "house:2", (22, 10): "gym:2",
              (35, 6): "look:pier", (9, 3): "look:pond"}
    npcs = [
        {"x": 26, "y": 8, "name": "钓翁 平八", "deck": None, "power": 0,
         "line": "湖里没有鱼，只有倒映的云。", "look": "fisher", "face": "right"},
        {"x": 14, "y": 12, "name": "游泳的少年 悠", "deck": "RIVAL", "power": 2,
         "line": "下水前先陪我打一场！", "look": "boy", "face": "down"},
        {"x": 13, "y": 6, "name": "卖冰的老婆婆", "deck": None, "power": 0,
         "line": "冰块化了就没了，决斗输了还能再来。", "look": "elder", "face": "down"},
    ]
    exits = _exits([(0, 10, "route1", 37, 10), (20, 0, "forest", 20, 18)])
    return _area("湖畔镇", g, events, npcs, exits, enc=0.08)


# ---------------------------------------------------------------- 4 森之镇
def _forest():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    # 南北主径 + 东西横径，两条岔路绕进林子
    _path(g, [(20, 19), (20, 12), (18, 12), (18, 4), (20, 4), (20, 1)])
    _path(g, [(8, 11), (16, 11), (16, 12), (26, 12), (33, 12)])
    _path(g, [(8, 11), (8, 6), (12, 6), (12, 8)])
    _path(g, [(33, 12), (33, 17), (26, 17), (26, 14)])
    _path(g, [(26, 12), (26, 15), (23, 15)])
    _block(g, 11, 3, 17, 8, "G")
    _block(g, 22, 6, 31, 8, "G")
    _block(g, 24, 14, 31, 17, "G")
    _block(g, 4, 13, 14, 17, "G")
    # 林间空地
    _block(g, 5, 5, 7, 7, "P")
    _put(g, [(6, 6)], "~")
    _put(g, [(5, 6), (7, 6), (5, 7), (6, 7), (7, 7)], "P")
    _put(g, [(26, 9), (26, 10), (26, 11)], "P")
    _put(g, [(26, 11)], "Y")                       # 3 号道馆（门在其下方）
    _put(g, [(26, 12)], "P")
    _put(g, [(12, 5)], "S")                        # 林中卡店
    _put(g, [(12, 6), (12, 7)], "P")
    # 密林
    forest_cells = []
    for (x0, y0, x1, y1) in [(2, 2, 9, 4), (22, 2, 25, 3), (28, 2, 37, 5),
                             (2, 8, 7, 12), (34, 6, 38, 11), (2, 18, 17, 18),
                             (27, 18, 38, 18), (12, 9, 15, 10)]:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                forest_cells.append((x, y))
    _put(g, forest_cells, "T")
    _put(g, [(17, 6), (18, 6), (17, 7), (22, 11), (23, 11), (30, 11), (9, 12)], "f")
    _put(g, [(16, 8), (21, 9), (27, 13)], "F")
    _put(g, [(19, 13), (34, 14)], "i")
    _put(g, [(8, 8)], "l")
    _put(g, [(20, 0)], "^")
    _put(g, [(20, 19)], "v")
    events = {(26, 12): "gym:3", (12, 7): "shop", (6, 5): "look:spring",
              (23, 15): "look:hollow"}
    npcs = [
        {"x": 10, "y": 6, "name": "森林守卫 森下", "deck": "RIVAL", "power": 3,
         "line": "这片林子认得我，不认得你。", "look": "hiker", "face": "down"},
        {"x": 24, "y": 8, "name": "迷路的旅人", "deck": None, "power": 0,
         "line": "往北是洞窟，没三枚徽章进不去。", "look": "trainer", "face": "left"},
        {"x": 21, "y": 17, "name": "采药的老婆婆", "deck": None, "power": 0,
         "line": "深草里长的蘑菇，煮汤最鲜。", "look": "elder", "face": "up"},
    ]
    exits = _exits([(20, 19, "town_lake", 20, 2), (20, 0, "cave", 20, 17, 3)])
    return _area("森之镇", g, events, npcs, exits, enc=0.14)


# ---------------------------------------------------------------- 5 岩窟镇
def _cave():
    g = _canvas(AREA_W, AREA_H, "#")
    _block(g, 2, 2, 38, 17, "R")                   # 洞窟主厅
    # 支洞：北侧高台、东侧长廊、南侧水潭
    _path(g, [(20, 18), (20, 15), (12, 15), (12, 11), (6, 11), (6, 7), (14, 7), (14, 12)])
    _path(g, [(20, 15), (24, 15), (24, 9), (30, 9), (30, 6), (35, 6)])
    _path(g, [(18, 18), (19, 18), (21, 18), (22, 18)])
    _block(g, 26, 12, 36, 16, "R")
    _block(g, 3, 3, 9, 6, "R")
    # 岩柱
    _put(g, [(6, 4), (7, 4), (6, 5), (12, 14), (13, 14), (31, 4), (32, 4),
             (34, 15), (9, 8), (26, 6), (17, 9), (23, 12), (29, 14), (4, 13)], "#")
    # 地下水潭 + 石桥
    _block(g, 3, 9, 5, 11, "~")
    _put(g, [(2, 9), (2, 10), (2, 11), (6, 9), (6, 10), (6, 11),
             (3, 8), (4, 8), (5, 8), (3, 12), (4, 12), (5, 12)], "R")
    _block(g, 16, 12, 22, 13, "~")
    _path(g, [(16, 13), (22, 13)], "=")
    _put(g, [(30, 9)], "Y")                        # 4 号道馆
    _put(g, [(30, 10), (30, 11)], "R")
    _put(g, [(20, 18)], "v")
    _put(g, [(20, 0)], "^")
    _put(g, [(39, 10)], ">")
    _path(g, [(38, 10), (34, 10), (34, 9), (30, 9)], "R")
    _path(g, [(20, 1), (20, 4), (26, 4), (26, 6)], "R")
    _put(g, [(24, 15)], "i")
    events = {(30, 10): "gym:4", (14, 12): "look:crystal",
              (17, 13): "look:underground_lake"}
    npcs = [
        {"x": 16, "y": 10, "name": "矿工 铁爷", "deck": None, "power": 0,
         "line": "洞里回声大，别乱喊。", "look": "miner", "face": "right"},
        {"x": 25, "y": 14, "name": "洞窟训练师 窟王", "deck": "RIVAL", "power": 4,
         "line": "想出去？先打赢我。", "look": "trainer", "face": "up"},
        {"x": 33, "y": 13, "name": "探洞的学徒", "deck": None, "power": 0,
         "line": "这洞里的石头会发光，像卡图的边框。", "look": "kid", "face": "left"},
    ]
    exits = _exits([(20, 18, "forest", 20, 1), (39, 10, "town_peak", 2, 10, 4)])
    return _area("岩窟镇", g, events, npcs, exits, enc=0.10)


# ---------------------------------------------------------------- 6 山顶镇
def _town_peak():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _path(g, [(1, 10), (7, 10), (7, 8), (14, 8), (14, 10), (19, 10), (24, 10),
              (24, 8), (32, 8), (32, 10), (38, 10)])
    _block(g, 6, 8, 14, 12, "P")                   # 西广场
    _block(g, 24, 8, 32, 12, "P")                  # 东广场
    _path(g, [(19, 10), (19, 1)], ".")             # 北上垭口
    _block(g, 18, 9, 20, 10, "P")
    _block(g, 15, 5, 21, 5, "P")
    _put(g, [(16, 4)], "S")
    _put(g, [(20, 4)], "H")
    _put(g, [(10, 9)], "Y")                        # 5 号道馆
    _put(g, [(10, 10), (10, 11)], "P")
    _put(g, [(28, 9)], "Y")                        # 6 号道馆
    _put(g, [(28, 10), (28, 11)], "P")
    # 雪线岩地与两段盘山路
    _block(g, 2, 2, 9, 6, "R")
    _block(g, 32, 2, 38, 6, "R")
    _path(g, [(9, 6), (9, 3), (5, 3)], "R")
    _path(g, [(32, 6), (35, 6), (35, 3)], "R")
    _path(g, [(7, 12), (7, 16), (13, 16), (13, 13)], ".")
    _path(g, [(27, 12), (27, 16), (34, 16), (34, 13)], ".")
    _path(g, [(19, 12), (19, 15), (16, 15), (16, 13)], ".")
    _put(g, [(4, 3), (5, 3), (35, 3), (36, 3), (3, 15), (4, 15), (30, 16)], "T")
    _put(g, [(11, 13), (12, 13), (27, 13), (28, 13), (17, 6), (23, 6)], "f")
    _put(g, [(8, 9), (13, 11), (26, 9), (31, 11)], "l")
    _put(g, [(15, 10), (23, 10), (19, 8)], "p")
    _put(g, [(12, 15), (30, 15)], "j")
    _put(g, [(19, 0)], "^")
    _put(g, [(0, 10)], "<")
    events = {(10, 10): "gym:5", (28, 10): "gym:6", (16, 5): "shop", (20, 5): "inn",
              (7, 14): "look:cliff", (34, 14): "look:hotspring"}
    npcs = [
        {"x": 14, "y": 6, "name": "登山者 峰子", "deck": "RIVAL", "power": 5,
         "line": "山顶的空气，最适合决斗。", "look": "hiker", "face": "down"},
        {"x": 24, "y": 6, "name": "炉边的老婆婆", "deck": None, "power": 0,
         "line": "北边的关卡镇，要六枚徽章才让过。", "look": "elder", "face": "right"},
        {"x": 31, "y": 14, "name": "卖热汤的老板", "deck": None, "power": 0,
         "line": "泡完温泉再决斗，手不会抖。", "look": "innkeeper", "face": "left"},
    ]
    exits = _exits([(0, 10, "cave", 37, 10), (19, 0, "gate", 20, 17, 6)])
    return _area("山顶镇", g, events, npcs, exits, enc=0.07)


# ---------------------------------------------------------------- 7 关卡镇
def _gate():
    g = _canvas(AREA_W, AREA_H, ",")
    _border(g)
    _path(g, [(1, 10), (6, 10), (6, 8), (15, 8), (15, 10), (19, 10), (19, 4),
              (20, 4), (20, 10), (24, 10), (24, 8), (34, 8), (34, 10), (38, 10)])
    _block(g, 5, 8, 15, 12, "P")
    _block(g, 24, 8, 34, 12, "P")
    _path(g, [(19, 19), (19, 13), (17, 13), (17, 11), (19, 11)])
    _block(g, 13, 12, 23, 14, "P")
    _put(g, [(10, 9)], "Y")                        # 7 号道馆
    _put(g, [(10, 10), (10, 11)], "P")
    _put(g, [(28, 9)], "Y")                        # 8 号道馆
    _put(g, [(28, 10), (28, 11)], "P")
    _block(g, 15, 5, 21, 5, "P")
    _put(g, [(16, 4)], "S")
    _put(g, [(20, 4)], "H")
    _put(g, [(19, 2), (20, 2)], "C")               # 冠军之门
    _put(g, [(19, 3), (20, 3)], "P")
    _put(g, [(20, 3)], "^")
    _put(g, [(3, 3), (4, 3), (35, 3), (36, 3), (3, 16), (4, 16), (35, 16), (22, 3)], "T")
    _put(g, [(7, 13), (8, 13), (31, 13), (32, 13), (12, 9), (26, 9)], "f")
    _put(g, [(7, 9), (13, 11), (30, 9), (33, 11)], "l")
    _put(g, [(12, 10), (26, 10), (18, 8)], "p")
    _put(g, [(9, 12), (29, 12), (17, 14)], "b")
    _put(g, [(19, 19)], "v")
    _put(g, [(21, 14)], "i")
    events = {(10, 10): "gym:7", (28, 10): "gym:8", (16, 5): "shop", (20, 5): "inn",
              (7, 11): "look:market", (31, 11): "look:blacksmith"}
    npcs = [
        {"x": 16, "y": 13, "name": "关卡守卫", "deck": None, "power": 0,
         "line": "集齐八枚徽章，冠军之门才会打开。", "look": "guard", "face": "down"},
        {"x": 22, "y": 11, "name": "卖卡的商人", "deck": None, "power": 0,
         "line": "八枚徽章的路，我在门口看了十年。", "look": "clerk", "face": "left"},
        {"x": 12, "y": 14, "name": "来自远方的挑战者", "deck": "BOSS", "power": 7,
         "line": "冠军之门前，先过我这一关。", "look": "warden", "face": "right"},
    ]
    exits = _exits([(19, 19, "town_peak", 19, 2),
                    (20, 3, "champion_road", 22, 26, 8)])
    return _area("关卡镇", g, events, npcs, exits, enc=0.05)


# ---------------------------------------------------------------- 室内房间
def _interior(kind, seed, title, back_area, back_at):
    """室内：15x10 正好一屏，进屋不用滚动。

    墙分两段——上段 "W" 是墙纸，下段 "N" 是护墙板 + 踢脚，侧面与底墙都用 "N"，
    这样一进屋先看到的是一整面墙，而不是一条细边。地面是错缝木地板，
    底墙中央一道槛 "y" 当门口，踩上去回到 back_area 的 back_at。
    家具按房型摆：卡店有长柜台 / 成排书架 / 试卡小桌，旅馆有柜台 / 两张餐桌 /
    三张床 / 灶，民居有餐桌配椅 / 书架 / 抽屉柜 / 灶 / 地毯，全是可看可摸的陈设。
    """
    W, H = 15, 10
    g = _canvas(W, H, "W")                   # 侧墙：护墙板
    for x in range(W):                       # 上墙：整面壁纸，窗与挂画嵌在下一排
        g[0][x] = "N"
        g[1][x] = "N"
    for x in range(W):                       # 底墙露出护墙板
        g[H - 1][x] = "W"
    # 顶墙开三扇窗、挂两幅画：有光进来，屋里才像屋子
    for x in (2, 7, 12):
        g[1][x] = "I"
    for x in (4, 10):
        g[1][x] = "J"
    g[H - 1][W // 2] = "y"
    _block(g, 1, 2, W - 2, H - 2, "u")       # 木地板
    door_x = W // 2
    g[H - 1][door_x] = "y"                   # 门槛（出口）
    g[H - 2][door_x] = "u"

    events = {}
    npcs = []

    def ev(x, y, key):
        events[(x, y)] = "look:%s" % key

    if kind == "shop":
        _block(g, 3, 4, 6, 4, "Q")                       # 四格长柜台
        _put(g, [(1, 2), (1, 3), (1, 4)], "V")           # 靠墙整排书架
        _put(g, [(13, 2), (13, 3)], "V")
        _put(g, [(10, 6)], "t")                         # 试卡小桌
        _put(g, [(9, 6), (11, 6)], "c")
        _put(g, [(12, 4)], "c")                         # 靠窗的试卡座
        _put(g, [(13, 7)], "V")                         # 角落展架
        _block(g, 5, 7, 8, 8, "U")                       # 门口地毯
        npcs.append({"x": 4, "y": 3, "name": title.split("·")[0] + "店主",
                     "deck": None, "power": 0, "shop": True,
                     "line": "欢迎，卡包刚到新的，先随便看。", "look": "clerk",
                     "face": "down"})
        npcs.append({"x": 10, "y": 3, "name": "对卡组的少年", "deck": "RIVAL",
                     "power": 2, "line": "我这张卡的边框是闪的，你看见没有？",
                     "look": "kid", "face": "down"})
        ev(4, 5, "counter")
        ev(1, 5, "shelf")
        ev(10, 7, "shop_table")
        ev(6, 7, "shop_rug")
    elif kind == "inn":
        _block(g, 2, 4, 4, 4, "Q")                       # 柜台
        _put(g, [(9, 4)], "t")                          # 楼上下来吃饭的桌
        _put(g, [(8, 4), (10, 4)], "c")
        _put(g, [(9, 7)], "t")
        _put(g, [(8, 7), (10, 7)], "c")
        _put(g, [(12, 2), (13, 2)], "z")                 # 两张床并排
        _put(g, [(13, 5)], "z")
        _put(g, [(1, 8)], "Z")                          # 灶
        _put(g, [(12, 7)], "V")
        _block(g, 6, 6, 7, 6, "U")
        _put(g, [(1, 2)], "V")
        _put(g, [(4, 8)], "V")                          # 另一侧书墙
        npcs.append({"x": 3, "y": 3, "name": title.split("·")[0] + "掌柜",
                     "deck": None, "power": 0, "inn": True,
                     "line": "住一晚？被褥刚晒过，热水管够。", "look": "innkeeper",
                     "face": "down"})
        npcs.append({"x": 6, "y": 3, "name": "刚打完牌的旅人", "deck": "RIVAL",
                     "power": 3, "line": "这里的床比决斗场舒服多了。",
                     "look": "trainer", "face": "right"})
        ev(3, 5, "inn_counter")
        ev(9, 5, "inn_table")
        ev(12, 3, "inn_bed")
        ev(1, 7, "inn_stove")
    else:
        # 民居：一道隔墙把房子分成"起居室 + 厨房"两间，从门洞穿过去
        for y in range(2, 8):
            if y != 6:
                g[y][8] = "W"                          # 隔墙通到地面，只留一个门洞
        g[6][8] = "u"                                   # 门洞：起居室 → 厨房
        _block(g, 9, 2, 13, 7, "K")                     # 厨房铺地砖，和起居室的木地板分开
        # 起居室（左）
        _put(g, [(2, 2), (3, 2)], "z")                   # 床
        _put(g, [(1, 6)], "V")                          # 书架
        _put(g, [(2, 7)], "X")                          # 抽屉柜
        _put(g, [(5, 5)], "t")                          # 小餐桌
        _put(g, [(4, 5), (6, 5)], "c")
        _block(g, 4, 7, 6, 7, "U")
        # 厨房（右）
        _put(g, [(12, 2)], "Z")                         # 灶
        _put(g, [(10, 2)], "Q")                         # 流水台
        _put(g, [(13, 4)], "V")
        _put(g, [(4, 2)], "V")                          # 起居室书墙
        _put(g, [(6, 3)], "c")                          # 窗边小椅
        _put(g, [(13, 7)], "c")
        _put(g, [(11, 5)], "t")                         # 厨房餐桌：盘子、杯子、烛台都在桌上
        _put(g, [(10, 5), (12, 5)], "c")
        npcs.append({"x": 11, "y": 6, "name": "屋里的主妇", "deck": None, "power": 0,
                     "line": "外面风大，进来喝口热的吧。锅上还温着汤。", "look": "innkeeper",
                     "face": "up"})
        npcs.append({"x": 4, "y": 6, "name": "在写作业的孩子", "deck": None, "power": 0,
                     "line": "我长大也要去冠军之路！先把算术写完……", "look": "kid",
                     "face": "up"})
        ev(5, 6, "dining_table")
        ev(1, 7, "bookshelf")
        ev(2, 3, "bed")
        ev(11, 4, "kitchen")
        ev(12, 3, "stove")
        ev(10, 3, "counter")
        ev(5, 8, "house_rug")

    exits = _exits([(door_x, H - 1, back_area, back_at[0], back_at[1])])
    for _e in exits:                        # 屋里出门也要按一下，别踩上去就滑出去
        _e["door"] = True
    return {"name": title, "rows": _rows(g), "events": events, "npcs": npcs,
            "exits": exits, "enc": 0.0, "indoor": True}


PORTALS = [
    ("in_home_shop", "shop", "卡店·决斗之镇", "town_home", (15, 5), (15, 6), 1),
    ("in_home_inn", "inn", "旅馆·决斗之镇", "town_home", (19, 5), (19, 6), 2),
    ("in_home_house", "house", "民居·决斗之镇", "town_home", (23, 5), (23, 6), 3),
    ("in_lake_shop", "shop", "卡店·湖畔镇", "town_lake", (8, 5), (8, 6), 4),
    ("in_lake_inn", "inn", "旅馆·湖畔镇", "town_lake", (12, 5), (12, 6), 5),
    ("in_lake_house", "house", "民居·湖畔镇", "town_lake", (16, 5), (16, 6), 6),
    ("in_forest_shop", "shop", "卡店·森之镇", "forest", (12, 7), (12, 8), 7),
    ("in_peak_shop", "shop", "卡店·山风镇", "town_peak", (16, 5), (16, 6), 8),
    ("in_peak_inn", "inn", "旅馆·山风镇", "town_peak", (20, 5), (20, 6), 9),
    ("in_gate_shop", "shop", "卡店·关卡镇", "gate", (16, 5), (16, 6), 10),
    ("in_gate_inn", "inn", "旅馆·关卡镇", "gate", (20, 5), (20, 6), 11),
]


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
    # 室内：镇上每一扇店门 / 家门，走上去就进屋；屋里的门槛再走回门口
    for (iid, kind, title, home, door, back, seed) in PORTALS:
        room = _interior(kind, seed, title, home, back)
        rows = room["rows"]
        spawn = (len(rows[0]) // 2, len(rows) - 2)
        out[iid] = room
        out[home]["exits"].append({"at": (door[0], door[1]), "to": iid,
                                   "pos": spawn, "need": 0, "door": True})
    return out


AREAS = _build()

ORDER = ["town_home", "route1", "town_lake", "forest", "cave", "town_peak",
         "gate", "champion_road", "champion_hall"] + [p[0] for p in PORTALS]


INDOOR = {p[0] for p in PORTALS}


def area(aid):
    return AREAS.get(aid) or AREAS[START_AREA]


def rows_of(aid):
    return area(aid)["rows"]


def events_of(aid):
    return area(aid)["events"]


def npcs_of(aid):
    return area(aid)["npcs"]


def exit_at(aid, x, y):
    """返回 (to_area, tx, ty, need, door)；不是出口返回 None。door=True 表示需要按键交互才进。"""
    for e in area(aid)["exits"]:
        if e["at"] == (x, y):
            return (e["to"], e["pos"][0], e["pos"][1], e["need"], bool(e.get("door")))
    return None


def door_at(aid, x, y):
    """该格是否是需要交互进入的门，返回 (to_area, tx, ty) 或 None"""
    for e in area(aid)["exits"]:
        if e["at"] == (x, y) and e.get("door"):
            return e["to"], e["pos"][0], e["pos"][1]
    return None


def door_name(aid):
    """区域显示名（用于门口提示）"""
    a = area(aid)
    return (a or {}).get("name") or aid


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


LOOKS = {
    "fountain": "喷泉水花溅到手背上，凉丝丝的。水底沉着几枚许愿的硬币。",
    "garden": "花坛里种着蓝铃和红三叶，花瓣上还挂着露水。",
    "well": "一口老井，井绳磨得发亮。往下喊一声，回声闷闷的。",
    "bridge": "木桥的板子被踩得发白，桥下的溪水撞着石头响。",
    "grove": "林子里有一块被踩平的草地，像谁常在这里打牌。",
    "field": "田垄整整齐齐，土是松的，能闻到雨后翻土的味道。",
    "pier": "栈桥尽头系着一条小船，桨上还挂着水草。",
    "pond": "池塘里的锦鲤聚在荷叶下，一有脚步声就散开。",
    "spring": "石缝里涌出一小股泉水，捧起来是甜的。",
    "hollow": "树洞里塞着一张写坏的卡牌，边缘被虫啃过。",
    "crystal": "岩壁上的晶簇泛着冷光，像被压缩的决斗能量。",
    "underground_lake": "地下湖静得没有一丝波纹，喊一声，回音绕三圈才散。",
    "cliff": "崖下是翻涌的云海，风大得能听见衣角在响。",
    "hotspring": "温泉冒着白汽，石头缝里咕嘟咕嘟地响，泡一会儿手就不抖了。",
    "market": "摊子上摆着卡包和单卡，摊主正把价格牌翻过来。",
    "blacksmith": "铁匠一锤一锤敲着决斗盘的外壳，火星溅到水桶里。",
    "counter": "柜台上摆着成排的卡包，玻璃罩下的单卡标着价钱。",
    "shelf": "架上的卡册按属性排好，翻两页就停不下来。",
    "shop_floor": "地毯软软的，店里有旧纸和油墨的味道。",
    "shop_rug": "门口的地毯被踩出一条浅痕，进来的人都在这里跺过脚。",
    "shop_table": "试卡的小桌上摊着几副拆开的牌，旁边压着记分纸。",
    "inn_stove": "灶上的锅还咕嘟着，热气把窗玻璃糊了一层白。",
    "house_rug": "地毯边角被踩得起了毛，踩上去暖乎乎的。",
    "kitchen": "厨房的案板上摊着切了一半的菜，锅里咕嘟着热气。",
    "stove": "灶膛里的火苗还在舔着锅底，暖得让人不想动。",
    "inn_counter": "柜台上摊着账本，钥匙挂在背后的木钉上。",
    "inn_table": "桌上还留着上一桌的牌阵，杯子里的茶是温的。",
    "inn_bed": "被褥晒得很蓬，枕头上有阳光的味道。",
    "dining_table": "桌上是热汤、面包和一碟腌菜，碗筷摆得整整齐齐。",
    "bookshelf": "书脊上写着《怪兽图鉴》《卡组构筑入门》，还有一本被翻旧的诗集。",
    "bed": "被子叠成方块，床头放着一个小小的怪兽玩偶。",
}


def look_text(key):
    return LOOKS.get(key) or "看不出什么特别的，但也不是完全没用。"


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


INDOOR_TEXT = {
    "shop": "推门进屋，纸墨味混着木地板的味道。柜台后有人在等你。",
    "inn": "屋里很暖，灶上的锅还咕嘟着。桌椅擦得干净。",
    "house": "屋主抬头笑了一下，屋里有饭菜的香气和小孩的说话声。",
}


def enter_text(aid):
    if aid in INDOOR:
        a = area(aid)
        for kind in ("shop", "inn", "house"):
            if kind in (a["name"].split("·")[0]):
                return INDOOR_TEXT[kind]
        return INDOOR_TEXT["house"]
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

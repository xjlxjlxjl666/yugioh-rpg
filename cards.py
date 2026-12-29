# 卡牌数据库：从 data/cards.json 加载全量卡池（官方中文卡名/数值）
# 兼容旧接口：MONSTERS / SPELLS / Card / STARTER_DECK / RIVAL_DECK / BOSS_DECK

import json
import os
import random
import sys

MAX_ATK = 5000

# ---------------------------------------------------------------- 数据定位
def _base_dir():
    """源码运行取本文件目录；PyInstaller 打包后取解包目录。"""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _candidates():
    here = os.path.dirname(os.path.abspath(__file__))
    c = [os.path.join(_base_dir(), "data", "cards.json"),
         os.path.join(here, "data", "cards.json"),
         os.path.join(os.path.dirname(os.path.realpath(sys.argv[0])), "data", "cards.json")]
    return c


def _load_json():
    for p in _candidates():
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return None


_RAW = _load_json() or {"monsters": [], "spells": []}

# ---------------------------------------------------------------- 内置经典卡（旧译名，有手绘像素模板）
LEGACY_MONSTERS = [
    ("栗子球", 300, 200, 1, "软乎乎的小毛球。虽然很弱，但很会躲。"),
    ("宝贝龙", 1200, 900, 3, "幼小的龙。翅膀还没长硬，脾气不小。"),
    ("时间魔术师", 500, 400, 2, "拨动时间的魔法师，总在关键时刻出现。"),
    ("圣妖精", 800, 2000, 4, "守护圣域的妖精，防御力惊人。"),
    ("哈比女郎", 1300, 1400, 4, "振翅的鸟人，爪风锐利。"),
    ("黑森林魔女", 1100, 1200, 4, "在森林深处调配药草的女巫。"),
    ("岩石巨兵", 1300, 2000, 4, "由岩石堆成的巨人，坚硬如墙。"),
    ("巨盾守护者", 100, 2600, 4, "举着巨盾的守卫，几乎打不穿。"),
    ("磁石战士", 1700, 1000, 4, "磁力驱动的战士，出手很快。"),
    ("双头龙", 1500, 1200, 5, "两颗头同时吐息，攻势凶猛。"),
    ("诅咒之龙", 2000, 1500, 5, "被诅咒缠身的龙，攻击力不俗。"),
    ("千年龙", 2400, 2000, 7, "活了千年的古龙，稳重而强大。"),
    ("暗黑骑士盖亚", 2300, 2100, 7, "骑着黑马的骑士，冲锋无人可挡。"),
    ("恶魔召唤", 2500, 1200, 6, "从黑暗中应召而来的恶魔。"),
    ("真红眼黑龙", 2400, 2000, 7, "赤红双眼的黑龙，一击灼烧全场。"),
    ("黑魔术师", 2500, 2100, 7, "最强的魔术师，攻守均衡。"),
    ("青眼白龙", 3000, 2500, 8, "以毁灭性攻击力著称的传说之龙。"),
    ("青眼亚白龙", 3000, 2500, 8, "亚种的青眼，同样拥有压倒性力量。"),
    ("真红眼暗钢龙", 2800, 2400, 8, "全身覆盖暗钢的真红眼进化体。"),
    ("电子终结龙", 4000, 2800, 10, "机械终极兵器，攻击力天下第一。"),
]
LEGACY_STYLE = {"栗子球": ("恶魔", "暗"), "宝贝龙": ("龙", "风"), "时间魔术师": ("魔法师", "光"),
                "圣妖精": ("天使", "光"), "哈比女郎": ("鸟兽", "风"), "黑森林魔女": ("魔法师", "暗"),
                "岩石巨兵": ("岩石", "地"), "巨盾守护者": ("战士", "地"), "磁石战士": ("岩石", "地"),
                "双头龙": ("龙", "风"), "诅咒之龙": ("龙", "暗"), "千年龙": ("龙", "光"),
                "暗黑骑士盖亚": ("战士", "地"), "恶魔召唤": ("恶魔", "暗"), "真红眼黑龙": ("龙", "暗"),
                "黑魔术师": ("魔法师", "暗"), "青眼白龙": ("龙", "光"), "青眼亚白龙": ("龙", "光"),
                "真红眼暗钢龙": ("龙", "暗"), "电子终结龙": ("机械", "光")}

# ---------------------------------------------------------------- 组织卡池
MONSTERS = {}      # name -> (atk, df, star, desc)  兼容旧接口
MON_INFO = {}      # name -> dict(race/attr/normal/cid/eff...)
MONSTER_LIST = []  # 按 ATK 降序，用于图鉴/卡组构建

for _m in _RAW.get("monsters", []):
    _n = _m.get("n")
    if not _n or _n in MON_INFO:
        continue
    _a, _d, _s = int(_m.get("a", 0)), int(_m.get("d", 0)), int(_m.get("s", 1))
    _desc = _m.get("desc", "")
    MONSTERS[_n] = (_a, _d, _s, _desc)
    MON_INFO[_n] = {"atk": _a, "df": _d, "star": _s, "desc": _desc,
                    "race": _m.get("r", "无"), "attr": _m.get("t", "无"),
                    "normal": bool(_m.get("normal")), "cid": _m.get("id", 0)}

for _n, _a, _d, _s, _desc in LEGACY_MONSTERS:
    if _n in MON_INFO:
        continue
    _race, _attr = LEGACY_STYLE.get(_n, ("无", "无"))
    MONSTERS[_n] = (_a, _d, _s, _desc)
    MON_INFO[_n] = {"atk": _a, "df": _d, "star": _s, "desc": _desc,
                    "race": _race, "attr": _attr, "normal": True, "cid": 0}

MONSTER_LIST = sorted(MON_INFO.keys(), key=lambda n: (-MON_INFO[n]["atk"], MON_INFO[n]["name"] if False else n))

# 魔法：name -> (effect, amount, desc)
SPELLS = {}
for _s in _RAW.get("spells", []):
    SPELLS[_s["n"]] = (_s["e"], int(_s.get("amt", 0)), _s.get("desc", ""))

# 卡池统计
def stats():
    races, attrs = {}, {}
    for n in MONSTER_LIST:
        i = MON_INFO[n]
        races[i["race"]] = races.get(i["race"], 0) + 1
        attrs[i["attr"]] = attrs.get(i["attr"], 0) + 1
    return {"monsters": len(MONSTER_LIST), "spells": len(SPELLS),
            "normal": sum(1 for n in MONSTER_LIST if MON_INFO[n]["normal"]),
            "races": races, "attrs": attrs}


EFFECT_TEXT = {"draw": "抽卡", "heal": "恢复LP", "damage": "伤害",
               "destroy_all": "全场破坏", "destroy_opp": "破坏敌怪", "buff_atk": "攻击强化"}


# 旧版魔法译名 -> 官方中文名（保证老存档不崩）
LEGACY_SPELL_ALIAS = {
    "闪电": "死亡流星",
    "治疗之泉": "治疗之神 迪安·凯特",
    "火花": "火球",
}


class Card:
    def __init__(self, name):
        name = LEGACY_SPELL_ALIAS.get(name, name)
        self.name = name
        self.mode = "atk"          # 场上表示：atk 攻击 / def 防御
        self.attacked = False
        self.face_down = False
        self.base_atk = 0
        self.base_df = 0
        if name in MON_INFO:
            info = MON_INFO[name]
            self.kind = "怪兽"
            self.atk = info["atk"]
            self.df = info["df"]
            self.star = info["star"]
            self.effect = None
            self.amount = 0
            self.desc = info["desc"]
            self.race = info["race"]
            self.attr = info["attr"]
            self.normal = info["normal"]
            self.cid = info["cid"]
        elif name in SPELLS:
            effect, amount, desc = SPELLS[name]
            self.kind = "魔法"
            self.atk = 0
            self.df = 0
            self.star = 0
            self.effect = effect
            self.amount = amount
            self.desc = desc
            self.race = ""
            self.attr = ""
            self.normal = False
            self.cid = 0
        else:
            raise KeyError("未知卡牌: %s" % name)
        self.base_atk = self.atk
        self.base_df = self.df

    def clone(self):
        c = Card(self.name)
        c.mode = self.mode
        c.attacked = self.attacked
        c.face_down = self.face_down
        c.atk = self.atk
        c.df = self.df
        return c

    def brief(self):
        if self.kind == "怪兽":
            return "%s 攻%d/防%d" % (self.name, self.atk, self.df)
        return "%s[魔法]" % self.name

    def effect_text(self):
        return EFFECT_TEXT.get(self.effect, str(self.effect))

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)



SPELL_PRICE = {"draw": 230, "heal": 250, "damage": 300,
               "destroy_all": 900, "destroy_opp": 600, "buff_atk": 350}


def price_of(card):
    """卡牌售价：魔法按效果类型定价，怪兽按星级/攻防"""
    if card.kind == "魔法":
        return SPELL_PRICE.get(card.effect, 250)
    base = 60 + card.star * 45 + card.atk // 12 + card.df // 25
    return int(base // 10 * 10)


def _deck(*specs):
    out = []
    for name, n in specs:
        for _ in range(n):
            out.append(Card(name))
    return out


# ---------------------------------------------------------------- 卡组
def STARTER_DECK():
    return _deck(("栗子球",1),("宝贝龙",3),("时间魔术师",1),("圣妖精",2),
                   ("哈比女郎",2),("黑森林魔女",2),("岩石巨兵",2),("巨盾守护者",2),
                   ("磁石战士",2),("双头龙",2),("诅咒之龙",2),("千年龙",2),
                   ("暗黑骑士盖亚",1),("恶魔召唤",1),("真红眼黑龙",1),("黑魔术师",1),
                   ("强欲之壶",3),("治疗之神 迪安·凯特",3),("火球",2),("黑洞",2),("天使的施舍",2),)


def RIVAL_DECK():
    return _deck(("栗子球",2),("宝贝龙",2),("哈比女郎",3),("黑森林魔女",2),
                   ("岩石巨兵",3),("磁石战士",3),("双头龙",3),("诅咒之龙",3),
                   ("千年龙",2),("暗黑骑士盖亚",2),("恶魔召唤",2),
                   ("强欲之壶",2),("治疗之神 迪安·凯特",2),("火球",2),("黑洞",1),
                   ("青眼亚白龙",1),)


def BOSS_DECK():
    return _deck(("栗子球",1),("圣妖精",2),("巨盾守护者",2),("岩石巨兵",2),
                   ("双头龙",2),("诅咒之龙",2),("千年龙",2),("暗黑骑士盖亚",3),
                   ("恶魔召唤",2),("真红眼黑龙",2),("黑魔术师",3),("青眼白龙",2),
                   ("青眼亚白龙",1),("电子终结龙",1),("真红眼暗钢龙",1),
                   ("强欲之壶",2),("治疗之神 迪安·凯特",2),("火球",2),)


FIELD_DECKS = {"RIVAL": RIVAL_DECK, "BOSS": BOSS_DECK}


# ---------------------------------------------------------------- 全池组卡
def filter_monsters(race=None, attr=None, star_min=1, star_max=12, normal_only=False):
    out = []
    for n in MONSTER_LIST:
        i = MON_INFO[n]
        if race and i["race"] != race:
            continue
        if attr and i["attr"] != attr:
            continue
        if not (star_min <= i["star"] <= star_max):
            continue
        if normal_only and not i["normal"]:
            continue
        out.append(n)
    return out


def random_deck(size=40, seed=None, race=None, attr=None, max_star=None, spell_ratio=0.18):
    """按星级曲线从全池构建卡组，保证可召唤性。"""
    rng = random.Random(seed)
    max_star = max_star or 12
    n_spell = max(2, int(round(size * spell_ratio)))
    n_mon = size - n_spell
    # 星级曲线：低星多，高星少
    curve = [(1, 2, 0.14), (3, 4, 0.40), (5, 6, 0.30), (7, max_star, 0.16)]
    pool = filter_monsters(race=race, attr=attr, star_max=max_star)
    by_star = {}
    for n in pool:
        by_star.setdefault(MON_INFO[n]["star"], []).append(n)
    picked = []
    for lo, hi, ratio in curve:
        need = int(round(n_mon * ratio))
        cand = [n for s, lst in by_star.items() if lo <= s <= hi for n in lst]
        if not cand:
            continue
        rng.shuffle(cand)
        picked.extend(cand[:need])
    # 补齐
    if len(picked) < n_mon:
        rest = [n for n in pool if n not in picked]
        rng.shuffle(rest)
        picked.extend(rest[:n_mon - len(picked)])
    picked = picked[:n_mon]
    # 同名卡最多 3 张
    out = []
    for n in picked:
        out.append(n)
    from collections import Counter
    cnt = Counter(out)
    final = []
    for n, c in cnt.items():
        final.extend([n] * min(c, 3))
    spells = list(SPELLS.keys())
    rng.shuffle(spells)
    deck = []
    for n in final:
        try:
            deck.append(Card(n))
        except KeyError:
            pass
    si = 0
    while len(deck) < size and spells:
        deck.append(Card(spells[si % len(spells)]))
        si += 1
    rng.shuffle(deck)
    return deck[:size]


def theme_decks(seed=20261229):
    """职业化主题卡组：不同种族/属性。"""
    out = {}
    themes = [("龙族", "龙", None), ("魔法师", "魔法师", None), ("机械", "机械", None),
              ("战士", "战士", None), ("暗属性", None, "暗"), ("光属性", None, "光")]
    for i, (label, race, attr) in enumerate(themes):
        out[label] = random_deck(40, seed=seed + i * 37, race=race, attr=attr)
    return out


if __name__ == "__main__":
    s = stats()
    print("怪兽 %d 种（通常 %d）/ 魔法 %d 种" % (s["monsters"], s["normal"], s["spells"]))
    print("初始卡组 %d 张" % len(STARTER_DECK()))
    print("对手卡组 %d 张 / BOSS %d 张" % (len(RIVAL_DECK()), len(BOSS_DECK())))
    d = random_deck(40, seed=1)
    print("全池随机卡组 %d 张，示例：%s" % (len(d), "、".join(c.name for c in d[:6])))

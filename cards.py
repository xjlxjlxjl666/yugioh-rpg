# -*- coding: utf-8 -*-
"""卡牌数据库：怪兽 / 魔法 / 卡组配置（GBA 风格文案，短句）"""

MAX_ATK = 4000

# name: (atk, df, star, 卡面描述)
MONSTERS = {
    "栗子球": (300, 200, 1, "软乎乎的小毛球。虽然很弱，但很会躲。"),
    "宝贝龙": (1200, 900, 3, "幼小的龙。翅膀还没长硬，脾气不小。"),
    "时间魔术师": (500, 400, 2, "拨动时间的魔法师，总在关键时刻出现。"),
    "圣妖精": (800, 2000, 4, "守护圣域的妖精，防御力惊人。"),
    "哈比女郎": (1300, 1400, 4, "振翅的鸟人，爪风锐利。"),
    "黑森林魔女": (1100, 1200, 4, "在森林深处调配药草的女巫。"),
    "岩石巨兵": (1300, 2000, 4, "由岩石堆成的巨人，坚硬如墙。"),
    "巨盾守护者": (100, 2600, 4, "举着巨盾的守卫，几乎打不穿。"),
    "磁石战士": (1700, 1000, 4, "磁力驱动的战士，出手很快。"),
    "双头龙": (1500, 1200, 5, "两颗头同时吐息，攻势凶猛。"),
    "诅咒之龙": (2000, 1500, 5, "被诅咒缠身的龙，攻击力不俗。"),
    "千年龙": (2400, 2000, 7, "活了千年的古龙，稳重而强大。"),
    "暗黑骑士盖亚": (2300, 2100, 7, "骑着黑马的骑士，冲锋无人可挡。"),
    "恶魔召唤": (2500, 1200, 6, "从黑暗中应召而来的恶魔。"),
    "真红眼黑龙": (2400, 2000, 7, "赤红双眼的黑龙，一击灼烧全场。"),
    "黑魔术师": (2500, 2100, 7, "最强的魔术师，攻守均衡。"),
    "青眼白龙": (3000, 2500, 8, "以毁灭性攻击力著称的传说之龙。"),
    "青眼亚白龙": (3000, 2500, 8, "亚种的青眼，同样拥有压倒性力量。"),
    "真红眼暗钢龙": (2800, 2400, 8, "全身覆盖暗钢的真红眼进化体。"),
    "电子终结龙": (4000, 2800, 10, "机械终极兵器，攻击力天下第一。"),
}

# name: (effect, amount, 卡面描述)
SPELLS = {
    "强欲之壶": ("draw", 2, "从卡组抽两张卡。"),
    "天使的施舍": ("draw", 2, "抽两张卡，量力而行。"),
    "治疗之泉": ("heal", 1200, "恢复自己 1200 点 LP。"),
    "闪电": ("damage", 1000, "对对手造成 1000 点伤害。"),
    "黑洞": ("damage", 1500, "吞掉对手 1500 点 LP。"),
}


class Card(object):
    """卡牌实例：每张牌都是独立对象（场上需要 mode / 攻击标记）"""

    def __init__(self, name):
        self.name = name
        self.mode = "atk"          # 场上表示：atk 攻击 / def 防御
        self.attacked = False      # 本回合是否已攻击
        self.face_down = False     # 里侧盖放
        if name in MONSTERS:
            atk, df, star, desc = MONSTERS[name]
            self.kind = "怪兽"
            self.atk = atk
            self.df = df
            self.star = star
            self.effect = None
            self.amount = 0
            self.desc = desc
        elif name in SPELLS:
            effect, amount, desc = SPELLS[name]
            self.kind = "魔法"
            self.atk = 0
            self.df = 0
            self.star = 0
            self.effect = effect
            self.amount = amount
            self.desc = desc
        else:
            raise KeyError("未知卡牌: %s" % name)

    def clone(self):
        c = Card(self.name)
        c.mode = self.mode
        c.attacked = self.attacked
        c.face_down = self.face_down
        return c

    def brief(self):
        if self.kind == "怪兽":
            return "%s 攻%d/防%d" % (self.name, self.atk, self.df)
        return "%s[魔法]" % self.name

    def effect_text(self):
        return {
            "draw": "抽卡",
            "heal": "恢复LP",
            "damage": "伤害",
        }.get(self.effect, str(self.effect))

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)


def _deck(*specs):
    out = []
    for name, n in specs:
        for _ in range(n):
            out.append(Card(name))
    return out


def STARTER_DECK():
    """玩家初始卡组：40 张，攻守兼备"""
    return _deck(
        ("栗子球", 3), ("宝贝龙", 3), ("时间魔术师", 2), ("圣妖精", 2),
        ("哈比女郎", 2), ("黑森林魔女", 2), ("岩石巨兵", 2), ("巨盾守护者", 2),
        ("磁石战士", 2), ("双头龙", 2), ("诅咒之龙", 2), ("千年龙", 2),
        ("暗黑骑士盖亚", 1), ("恶魔召唤", 1), ("真红眼黑龙", 1), ("黑魔术师", 1),
        ("强欲之壶", 3), ("治疗之泉", 3), ("闪电", 2), ("黑洞", 2), ("天使的施舍", 2),
    )


def RIVAL_DECK():
    """据点对手：中量级卡组"""
    return _deck(
        ("栗子球", 2), ("宝贝龙", 2), ("哈比女郎", 3), ("黑森林魔女", 2),
        ("岩石巨兵", 3), ("磁石战士", 3), ("双头龙", 3), ("诅咒之龙", 3),
        ("千年龙", 2), ("暗黑骑士盖亚", 2), ("恶魔召唤", 2),
        ("强欲之壶", 2), ("治疗之泉", 2), ("闪电", 2), ("黑洞", 1),
        ("青眼亚白龙", 1),
    )


def BOSS_DECK():
    """决斗王：顶级卡组"""
    return _deck(
        ("栗子球", 1), ("圣妖精", 2), ("巨盾守护者", 2), ("岩石巨兵", 2),
        ("双头龙", 2), ("诅咒之龙", 2), ("千年龙", 2), ("暗黑骑士盖亚", 3),
        ("恶魔召唤", 2), ("真红眼黑龙", 2), ("黑魔术师", 3), ("青眼白龙", 2),
        ("青眼亚白龙", 1), ("电子终结龙", 1), ("真红眼暗钢龙", 1),
        ("强欲之壶", 2), ("治疗之泉", 2), ("闪电", 2),
    )


FIELD_DECKS = {
    "RIVAL": RIVAL_DECK,
    "BOSS": BOSS_DECK,
}

if __name__ == "__main__":
    print("怪兽 %d 种 / 魔法 %d 种" % (len(MONSTERS), len(SPELLS)))
    print("初始卡组 %d 张" % len(STARTER_DECK()))
    print("对手卡组 %d 张 / BOSS %d 张" % (len(RIVAL_DECK()), len(BOSS_DECK())))

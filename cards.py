# 卡牌数据库
#   仓库只保存卡片 ID（data/card_ids.json，约 55KB）
#   完整卡牌信息走「本地缓存优先 + 百鸽 API 按需补齐」
#   数据来源：https://ygocdb.com/  接口 /api/v0/cards.zip 与 /api/v0/card/{id}
# 兼容旧接口：MONSTERS / SPELLS / Card / STARTER_DECK / RIVAL_DECK / BOSS_DECK

import json
import os
import random
import sys

MAX_ATK = 5000

API_BASE = "https://ygocdb.com/api/v0"
API_ZIP = API_BASE + "/cards.zip"
API_CARD = API_BASE + "/card/%d"
CACHE_TTL = 7 * 24 * 3600      # 缓存超过 7 天尝试更新一次

RACE = {0x1: "战士", 0x2: "魔法师", 0x4: "天使", 0x8: "恶魔", 0x10: "不死",
        0x20: "机械", 0x40: "水", 0x80: "炎", 0x100: "岩石", 0x200: "鸟兽",
        0x400: "植物", 0x800: "昆虫", 0x1000: "雷", 0x2000: "龙", 0x4000: "兽",
        0x8000: "兽战士", 0x10000: "恐龙", 0x20000: "鱼", 0x40000: "海龙",
        0x80000: "爬虫类", 0x100000: "念动力", 0x200000: "幻神兽",
        0x400000: "创造神", 0x800000: "幻龙", 0x1000000: "电子界"}
ATTR = {0x1: "地", 0x2: "水", 0x4: "炎", 0x8: "风", 0x10: "光", 0x20: "暗", 0x40: "神"}


def _pick(v, table):
    for bit, name in table.items():
        if v & bit:
            return name
    return "无"


# ---------------------------------------------------------------- 路径定位
def _base_dir():
    """源码运行取本文件目录；PyInstaller 打包后取解包目录。"""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _work_dir():
    """exe（或源码）所在的真实目录，用于写缓存。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _find(name, extra=()):
    """在多个候选位置查找数据文件。"""
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [
        os.path.join(_work_dir(), "data", name),
        os.path.join(_base_dir(), "data", name),
        os.path.join(here, "data", name),
    ] + list(extra)
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def _read_json(path):
    if not path:
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# ---------------------------------------------------------------- 卡池缓存
CARD_IDS = []            # 可玩怪兽 ID
CACHE = {}               # id -> [名字, 攻, 守, 星, 种族, 属性, 描述, 是否通常]
CACHE_SOURCE = "none"    # builtin / cache / network / none


def cache_file():
    return os.path.join(_work_dir(), "data", "card_cache.json")


def load_ids():
    raw = _read_json(_find("card_ids.json"))
    if not raw:
        return []
    return [int(x) for x in raw.get("ids", [])]


def load_cache():
    raw = _read_json(_find("card_cache.json"))
    if not raw:
        return {}
    cards = raw.get("cards") or {}
    return {int(k): v for k, v in cards.items()}


def _write_cache(cards, digest=""):
    path = cache_file()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"version": 3, "zip_md5": digest, "cards": {str(k): v for k, v in cards.items()}},
                      f, ensure_ascii=False, separators=(",", ":"))
        return True
    except Exception:
        return False


def _http_get(url, timeout=15):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "YGO-RPG/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_missing(ids, timeout=15, log=None):
    """联网补齐缺失的卡片信息，成功返回新增条数。"""
    if not ids:
        return 0
    got = {}
    # 首选一次性全量包（一次请求拿齐，最省事）
    try:
        import io
        import zipfile
        raw = _http_get(API_ZIP, timeout=timeout)
        z = zipfile.ZipFile(io.BytesIO(raw))
        full = json.loads(z.read("cards.json").decode("utf-8"))
        want = set(ids)
        for c in full.values():
            cid = int(c.get("id", 0))
            if cid not in want:
                continue
            d = c.get("data") or {}
            t = d.get("type", 0)
            got[cid] = [
                (c.get("cn_name") or c.get("sc_name") or str(cid)),
                int(d.get("atk", 0) or 0), int(d.get("def", 0) or 0), int(d.get("level", 1) or 1),
                _pick(d.get("race", 0), RACE), _pick(d.get("attribute", 0), ATTR),
                ((c.get("text") or {}).get("desc") or "").replace("\r", " ").replace("\n", " ").strip()[:44],
                1 if (t & 0x10) else 0,
            ]
        if log:
            log("卡池已从网络更新 %d 张" % len(got))
    except Exception:
        # 退化为逐张接口
        for cid in list(ids)[:400]:
            try:
                c = json.loads(_http_get(API_CARD % cid, timeout=6).decode("utf-8"))
                d = c.get("data") or {}
                got[cid] = [
                    (c.get("text") or {}).get("name", str(cid)),
                    int(d.get("atk", 0) or 0), int(d.get("def", 0) or 0), int(d.get("level", 1) or 1),
                    _pick(d.get("race", 0), RACE), _pick(d.get("attribute", 0), ATTR),
                    ((c.get("text") or {}).get("desc") or "").replace("\r", " ").replace("\n", " ").strip()[:44],
                    1 if ((d.get("type", 0)) & 0x10) else 0,
                ]
            except Exception:
                continue
        if log and got:
            log("卡池逐张补齐 %d 张" % len(got))
    return got


def ensure_cache(allow_network=True, log=None):
    """确保卡池可用：本地缓存 -> 联网补齐 -> 内置经典卡兜底。"""
    global CARD_IDS, CACHE, CACHE_SOURCE
    CARD_IDS = load_ids()
    CACHE = load_cache()
    CACHE_SOURCE = "cache" if CACHE else "none"
    if allow_network and CARD_IDS:
        missing = [i for i in CARD_IDS if i not in CACHE]
        # 缓存缺失过多时一次性补齐（首次运行）
        if missing and (len(missing) > 50 or not CACHE):
            got = fetch_missing(CARD_IDS, log=log)
            if got:
                CACHE.update(got)
                _write_cache(CACHE)
                CACHE_SOURCE = "network"
    return len(CACHE)


# ---------------------------------------------------------------- 魔法卡（引擎可实现的效果，手工挑选）
SPELL_RAW = [
    ("强欲之壶", "draw", 2, "从卡组抽 2 张卡。"),
    ("天使的施舍", "draw", 3, "抽 3 张卡，然后弃掉 2 张。"),
    ("暗之诱惑", "draw", 2, "抽 2 张卡。"),
    ("贪欲之壶", "draw", 2, "墓地回到卡组，抽 2 张卡。"),
    ("成金哥布林", "draw", 1, "对手恢复 1000 LP，自己抽 1 张。"),
    ("治疗之神 迪安·凯特", "heal", 1000, "自己恢复 1000 LP。"),
    ("天使的鲜血", "heal", 1000, "自己恢复 1000 LP。"),
    ("魔族的咖喱", "heal", 500, "自己恢复 500 LP。"),
    ("火球", "damage", 500, "给予对手 500 点伤害。"),
    ("火刑", "damage", 600, "给予对手 600 点伤害。"),
    ("雷鸣", "damage", 300, "给予对手 300 点伤害。"),
    ("死亡流星", "damage", 1000, "给予对手 1000 点伤害。"),
    ("黑洞", "destroy_all", 0, "破坏场上所有怪兽。"),
    ("雷击", "destroy_opp", 0, "破坏对手场上所有怪兽。"),
    ("恶魔之斧", "buff_atk", 1000, "装备怪兽攻击力上升 1000。"),
    ("巨大化", "buff_atk", 1000, "装备怪兽攻击力翻倍。"),
    ("魔导师之力", "buff_atk", 500, "每有 1 张魔法·陷阱，攻击力上升 500。"),
]

_RAW = {"monsters": [], "spells": [{"n": n, "e": e, "amt": a, "desc": d} for n, e, a, d in SPELL_RAW]}

# ---------------------------------------------------------------- 陷阱卡（效果明确、无结算歧义）
#   effect  ->  触发时机见 TRAP_TIMING：attack=对手攻击宣言 / summon=对手召唤成功 / own_main=自己主要阶段
TRAP_RAW = [
    ("攻击无力化", "negate_attack", 0, "对手怪兽攻击宣言时发动：那次攻击无效，该怪兽本回合不能再攻击。"),
    ("炸裂装甲", "destroy_attacker", 0, "对手怪兽攻击宣言时发动：破坏那只攻击的怪兽。"),
    ("神圣防护罩 -反射镜力-", "destroy_all_atk", 0, "对手怪兽攻击宣言时发动：对手场上攻击表示的怪兽全部破坏。"),
    ("魔法筒", "reflect_damage", 0, "对手怪兽攻击宣言时发动：那次攻击无效，给予对手该怪兽攻击力数值的伤害。"),
    ("和睦的使者", "no_battle_damage", 0, "对手怪兽攻击宣言时发动：本回合自己怪兽不会被战斗破坏，战斗伤害为 0。"),
    ("落穴", "destroy_summon", 1000, "对手召唤攻击力 1000 以上的怪兽时发动：破坏那只怪兽。"),
    ("强欲之瓶", "draw", 1, "盖放后，在自己的抽卡阶段自动发动：抽 1 张卡。"),
]

# 魔法 / 陷阱的官方卡片 ID：由百鸽官方卡库(ygocdb)按官方中文卡名精确解析后写入
# data/spelltrap.json，绝不使用记忆或猜测的 ID；文件缺失时这些卡只用像素图兜底。
ST_FILE = "spelltrap.json"
ST_IDS = {}


def load_spell_trap_ids():
    """name -> (官方卡片 ID, 卡种)，来源 data/spelltrap.json。"""
    raw = _read_json(_find(ST_FILE))
    out = {}
    if not raw:
        return out
    for name, v in (raw.get("cards") or {}).items():
        try:
            cid = int((v or {}).get("cid") or 0)
        except Exception:
            continue
        kind = (v or {}).get("kind") or ""
        if cid > 0 and kind in ("魔法", "陷阱"):
            out[name] = (cid, kind)
    return out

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

# ---------------------------------------------------------------- 卡图可用性
#   判据只有一条：官方卡图源（https://cdn.233.momobako.com/ygopro/pics/{id}.jpg）上是否真有这张图。
#   结论由 data/art_missing.json 提供（全量探测结果，仅收录确认 404 的卡片）。
#   本地 cache/cardimg 只是「已下载」的缓存，绝不作为「有没有官方卡图」的依据；
#   网络超时/连接异常一律视为「未知」，保留卡片、运行时按需下载。
ART_PROBE_FILE = "art_missing.json"
ART_SOURCE = "https://cdn.233.momobako.com/ygopro/pics/%d.jpg"

ART_IDS = set()                 # 本地已落盘的官方卡图 ID（仅用于显示统计/优先加载）
OFFICIAL_ART_MISSING = set()    # 官方源确认无卡图的 ID（唯一剔除依据）
ART_PROBE_META = {}             # 探测元信息（时间/来源/统计），仅用于展示


def art_dirs():
    """卡图缓存目录：exe/源码同目录优先，其次打包内置目录。"""
    out = []
    for d in (os.path.join(_work_dir(), "cache", "cardimg"),
              os.path.join(_base_dir(), "cache", "cardimg")):
        if d and d not in out:
            out.append(d)
    return out


def scan_art_ids():
    """扫描本地已落盘的官方卡图 ID 集合（0 号占位图不算）。"""
    ids = set()
    for d in art_dirs():
        try:
            for n in os.listdir(d):
                if not n.lower().endswith(".png"):
                    continue
                stem = os.path.splitext(n)[0]
                if stem.isdigit():
                    cid = int(stem)
                    if cid > 0:
                        ids.add(cid)
        except Exception:
            continue
    return ids


def has_art(name):
    """该怪兽在官方卡图源上是否有官方卡图（与本地是否已下载无关）"""
    info = MON_INFO.get(name)
    if not info:
        return False
    cid = int(info.get("cid") or 0)
    if cid <= 0:
        return False
    return cid not in OFFICIAL_ART_MISSING


def has_local_art(name):
    """本地是否已缓存该卡的官方卡图（图鉴/卡店可优先用，其余按需下载）"""
    info = MON_INFO.get(name)
    if not info:
        return False
    cid = int(info.get("cid") or 0)
    return bool(cid) and cid in ART_IDS


def load_official_missing():
    """读取官方卡图存在性探测结论。
    文件缺失/损坏 → 返回空集：读不到数据时宁可保留全部卡片，也不能把卡删掉。"""
    raw = _read_json(_find(ART_PROBE_FILE))
    if not raw:
        return set(), {}
    if isinstance(raw, list):
        ids, meta = raw, {}
    else:
        ids = raw.get("missing") or []
        meta = {k: raw[k] for k in ("probed_at", "source", "counts", "unknown_count")
                if raw.get(k) is not None}
    out = set()
    for x in ids:
        try:
            cid = int(x)
        except Exception:
            continue
        if cid > 0:
            out.add(cid)
    return out, meta


# ---------------------------------------------------------------- 组织卡池
MONSTERS = {}      # name -> (atk, df, star, desc)  兼容旧接口
MON_INFO = {}      # name -> dict(race/attr/normal/cid/eff...)
MONSTER_LIST = []  # 按 ATK 降序，用于图鉴/卡组构建
DROPPED_NO_ART = []  # 因缺官方卡图被清理的怪兽名


def _prune_without_art():
    """只剔除「官方卡图源确认没有卡图」的怪兽。
    以前按本地 cache/cardimg 是否有图判断，会把几千张尚未下载的卡误删；
    现在只认 data/art_missing.json 里确认 404 的 ID，其余全部保留并走运行时按需下载。
    网络异常、探测未完成一律保留（不能当成没图）。"""
    global MONSTER_LIST, ART_IDS, DROPPED_NO_ART, OFFICIAL_ART_MISSING, ART_PROBE_META
    ART_IDS = scan_art_ids()
    missing, meta = load_official_missing()
    OFFICIAL_ART_MISSING = missing
    ART_PROBE_META = meta
    dropped = []
    for n, i in list(MON_INFO.items()):
        try:
            cid = int(i.get("cid") or 0)
        except Exception:
            cid = 0
        if cid > 0 and cid in missing:
            dropped.append(n)
            MON_INFO.pop(n, None)
            MONSTERS.pop(n, None)
    DROPPED_NO_ART = sorted(dropped)
    MONSTER_LIST = sorted(MON_INFO.keys(), key=lambda n: (-MON_INFO[n]["atk"], n))
    return len(dropped)


def rebuild_pool():
    """用当前 CACHE + 内置经典卡重建内存卡池，并剔除官方源确认没有卡图的怪兽。"""
    global MONSTERS, MON_INFO, MONSTER_LIST
    MONSTERS = {}
    MON_INFO = {}
    for cid, v in CACHE.items():
        try:
            nm, a, d, s, race, attr, desc, is_normal = v
        except Exception:
            continue
        if not nm or nm in MON_INFO:
            continue
        a, d, s = int(a), int(d), int(s) if s else 1
        MONSTERS[nm] = (a, d, s, desc)
        MON_INFO[nm] = {"atk": a, "df": d, "star": s, "desc": desc,
                        "race": race, "attr": attr,
                        "normal": bool(is_normal), "cid": cid}

    # 内置经典卡（旧译名、没有官方卡片 ID）只在官方卡池不可用时兜底，
    # 正常情况不混进卡池——它们取不到官方卡图，且与官方命名的同一张卡重复。
    if len(MON_INFO) < 50:
        for _n, _a, _d, _s, _desc in LEGACY_MONSTERS:
            if _n in MON_INFO:
                continue
            _race, _attr = LEGACY_STYLE.get(_n, ("无", "无"))
            MONSTERS[_n] = (_a, _d, _s, _desc)
            MON_INFO[_n] = {"atk": _a, "df": _d, "star": _s, "desc": _desc,
                            "race": _race, "attr": _attr, "normal": True, "cid": 0}

    _prune_without_art()
    return len(MONSTER_LIST)



def sync(allow_network=True, log=None):
    """补齐卡池并重建内存索引，供菜单/启动时手动刷新调用。"""
    ensure_cache(allow_network=allow_network, log=log)
    return rebuild_pool()


ensure_cache(allow_network=False)
rebuild_pool()

# 魔法：name -> (effect, amount, desc)
SPELLS = {}
for _s in _RAW.get("spells", []):
    SPELLS[_s["n"]] = (_s["e"], int(_s.get("amt", 0)), _s.get("desc", ""))

# 陷阱：name -> (effect, amount, desc)
TRAPS = {}
for _n, _e, _a, _d in TRAP_RAW:
    TRAPS[_n] = (_e, int(_a), _d)

# 魔法 / 陷阱的官方卡片 ID（卡图走与怪兽同一套 cache/cardimg 机制）
ST_IDS = load_spell_trap_ids()
SPELL_IDS = {n: ST_IDS[n][0] for n in SPELLS if n in ST_IDS}
TRAP_IDS = {n: ST_IDS[n][0] for n in TRAPS if n in ST_IDS}

# 陷阱触发时机：盖放当回合不能发动，之后每次时点到来时由持有方决定是否发动
TRAP_TIMING = {
    "negate_attack": "attack", "reflect_damage": "attack",
    "destroy_attacker": "attack", "destroy_all_atk": "attack",
    "no_battle_damage": "attack", "destroy_summon": "summon",
    "draw": "own_main",
}


def cid_of(name):
    """任意卡名对应的官方卡片 ID（怪兽走官方卡池，魔法/陷阱走官方解析表）。"""
    info = MON_INFO.get(name)
    if info:
        try:
            return int(info.get("cid") or 0)
        except Exception:
            return 0
    v = ST_IDS.get(name)
    return v[0] if v else 0

# 卡池统计
def stats():
    races, attrs = {}, {}
    for n in MONSTER_LIST:
        i = MON_INFO[n]
        races[i["race"]] = races.get(i["race"], 0) + 1
        attrs[i["attr"]] = attrs.get(i["attr"], 0) + 1
    return {"monsters": len(MONSTER_LIST), "spells": len(SPELLS), "traps": len(TRAPS),
            "normal": sum(1 for n in MONSTER_LIST if MON_INFO[n]["normal"]),
            "races": races, "attrs": attrs}


EFFECT_TEXT = {"draw": "抽卡", "heal": "恢复LP", "damage": "伤害",
               "destroy_all": "全场破坏", "destroy_opp": "破坏敌怪", "buff_atk": "攻击强化"}

# 陷阱效果短名（卡面/详情用）
TRAP_TEXT = {"negate_attack": "攻击无效", "destroy_attacker": "破坏攻击怪兽",
             "destroy_all_atk": "全破攻表怪兽", "reflect_damage": "伤害反弹",
             "no_battle_damage": "战破免疫", "destroy_summon": "召唤时破坏",
             "draw": "抽卡"}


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
            # 官方卡片 ID（来自 data/spelltrap.json），卡面走官方卡图
            self.cid = ST_IDS.get(name, (0, ""))[0]
        elif name in TRAPS:
            effect, amount, desc = TRAPS[name]
            self.kind = "陷阱"
            self.atk = 0
            self.df = 0
            self.star = 0
            self.effect = effect
            self.amount = amount
            self.desc = desc
            self.race = ""
            self.attr = ""
            self.normal = False
            self.cid = ST_IDS.get(name, (0, ""))[0]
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
        return "%s[%s]" % (self.name, self.kind)

    def effect_text(self):
        if self.kind == "陷阱":
            return TRAP_TEXT.get(self.effect, str(self.effect))
        return EFFECT_TEXT.get(self.effect, str(self.effect))

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)



SPELL_PRICE = {"draw": 230, "heal": 250, "damage": 300,
               "destroy_all": 900, "destroy_opp": 600, "buff_atk": 350}

TRAP_PRICE = {"negate_attack": 500, "destroy_attacker": 550, "destroy_all_atk": 900,
              "reflect_damage": 700, "no_battle_damage": 450, "destroy_summon": 500,
              "draw": 300}


def price_of(card):
    """卡牌售价：魔法/陷阱按效果类型定价，怪兽按星级/攻防"""
    if card.kind == "魔法":
        return SPELL_PRICE.get(card.effect, 250)
    if card.kind == "陷阱":
        return TRAP_PRICE.get(card.effect, 500)
    base = 60 + card.star * 45 + card.atk // 12 + card.df // 25
    return int(base // 10 * 10)


def _deck(*specs):
    """构造卡组：自动跳过已被清理（不在当前卡池）的卡，保证卡组永远可用。"""
    out = []
    for name, n in specs:
        if name not in MON_INFO and name not in SPELLS and name not in TRAPS:
            continue
        for _ in range(int(n)):
            try:
                out.append(Card(name))
            except KeyError:
                break
    if not out:
        # 极端兜底：卡池里随便挑低星怪兽，保证能开局
        mons = [n for n in MONSTER_LIST if MON_INFO[n]["star"] <= 4][:10] or MONSTER_LIST[:10]
        out = [Card(n) for n in mons]
    return out


# ---------------------------------------------------------------- 卡组
def STARTER_DECK():
    """主角初始卡组：低星主力铺场 + 少量上级怪兽收尾，前期就能打出节奏。
    全部卡牌都带官方卡图（经过卡池清理校验）。"""
    return _deck(("栗子球", 1), ("时间魔术师", 2), ("食人植物", 2),
                 ("银牙狼", 3), ("岩石巨兵", 2), ("宝贝龙", 2),
                 ("牛头人", 3), ("双头恐龙王", 2), ("神圣人偶", 2),
                 ("精灵剑士", 2), ("鹰身女郎", 2), ("魔物狩人", 2),
                 ("诅咒之龙", 2), ("恶魔召唤", 2),
                 ("真红眼黑龙", 1), ("黑魔术师", 1),
                 ("强欲之壶", 2), ("天使的施舍", 1), ("治疗之神 迪安·凯特", 2),
                 ("火球", 2), ("黑洞", 1), ("雷击", 1))


def RIVAL_DECK():
    """路人对决卡组：中等强度，能稳定铺出 1600~2500 的怪兽。"""
    return _deck(("栗子球", 1), ("银牙狼", 3), ("猛犸的墓场", 2), ("宝贝龙", 2),
                 ("牛头人", 3), ("双头恐龙王", 3), ("铠蜥蜴", 2),
                 ("美杜莎的亡灵", 2), ("老虎斧战士", 2), ("精灵剑士", 2),
                 ("诅咒之龙", 2), ("恶魔召唤", 2), ("真红眼黑龙", 1),
                 ("强欲之壶", 2), ("火球", 2), ("治疗之神 迪安·凯特", 2), ("黑洞", 1),
                 ("炸裂装甲", 2), ("攻击无力化", 1), ("强欲之瓶", 1))


def BOSS_DECK():
    """城堡 BOSS 卡组：上级怪兽压制，2500~3000 打点。"""
    return _deck(("银牙狼", 2), ("岩石巨兵", 2), ("牛头人", 3), ("双头恐龙王", 2),
                 ("诅咒之龙", 2), ("审判者", 2), ("恶魔召唤", 3),
                 ("真红眼黑龙", 2), ("黑魔术师", 3), ("青眼白龙", 2), ("混沌战士", 1),
                 ("强欲之壶", 2), ("治疗之神 迪安·凯特", 2), ("火球", 2),
                 ("黑洞", 2), ("雷击", 2),
                 ("神圣防护罩 -反射镜力-", 1), ("魔法筒", 1), ("炸裂装甲", 2), ("和睦的使者", 1))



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
    traps = [n for n in TRAPS if TRAP_IDS.get(n)]
    rng.shuffle(traps)
    deck = []
    for n in final:
        try:
            deck.append(Card(n))
        except KeyError:
            pass
    si = 0
    while len(deck) < size and (spells or traps):
        if traps and si % 5 == 4:
            deck.append(Card(traps[(si // 5) % len(traps)]))
        elif spells:
            deck.append(Card(spells[si % len(spells)]))
        else:
            deck.append(Card(traps[si % len(traps)]))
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
    print("怪兽 %d 种（通常 %d）/ 魔法 %d 种 / 陷阱 %d 种"
          % (s["monsters"], s["normal"], s["spells"], s["traps"]))
    print("初始卡组 %d 张" % len(STARTER_DECK()))
    print("对手卡组 %d 张 / BOSS %d 张" % (len(RIVAL_DECK()), len(BOSS_DECK())))
    d = random_deck(40, seed=1)
    print("全池随机卡组 %d 张，示例：%s" % (len(d), "、".join(c.name for c in d[:6])))

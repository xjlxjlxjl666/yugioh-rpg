# 卡图模块：从百鸽卡图 CDN 按需下载，本地磁盘缓存
#   源：https://cdn.233.momobako.com/ygopro/pics/{卡片ID}.jpg
#   策略：先用缓存；缺失则后台线程下载；下载完成前用程序化像素图顶着

import os
import queue
import threading

import pygame

import cards

IMG_URL = "https://cdn.233.momobako.com/ygopro/pics/%d.jpg"
THUMB_W, THUMB_H = 210, 280     # 3:4 卡片比例，详情面板可原尺寸展开不糊
_MEM = {}                       # 内存缓存 id -> Surface
_FAILED = set()                 # 下载失败的不再重试
_QUEUE = queue.Queue()
_WORKER = None
_LOCK = threading.Lock()


def cache_dir():
    d = os.path.join(cards._work_dir(), "cache", "cardimg")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return None
    return d


def _thumb_path(cid):
    d = cache_dir()
    return os.path.join(d, "%d.png" % cid) if d else None


def _read_paths(cid):
    """读取候选：exe 同目录缓存（可写） -> 打包内置缓存（只读）。"""
    out = []
    p = _thumb_path(cid)
    if p:
        out.append(p)
    try:
        bundled = os.path.join(cards._base_dir(), "cache", "cardimg", "%d.png" % cid)
        if bundled not in out:
            out.append(bundled)
    except Exception:
        pass
    return out


def has_any_cache():
    d = cache_dir()
    if not d:
        return False
    try:
        return any(n.endswith(".png") for n in os.listdir(d))
    except Exception:
        return False


def load_cached(cid):
    """只从内存/磁盘取，不发起网络请求。"""
    if cid in _MEM:
        return _MEM[cid]
    for p in _read_paths(cid):
        if os.path.exists(p):
            try:
                surf = pygame.image.load(p).convert_alpha() if pygame.display.get_surface() \
                    else pygame.image.load(p)
                _MEM[cid] = surf
                return surf
            except Exception:
                continue
    return None


def _download(cid):
    """下载并生成缩略图，返回 Surface 或 None。"""
    try:
        import urllib.request
        req = urllib.request.Request(IMG_URL % cid, headers={
            "User-Agent": "YGO-RPG/1.0", "Referer": "https://ygocdb.com/"})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read()
        if len(raw) < 512:
            return None
        tmp = pygame.image.load_extended if False else None
        import io
        surf = pygame.image.load(io.BytesIO(raw))
        surf = surf.convert_alpha() if pygame.display.get_surface() else surf
        sw, sh = surf.get_size()
        # 先按原始比例缩到能装进 126x168 的最大尺寸，再多留一圈裁切余量
        k = max(THUMB_W / float(sw), THUMB_H / float(sh))
        nw, nh = max(THUMB_W, int(sw * k)), max(THUMB_H, int(sh * k))
        surf = pygame.transform.smoothscale(surf, (nw, nh))
        if nw > THUMB_W or nh > THUMB_H:
            surf = surf.subsurface(pygame.Rect((nw - THUMB_W) // 2, (nh - THUMB_H) // 2,
                                               THUMB_W, THUMB_H)).copy()
        p = _thumb_path(cid)
        if p:
            try:
                pygame.image.save(surf, p)
            except Exception:
                pass
        return surf
    except Exception:
        return None


def _worker():
    while True:
        cid = _QUEUE.get()
        if cid is None:
            return
        if cid in _MEM or cid in _FAILED:
            continue
        p = _thumb_path(cid)
        if p and os.path.exists(p):
            continue
        surf = _download(cid)
        with _LOCK:
            if surf is None:
                _FAILED.add(cid)
            else:
                _MEM[cid] = surf


def start_worker():
    global _WORKER
    if _WORKER and _WORKER.is_alive():
        return
    _WORKER = threading.Thread(target=_worker, name="cardart", daemon=True)
    _WORKER.start()


def request(cid):
    """请求后台下载某张卡图（不阻塞）。"""
    if not cid or cid in _MEM or cid in _FAILED:
        return
    start_worker()
    try:
        _QUEUE.put_nowait(cid)
    except Exception:
        pass


def get(cid):
    """取卡图：命中缓存立刻返回，否则排队下载并返回 None。"""
    if not cid:
        return None
    surf = load_cached(cid)
    if surf is not None:
        return surf
    request(cid)
    return None


def prefetch(card_names, limit=60):
    """预取一批卡名的卡图。"""
    n = 0
    for name in card_names:
        cid = 0
        try:
            cid = cards.cid_of(name)
        except Exception:
            info = cards.MON_INFO.get(name) or {}
            cid = info.get("cid") or 0
        if cid:
            request(cid)
            n += 1
            if n >= limit:
                break
    return n


def stats():
    d = cache_dir()
    if not d:
        return {"files": 0, "mb": 0.0, "mem": len(_MEM), "failed": len(_FAILED)}
    total, cnt = 0, 0
    try:
        for n in os.listdir(d):
            if n.endswith(".png"):
                cnt += 1
                total += os.path.getsize(os.path.join(d, n))
    except Exception:
        pass
    return {"files": cnt, "mb": round(total / 1048576, 2), "mem": len(_MEM), "failed": len(_FAILED)}

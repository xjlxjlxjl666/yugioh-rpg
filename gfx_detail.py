"""Tile detail layer.

The base tiles in gfx.py are fine in shape but only 4-8 variants each, so large
areas read as an obvious repeating pattern. This module adds two things without
touching the original painters:

1. variant expansion - every tile gets extra siblings with different speckles
2. per-terrain detail - grass blades, road grit, water glints, stone wear

Everything is deterministic (seeded) so a map looks identical between runs.
"""

import random

GRASS = (",", "G")
DIRT = (".",)
STONE = ("P",)
WATER = ("~",)
SHORE = ("s",)
ROCK = ("R",)
WALL = ("#",)


def _put(s, x, y, col):
    w, h = s.get_size()
    if 0 <= x < w and 0 <= y < h:
        s.set_at((x, y), col)


def _band(s, rng, top=True, col=(255, 255, 232), d0=0.5, d1=0.22):
    """A soft light/dark band along one edge, dithered so it never looks striped.

    col/d0/d1 让每条地形的压边用自己色调的亮色，避免石板广场上撒出一排白点。
    """
    w, h = s.get_size()
    if top:
        for y in (0, 1):
            for x in range(w):
                if rng.random() < (d0 if y == 0 else d1):
                    _put(s, x, y, col)
    else:
        for y in (h - 1, h - 2):
            for x in range(w):
                if rng.random() < (0.45 if y == h - 1 else 0.2):
                    _put(s, x, y, (26, 46, 30))


def _blades(s, rng, n, palette, tip):
    w, h = s.get_size()
    for _ in range(n):
        x = rng.randrange(1, w - 1)
        y = rng.randrange(6, h - 1)
        tall = rng.randint(2, 4)
        col = rng.choice(palette)
        for k in range(tall):
            _put(s, x, y - k, col)
        _put(s, x, y - tall, tip)
        if rng.random() < 0.4:
            _put(s, x + 1, y - 1, col)


def _grit(s, rng, n):
    w, h = s.get_size()
    for _ in range(n):
        x = rng.randrange(1, w - 1)
        y = rng.randrange(1, h - 1)
        shade = rng.choice([(188, 172, 138), (150, 132, 102), (208, 196, 164)])
        _put(s, x, y, shade)
        if rng.random() < 0.25:
            _put(s, x + 1, y, (120, 104, 80))


def _glint(s, rng, n):
    w, h = s.get_size()
    for _ in range(n):
        x = rng.randrange(1, w - 3)
        y = rng.randrange(3, h - 2)
        length = rng.randint(2, 4)
        for k in range(length):
            _put(s, x + k, y, (176, 214, 238))
        if rng.random() < 0.5:
            _put(s, x + 1, y + 1, (120, 176, 214))


def _wear(s, rng, n):
    w, h = s.get_size()
    for _ in range(n):
        x = rng.randrange(1, w - 2)
        y = rng.randrange(1, h - 2)
        _put(s, x, y, (152, 148, 128))
        if rng.random() < 0.3:
            _put(s, x + 1, y, (118, 116, 98))


def _crack(s, rng, n):
    w, h = s.get_size()
    for _ in range(n):
        x = rng.randrange(2, w - 3)
        y = rng.randrange(2, h - 3)
        for k in range(rng.randint(2, 4)):
            _put(s, x + k, y + (k % 2), (74, 70, 60))


def _moss(s, rng, n):
    for _ in range(n):
        x = rng.randrange(1, s.get_width() - 2)
        y = rng.randrange(1, s.get_height() - 2)
        _put(s, x, y, (86, 132, 74))
        if rng.random() < 0.4:
            _put(s, x, y + 1, (62, 104, 58))


def decorate(surf, ch, seed):
    """Return an enriched copy of one tile."""
    s = surf.copy()
    rng = random.Random(seed)
    if ch in GRASS:
        _blades(s, rng, rng.randint(6, 12),
                [(70, 142, 76), (52, 112, 58), (96, 168, 98), (44, 96, 52)],
                (156, 212, 122))
        if rng.random() < 0.5:
            _moss(s, rng, rng.randint(1, 3))
        _band(s, rng, True, (172, 208, 126), 0.34, 0.14)
    elif ch in DIRT:
        _grit(s, rng, rng.randint(10, 20))
        _crack(s, rng, rng.randint(0, 2))
        if rng.random() < 0.45:
            _blades(s, rng, rng.randint(1, 3),
                    [(74, 128, 66), (58, 108, 56)], (140, 196, 112))
        _band(s, rng, False)
    elif ch in STONE:
        _wear(s, rng, rng.randint(6, 12))
        if rng.random() < 0.35:
            _moss(s, rng, rng.randint(1, 3))
        _band(s, rng, True, (198, 192, 174), 0.30, 0.12)
    elif ch in WATER:
        _glint(s, rng, rng.randint(2, 5))
        _band(s, rng, True, (150, 202, 240), 0.26, 0.10)
    elif ch in SHORE:
        _grit(s, rng, rng.randint(4, 8))
        if rng.random() < 0.6:
            _moss(s, rng, rng.randint(1, 2))
    elif ch in ROCK:
        _wear(s, rng, rng.randint(5, 10))
        _crack(s, rng, rng.randint(1, 2))
    elif ch in WALL:
        _moss(s, rng, rng.randint(1, 4))
        _crack(s, rng, rng.randint(0, 2))
    return s


def expand_ground(g):
    """Double each terrain's variant count with freshly detailed siblings."""
    out = {}
    for ch, frames in g.items():
        grown = list(frames)
        for i, base in enumerate(frames):
            grown.append(decorate(base, ch, hash((ch, i)) & 0xFFFFFF))
        out[ch] = grown
    return out

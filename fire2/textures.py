"""
Part 15: small procedural textures for the grass and water tiles (made in code, no image files).
They are light grey-scale patterns: the tile colour multiplies them, so grass stays green and
water stays blue while the blades / ripples show on top.
"""
import math
import random

from panda3d.core import PNMImage, Texture, SamplerState, TextureStage

_cache = {}
N = 128


def _finish(img, name):
    tex = Texture(name)
    tex.load(img)
    tex.setWrapU(SamplerState.WM_repeat)
    tex.setWrapV(SamplerState.WM_repeat)
    tex.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    tex.setMagfilter(SamplerState.FT_linear)
    return tex


def _put(img, x, y, v):
    img.setXel(x % N, y % N, v, v, v)


def _dot(img, x, y, v, r=1):
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            _put(img, x + dx, y + dy, v)


def grass_texture():
    if "grass" in _cache:
        return _cache["grass"]
    rng = random.Random(15)
    img = PNMImage(N, N, 3)
    for y in range(N):
        for x in range(N):
            _put(img, x, y, 0.88 + rng.uniform(-0.05, 0.05))
    for _ in range(46):                        # tufts: three bold blades fanning out
        x, y = rng.randrange(N), rng.randrange(N)
        for lean in (-0.5, 0.0, 0.5):
            ln = rng.randint(12, 20)
            for i in range(ln):
                v = 0.5 + 0.4 * (i / ln)
                _dot(img, int(x + lean * i), y + i, v, 1 if i < ln * 0.6 else 0)
    for _ in range(40):                        # bright highlights
        _dot(img, rng.randrange(N), rng.randrange(N), 1.0, 1)
    tex = _finish(img, "grass")
    _cache["grass"] = tex
    return tex


def water_texture():
    if "water" in _cache:
        return _cache["water"]
    rng = random.Random(16)
    img = PNMImage(N, N, 3)
    for y in range(N):
        for x in range(N):
            w = math.sin(y / N * 6.283 * 3 + math.sin(x / N * 6.283 * 2) * 1.2)
            _put(img, x, y, 0.78 + 0.14 * w)
    for k in range(4):                         # bold light wave crests
        for x in range(N):
            yy = int(k * N / 4 + 8 + 7 * math.sin(x / N * 6.283 * 2 + k * 1.7))
            _dot(img, x, yy, 1.0, 1)
    for _ in range(14):                        # sparkles
        _dot(img, rng.randrange(N), rng.randrange(N), 1.0, 2)
    tex = _finish(img, "water")
    _cache["water"] = tex
    return tex


def mud_texture():
    if "mud" in _cache:
        return _cache["mud"]
    rng = random.Random(17)
    img = PNMImage(N, N, 3)
    for y in range(N):
        for x in range(N):
            v = 0.82 + 0.1 * math.sin(x / N * 6.283 * 3 + math.sin(y / N * 6.283 * 2) * 2) \
                + rng.uniform(-0.06, 0.06)
            _put(img, x, y, max(0.5, min(1.0, v)))
    for _ in range(40):                        # dark wet patches
        cx, cy, r = rng.randrange(N), rng.randrange(N), rng.randint(3, 8)
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                if xx * xx + yy * yy <= r * r:
                    _put(img, cx + xx, cy + yy, 0.58 + 0.05 * rng.random())
    for _ in range(30):                        # small pebbles
        cx, cy = rng.randrange(N), rng.randrange(N)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            _put(img, cx + dx, cy + dy, 1.0)
    tex = _finish(img, "mud")
    _cache["mud"] = tex
    return tex


def texture_for(kind):
    if kind == "mud":
        return mud_texture()
    if kind == "grass":
        return grass_texture()
    if kind == "water":
        return water_texture()
    return None


def apply_tile_texture(node, kind, x, y):
    """Textures a tile box. Each tile gets its own offset / turn so a field does not look tiled."""
    tex = texture_for(kind)
    if tex is None:
        return
    node.setTexture(tex)
    r = random.Random((x * 7919) ^ (y * 104729))
    node.setTexOffset(TextureStage.getDefault(), r.random(), r.random())

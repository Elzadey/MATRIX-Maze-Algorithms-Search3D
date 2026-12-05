"""
Feature E - nicer look while the search runs (and a bumpy mud texture).

  1. the cell the algorithm is checking RIGHT NOW is lit with a bright pulsing marker (the "head")
  2. cells that were just explored GLOW: they start bright, a little bigger, and settle into
     their normal explored color
  3. the final path is one continuous glowing line (fire2/path_fx.py)
  4. the character walks on that line (the path goes through the cell centers)
  5. mud floors get dark bumps / puddles, so they are recognised without the number
"""
import math
import random
import time as pytime

from panda3d.core import TransparencyAttrib, Vec4

from .settings import *  # noqa: F401,F403

COL_HEAD = C(255, 236, 90)         # the cell being checked now
GLOW_TIME = 0.8                    # seconds a freshly explored cell needs to settle


def _lerp(a, b, k):
    return Vec4(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k,
                a.z + (b.z - a.z) * k, a.w + (b.w - a.w) * k)


class SearchFxMixin:
    # ------------------------------------------------ explored cells that glow
    def explore_tile(self, parent, x, y, final, alpha=1.0):
        """An explored cell: bright and big at first, then it settles into `final`."""
        bright = _lerp(final, Vec4(1, 1, 1, 1), 0.85)
        t = self.box(parent, (x, y, 0.03), (1.3, 1.3, 0.08), bright)
        t.setTransparency(TransparencyAttrib.MAlpha)
        t.setAlphaScale(alpha)
        t.setLightOff()
        self.fx_fresh.append([t, pytime.perf_counter(), final, bright])
        return t

    # ------------------------------------------------ the cell checked right now
    def set_head(self, owner, parent, x, y, col=COL_HEAD):
        h = self.fx_heads.get(owner)
        if h is None or h["tile"].isEmpty():
            tile = self.box(parent, (x, y, 0.07), (1.0, 1.0, 0.06), col)
            tile.setTransparency(TransparencyAttrib.MAlpha)
            tile.setLightOff()
            orb = self.ball(parent, (x, y, 0.34), 0.42, col)
            orb.setLightOff()
            self.fx_heads[owner] = dict(tile=tile, orb=orb)
        else:
            h["tile"].setPos(x, y, 0.07)
            h["orb"].setPos(x, y, 0.34)

    def clear_head(self, owner):
        h = self.fx_heads.pop(owner, None)
        if h:
            for n in (h["tile"], h["orb"]):
                if not n.isEmpty():
                    n.removeNode()

    def clear_fx(self):
        """Forget all effects (their nodes were removed with run_root / race_root)."""
        self.fx_fresh.clear()
        self.fx_heads.clear()

    def update_search_fx(self):
        now = pytime.perf_counter()
        keep = []
        for e in self.fx_fresh:
            node, born, final, bright = e
            if node.isEmpty():
                continue
            k = (now - born) / GLOW_TIME
            if k >= 1:
                node.setColor(final)
                node.setScale(0.96, 0.96, 0.08)
                continue
            k = 1 - (1 - k) ** 2                       # ease out
            node.setColor(_lerp(bright, final, k))
            s = 1.3 - 0.34 * k
            node.setScale(s, s, 0.08)
            keep.append(e)
        self.fx_fresh[:] = keep
        pulse = 0.5 + 0.5 * math.sin(now * 12)
        for owner in list(self.fx_heads):
            h = self.fx_heads[owner]
            if h["tile"].isEmpty():
                del self.fx_heads[owner]
                continue
            h["orb"].setScale(self.sphere_scale * 0.42 * (0.8 + 0.5 * pulse))
            h["tile"].setAlphaScale(0.55 + 0.45 * pulse)

    # ------------------------------------------------ mud texture
    def mud_decor(self, parent, x, y, base):
        """Dark bumps / puddles and a few light pebbles on a mud tile."""
        rng = random.Random((x * 73856093) ^ (y * 19349663))
        dark = Vec4(base.x * 0.55, base.y * 0.55, base.z * 0.55, 1)
        light = Vec4(min(1, base.x * 1.3), min(1, base.y * 1.3), min(1, base.z * 1.3), 1)
        for i in range(6):
            n = self.sphere.copyTo(parent)
            n.setPos(x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), 0.0)
            if i < 4:                                   # flat dark puddles
                n.setScale(self.sphere_scale * rng.uniform(0.2, 0.34),
                           self.sphere_scale * rng.uniform(0.14, 0.26),
                           self.sphere_scale * 0.07)
                n.setColor(dark)
            else:                                       # small light clods
                d = rng.uniform(0.07, 0.11)
                n.setScale(self.sphere_scale * d, self.sphere_scale * d, self.sphere_scale * d * 0.8)
                n.setColor(light)

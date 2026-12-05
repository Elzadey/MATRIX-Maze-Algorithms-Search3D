"""
Final path effect: glowing orange line + pulsing lights (instead of plain colored tiles).
"""
import math
import time as pytime

from panda3d.core import TransparencyAttrib

from .settings import *  # noqa: F401,F403


class PathFxMixin:
    def glow_line(self, a, b):
        """A piece of the glowing line between two neighbouring path cells."""
        (x1, y1), (x2, y2) = a, b
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        sx, sy = abs(x2 - x1), abs(y2 - y1)
        halo = self.box(self.run_root, (cx, cy, 0.1), (sx + 0.3, sy + 0.3, 0.03), COL_GLOW_HALO)
        halo.setTransparency(TransparencyAttrib.MAlpha)
        halo.setLightOff()
        halo.setDepthWrite(False)
        core = self.box(self.run_root, (cx, cy, 0.13), (sx + 0.1, sy + 0.1, 0.05), COL_GLOW_LINE)
        core.setLightOff()
        self.markers += [halo, core]

    def glow_orb(self, x, y, idx, end=False):
        """A pulsing light on a path node."""
        halo = self.ball(self.run_root, (x, y, 0.28), 0.75 if end else 0.62, COL_ORB_HALO)
        halo.setTransparency(TransparencyAttrib.MAlpha)
        halo.setLightOff()
        halo.setDepthWrite(False)
        core = self.ball(self.run_root, (x, y, 0.28), 0.4 if end else 0.3,
                         COL_ORB_END if end else COL_ORB)
        core.setLightOff()
        self.markers += [halo, core]
        self.pulses.append((core, halo, core.getScale().x, halo.getScale().x, idx))

    def add_path_piece(self, path, i):
        x, y = path[i]
        if i > 0:
            self.glow_line(path[i - 1], path[i])
        last = len(path) - 1
        if i == 0 or i == last or i % 2 == 0:
            self.glow_orb(x, y, i, end=(i in (0, last)))

    def update_pulses(self):
        """Pulsing lights on the final path (a wave runs along the path)."""
        now = pytime.perf_counter()
        for core, halo, b1, b2, idx in self.pulses:
            k = 0.5 + 0.5 * math.sin(now * 5.0 - idx * 0.7)
            core.setScale(b1 * (0.85 + 0.3 * k))
            halo.setScale(b2 * (0.8 + 0.5 * k))
            halo.setAlphaScale(0.45 + 0.55 * k)

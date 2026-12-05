"""
Feature E (new) - MINI MAP, and feature F (new) - SEARCH SPEED SLIDER.

Mini map (top-right corner, key I to hide / show):
    walls, terrain (grass / mud / water / fire), the cells explored so far (light blue),
    the final path (orange), the start (green), the exit (gold square) and YOU (pink dot).
    It shows the WHOLE maze even in Third Person view, where you only see a small part.
    (It is hidden in the race, where five mazes are on screen anyway.)

Search Visualization Speed slider (bottom-right, and in Settings):
    how many explored cells are shown per second (before: REVEAL_RATE = 70, fixed).
    Left = slow (to understand the algorithm), right = fast (to see the result quickly).
    The value lives in fire2/state.py (state.reveal) and is used by the single run and the race.
    It also scales the final-path drawing and the walking speed of the character (state.pace()).
"""
import math
import time as pytime

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectFrame, DirectSlider
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import CardMaker, PNMImage, SamplerState, Texture, TextNode

from fire2 import state
from fire2.settings import *          # noqa: F401,F403

SPEED_MIN, SPEED_MAX = 5, 200         # explored cells per second
MM_SIZE = 0.5                         # mini map size on screen

MM_WALL = (0.16, 0.22, 0.36)
MM_FLOOR = (0.93, 0.91, 0.85)
MM_KIND = {"grass": (0.62, 0.80, 0.48), "mud": (0.55, 0.38, 0.24),
           "water": (0.25, 0.60, 0.85), "fire": (0.90, 0.30, 0.10)}
MM_EXPLORED = (0.45, 0.72, 0.95)
MM_PATH = (1.0, 0.55, 0.30)
MM_START = (0.1, 0.8, 0.2)
MM_GOAL = (1.0, 0.82, 0.1)


def _mixrgb(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


class HudMixin:
    # ------------------------------------------------------------ build
    def build_hud(self):
        self.hud_visible = False
        self.mm_on = True                    # the I key switches the mini map on / off
        self._mm_shown = False
        self._sp_shown = False
        self._mm_sig = None
        self.speed_blocks = []
        self._sp_lock = False
        self.build_minimap()
        # search speed slider, bottom-right, visible while playing
        self.speed_panel = self.make_speed_block(self.a2dBottomRight, -0.99, 0.2)
        self.speed_panel.hide()

    # ------------------------------------------------------------ speed slider
    def make_speed_block(self, parent, x, z, w=0.95):
        """The panel 'Search Visualization Speed' with a slider; (x, z) = its bottom-left corner."""
        f = DirectFrame(parent=parent, frameColor=(0, 0, 0, 0.78), frameSize=(0, w, 0, 0.3),
                        pos=(x, 0, z))
        val = OnscreenText(text=str(int(state.reveal)), parent=f, pos=(0.04, 0.215), scale=0.065,
                           fg=T_YELLOW, align=TextNode.ALeft, mayChange=True)
        OnscreenText(text="Search Visualization Speed", parent=f, pos=(w - 0.04, 0.235),
                     scale=0.038, fg=T_WHITE, align=TextNode.ARight, shadow=(0, 0, 0, 1))
        holder = []
        slider = DirectSlider(parent=f, range=(SPEED_MIN, SPEED_MAX), value=state.reveal,
                              pageSize=10, scale=(w - 0.12) / 2, pos=(w / 2, 0, 0.12),
                              frameColor=(0.25, 0.25, 0.3, 1), relief=DGG.FLAT,
                              thumb_frameSize=(-0.045, 0.045, -0.11, 0.11),
                              thumb_frameColor=(1, 1, 1, 1), thumb_relief=DGG.FLAT,
                              command=lambda: self.speed_changed(holder[0]))
        holder.append(slider)
        OnscreenText(text="Slow", parent=f, pos=(0.05, 0.03), scale=0.032, fg=T_GRAY,
                     align=TextNode.ALeft)
        OnscreenText(text="Fast", parent=f, pos=(w - 0.05, 0.03), scale=0.032, fg=T_GRAY,
                     align=TextNode.ARight)
        OnscreenText(text="slow = understand the algorithm, fast = quick result", parent=f,
                     pos=(w / 2, 0.03), scale=0.026, fg=T_GRAY, align=TextNode.ACenter)
        self.speed_blocks.append((val, slider))
        return f

    def speed_changed(self, src):
        if self._sp_lock:
            return
        v = int(round(src["value"]))
        state.reveal = v
        self._sp_lock = True
        try:
            for val, sl in self.speed_blocks:
                val.setText(str(v))
                if sl is not src and abs(sl["value"] - v) > 0.5:
                    sl["value"] = v
        finally:
            self._sp_lock = False

    # ------------------------------------------------------------ show / hide
    def hud_show(self):
        self.hud_visible = True              # update_hud() shows the slider panel

    def hud_hide(self):
        self.hud_visible = False
        self.speed_panel.hide()
        self._sp_shown = False
        self.mm_root.hide()
        self._mm_shown = False

    def toggle_minimap(self):
        self.mm_on = not self.mm_on
        self._mm_sig = None
        if hasattr(self, "settings_refresh"):      # Part 10: the settings screen + settings.json
            self.settings_refresh()
            self.save_prefs()

    # ------------------------------------------------------------ mini map
    def build_minimap(self):
        s = MM_SIZE
        self.mm_root = self.a2dTopRight.attachNewNode("minimap")
        self.mm_root.setPos(-s - 0.05, 0, -s - 0.06)
        DirectFrame(parent=self.mm_root, frameColor=(0, 0, 0, 0.85),
                    frameSize=(-0.015, s + 0.015, -0.015, s + 0.015))
        self.mm_img = PNMImage(W, H, 3)
        self.mm_tex = Texture("minimap")
        self.mm_tex.setMagfilter(SamplerState.FT_nearest)
        self.mm_tex.setMinfilter(SamplerState.FT_nearest)
        self.mm_tex.setWrapU(SamplerState.WM_clamp)
        self.mm_tex.setWrapV(SamplerState.WM_clamp)
        cm = CardMaker("mm")
        cm.setFrame(0, s, 0, s)
        self.mm_card = self.mm_root.attachNewNode(cm.generate())
        self.mm_card.setTexture(self.mm_tex)
        cs = s / W
        self.mm_cs = cs
        d = cs * 0.95
        self.mm_goal_out = DirectFrame(parent=self.mm_root, frameColor=(0, 0, 0, 1),
                                       frameSize=(-d, d, -d, d))
        self.mm_goal_in = DirectFrame(parent=self.mm_root, frameColor=(1, 0.82, 0.1, 1),
                                      frameSize=(-d * 0.7, d * 0.7, -d * 0.7, d * 0.7))
        self.place_minimap_goal()
        self.mm_hero_out = DirectFrame(parent=self.mm_root, frameColor=(1, 1, 1, 1),
                                       frameSize=(-cs * 0.9, cs * 0.9, -cs * 0.9, cs * 0.9))
        self.mm_hero = DirectFrame(parent=self.mm_root, frameColor=(1, 0.2, 0.55, 1),
                                   frameSize=(-cs * 0.62, cs * 0.62, -cs * 0.62, cs * 0.62))
        OnscreenText(text="MAP  (I)", parent=self.mm_root, pos=(s / 2, -0.055), scale=0.035,
                     fg=T_GRAY, shadow=(0, 0, 0, 1))
        self.mm_root.hide()

    def place_minimap_goal(self):
        """Put the gold exit square on the mini map where the exit is now (Part 7: it can move)."""
        g = self.mm_cell(GOAL[0], GOAL[1])
        for n in (self.mm_goal_out, self.mm_goal_in):
            n.setPos(g[0], 0, g[1])

    def mm_cell(self, x, y):
        """Center of maze cell (x, y) in the mini map's own coordinates."""
        return ((x + 0.5) * self.mm_cs, (y + 0.5) * self.mm_cs)

    def mm_draw(self):
        S = self.S
        ph = S["phase"]
        explored, path = set(), set()
        if ph in ("search", "mark", "walk", "done", "fire"):
            explored = set(S["order"][:S["i"]])
            if ph == "mark":
                path = set(S["path"][:S["pi"]])
            elif ph in ("walk", "done", "fire"):
                path = set(S["path"])
        img = self.mm_img
        for y in range(H):
            for x in range(W):
                if state.grid[y][x] == 1:
                    c = MM_WALL
                else:
                    c = MM_KIND.get(state.terrain[y][x], MM_FLOOR)
                    if (x, y) in explored:
                        c = _mixrgb(c, MM_EXPLORED, 0.65)
                    if (x, y) in path:
                        c = MM_PATH
                    if (x, y) == START:
                        c = MM_START
                img.setXel(x, H - 1 - y, c[0], c[1], c[2])      # image row 0 = top
        self.mm_tex.load(img)

    def update_hud(self):
        """Called every frame from the game's update()."""
        ph = self.S["phase"]
        # the slider panel steps aside while the comparison dashboard (charts) is open
        sp = self.hud_visible and not getattr(self, "dash_visible", False)
        if sp != self._sp_shown:
            self._sp_shown = sp
            if sp:
                self.speed_panel.show()
            else:
                self.speed_panel.hide()
        want = (self.hud_visible and self.mm_on and ph not in ("menu", "race", "race_done"))
        if want != self._mm_shown:
            self._mm_shown = want
            if want:
                self.mm_root.show()
            else:
                self.mm_root.hide()
        if not want:
            return
        S = self.S
        sig = (id(self.world), ph, S["i"], S["pi"], len(state.fire_on), len(S["order"]))
        if len(state.grid) != H:             # Part 6: no maze loaded - nothing to draw
            return
        if sig != self._mm_sig:
            self._mm_sig = sig
            self.mm_draw()
        p = self.hero.getPos()
        mx, mz = (p.x + 0.5) * self.mm_cs, (p.y + 0.5) * self.mm_cs
        k = 0.9 + 0.25 * math.sin(pytime.perf_counter() * 7)
        for n in (self.mm_hero, self.mm_hero_out):
            n.setPos(mx, 0, mz)
            n.setScale(k)

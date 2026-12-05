"""
Look of the maze environment (THEME in settings.py): thin walls, tiled floor, terrain colors,
numbers on tiles, sky and decorations. Only visuals - the maze logic is in the game file.
"""
import math
import random

from panda3d.core import (
    Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter, TextNode,
    TransparencyAttrib,
)

from . import state
from .settings import *  # noqa: F401,F403
from .state import grid, cost, terrain
from .textures import apply_tile_texture


class SceneryMixin:
    def setup_background(self):
        """Background color / sky for the chosen THEME."""
        if THEME == "clean":
            self.setBackgroundColor(*COL_NAVY)
        elif THEME == "pastel":
            self.setBackgroundColor(0.82, 0.72, 0.78)
            self.make_sky()
        else:
            self.setBackgroundColor(38 / 255, 92 / 255, 48 / 255)

    def make_sky(self):
        """Soft lilac -> peach gradient that always fills the screen (glued to the camera)."""
        vd = GeomVertexData("sky", GeomVertexFormat.getV3c4(), Geom.UHStatic)
        vw = GeomVertexWriter(vd, "vertex")
        cw = GeomVertexWriter(vd, "color")
        for x, z, col in ((-1, -1, SKY_BOTTOM), (1, -1, SKY_BOTTOM),
                          (1, 1, SKY_TOP), (-1, 1, SKY_TOP)):
            vw.addData3(x, 0, z)
            cw.addData4(*col)
        tris = GeomTriangles(Geom.UHStatic)
        tris.addVertices(0, 1, 2)
        tris.addVertices(0, 2, 3)
        geom = Geom(vd)
        geom.addPrimitive(tris)
        node = GeomNode("sky")
        node.addGeom(geom)
        sky = self.cam.attachNewNode(node)
        sky.setPos(0, 500, 0)
        sky.setScale(1600)
        sky.setTwoSided(True)
        sky.setLightOff(1)
        sky.setShaderOff(1)
        sky.setBin("background", 0)
        sky.setDepthTest(False)
        sky.setDepthWrite(False)

    def make_floor(self):
        if THEME == "clean":
            # grey slab under the tiles: shows as the thin grid lines between them
            self.box(self.render, ((W - 1) / 2, (H - 1) / 2, -0.2), (W, H, 0.2), C(196, 190, 178))
            return
        if THEME == "pastel":
            # dark sand slab under the tiles: shows as the grout between them
            self.box(self.render, ((W - 1) / 2, (H - 1) / 2, -0.2), (W + 0.2, H + 0.2, 0.2),
                     C(196, 176, 145))
            return
        self.box(self.render, ((W - 1) / 2, (H - 1) / 2, -0.12), (120, 120, 0.02), COL_MEADOW)

    def build_world(self):
        if self.world:
            self.world.removeNode()
        self.world = self.render.attachNewNode("world")
        if self.labels:
            self.labels.removeNode()
        self.labels = self.render.attachNewNode("labels")
        if getattr(self, "fire_root", None):
            self.fire_root.removeNode()
        self.fire_root = self.render.attachNewNode("fire")   # moving flames (not flattened)
        self.fires = []
        if not getattr(self, "fire_running", False):
            self.fire_running = True
            self.taskMgr.add(self.fire_task, "fire_task")
        numbers = LEVELS[state.level]["show_numbers"]
        rng = random.Random()                # only used for decoration (colors, flowers...)
        clean, pastel = THEME == "clean", THEME == "pastel"
        if clean:
            pal = CLEAN_TERRAIN
        elif pastel:
            pal = PASTEL_TERRAIN
        else:
            pal = dict(mud=COL_MUD, grass=COL_GRASS, water=COL_WATER)
        for y in range(H):
            for x in range(W):
                is_wall = grid[y][x] == 1
                if clean:
                    if x in (0, W - 1) or y in (0, H - 1):
                        continue                      # the frame is drawn in thin_walls()
                elif is_wall:
                    if pastel:
                        self.block(x, y, rng)
                    else:
                        self.hedge(x, y, rng)
                    continue
                if clean:
                    col = C(*CLEAN_FLOOR[(x + y) % 2])
                elif pastel:
                    col = C(*rng.choice(PASTEL_SAND))
                else:
                    col = COL_CREAM_A if (x + y) % 2 == 0 else COL_CREAM_B
                kind = "road" if is_wall else terrain[y][x]
                if kind in pal:
                    col = pal[kind]
                if (x, y) == START:
                    col = COL_GREEN
                if (x, y) == GOAL:
                    col = COL_GOLD
                z = -0.09 if kind == "water" else -0.05
                size = 1 if THEME == "garden" else 0.96
                tile = self.box(self.world, (x, y, z), (size, size, 0.1), col)
                if kind in ("grass", "water", "mud") and (x, y) not in (START, GOAL):
                    apply_tile_texture(tile, kind, x, y)       # Part 15: grass / water textures
                if kind == "mud":
                    self.mud_decor(self.world, x, y, col)      # fire2/search_fx.py
                if kind == "fire":
                    self.flame(x, y)
        if clean:
            self.thin_walls()
        elif pastel:
            self.decorate(rng)
        self.world.flattenStrong()

    def flame(self, x, y, parent=None, big=1.0):
        """Animated fire on a tile: a glowing ball of fire with flames that rise, shrink and
        flicker off it. The burnt tile stays where it is; only the flames move (fire_task)."""
        parent = parent if parent is not None else self.fire_root
        rng = random.Random(x * 131 + y * 17)         # fixed per tile: a stable, natural look
        core = self.ball(parent, (x, y, 0.3), 0.5, FIRE_CORE)
        core.setLightOff()
        glow = self.ball(parent, (x, y, 0.3), 0.72, FIRE_GLOW)
        glow.setLightOff()
        glow.setTransparency(TransparencyAttrib.MAlpha)
        glow.setDepthWrite(False)
        tongues = []
        for i in range(9):
            n = self.ball(parent, (x, y, 0.3), 0.3, FLAME_COLORS[0])
            n.setLightOff()
            ang = rng.uniform(0, 6.283)
            tongues.append(dict(n=n, ph=i / 9 + rng.uniform(-0.04, 0.04),
                                sp=rng.uniform(0.9, 1.5), r=rng.uniform(0.05, 0.22),
                                a=ang, sz=rng.uniform(0.34, 0.5), wob=rng.uniform(2, 5)))
        self.fires.append(dict(x=x, y=y, core=core, glow=glow, t=tongues, big=big,
                               ph=rng.uniform(0, 6.283)))

    def fire_task(self, task):
        """Every frame: flames rise from the tile, shrink, change red-orange-yellow, wobble."""
        now = task.time
        k = self.sphere_scale                     # ball() sizes are diameter * sphere_scale
        for f in self.fires:
            x, y = f["x"], f["y"]
            bg = f.get("big", 1.0)
            pulse = 1 + 0.12 * math.sin(now * 9 + f["ph"]) + 0.06 * math.sin(now * 23 + f["ph"])
            c = 0.5 * pulse
            f["core"].setScale(c * k * bg, c * k * bg, c * k * 1.15 * bg)
            g = 0.72 * (1 + 0.15 * math.sin(now * 6 + f["ph"]))
            f["glow"].setScale(g * k * bg, g * k * bg, g * k * bg)
            for t in f["t"]:
                p = (now * t["sp"] * 0.8 + t["ph"]) % 1.0      # 0 = base, 1 = top
                rise = p ** 0.9
                z = 0.28 + rise * 0.95 * bg
                r = t["r"] * (1 - p)                            # drifts to the middle going up
                a = t["a"] + now * 1.5 * t["wob"] * 0.2
                dx = r * math.cos(a) + 0.07 * math.sin(now * t["wob"] * 2 + t["ph"] * 9) * p
                dy = r * math.sin(a) + 0.07 * math.cos(now * t["wob"] * 2 + t["ph"] * 9) * p
                s = t["sz"] * (1 - p) ** 0.7 + 0.03
                t["n"].setPos(x + dx, y + dy, z)
                t["n"].setScale(s * k * bg, s * k * bg, s * k * bg * (1.5 - 0.5 * p))
                t["n"].setColor(FIRE_RAMP(p))
        return task.cont

    def thin_walls(self):
        """Thin walls on top of the grid: a thick frame + thin inner walls."""
        t, h = WALL_T, WALL_H

        def wall(x, y, sx, sy):
            self.box(self.world, (x, y, h / 2), (sx, sy, h), COL_WALL)
            self.box(self.world, (x, y, h + 0.02), (sx, sy, 0.04), COL_WALL_TOP)

        # outer frame (one cell thick)
        wall((W - 1) / 2, H - 1, W, 1)
        wall((W - 1) / 2, 0, W, 1)
        wall(0, (H - 1) / 2, 1, H - 2)
        wall(W - 1, (H - 1) / 2, 1, H - 2)
        # inner walls: a thin post on every wall cell, joined to the wall cells next to it
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if grid[y][x] != 1:
                    continue
                wall(x, y, t, t)
                if grid[y][x + 1] == 1:
                    wall(x + 0.5, y, 1.0, t)
                if grid[y + 1][x] == 1:
                    wall(x, y + 0.5, t, 1.0)
                if x == 1:
                    wall(x - 0.5, y, 1.0, t)
                if y == 1:
                    wall(x, y - 0.5, t, 1.0)

    def block(self, x, y, rng):
        """A chunky clay block: sage green, cream or terracotta, with a lighter top."""
        (r, g, b), _ = rng.choices(PASTEL_WALLS, weights=[w for _, w in PASTEL_WALLS])[0]
        self.box(self.world, (x, y, 0.75), (0.94, 0.94, 1.5), C(r, g, b))
        self.box(self.world, (x, y, 1.5), (0.86, 0.86, 0.1),
                 C(min(255, r + 18), min(255, g + 18), min(255, b + 18)))

    def decorate(self, rng):
        """Small cacti and rocks around the maze (outside the border)."""
        for _ in range(9):
            side = rng.choice("NSEW")
            t = rng.uniform(1, W - 2)
            off = rng.uniform(0.9, 1.5)
            x, y = {"N": (t, H - 0.5 + off), "S": (t, -0.5 - off),
                    "E": (W - 0.5 + off, t), "W": (-0.5 - off, t)}[side]
            if rng.random() < 0.65:
                self.cactus(x, y)
            else:
                self.rock(x, y, rng)

    def stretch(self, n, sz):
        s = n.getScale().x
        n.setScale(s, s, s * sz)

    def cactus(self, x, y):
        self.box(self.world, (x, y, -0.05), (0.8, 0.8, 0.1), C(222, 200, 160))
        green = C(104, 160, 98)
        self.stretch(self.ball(self.world, (x, y, 0.5), 0.3, green), 2.6)
        for s in (-1, 1):
            self.stretch(self.ball(self.world, (x + s * 0.2, y, 0.6), 0.18, green), 1.8)

    def rock(self, x, y, rng):
        n = self.ball(self.world, (x, y, 0.1), rng.uniform(0.3, 0.5), C(205, 198, 192))
        self.stretch(n, 0.6)

    def hedge(self, x, y, rng):
        """A grass hedge block, with grass tufts and sometimes a daisy on top."""
        self.box(self.world, (x, y, 0.75), (1, 1, 1.5), COL_HEDGE)
        self.box(self.world, (x, y, 1.52), (1, 1, 0.04), COL_HEDGE_TOP)
        for _ in range(5):
            t = self.box(self.world,
                         (x + rng.uniform(-0.32, 0.32), y + rng.uniform(-0.32, 0.32), 1.55),
                         (rng.uniform(0.2, 0.38), rng.uniform(0.05, 0.1), 0.05),
                         rng.choice(HEDGE_TUFTS))
            t.setH(rng.uniform(0, 180))
        if rng.random() < 0.22:
            self.flower(x + rng.uniform(-0.15, 0.15), y + rng.uniform(-0.15, 0.15), 1.58, rng)

    def flower(self, x, y, z, rng):
        """White daisy with a yellow-orange center (flat, looks good from above)."""
        r = rng.uniform(0.9, 1.15)
        a0 = rng.uniform(0, 60)
        for i in range(6):
            a = math.radians(a0 + i * 60)
            n = self.ball(self.world, (x + math.cos(a) * 0.17 * r, y + math.sin(a) * 0.17 * r, z),
                          0.22 * r, COL_PETAL)
            n.setScale(n.getScale().x, n.getScale().y, n.getScale().x * 0.45)
        self.ball(self.world, (x, y, z + 0.03), 0.17 * r, COL_POLLEN)

    def label(self, x, y, text, size, dark=False):
        """Flat text lying on a tile (readable from the helicopter view)."""
        tn = TextNode("lbl")
        tn.setText(text)
        tn.setAlign(TextNode.ACenter)
        tn.setTextColor(*((0.18, 0.2, 0.12, 1) if dark else (1, 1, 1, 1)))
        tn.setShadow(0.06, 0.06)
        tn.setShadowColor(*((1, 1, 1, 0.7) if dark else (0, 0, 0, 1)))
        holder = self.labels.attachNewNode("lbl_holder")
        holder.setPos(x, y, 0.16)
        holder.setP(-90)
        holder.setScale(size)
        t = holder.attachNewNode(tn)
        t.setZ(-0.33)                       # center the text vertically
        t.setLightOff()

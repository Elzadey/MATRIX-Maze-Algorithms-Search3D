"""
Victory effect when the character reaches the goal:
  * Confetti : 150-250 small colored quads, random velocity, gone after 2 seconds
  * Sound    : short "win" jingle (M mutes it, it goes through the game's play())
  * Banner   : "GOAL REACHED!"  +  algorithm | cost | steps
  * Camera   : quick zoom-in on the goal tile (helicopter view) and back
  * Girl     : jumps and waves with both arms up
"""
import math
import random
import struct
import wave
from pathlib import Path

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.interval.IntervalGlobal import Sequence, Func, Wait, LerpPosInterval
from direct.task import Task
from panda3d.core import Filename, Point3, TextNode, TransparencyAttrib, Vec3

from fire2.settings import GOAL, W, H, HELI_TILT, CAM_H, C

HERE = Path(__file__).resolve().parent.parent
CONFETTI_LIFE = 2.0
GRAVITY = 9.0
PALETTE = [C(255, 80, 90), C(255, 170, 40), C(255, 225, 60), C(90, 220, 110),
           C(70, 190, 255), C(150, 110, 255), C(255, 110, 200), C(255, 255, 255)]
ZOOM_TIME = 1.6


def make_victory_wav():
    path = HERE / "victory.wav"
    if path.exists():
        return path
    rate = 22050
    # rising arpeggio, then a bright final chord
    seq = [([523.25], 0.12), ([659.25], 0.12), ([783.99], 0.12), ([1046.5], 0.14),
           ([523.25, 659.25, 783.99, 1046.5], 0.7)]
    frames = bytearray()
    for freqs, dur in seq:
        n = int(rate * dur)
        for i in range(n):
            t = i / rate
            env = min(1.0, i / 200) * (1 - i / n) ** 1.5
            v = sum(math.sin(2 * math.pi * f * t) + 0.3 * math.sin(4 * math.pi * f * t)
                    for f in freqs) / len(freqs)
            frames += struct.pack("<h", int(32767 * 0.45 * env * v / 1.3))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return path


class VictoryMixin:
    def build_victory(self):
        self.confetti = []
        self.goal_banner = None
        self.zoom_t = None
        try:
            p = make_victory_wav()
            self.snd["victory"] = self.loader.loadSfx(Filename.fromOsSpecific(str(p)))
        except Exception as e:
            print("victory sound disabled:", e)

    # ---------------------------------------------------------- confetti
    def spawn_confetti(self, x, y, count=None, parent=None):
        count = count or random.randint(150, 250)
        parent = parent or self.render
        for _ in range(count):
            n = self.cube.copyTo(parent)
            n.setPos(x, y, 0.6)
            n.setScale(random.uniform(0.08, 0.16), random.uniform(0.05, 0.1), 0.012)
            n.setColor(random.choice(PALETTE))
            n.setLightOff()
            n.setTwoSided(True)
            n.setHpr(random.uniform(0, 360), random.uniform(0, 360), random.uniform(0, 360))
            n.setTransparency(TransparencyAttrib.MAlpha)
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(1.0, 4.5)
            self.confetti.append(dict(
                n=n, t=0.0,
                v=Vec3(math.cos(a) * sp, math.sin(a) * sp, random.uniform(3.0, 8.0)),
                w=Vec3(random.uniform(-500, 500), random.uniform(-500, 500), random.uniform(-500, 500))))

    def update_confetti(self, dt):
        keep = []
        for p in self.confetti:
            p["t"] += dt
            if p["t"] >= CONFETTI_LIFE:
                p["n"].removeNode()
                continue
            n, v = p["n"], p["v"]
            v.z -= GRAVITY * dt
            v.x *= 1 - 0.8 * dt
            v.y *= 1 - 0.8 * dt
            pos = n.getPos() + v * dt
            if pos.z < 0.06:
                pos.z = 0.06
                v.z = 0
                v.x *= 0.85
                v.y *= 0.85
            n.setPos(pos)
            n.setHpr(n.getHpr() + p["w"] * dt)
            left = CONFETTI_LIFE - p["t"]
            if left < 0.4:
                n.setAlphaScale(left / 0.4)
            keep.append(p)
        self.confetti = keep

    def clear_confetti(self):
        for p in self.confetti:
            p["n"].removeNode()
        self.confetti = []

    # ---------------------------------------------------------- banner
    def show_goal_banner(self, name, cost_, steps):
        """Result card in the same look as the rest of the interface: dark card, thin border,
        green accent, a check badge, and three stat tiles (algorithm, cost, steps)."""
        from compare.colors import ALGO_ORDER, algo_rgb
        from ui.components import button, fade_in, label
        from ui.theme import COL, FONT
        self.hide_goal_banner()
        w, h = 1.06, 0.60
        f = DirectFrame(parent=self.aspect2d, frameColor=(0, 0, 0, 0), frameSize=(-w / 2, w / 2, -h / 2, h / 2),
                        pos=(0, 0, 0.08), sortOrder=60)
        DirectFrame(parent=f, frameColor=(0, 0, 0, 0.45),
                    frameSize=(-w / 2 + 0.02, w / 2 + 0.02, -h / 2 - 0.02, h / 2 - 0.02))      # soft shadow
        DirectFrame(parent=f, frameColor=COL.BORDER,
                    frameSize=(-w / 2 - 0.004, w / 2 + 0.004, -h / 2 - 0.004, h / 2 + 0.004))
        DirectFrame(parent=f, frameColor=(0.075, 0.09, 0.14, 0.97), frameSize=(-w / 2, w / 2, -h / 2, h / 2))
        DirectFrame(parent=f, frameColor=COL.SUCCESS, frameSize=(-w / 2, w / 2, h / 2 - 0.012, h / 2))
        # round check badge
        badge = DirectFrame(parent=f, frameColor=(0, 0, 0, 0), pos=(0, 0, h / 2 - 0.115))
        for rad, col in ((0.062, (0.12, 0.30, 0.18, 1)), (0.048, COL.SUCCESS)):
            d = self._disc(rad, col)
            d.reparentTo(badge)
        for (x, z, ln, ang) in ((-0.019, -0.010, 0.036, 45), (0.013, -0.003, 0.064, -45)):
            DirectFrame(parent=badge, frameColor=(0.06, 0.12, 0.08, 1), pos=(x, 0, z),
                        frameSize=(-ln / 2, ln / 2, -0.0065, 0.0065), hpr=(0, 0, ang))
        label(f, "GOAL REACHED", (0, h / 2 - 0.235), kind="heading", scale=0.062)
        label(f, f"{name} found the exit", (0, h / 2 - 0.292), kind="small")
        tiles = (("ALGORITHM", name, algo_rgb(name) if name in ALGO_ORDER else COL.TEXT_PRIMARY),
                 ("PATH COST", str(cost_), COL.TEXT_PRIMARY),
                 ("PATH STEPS", str(steps), COL.TEXT_PRIMARY))
        tw, gap = 0.30, 0.03
        x0 = -(3 * tw + 2 * gap) / 2
        for k, (cap, val, col) in enumerate(tiles):
            x = x0 + k * (tw + gap)
            DirectFrame(parent=f, frameColor=(0.12, 0.145, 0.21, 1),
                        frameSize=(x, x + tw, -0.115, -0.005 + 0.0), pos=(0, 0, 0.0))
            label(f, cap, (x + tw / 2, -0.04), kind="tiny", scale=0.025)
            label(f, val, (x + tw / 2, -0.093), kind="heading", scale=0.055, fg=col)
        button(f, "Continue", (0, 0, -h / 2 + 0.07), self.hide_goal_banner, kind="primary",
               width=0.36, height=0.075, text_scale=FONT.SMALL)
        f.setScale(0.92)
        f.scaleInterval(0.25, 1.0, blendType="easeOut").start()
        fade_in(f, 0.25)
        self.goal_banner = f
        self.taskMgr.remove("hide_goal_banner")
        self.taskMgr.doMethodLater(5.0, lambda t: (self.hide_goal_banner(), Task.done)[1],
                                   "hide_goal_banner")

    @staticmethod
    def _disc(radius, col, seg=40):
        """A filled round shape for 2D (DirectGUI frames are rectangles only)."""
        from panda3d.core import (Geom, GeomNode, GeomTrifans, GeomVertexData, GeomVertexFormat,
                                  GeomVertexWriter, NodePath)
        vd = GeomVertexData("disc", GeomVertexFormat.getV3(), Geom.UHStatic)
        vw = GeomVertexWriter(vd, "vertex")
        vw.addData3(0, 0, 0)
        for i in range(seg + 1):
            a = 2 * math.pi * i / seg
            vw.addData3(radius * math.cos(a), 0, radius * math.sin(a))
        fan = GeomTrifans(Geom.UHStatic)
        fan.addConsecutiveVertices(0, seg + 2)
        fan.closePrimitive()
        g = Geom(vd)
        g.addPrimitive(fan)
        n = GeomNode("disc")
        n.addGeom(g)
        np_ = NodePath(n)
        np_.setColor(*col)
        np_.setTransparency(TransparencyAttrib.MAlpha)
        return np_

    def hide_goal_banner(self):
        self.taskMgr.remove("hide_goal_banner")
        if self.goal_banner is not None:
            self.goal_banner.destroy()
            self.goal_banner = None

    # ---------------------------------------------------------- the whole effect
    def celebrate(self, name, cost_, steps):
        """Single run reached the goal."""
        self.spawn_confetti(GOAL[0], GOAL[1])
        self.play("victory")
        self.show_goal_banner(name, cost_, steps)
        # the girl jumps with both arms up
        for a in self.arms:
            a.setP(-150)
        Sequence(
            LerpPosInterval(self.vis, 0.22, Point3(0, 0, 0.45), blendType="easeOut"),
            LerpPosInterval(self.vis, 0.22, Point3(0, 0, 0), blendType="easeIn"),
            LerpPosInterval(self.vis, 0.22, Point3(0, 0, 0.3), blendType="easeOut"),
            LerpPosInterval(self.vis, 0.22, Point3(0, 0, 0), blendType="easeIn"),
            Wait(1.2),
            Func(self.reset_pose),
        ).start()
        if self.S["mode"] == "heli" and HELI_TILT > 0:
            self.zoom_t = 0.0

    def hide_victory(self):
        """A new run / maze starts: everything of the effect goes away."""
        self.clear_confetti()
        self.hide_goal_banner()
        was_zooming = self.zoom_t is not None
        self.zoom_t = None
        if was_zooming and self.S["mode"] == "heli":
            self.set_mode("heli")           # put the camera back where the zoom left it

    def update_victory(self, dt):
        if self.confetti:
            self.update_confetti(dt)
        if self.zoom_t is None:
            return
        if self.S["mode"] != "heli":
            self.zoom_t = None
            return
        self.zoom_t += dt
        if self.zoom_t >= ZOOM_TIME:
            self.zoom_t = None
            self.set_mode("heli")
            return
        k = math.sin(math.pi * self.zoom_t / ZOOM_TIME)
        k = k * k * (3 - 2 * k)                       # smooth in and out
        cx, cy = (W - 1) / 2, (H - 1) / 2
        centre = Vec3(cx, cy, 0)
        goal = Vec3(GOAL[0], GOAL[1], 0)
        p0 = Vec3(cx, cy - HELI_TILT * CAM_H, CAM_H * 0.92)
        p1 = goal + (p0 - centre) * 0.45
        self.camera.setPos(p0 + (p1 - p0) * k)
        self.camera.lookAt(Point3(*(centre + (goal - centre) * k)))

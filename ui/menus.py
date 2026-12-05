"""
Feature F - User Interface.

The program opens on a MAIN MENU (built in ui/main_menu.py; clickable buttons, no key shortcuts to learn):

    MAZE SEARCH 3D
      Play         -> level select (Easy / Medium / Hard), then the maze
      Custom Maze  -> paint your own maze with the mouse, then run the algorithms on it
      How to Play  -> Part 9: four tabs (algorithms, data structures, maze elements, controls)
      Settings     -> Part 10: sound, mini map, key hints, start camera, speed (saved)
      Exit

Esc goes back one screen (from the game back to the main menu, from the main menu it quits).
The old key shortcuts (1-5, A, D, R, N, L ...) still work in the game.
"""
import sys
from collections import deque

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import MouseButton, Point3, TextNode

from fire2 import state
from fire2.settings import *          # noqa: F401,F403
from ui.editor import EditorMixin       # Part 7: the custom maze editor
from ui.howto import HowToMixin         # Part 9: the How to Play screen (four tabs)
from ui.main_menu import MainMenuMixin   # Part 4: the main menu screen + navigate()
from ui.settings_screen import SettingsMixin   # Part 10: the settings screen
from ui.components import fade_in                # Part 11: screen transition
from ui.theme import BUTTON_STATES_PRIMARY      # Part 11: one hover / pressed look

class MenuMixin(EditorMixin, HowToMixin, SettingsMixin, MainMenuMixin):
    # ------------------------------------------------------------ helpers
    def mbtn(self, parent, text, z, cmd, x=0.0, w=0.9, h=0.115, fg=T_WHITE, ts=0.065, args=()):
        return DirectButton(
            parent=parent, text=text, text_fg=fg, text_scale=ts, text_pos=(0, -ts * 0.33),
            frameSize=(-w / 2, w / 2, -h / 2, h / 2), relief=DGG.FLAT, pos=(x, 0, z),
            frameColor=BUTTON_STATES_PRIMARY,
            command=cmd, extraArgs=list(args), pressEffect=1,
            rolloverSound=None, clickSound=None)

    def mtext(self, parent, txt, z, scale=0.06, fg=T_GRAY, x=0.0, align=TextNode.ACenter):
        return OnscreenText(text=txt, parent=parent, pos=(x, z), scale=scale, fg=fg,
                            align=align, shadow=(0, 0, 0, 1), mayChange=True)

    def new_screen(self, name, alpha=0.82):
        f = DirectFrame(parent=self.aspect2d, frameColor=(0, 0, 0, alpha), frameSize=(-3, 3, -1, 1))
        f.hide()
        self.scr[name] = f
        return f

    # ------------------------------------------------------------ build all screens
    def build_screens(self):
        self.scr = {}
        self.menu_screen = "main"
        self.default_cam = "heli"
        self.key_hints = True                # Part 10: the key-hint line under the bottom bar
        self.cm_task_added = False
        self.build_main_screen()
        self.build_level_screen()
        self.build_howto()
        self.build_settings_screen()
        self.build_custom_screen()

    def hide_screens(self):
        for f in self.scr.values():
            f.hide()

    def show_screen(self, name):
        """Show one menu screen over the (dimmed) maze. Leaving a run / race cleans it up."""
        if self.S["phase"] != "menu":
            self.clear_run()
        self.S["phase"] = "menu"
        self.menu_screen = name
        self.hide_screens()
        self.scr[name].show()
        fade_in(self.scr[name])              # Part 11: a short fade instead of a hard cut
        self.legend.hide()
        self.hud_hide()
        self.layout_hide()                   # Part 5: the game frame belongs to the game screen
        self.menu_note.setText("")
        if name == "main":
            self.mm_note.setText("")             # clear any notice left by ui/main_menu.py navigate()
        if name == "custom":
            self.cm_reset_message()
        if name == "howto":
            self.howto_show(self.howto_tab)      # Part 9: redraw the open tab
        if name == "settings":
            self.settings_refresh()              # Part 10: show the live values

    def on_escape(self):
        if self.S["phase"] == "menu" and self.menu_screen == "main":
            sys.exit()
        self.show_screen("main")

    # main menu: built in ui/main_menu.py (MainMenuMixin: build_main_screen, navigate)

    # ------------------------------------------------------------ level select (Play)
    def build_level_screen(self):
        """Choose a level: three clean cards (number, name, difficulty pips). No extra text."""
        from ui.components import button, label, panel
        from ui.theme import COL, FONT, rgba
        f = self.new_screen("levels", 0.9)
        self.menu = f
        panel(f, (-3, 3, 0.915, 0.925), color=COL.ACCENT_PRIMARY, bordered=False)
        panel(f, (-3, 3, -0.925, -0.915), color=COL.ACCENT_SECONDARY, bordered=False)
        label(f, "CHOOSE A LEVEL", (0, 0.62), kind="title", scale=0.12)
        panel(f, (-0.3, 0.3, 0.535, 0.539), color=COL.BORDER, bordered=False)
        cw, ch, gap = 0.62, 0.86, 0.07
        accents = {1: COL.SUCCESS, 2: COL.WARNING, 3: COL.ERROR}
        names = {1: "Easy", 2: "Medium", 3: "Hard"}
        x0 = -(3 * cw + 2 * gap) / 2 + cw / 2
        for lv in (1, 2, 3):
            x = x0 + (lv - 1) * (cw + gap)
            acc = accents[lv]
            card = DirectButton(
                parent=f, relief=DGG.FLAT, pos=(x, 0, 0.0), frameSize=(-cw / 2, cw / 2, -ch / 2 + 0.07, ch / 2 + 0.07),
                frameColor=(rgba(23, 27, 40, 245), rgba(36, 44, 68, 255), rgba(30, 36, 56, 255),
                            rgba(18, 18, 20, 140)),
                command=self.choose_level, extraArgs=[lv], pressEffect=0,
                rolloverSound=None, clickSound=None)
            top = ch / 2 + 0.07
            DirectFrame(parent=card, frameColor=COL.BORDER,
                        frameSize=(-cw / 2 - 0.004, -cw / 2, -ch / 2 + 0.07, top))
            DirectFrame(parent=card, frameColor=COL.BORDER, frameSize=(cw / 2, cw / 2 + 0.004, -ch / 2 + 0.07, top))
            DirectFrame(parent=card, frameColor=COL.BORDER,
                        frameSize=(-cw / 2 - 0.004, cw / 2 + 0.004, -ch / 2 + 0.066, -ch / 2 + 0.07))
            DirectFrame(parent=card, frameColor=acc, frameSize=(-cw / 2 - 0.004, cw / 2 + 0.004, top - 0.014, top))
            label(card, str(lv), (0, 0.21), kind="title", scale=0.42, fg=acc)
            label(card, names[lv].upper(), (0, -0.12), kind="heading", scale=0.075)
            for k in range(3):                       # difficulty pips: filled = how hard
                px = (k - 1) * 0.085
                DirectFrame(parent=card, frameColor=acc if k < lv else rgba(48, 55, 76),
                            frameSize=(px - 0.026, px + 0.026, -0.265, -0.213))
        button(f, "Back", (0, 0, -0.72), self.show_screen, kind="secondary", width=0.5,
               text_scale=FONT.SMALL, extra_args=["main"])
        self.menu_note = self.mtext(f, "", -0.86, 0.045, T_RED)

    # ------------------------------------------------------------ settings
    # Part 10: the whole screen lives in ui/settings_screen.py (SettingsMixin).
    def toggle_sound(self):                     # M key (replaces the one in the game file)
        self.on_set_sound(not self.S["sound"])
        self.settings_refresh()


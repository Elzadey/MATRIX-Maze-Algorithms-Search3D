"""
Part 10 - SETTINGS SCREEN.

Five settings, built from the shared components in ui/components.py, in the same
card / header / divider shape the other screens use:

    Sound effects      ON / OFF   -> the game's sound effects (the M key too)
    Mini map           ON / OFF   -> the map in the right panel (the I key too)
    Key hints          ON / OFF   -> the key-hint line under the bottom bar
    Start camera       Helicopter / Third person / Free roam
                                  -> the view a new maze starts in
    Search speed       5 - 200    -> the same slider as the one in the right panel

Every change is applied immediately and written to settings.json by ui/prefs.py,
so it is still there on the next start. Values come back through apply_prefs()
at startup; anything missing or broken in the file falls back to ui/prefs.DEFAULTS.

Nothing here touches the maze, the search algorithms or the drawing code: the
settings only flip switches the game already has.
"""
from direct.gui.DirectGui import DirectFrame
from panda3d.core import TextNode

from fire2 import state
from ui import prefs
from ui.components import Slider, Toggle, button, dropdown, label, panel
from ui.theme import COL, FONT

CAMERAS = [("heli", "Helicopter"), ("third", "Third person"), ("free", "Free roam")]


class SettingsMixin:
    # ------------------------------------------------------------ build
    def build_settings_screen(self):
        """The settings card; drawn once, refreshed every time the screen opens."""
        f = self.new_screen("settings", 0.82)
        self._prefs_ready = False            # nothing is written until apply_prefs() has loaded
        card = panel(f, (-0.92, 0.92, -0.60, 0.60), color=COL.PANEL)
        self.set_card = card
        label(card, "SETTINGS", (-0.86, 0.47), kind="heading", align=TextNode.ALeft)
        label(card, "saved in settings.json", (0.86, 0.47), kind="tiny", align=TextNode.ARight)
        self._set_rule(card, 0.44)

        # ---- row 1: sound | mini map
        label(card, "Sound effects", (-0.83, 0.355), kind="small", align=TextNode.ALeft)
        label(card, "Mini map", (0.05, 0.355), kind="small", align=TextNode.ALeft)
        self.set_sound = Toggle(card, (-0.44, 0, 0.255), "Sound", self.S["sound"],
                                self.on_set_sound, width=0.78)
        self.set_map = Toggle(card, (0.44, 0, 0.255), "Mini map", self.mm_on,
                              self.on_set_map, width=0.78)

        # ---- row 2: key hints | start camera
        label(card, "Key hints under the bar", (-0.83, 0.135), kind="small", align=TextNode.ALeft)
        label(card, "Start camera", (0.05, 0.135), kind="small", align=TextNode.ALeft)
        self.set_hints = Toggle(card, (-0.44, 0, 0.035), "Key hints", self.key_hints,
                                self.on_set_hints, width=0.78)
        self.set_cam = dropdown(card, (0.44, 0, 0.035), [n for _, n in CAMERAS],
                                selected=self._cam_name(self.default_cam),
                                command=self.on_set_camera, width=0.78, height=0.115,
                                text_scale=FONT.SMALL)

        # ---- row 3: the search speed slider (the same value as the panel slider)
        self._set_rule(card, -0.035)
        self.set_speed = Slider(card, (-0.86, 0, -0.345), (prefs.SPEED_MIN, prefs.SPEED_MAX),
                                state.reveal, command=self.on_set_speed, width=1.72,
                                label_text="Search visualization speed", value_fmt="{:.0f}")
        # Part 11: same slider shape as the one in the right panel (thin thumb, visible track)
        w = self.set_speed.widget
        w["frameColor"] = (0.25, 0.25, 0.3, 1)
        w["thumb_frameSize"] = (-0.018, 0.018, -0.055, 0.055)
        w["thumb_frameColor"] = COL.ACCENT_PRIMARY
        if not hasattr(self, "speed_blocks"):
            self.speed_blocks = []
        self.speed_blocks.append((self.set_speed.value_label, self.set_speed.widget))

        # ---- footer: what was saved, and the way back
        self.set_note = label(card, "", (-0.83, -0.44), kind="tiny", align=TextNode.ALeft)
        button(card, "Back", (-0.45, 0, -0.53), self.show_screen, kind="primary",
               width=0.5, text_scale=FONT.SMALL, extra_args=["main"],
               tip="Back to the main menu (Esc)")
        button(card, "Restore defaults", (0.42, 0, -0.53), self.on_set_defaults,
               kind="secondary", width=0.7, text_scale=FONT.SMALL,
               tip="Sound on, speed 70, helicopter camera, mini map and key hints on")
        self.settings_refresh()

    def _set_rule(self, card, y):
        DirectFrame(parent=card, frameColor=COL.BORDER, frameSize=(-0.86, 0.86, y, y + 0.0025))

    def _cam_name(self, key):
        return [n for k, n in CAMERAS if k == key][0]

    # ------------------------------------------------------------ refresh / apply
    def settings_refresh(self):
        """Point every widget at the live values (after a change, or a load)."""
        if not hasattr(self, "set_sound"):
            return
        self.set_sound.set(self.S["sound"])
        self.set_map.set(self.mm_on)
        self.set_hints.set(self.key_hints)
        self.set_cam.set(self._cam_name(self.default_cam))
        self.set_speed.set(int(state.reveal))

    def apply_key_hints(self):
        """Show or hide the key-hint line under the bottom bar."""
        hint = getattr(self, "hint", None)
        if hint is None:
            return
        hint.show() if self.key_hints else hint.hide()

    def save_prefs(self):
        """Write the five settings; say on screen whether the file was written.
        Nothing is written before the saved file has been loaded (a widget built
        during startup must never overwrite the player's settings)."""
        if not getattr(self, "_prefs_ready", False):
            return False
        ok = prefs.save({"sound": self.S["sound"], "speed": int(state.reveal),
                         "camera": self.default_cam, "minimap": self.mm_on,
                         "key_hints": self.key_hints})
        if hasattr(self, "set_note"):
            self.set_note.setText("Saved." if ok else
                                  "Not saved - the game folder is read-only (the change still works now)")
            self.set_note.setFg(COL.TEXT_MUTED if ok else COL.WARNING)
        return ok

    def apply_prefs(self):
        """Called once at startup: the saved values become the live settings."""
        p = prefs.load()
        self.S["sound"] = p["sound"]
        state.reveal = p["speed"]
        self.default_cam = p["camera"]
        self.mm_on = p["minimap"]
        self.key_hints = p["key_hints"]
        self.apply_key_hints()
        for val, sl in getattr(self, "speed_blocks", []):
            val.setText(str(int(state.reveal)))
            sl["value"] = int(state.reveal)
        lay = getattr(self, "lay_speed", None)      # ui/layout.py: the slider in the right panel
        if lay is not None:
            lay.set(int(state.reveal))
        state.reveal = p["speed"]
        self.settings_refresh()
        self._prefs_ready = True

    # ------------------------------------------------------------ the five settings
    def on_set_sound(self, value):
        self.S["sound"] = bool(value)
        self.save_prefs()

    def on_set_map(self, value):
        self.mm_on = bool(value)
        self.save_prefs()

    def on_set_hints(self, value):
        self.key_hints = bool(value)
        self.apply_key_hints()
        self.save_prefs()

    def on_set_camera(self, name):
        self.default_cam = [k for k, n in CAMERAS if n == name][0]
        self.save_prefs()

    def on_set_speed(self, value):
        self._lay_speed_changed(value)       # ui/layout.py: stores it and moves the panel slider
        self.save_prefs()

    def on_set_defaults(self):
        """Back to the safe values, and save them."""
        self.S["sound"] = prefs.DEFAULTS["sound"]
        state.reveal = prefs.DEFAULTS["speed"]
        self.default_cam = prefs.DEFAULTS["camera"]
        self.mm_on = prefs.DEFAULTS["minimap"]
        self.key_hints = prefs.DEFAULTS["key_hints"]
        self.apply_key_hints()
        for val, sl in getattr(self, "speed_blocks", []):
            val.setText(str(int(state.reveal)))
            sl["value"] = int(state.reveal)
        self.settings_refresh()
        self.save_prefs()

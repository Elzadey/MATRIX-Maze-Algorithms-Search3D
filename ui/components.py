"""
Feature F (continued) - REUSABLE UI COMPONENTS.

Small, theme-driven building blocks on top of DirectGUI, built from the
tokens in ui/theme.py. Every future screen (main menu, level select, settings,
custom maze editor, HUD, dashboard, ...) should be assembled from these
instead of each picking its own colors and sizes, the way ui/menus.py and
ui/hud.py currently do.

Nothing here builds a screen: no layout decisions beyond a single widget's
own shape, no game logic, no imports from fire2's maze / search / character
code. Each function or class returns a plain DirectGUI object (or a thin
wrapper around one) that a screen can parent, position and compose.

Components provided, one per requirement:
    panel(...)          - panels and cards
    label(...)           - labels and section titles
    button(...)          - primary / secondary buttons (kind="primary"/"secondary")
    Toggle               - ON / OFF toggle controls
    Slider                - labeled slider with a live value readout
    dropdown(...)        - dropdown / option menu
    status_badge(...)    - small colored status indicator

Usage from a future screen module:

    from ui.components import panel, label, button, Toggle, Slider, dropdown, status_badge

    screen = panel(self.aspect2d, (-1, 1, -0.7, 0.7), title="SETTINGS")
    button(screen, "Back", (0, 0, -0.5), self.show_screen, kind="secondary",
           extra_args=["main"])
    sound = Toggle(screen, (0, 0, 0.3), "Sound", value=True, command=on_sound_changed)
    speed = Slider(screen, (0, 0, 0.0), (5, 200), value=70, command=on_speed_changed,
                   label_text="Search Visualization Speed")
    cam = dropdown(screen, (0, 0, -0.2), ["Helicopter", "Third person", "Free roam"])
    status_badge(screen, (0, -0.6), "Optimal", state="success")
"""
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectOptionMenu, DirectSlider
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from ui.theme import BORDER_WIDTH, BUTTON_STATES_PRIMARY, BUTTON_STATES_SECONDARY, COL, FONT, SPACE

__all__ = ["panel", "label", "button", "Toggle", "Slider", "dropdown", "status_badge",
           "fade_in"]

# label() / status_badge() size and color presets, keyed by "kind" / "state"
_LABEL_SIZE = {"title": FONT.TITLE, "heading": FONT.HEADING, "body": FONT.BODY,
               "muted": FONT.BODY, "small": FONT.SMALL, "tiny": FONT.TINY}
_LABEL_COLOR = {"title": COL.TEXT_PRIMARY, "heading": COL.TEXT_PRIMARY, "body": COL.TEXT_PRIMARY,
                "muted": COL.TEXT_MUTED, "small": COL.TEXT_MUTED, "tiny": COL.TEXT_MUTED}
_STATUS_COLOR = {"success": COL.SUCCESS, "warning": COL.WARNING, "error": COL.ERROR,
                 "neutral": COL.TEXT_MUTED}


# ---------------------------------------------------------------- panels & cards
def panel(parent, frame_size, pos=(0, 0, 0), color=None, bordered=True, title=None):
    """A themed panel / card: the background surface for a screen, a HUD block,
    a dialog or a table.

    frame_size = (left, right, bottom, top), in the parent's own 2D units.
    Pass title= to drop a themed heading inside the top-left of the panel.
    Returns the panel's DirectFrame - attach further widgets to it as their
    `parent`, and position them relative to frame_size / pos like any DirectGUI
    child.
    """
    l, r, b, t = frame_size
    if bordered:
        DirectFrame(parent=parent, frameColor=COL.BORDER,
                    frameSize=(l - BORDER_WIDTH, r + BORDER_WIDTH, b - BORDER_WIDTH, t + BORDER_WIDTH),
                    pos=pos)
    f = DirectFrame(parent=parent, frameColor=color if color is not None else COL.PANEL,
                    frameSize=frame_size, pos=pos)
    if title:
        label(f, title, (l + SPACE.SM, t - SPACE.MD), kind="heading", align=TextNode.ALeft)
    return f


# ---------------------------------------------------------------- labels & section titles
def label(parent, text, pos, kind="body", align=TextNode.ACenter, fg=None, scale=None, **kwargs):
    """A themed text label or section title.

    kind: "title" | "heading" | "body" | "muted" | "small" | "tiny" - picks the
    font size and color from ui.theme; pass fg= to override just the color
    (e.g. a status color) while keeping the size for that kind.
    """
    return OnscreenText(
        text=text, parent=parent, pos=pos,
        scale=scale if scale is not None else _LABEL_SIZE.get(kind, FONT.BODY),
        fg=fg if fg is not None else _LABEL_COLOR.get(kind, COL.TEXT_PRIMARY),
        align=align, shadow=(0, 0, 0, 1), mayChange=True, **kwargs)


# ---------------------------------------------------------------- buttons
def button(parent, text, pos, command, kind="primary", width=0.9, height=0.115,
           text_scale=None, extra_args=(), tip=None, tip_above=True):
    """A themed button.

    kind="primary" is the accented button for a screen's main action (Play,
    PLAY, a level choice); kind="secondary" is the quieter button used for
    everything else (Back, a toggle's own button body, a dropdown's frame).
    `command` is called with `extra_args` when clicked, same as DirectButton.

    Part 11: the four frameColor states in ui/theme.py give the button its
    hover (lighter) and pressed (darker) look; pass tip="..." for a one-line
    tooltip that appears on hover (tip_above=False puts it under the button,
    for buttons that sit near the bottom of the screen).
    """
    states = BUTTON_STATES_PRIMARY if kind == "primary" else BUTTON_STATES_SECONDARY
    ts = text_scale if text_scale is not None else FONT.BODY
    btn = DirectButton(
        parent=parent, text=text, text_fg=COL.TEXT_PRIMARY, text_scale=ts,
        text_pos=(0, -ts * 0.33), frameSize=(-width / 2, width / 2, -height / 2, height / 2),
        relief=DGG.FLAT, pos=pos, frameColor=states, command=command,
        extraArgs=list(extra_args), pressEffect=1, rolloverSound=None, clickSound=None)
    if tip:
        attach_tip(btn, tip, above=tip_above)
    return btn


def attach_tip(widget, text, above=True, scale=None):
    """Part 11: a one-line tooltip on hover, for any DirectGUI widget.

    The tooltip is a small dark label inside the widget, hidden until the mouse
    is over it (DirectGUI's WITHIN / WITHOUT events), so it never takes space on
    the screen and never covers another control.
    """
    tip = OnscreenText(text=text, parent=widget, pos=(0, 0.105 if above else -0.125),
                       scale=scale if scale is not None else FONT.TINY,
                       fg=COL.TEXT_PRIMARY, bg=(0.02, 0.03, 0.05, 0.92), align=TextNode.ACenter,
                       shadow=(0, 0, 0, 1), mayChange=True)
    tip.hide()
    widget.tip_events = (widget.bind(DGG.WITHIN, lambda _e: tip.show()),
                         widget.bind(DGG.WITHOUT, lambda _e: tip.hide()))
    widget.tip = tip
    return tip


def fade_in(node, seconds=0.12):
    """Part 11: a small transition when a screen appears (alpha 0 -> 1).

    Uses Panda3D's own interval, so it needs no task of its own and every child
    (labels, buttons, cards) fades with the frame it belongs to.
    """
    try:
        node.setColorScale(1, 1, 1, 0)
        node.colorScaleInterval(seconds, (1, 1, 1, 1)).start()
    except Exception:
        node.clearColorScale()


# ---------------------------------------------------------------- toggle controls
class Toggle:
    """An ON / OFF control, shown as a themed button whose label carries its
    own state (e.g. "Sound:  ON"). Used for settings like sound or the mini
    map, wherever a value is simply on or off.

        t = Toggle(screen, (0, 0, 0.3), "Sound", value=True, command=on_change)
        t.set(False)          # sync it to external state without a click
        t.value                # current True / False
    """
    def __init__(self, parent, pos, label_text, value, command=None, width=1.3, height=0.115):
        self.label_text = label_text
        self.value = bool(value)
        self.command = command
        self.widget = button(parent, self._text(), pos, self._on_click,
                              kind="secondary", width=width, height=height)

    def _text(self):
        return f"{self.label_text}:  {'ON' if self.value else 'OFF'}"

    def _on_click(self):
        self.value = not self.value
        self.widget["text"] = self._text()
        if self.command:
            self.command(self.value)

    def set(self, value):
        """Update the toggle to match external state, without firing command."""
        self.value = bool(value)
        self.widget["text"] = self._text()


# ---------------------------------------------------------------- sliders
class Slider:
    """A labeled slider with a live numeric readout - one reusable shape for
    any min/max value on any screen (search speed today; volume, zoom, or a
    maze-size setting tomorrow).

        s = Slider(screen, (0, 0, 0), (5, 200), value=70, command=on_speed_changed,
                   label_text="Search Visualization Speed")
        s.set(120)             # sync it to external state without moving the thumb by hand
    """
    def __init__(self, parent, pos, value_range, value, command=None, width=0.95,
                 label_text="", value_fmt="{}", low_text="Low", high_text="High"):
        self.command = command
        self.value_fmt = value_fmt
        f = panel(parent, (0, width, 0, 0.3), pos=pos, bordered=False)
        self.frame = f
        self.value_label = label(f, value_fmt.format(value), (0.04, 0.215), kind="small",
                                 align=TextNode.ALeft)
        if label_text:
            label(f, label_text, (width - 0.04, 0.235), kind="small", align=TextNode.ARight)
        self.widget = DirectSlider(
            parent=f, range=value_range, value=value, pageSize=(value_range[1] - value_range[0]) / 20,
            scale=(width - 0.12) / 2, pos=(width / 2, 0, 0.12),
            frameColor=BUTTON_STATES_SECONDARY[0], relief=DGG.FLAT,
            thumb_frameSize=(-0.045, 0.045, -0.11, 0.11),
            thumb_frameColor=COL.ACCENT_PRIMARY, thumb_relief=DGG.FLAT,
            command=self._on_move)
        if low_text:
            label(f, low_text, (0.05, 0.03), kind="tiny", align=TextNode.ALeft)
        if high_text:
            label(f, high_text, (width - 0.05, 0.03), kind="tiny", align=TextNode.ARight)

    def _on_move(self):
        v = self.widget["value"]
        self.value_label.setText(self.value_fmt.format(v))
        if self.command:
            self.command(v)

    def set(self, value):
        """Move the thumb and update the readout without calling command()."""
        self.widget["value"] = value
        self.value_label.setText(self.value_fmt.format(value))


# ---------------------------------------------------------------- dropdown menus
def dropdown(parent, pos, options, selected=None, command=None, width=1.3, height=0.115,
             text_scale=None):
    """A themed dropdown / option menu for a small, bounded set of choices
    (e.g. the starting camera), as an alternative to a "click to cycle"
    button. `options` is a list of strings; `command` is called with the
    chosen string.
    """
    ts = text_scale if text_scale is not None else FONT.BODY
    initial = selected if selected is not None else options[0]
    menu = DirectOptionMenu(
        parent=parent, text=initial, items=options, initialitem=options.index(initial),
        pos=pos, text_scale=ts, text_fg=COL.TEXT_PRIMARY,
        frameSize=(-width / 2, width / 2, -height / 2, height / 2),
        frameColor=BUTTON_STATES_SECONDARY[0], relief=DGG.FLAT,
        highlightColor=COL.ACCENT_PRIMARY,
        popupMenu_frameColor=COL.BG_SECONDARY,
        item_frameColor=BUTTON_STATES_SECONDARY[0], item_text_scale=ts,
        item_text_fg=COL.TEXT_PRIMARY, command=command)
    # Part 11: the little arrow sat outside the box as a big white block; make it a
    # small accent square inside the right edge, and give the box a hover colour.
    menu["frameSize"] = (-width / 2, width / 2, -height / 2, height / 2)   # items resize it
    menu.popupMarker["relief"] = DGG.FLAT
    menu.popupMarker["frameColor"] = COL.ACCENT_PRIMARY
    menu.popupMarker["frameSize"] = (-0.02, 0.02, -0.02, 0.02)
    menu.popupMarker.setPos(width / 2 - 0.05, 0, 0)
    menu["text_pos"] = (0, -ts * 0.33)
    return menu


# ---------------------------------------------------------------- status indicators
def status_badge(parent, pos, text, state="neutral", scale=None):
    """A small colored status indicator (a word or short phrase, not a widget
    with its own background) - e.g. a result row's "Optimal" / "Not optimal",
    or a connection / sound state.

    state: "success" | "warning" | "error" | "neutral" - picks the color.
    """
    return OnscreenText(
        text=text, parent=parent, pos=pos, scale=scale if scale is not None else FONT.SMALL,
        fg=_STATUS_COLOR.get(state, COL.TEXT_MUTED), align=TextNode.ACenter,
        shadow=(0, 0, 0, 1), mayChange=True)

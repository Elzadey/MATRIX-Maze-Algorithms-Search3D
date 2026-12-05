"""
Feature F (continued) - UI THEME.

Design tokens for the 2D interface chrome: main menu, level select, settings,
custom maze editor (ui/menus.py), HUD / mini map / speed slider (ui/hud.py),
the results table and status bar (maze_search_panda3d.py), and the comparison
dashboard (compare/dashboard.py).

This is deliberately separate from fire2/settings.py, which holds the look of
the 3D game WORLD (walls, floor, terrain, fire, camera). This module is only
about screens, panels, text and buttons - the things drawn in 2D on top of
the world with DirectGUI / OnscreenText. Nothing here changes how the maze,
the algorithms or the character look or behave.

Everything is a plain value (a Vec4 color or a float), so it works as a
drop-in for any DirectGUI `frameColor` / `fg` / `text_scale` / `pos` argument -
no new widgets or screens are defined here, just the palette, type scale and
spacing they should use.

Usage from a future UI module:

    from ui.theme import COL, FONT, SPACE, BUTTON_STATES

    DirectFrame(parent=self.aspect2d, frameColor=COL.PANEL,
                frameSize=(-1, 1, -0.6, 0.6))
    OnscreenText(text="SETTINGS", scale=FONT.HEADING, fg=COL.TEXT_PRIMARY,
                 pos=(0, SPACE.LG))
    DirectButton(text="Play", frameColor=BUTTON_STATES, text_scale=FONT.BODY)
"""
from types import SimpleNamespace

from panda3d.core import Vec4


def rgba(r, g, b, a=255):
    """0-255 ints -> a Panda3D Vec4 (0-1 floats). Same convention as fire2.settings.C."""
    return Vec4(r / 255, g / 255, b / 255, a / 255)


# ---------------------------------------------------------------- palette
# One consistent dark theme for every menu, panel and piece of HUD text.
COL = SimpleNamespace(
    # backgrounds
    BG_MAIN=rgba(13, 16, 24, 235),          # full-screen menu backdrop (DirectFrame behind a screen)
    BG_SECONDARY=rgba(19, 23, 34, 235),     # nested surfaces: sub-panels, dropdowns, dialogs
    PANEL=rgba(23, 27, 40, 225),            # HUD panels: legend, results table, dashboard, mini map frame

    # accents
    ACCENT_PRIMARY=rgba(90, 140, 240),      # primary actions, active state, focus highlight
    ACCENT_SECONDARY=rgba(175, 120, 240),   # secondary highlight / selection (echoes the A* violet)

    # text
    TEXT_PRIMARY=rgba(235, 238, 245),       # headings, primary labels, values
    TEXT_MUTED=rgba(145, 153, 173),         # hints, captions, secondary labels

    # borders / dividers
    BORDER=rgba(58, 66, 90),

    # status
    SUCCESS=rgba(120, 220, 120),
    WARNING=rgba(250, 190, 70),
    ERROR=rgba(235, 95, 95),
)

# DirectButton / DirectSlider accept a 4-tuple of colors for
# (normal, rollover/ready, pressed/click, disabled) - one place to keep them in sync.
# PRIMARY is for the main action on a screen (Play, PLAY, Settings); SECONDARY is
# the quieter button used everywhere else (Back, toggles, dropdowns).
BUTTON_STATES_PRIMARY = (
    rgba(26, 31, 46, 235),      # normal
    rgba(70, 95, 160, 255),     # rollover
    rgba(46, 58, 96, 255),      # pressed
    rgba(18, 18, 20, 140),      # disabled
)
BUTTON_STATES_SECONDARY = (
    rgba(23, 27, 40, 235),      # normal (same as COL.PANEL, quieter than primary)
    rgba(50, 56, 78, 255),      # rollover
    rgba(34, 39, 56, 255),      # pressed
    rgba(18, 18, 20, 140),      # disabled
)
BUTTON_STATES = BUTTON_STATES_PRIMARY     # kept as an alias: existing name from Part 2

# ---------------------------------------------------------------- typography
# `scale=` values for OnscreenText / DirectButton text_scale, tuned to the sizes
# already in use across the menus, HUD and dashboard.
FONT = SimpleNamespace(
    TITLE=0.12,        # screen titles ("MAZE SEARCH 3D", "SETTINGS")
    HEADING=0.065,     # section headings, button labels, status bar
    BODY=0.05,         # normal text, table rows
    SMALL=0.038,       # secondary labels, slider captions
    TINY=0.03,         # fine print, bar-chart value labels
)

# ---------------------------------------------------------------- spacing & shape
# Panda3D's 2D coordinate space runs roughly -1..1 (aspect2d), so spacing here
# is in the same units as the `pos=` / `frameSize=` values used throughout ui/.
SPACE = SimpleNamespace(
    XS=0.02,
    SM=0.04,
    MD=0.08,
    LG=0.14,
)

# DirectGUI frames are plain rectangles - there is no native rounded-corner
# support, so RADIUS is a planning constant (for a future rounded 9-slice card
# texture or a drawn border) rather than something `frameSize` can consume today.
RADIUS = 0.015

BORDER_WIDTH = 0.004       # frameSize inset used for drawn borders (a slightly larger
                           # frame of COL.BORDER placed behind a COL.PANEL frame)

"""
Part 10 - SAVED SETTINGS.

The Settings screen writes its values to settings.json next to the game file and
reads them back on the next start. Nothing else in the project stores anything,
so this is the smallest thing that fits: one small JSON file, plain values, no
new dependency.

Rules kept here:
  * DEFAULTS are the safe values. A missing file, an unreadable file, a broken
    JSON, a wrong type or an out of range number all fall back to the default of
    that one setting - the game never fails to start because of this file.
  * Only the five settings the Settings screen shows are stored; anything else
    in the file is ignored.
  * save() never raises: if the folder is read-only the game keeps running with
    the values in memory and the screen says so.

    prefs.load()             -> {"sound": True, "speed": 70, ...}
    prefs.save({...})        -> True when the file was written
    prefs.DEFAULTS           -> a copy of the default values
"""
import json
import os
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(HERE, "settings.json")

SPEED_MIN, SPEED_MAX = 5, 200
CAMERAS = ("heli", "third", "free")

DEFAULTS = {
    "sound": True,       # sound effects on
    "speed": 70,         # cells explored per second (the slider's normal value)
    "camera": "heli",    # camera the game starts a new maze in
    "minimap": True,     # mini map shown in the right panel
    "key_hints": True,   # the key-hint line under the bottom bar
}


def _clean(raw):
    """Keep only known keys, with the right type and range; default the rest."""
    out = dict(DEFAULTS)
    if not isinstance(raw, dict):
        return out
    for key, default in DEFAULTS.items():
        if key not in raw:
            continue
        val = raw[key]
        if isinstance(default, bool):
            if isinstance(val, bool):
                out[key] = val
            elif isinstance(val, (int, float)) and val in (0, 1):
                out[key] = bool(val)
        elif isinstance(default, int):
            try:
                num = int(round(float(val)))
            except (TypeError, ValueError):
                continue
            out[key] = max(SPEED_MIN, min(SPEED_MAX, num))
        elif isinstance(default, str):
            if isinstance(val, str) and val in CAMERAS:
                out[key] = val
    return out


def load(path=None):
    """The saved settings, with every missing / broken value replaced by its default."""
    p = path or PATH
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return _clean(json.load(fh))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(values, path=None):
    """Write the settings. Returns True on success, False if the file could not be
    written (read-only folder, no permission); never raises."""
    p = path or PATH
    data = _clean(values)
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(prefix=".settings-", suffix=".json", dir=os.path.dirname(p))
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, p)
        return True
    except OSError:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        return False

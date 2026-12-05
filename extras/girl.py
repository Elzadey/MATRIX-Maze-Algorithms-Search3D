"""
Cute 3D girl character (built only from the game's own cube / sphere models,
no model files needed).  She looks towards +Y like the old hero, so the walking
code in the game (setH / legs / arms pitch) works without any change.

build_girl(app, parent, dress)  ->  dict(vis=..., legs=[l, r], arms=[l, r])
  * parent : node the girl is attached to (the hero node, or a racer root)
  * dress  : dress color (the race mode gives every algorithm its own color)
"""
from fire2.settings import C


def _mix(col, other, k):
    return type(col)(col.x + (other.x - col.x) * k, col.y + (other.y - col.y) * k,
                     col.z + (other.z - col.z) * k, col.w)


def ell(app, parent, pos, size, col, unlit=False):
    """Ellipsoid: `size` = (width, depth, height) diameters."""
    n = app.sphere.copyTo(parent)
    k = app.sphere_scale
    n.setPos(*pos)
    n.setScale(size[0] * k, size[1] * k, size[2] * k)
    n.setColor(col)
    if unlit:
        n.setLightOff()
    return n


def build_girl(app, parent, dress=None):
    skin = C(255, 218, 190)
    hair = C(96, 54, 40)
    white = C(255, 255, 255)
    black = C(25, 20, 30)
    ribbon = C(255, 70, 120)
    shoe = C(205, 60, 100)
    dress = dress if dress is not None else C(255, 130, 180)
    trim = _mix(dress, white, 0.6)

    vis = parent.attachNewNode("vis")
    vis.setScale(0.85)

    # ---- dress: bell skirt, frilly hem, bodice, belt with a bow, white collar
    ell(app, vis, (0, 0, 0.56), (0.58, 0.50, 0.42), dress)
    ell(app, vis, (0, 0, 0.40), (0.63, 0.55, 0.14), trim)
    ell(app, vis, (0, 0, 0.86), (0.34, 0.26, 0.36), dress)
    ell(app, vis, (0, 0, 0.72), (0.37, 0.29, 0.08), ribbon)
    for s in (-1, 1):
        ell(app, vis, (s * 0.07, -0.15, 0.72), (0.12, 0.06, 0.09), ribbon)
    ell(app, vis, (0, 0.02, 1.03), (0.27, 0.21, 0.07), white)

    # ---- legs (pivot at the hip: the game swings them), socks and shoes
    legs, arms = [], []
    for s in (-1, 1):
        leg = vis.attachNewNode("leg")
        leg.setPos(s * 0.09, 0, 0.36)
        app.box(leg, (0, 0, -0.14), (0.09, 0.09, 0.28), skin)
        app.box(leg, (0, 0, -0.26), (0.10, 0.10, 0.10), white)
        ell(app, leg, (0, 0.03, -0.33), (0.13, 0.20, 0.09), shoe)
        legs.append(leg)

        arm = vis.attachNewNode("arm")
        arm.setPos(s * 0.22, 0, 0.98)
        app.box(arm, (0, 0, -0.14), (0.07, 0.07, 0.28), skin)
        ell(app, arm, (0, 0, 0), (0.15, 0.15, 0.15), dress)         # puff sleeve
        ell(app, arm, (0, 0, -0.30), (0.09, 0.09, 0.09), skin)      # hand
        arms.append(arm)

    # ---- big round head
    ell(app, vis, (0, 0, 1.30), (0.54, 0.48, 0.46), skin)

    # ---- hair: back, fringe, side locks, two pigtails with ties, bow on top
    ell(app, vis, (0, -0.05, 1.34), (0.60, 0.52, 0.50), hair)
    ell(app, vis, (0, 0.12, 1.50), (0.56, 0.34, 0.20), hair)
    for s in (-1, 1):
        ell(app, vis, (s * 0.22, 0.13, 1.42), (0.18, 0.20, 0.28), hair)
        ell(app, vis, (s * 0.34, -0.02, 1.20), (0.20, 0.20, 0.34), hair)
        ell(app, vis, (s * 0.36, 0.0, 0.98), (0.15, 0.15, 0.24), hair)
        ell(app, vis, (s * 0.31, 0.0, 1.38), (0.10, 0.10, 0.10), ribbon)
    ell(app, vis, (0.13, 0.05, 1.58), (0.14, 0.09, 0.10), ribbon)
    ell(app, vis, (0.29, 0.05, 1.58), (0.14, 0.09, 0.10), ribbon)
    ell(app, vis, (0.21, 0.05, 1.58), (0.07, 0.07, 0.07), _mix(ribbon, white, 0.3))

    # ---- face: big shiny eyes, lashes, blush, little smile (unlit = always crisp)
    for s in (-1, 1):
        ex = s * 0.13
        ell(app, vis, (ex, 0.20, 1.30), (0.13, 0.06, 0.15), white, True)
        ell(app, vis, (ex, 0.235, 1.30), (0.10, 0.03, 0.12), C(70, 120, 90), True)
        ell(app, vis, (ex, 0.25, 1.30), (0.06, 0.02, 0.08), black, True)
        ell(app, vis, (ex + 0.02, 0.265, 1.34), (0.035, 0.02, 0.035), white, True)
        ell(app, vis, (ex, 0.215, 1.385), (0.15, 0.04, 0.025), black, True)
        ell(app, vis, (s * 0.21, 0.15, 1.20), (0.10, 0.05, 0.06), C(255, 140, 155))
    ell(app, vis, (0, 0.21, 1.15), (0.07, 0.03, 0.04), C(225, 70, 95), True)

    return dict(vis=vis, legs=legs, arms=arms)

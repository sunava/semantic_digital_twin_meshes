"""Build object #175, the screw-cap laboratory bottle, in objects/laboratory/laboratory_bottle/.

    blender --background --factory-startup --python scripts/build_laboratory_bottle.py

See laboratory_model.py for the outputs and options. All dimensions are metres. The glass is the
bottle of #174 (bottle-top dispenser). Its outline was read off two photos of the bottle.
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import BOTTLE_RIM, Model, bottle, bottle_shapes, cyl, lathe, ring, run  # noqa: E402

CAP_Z = 0.2035                 # lower edge of the closed cap
CAP_H = 0.0265                 # 230 mm overall with the cap on
CAP_R, CAP_RIM_R, CAP_RIM_H = 0.0257, 0.0274, 0.0063   # ribbed part, and the plain rim below it
CAP_RIBS = 36
RING_Z = 0.2194                # lower edge of the pouring ring on the neck


def cap():
    """Screw cap: grooves between flat ribs, a plain rim at the bottom, and a lip inside that seals the pouring ring."""
    def grooves(r, z, a):
        depth = 0.0007 * min(1.0, max(0.0, (z - CAP_RIM_H - 0.0002) / 0.0006), max(0.0, (CAP_H - 0.0012 - z) / 0.0012))
        return depth * max(0.0, (math.cos(CAP_RIBS * a) - 0.35) / 0.65) if r > 0.0235 else 0.0
    side = [CAP_RIM_H + 0.0003, CAP_RIM_H + 0.0009, 0.0150, 0.0225]
    outside = [(0.0270, 0.0), (0.0274, 0.0004), (0.0274, CAP_RIM_H - 0.0005), (0.0269, CAP_RIM_H)] + [(CAP_R, z) for z in side]
    outside += [(CAP_R - 0.0025 * (1 - math.cos(a)), CAP_H - 0.0025 * (1 - math.sin(a))) for a in (math.pi / 2 * i / 6 for i in range(7))]
    inside = CAP_H - 0.0021
    return [("cobalt", lathe([(0, inside), (0.0228, inside), (0.0228, 0.0), *outside, (0.0205, CAP_H), (0.0200, CAP_H - 0.0004), (0, CAP_H - 0.0004)], seg=CAP_RIBS * 12, groove=grooves), True),
            ("cobalt", lathe([(0.0136, inside - 0.0012), (0.0144, inside - 0.0012), (0.0148, inside + 0.0002), (0.0136, inside + 0.0002)]), True)]


def pouring_ring():
    """The sleeve grips the outside of the rim; the flange covers it and ends in a drip lip."""
    top = BOTTLE_RIM - RING_Z
    return [("cobalt", lathe([(0.0208, 0.0), (0.0214, 0.0), (0.0217, 0.0004), (0.0217, top + 0.0007), (0.0220, top + 0.0017), (0.0217, top + 0.0022), (0.0205, top + 0.0017),
                              (0.0170, top + 0.0011), (0.0158, top + 0.0006), (0.0155, top + 0.0003), (0.0160, top + 0.0002), (0.0208, top + 0.0002)]), True)]


# child: parent, type, origin, axis, lower, upper, inspection position (for a loose part: how far it is moved)
JOINTS = {
    "pouring_ring": ("body", "floating", (0, 0, RING_Z), None, None, None, (0.0, 0.0, 0.0160)),
    "cap": ("body", "floating", (0, 0, CAP_Z), None, None, None, (0.0, 0.0, 0.0500)),
}
# name, link, origin, rpy, purpose
FRAMES = [
    ("contents_volume", "body", (0, 0, 0.0800), (0, 0, 0), "container_volume"),
    ("bottle_grip", "body", (0, 0, 0.0850), (0, -math.pi / 2, 0), "grasp"),
    ("neck_thread", "body", (0, 0, BOTTLE_RIM), (0, 0, 0), "tool_attachment"),
    ("cap_grip", "cap", (0, 0, 0.0150), (0, 0, 0), "grasp"),
    ("pouring_ring_grip", "pouring_ring", (0, 0, 0.0040), (0, 0, 0), "grasp"),
    ("pour_edge", "pouring_ring", (0, -0.0220, BOTTLE_RIM - RING_Z + 0.0017), (0, 0, 0), "pour_edge"),
]


def collisions():
    """Rings of boxes keep the bottle, its neck, the pouring ring and the cap hollow."""
    return {
        "body": bottle_shapes(),
        "pouring_ring": ring(0.0218, 0.0009, 0.0, 0.0056) + ring(0.0218, 0.0060, 0.0057, 0.0074),
        "cap": ring(0.0264, 0.0034, 0.0, 0.0242) + [cyl((0, 0, 0.0255), 0.0256, 0.0020)],
    }


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    up = lambda z: (0.0, 0.0, z)
    sweeps = [dict(cap=up(c), pouring_ring=up(p)) for c in (0, 0.004, 0.012, 0.024, 0.030, 0.060) for p in (0, 0.004, 0.012, 0.024, 0.030) if p <= c]      # the cap comes off before the ring
    run(Model("laboratory_bottle", {"body": bottle(), "pouring_ring": pouring_ring(), "cap": cap()}, JOINTS, FRAMES, collisions(), sweeps))


if __name__ == "__main__":
    main()

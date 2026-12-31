"""Standalone preview cameras. Offsets scale with the object's longest side."""

REST = dict(offset=(.81, -2.5, 1.05))
SOFA = dict(rest=REST, rear=dict(offset=(-.97, 2.5, .61)))

SHOTS = {
    'large_sofa': SOFA,
    'small_sofa': SOFA,
    'floor_lamp': {
        'rest': dict(location=(1.1, -3.2, 1.55), span=2.26, resolution=(840, 1200)),
        'underside': dict(location=(.78, -1.45, 1.02), target=(0, 0, 1.81), span=.89,
                          resolution=(1120, 720)),
    },
    'wooden_stool': {
        'rest': REST,
        'underside': dict(location=(.21, -1.32, .91), span=.685, pose='side'),
    },
    'shelving_divider': {
        'rest': REST,
        'bench': dict(offset=(1.36, 2.45, .93)),
        'window_end': dict(offset=(-2.5, -1.26, .48), span=3.01),
        'aisle_end': dict(offset=(2.5, 1.53, .49), span=3.01),
        'open': dict(offset=(-.69, -2.6, .75), pose='open'),
        'bench_open': dict(offset=(.82, 2.5, .99), pose='open'),
    },
    'tv_console': {
        'rest': REST,
        'open': dict(location=(-.92, -3.4, 1.99), target=(0, -.16, .26), pose='drawers'),
    },
}

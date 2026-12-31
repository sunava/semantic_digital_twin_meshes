"""Camera poses in metres for the public room previews."""


def shot(position, target, lens, *, subject=None, opened=False):
    return dict(position=position, target=target, lens_mm=lens, near_m=.005, shift_y=0,
                portrait=False, subject=subject, opened=opened)


PUBLIC = {
    'seating': shot([5.02, .76, 1.48], [2.05, 3.2, 1.04], 25),
    'bench': shot([6.46, .74, 1.46], [6.68, 4.65, 1.01], 23),
    'robot': shot([4.94, 1.12, .29], [2.30, 3.52, .55], 23),
    'chairs': shot([6.26, .4, .86], [7.6, .94, .31], 32),
    'seam': shot([1.84, 3.68, .592], [1.86, 3.82, .42], 35, subject='large_sofa_1/seat_1'),
    'small_arm': shot([1.135, 2.472, .872], [1.276, 2.316, .720], 35, subject='small_sofa_1/right_arm'),
    'stool': shot([1.775, 2.733, .46], [1.625, 2.885, .334], 23,
                  subject='wooden_stool_1/Corner band'),
    'chair': shot([7.24, .225, .603], [7.44, .373, .477], 28,
                  subject='AICOR Chair/Oak seat'),
    'lamp': shot([.54, 4.14, 1.744], [.399, 4.316, 1.891], 31,
                 subject='floor_lamp_1/Recessed diffuser'),
    'divider': shot([6.12, 3.317, .592], [5.973, 3.424, .437], 36,
                    subject='place_shelving_divider/bench_pad_1'),
    'console': shot([7.33, 2.90, .61], [7.57, 2.81, .497], 30,
                    subject='tv_console_centre_drawer_joint/Veneer'),
    'wall_display': shot([.346, 2.756, 1.66], [.19, 2.95, 1.704], 32,
                         subject='place_wall_screen/Convex objective'),
    'tv_display': shot([7.61, 2.103, .703], [7.77, 2.32, .627], 24,
                       subject='place_tv_screen/TV frame'),
    'window_handles': shot([3.958, 4.669, 1.058], [3.955, 4.90, 1.032], 32,
                           subject='place_window_2/Lever'),
    'window_corner': shot([4.682, 4.78, 1.832], [4.785, 4.95, 1.942], 32,
                          subject='place_window_2/Glazing bead'),
    'carpet': shot([.204, 2.50, .134], [.03, 2.56, 0], 32,
                   subject='aicor_sofa_room/Carpet'),
    'sockets': shot([.169, 3.126, .247], [.04, 2.95, .175], 28,
                    subject='aicor_sofa_room/Three sockets'),
    'open_console': shot([5.96, 2.74, 1.27], [7.58, 2.83, .56], 21, opened=True),
    'open_divider': shot([2.57, 3.41, 1.58], [5.57, 3.28, 1.03], 25, opened=True),
    'open_bench': shot([7.33, 1.642, 1.193], [5.88, 2.17, .426], 24, opened=True),
}

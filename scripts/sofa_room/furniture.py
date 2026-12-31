"""Loose furniture, with its local origin on the floor and front toward -Y."""
from model import Model


def large_sofa():
    return sofa('large_sofa', 2.04, 3, 'Width is 204 cm', 'five')


def small_sofa():
    return sofa('small_sofa', 37*.0254, 1, 'Width is 37 inches', 'four')


def sofa(name, w, seats, width_note, photos):
    d, h = 31*.0254, 28.5*.0254
    m = Model(name, [w, d, h],
              f'{width_note}, front-to-back depth is 31 inches and height is 28.5 inches. '
              f'The seat height, arm thickness and blade profiles are estimates from {photos} photographs.')
    m.info.update(body=m.name, movable=True)
    part = m.part
    arm, blade = .17, .007
    inner = w - 2*(arm + blade)
    base, seat = .156, .421
    for side, s in [('left', -1), ('right', 1)]:
        x = s*(w-arm)/2
        m.cushion(side+'_arm', 'arm', (x, 0, (h+base)/2), (arm, d, h-base))
        # Each blade fills the gap between the arm and upholstery. The taller
        # rear pair supports the back across the narrow gap above the seat.
        px = s*(inner+blade)/2
        for end, sign, top in [('front', -1, .265), ('back', 1, .636)]:
            py = sign*(d/2-.023)
            part(side+'_'+end+'_blade', 'chrome', (px, py, (top+.004)/2),
                 (blade, .04, top-.004), .0011)
            part(side+'_'+end+'_glide', 'rubber', (px, py, .002), (.018, .046, .004), .0008)
        part(side+'_runner', 'chrome', (px, 0, base+.012), (blade, d-.086, .024), .001)

    span = inner/seats
    for i in range(seats):
        x = (i-(seats-1)/2)*span
        m.cushion(f'seat_{i+1}', 'seat', (x, 0, (seat+base)/2), (span, d-.006, seat-base))
        m.cushion(f'back_{i+1}', 'back', (x, d/2-.096, (h+.444)/2), (span, .18, h-.444))
        # Leave a margin along the welt and clear the overhang of the back.
        m.surface(f'seat_{i+1}', x, -.095, seat, span-.03, d-.225, collision=f'seat_{i+1}')
    return m

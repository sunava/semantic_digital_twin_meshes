"""Reconstruct the embossed black hide from measured grain statistics."""
import numpy as np

import surface_maps


TILE_METRES = .256
COLOUR = '171516'
PIPING = '171517'
ROUGHNESS = .366


def grain_maps(rgb, roughness):
    # RMS Fourier amplitudes measured on the near arm, not a crop of the photo.
    # Radial bins are cycles/mm. Angular bins start at +X and span half a turn.
    radial = [.275, .405, .765, 1, .782, .502, .328, .252, .190,
              .154, .128, .111, .095, .086, .071]
    angular = [.715, .762, .801, .884, .899, 1.097, 1.339, 1.189,
               1.311, 1.320, .939, .745]
    n = 1024
    rng = np.random.default_rng(42)
    freq = np.fft.fftfreq(n, d=TILE_METRES*1000/n)
    u, v = np.meshgrid(freq, freq)
    radius = np.hypot(u, v)
    profile = np.interp(radius, np.arange(len(radial))*.1+.15, radial, left=0, right=0)
    profile *= np.interp(np.arctan2(v, u), np.arange(len(angular))*np.pi/12, angular,
                         period=np.pi)

    def field(weight):
        noise = np.fft.fft2(rng.standard_normal(radius.shape))
        value = np.fft.ifft2(noise*weight).real
        return value / value.std()

    # New phases remove the photographed shading. Keep the raised grain broad
    # and flatten its peaks, leaving small creases between them.
    grain = np.tanh(.78*field(profile))
    wear = field(np.exp(-(radius/.035)**2))
    colour = rgb * (1 + .054*grain + .012*wear)[:, :, None]
    rough = np.clip(roughness - .028*grain - .008*wear, .24, .52)
    slopes = [.082*(np.roll(grain, 1, axis) - np.roll(grain, -1, axis)) for axis in (1, 0)]
    normal = np.stack([*slopes, np.ones_like(grain)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return colour, normal*.5+.5, rough


def upholstery(tree, shader, rgb, roughness):
    colour, normal, rough = grain_maps(rgb, roughness)
    surface_maps.base_colour(tree, shader, 'Hide', colour)
    surface_maps.normal_map(tree, shader, 'Embossing', normal)
    surface_maps.finish_map(tree, shader, 'Roughness', rough[:, :, None])

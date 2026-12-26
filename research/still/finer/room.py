"""COMPUTED.  How much spare signal a still code of 100,000 bytes has, by the number of cells across and the levels of each colour.

    python3 room.py

A cell is a square of light, the lens blurs it (Gaussian, `blur` camera pixels), camera pixels of each colour sample it, each with its noise.
The share of what a cell of M evenly spaced levels sends that gets through at each fineness of detail gives the bits a cell could carry; the code
needs 100,000 bytes over all cells.  Printed is how many times the noise (in dB) could grow before the bits no longer fit, if everything else were
perfect.  A real reader gets less; the use of this is to compare one kind of code with another under the same photo.
"""
import numpy as np
f = np.fft.fftfreq(64)
fy, fx = np.meshgrid(f, f, indexing='ij')                                 # cycles a cell
F2 = fy ** 2 + fx ** 2
BOX = (np.sinc(fy) * np.sinc(fx)) ** 2


def bits(M, m, blur, noise, share):
    """bits a cell carries in one colour, at most.  m: camera pixels to a cell; share: of the camera's pixels that see this colour."""
    power = (0.92 ** 2 / 12) * (M + 1) / (M - 1)
    snr = power * BOX * np.exp(-4 * np.pi ** 2 * F2 * blur ** 2 / m ** 2) * m * m * share / noise ** 2
    return min(np.log2(M), np.mean(0.5 * np.log2(1 + snr)))


def spare(cells, M, m_page, blur, noise):
    m = m_page * 375 / cells
    need = 8 * 100000 / (cells ** 2 * 15 / 16)
    for db in np.arange(0, 60, 0.5):
        n = noise * 10 ** (db / 20)
        if bits(M[0], m, blur, n * 1.6, .25) + bits(M[1], m, blur, n, .5) + bits(M[2], m, blur, n * 1.5, .25) < need:
            return db
    return 60


print('dB of extra noise that 100,000 bytes could stand, in theory.  m: camera pixels to a page pixel.  noise 0.015 at mid grey')
print(f"{'cells, levels':22s}" + ''.join(f'  m {m} blur {b}' for m, b in ((3.3, 1.0), (3.3, 1.5), (6.6, .8), (6.6, 1.2), (6.6, 2.0), (6.6, 3.0))))
for cells, M in ((375, (8, 8, 8)), (375, (4, 16, 4)), (500, (4, 4, 4)), (653, (2, 4, 2)), (653, (2, 2, 2)), (750, (2, 2, 2)), (1125, (2, 2, 2))):
    print(f'{cells:5d} {str(M):16s}' + ''.join(f'{spare(cells, M, m, b, .015):15.1f}' for m, b in ((3.3, 1.0), (3.3, 1.5), (6.6, .8), (6.6, 1.2), (6.6, 2.0), (6.6, 3.0))))

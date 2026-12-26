"""How far should the reader look?  SIMULATION ONLY - not a measurement.

The reader in sim375.py makes each cell from a 9 x 9 patch of samples that reaches 1.5 cells each way.  In a soft
photo a cell's light has spread further than that.  This tries wider patches on one sharp photo and three soft
ones, for 512 and 4,096 dark-weighted colours.  It was run because the photo checker (../chart/check.py), which at
first looked 1 1/3 cells each way, read soft pretend photos 0.15 to 0.3 bits a cell lower than sim375.py.

    python3 reach.py > results/reach.txt
"""
from multiprocessing import Pool
import sim375

PHOTOS = [(5.5, 1.5, 'sharp: 5.5 camera pixels to a cell, blur 1.5'), (3.4, 1.5, '3.4 camera pixels to a cell, blur 1.5'),
          (2.9, 1.5, '2.9 camera pixels to a cell, blur 1.5'), (5.5, 3.0, 'out of focus: 5.5 camera pixels to a cell, blur 3.0')]
WINDOWS = [(9, 1.5), (11, 5 / 3), (13, 2.0), (15, 7 / 3)]          # samples across the patch, and how many cells it reaches each way
LEVELS = [8, 16]


def one(job):
    m, blur, M, K, reach = job
    return job, sim375.run(M, m, blur, 0.02, uneven=0.02, gamma=1.6, N=160, K=K, reach=reach)['total']


if __name__ == '__main__':
    jobs = [(m, blur, M, K, reach) for m, blur, _ in PHOTOS for M in LEVELS for K, reach in WINDOWS]
    with Pool(4) as pool:
        got = dict(pool.map(one, jobs))
    print('How far the reader looks.  SIMULATION ONLY.')
    print('Bits a cell carried, dark-weighted levels, noise 0.02, each light off by 2%, 160 x 160 cells.')
    print()
    print(f"{'':56s}{'levels':>7s}" + ''.join(f'{f"{K} x {K}, {reach:.2f} cells":>22s}' for K, reach in WINDOWS))
    for m, blur, words in PHOTOS:
        for M in LEVELS:
            print(f"{words if M == LEVELS[0] else '':56s}{M:7d}" + ''.join(f'{got[(m, blur, M, K, reach)]:22.2f}' for K, reach in WINDOWS))
    print()
    gain = [got[(m, blur, 16, 13, 2.0)] - got[(m, blur, 16, 9, 1.5)] for m, blur, _ in PHOTOS[1:]]
    print(f"Looking 2 cells each way instead of 1.5 gains {min(gain):.2f} to {max(gain):.2f} bits a cell at 16 levels in the three soft photos,")
    print(f"and {got[(5.5, 1.5, 16, 13, 2.0)] - got[(5.5, 1.5, 16, 9, 1.5)]:+.2f} in the sharp one.")

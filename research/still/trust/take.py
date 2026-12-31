#!/usr/bin/env python3
"""Pretend photos of one code from two distances, in two more ways than check/take.py makes them.  SIMULATION ONLY.

    python3 take.py KIND SEED SIZE SCREEN COUNT ENDING FOLDER TRUTH PLACES [name=value ...]

KIND  rawnear   two photos: 0.dng, a raw one from about 5 cm (the 0.5x camera), and 1.ENDING, an ordinary careful one from 20 cm (the main camera)
      three     three photos: 0.ENDING and 1.ENDING from about 5 cm, each held anew, and 2.ENDING, a careful one from 20 cm
      any other goes to check/take.py as it is ("mixed" there: 0 from about 5 cm, 1 from 20 cm)

It is check/take.py's "mixed" with other names for the files: the same code in every photo, what is put in goes into the photos from near, and the one from
20 cm is always a plain careful photo.  Nothing of check/ is changed; its two cameras are given other lists of files as they are called.
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    kind, seed, size, screen, count, ending, folder = sys.argv[1:8]
    spec = importlib.util.spec_from_file_location('check_take', os.path.join(HERE, 'check', 'take.py'))
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    if kind not in ('rawnear', 'three'):
        return C.main()
    assert int(count) == {'rawnear': 2, 'three': 3}[kind], 'rawnear is two photos, three is three'
    near, far = ([f'{folder}/0.dng'], [f'{folder}/1.{ending}']) if kind == 'rawnear' else ([f'{folder}/0.{ending}', f'{folder}/1.{ending}'], [f'{folder}/2.{ending}'])
    module = C.module

    def other_files(name, *path):
        m = module(name, *path)
        if name == 'take_before':
            take_far, take_close = m.far, m.close
            m.far = lambda seed, size, screen, camera, photos, truth, more: take_far(seed, size, screen, camera, far, truth, more)
            m.close = lambda seed, size, screen, photos, truth, places, more, wide: take_close(seed, size, screen, near, truth, places, more, wide)
        return m
    C.module = other_files
    sys.argv[1] = 'mixed'
    C.main()


if __name__ == '__main__':
    main()

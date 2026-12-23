"""Still codes with cells smaller than a page pixel.  An experiment.

The same as ../cellcode.py, but the picture has 750 x 750 cells and is still shown 375 page pixels wide.  A phone, a tablet and a
MacBook draw a page pixel as 2 x 2 real ones (many phones 3 x 3), so a cell is then one real pixel of the screen.  Four times as many cells
need a quarter of the bits each: with every colour just off or on and half of the bits spare, 750 x 750 cells hold 100,000 bytes.

    python3 cellcode.py list | RUNG out.png [file]        CELLS=375 in the environment gives another number of cells across
"""
import os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = int(os.environ.get('CELLS', 750))
FRAME = max(2, round(2 * SIDE / 375))                                    # two page pixels of black, as before
_there = os.path.join(HERE, '..', 'cellcode.py')
_text = open(_there).read().replace('SIDE, FRAME = 375, 2', f'SIDE, FRAME = {SIDE}, {FRAME}')
assert f'SIDE, FRAME = {SIDE}' in _text
_name, _file = __name__, __file__
__file__ = _there                                                        # it looks for ../wave from where it lies
exec(compile(_text.split("if __name__ == '__main__':")[0], _there, 'exec'), globals())
__file__ = _file
RUNGS = {
    'two100': dict(M=(2, 2, 2), every=16, rate=0.5178),
    'two140': dict(M=(2, 2, 2), every=16, rate=0.72),
    'four200': dict(M=(4, 4, 4), every=16, rate=0.51),
    'four270': dict(M=(4, 4, 4), every=16, rate=0.69),
}
if SIDE == 653:                                                          # a MacBook Air as it comes has 653 real pixels where a page draws 375 (../mac/)
    RUNGS = {
        'mix100': dict(M=(2, 4, 2), every=16, rate=0.512),
        'two100': dict(M=(2, 2, 2), every=16, rate=0.683),
    }
if __name__ == '__main__':
    exec(compile("if True:" + _text.split("if __name__ == '__main__':")[1], _there, 'exec'), globals())

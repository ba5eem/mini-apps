"""Puts the codes into show.src.html -> show.html, a page with nothing else to load.

    python3 page.py

The bytes in each code are made from seed 1 (shoot.data_for), so anyone can check what a photo should give.
page.py FOLDER SIZE OUT.png makes one code; the folders have sizes of their own, so each is asked in a program of its own.
"""
import base64, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = [('nearer', 'p100', 'near'), ('joined', 'k100', 'far'), ('finer', 'two100', 'fine'), ('finer', 'four200', 'fine')]   # folder, size, where on the page


def one(folder, rung, out):
    sys.path.insert(0, os.path.join(HERE, folder))
    import numpy as np
    from PIL import Image
    import cellcode
    n = cellcode.layout(rung).nbytes
    data = np.random.default_rng([1, 77]).integers(0, 256, n, dtype=np.uint8).tobytes()      # as shoot.data_for(rung, 1)
    img = cellcode.make(rung, data)
    Image.fromarray(img).save(out, 'PNG', optimize=True)
    print(json.dumps(dict(rung=rung, bytes=n, side=len(img))))


def ladder():
    sys.path.insert(0, HERE)
    import cellcode
    return sorted(cellcode.RUNGS, key=lambda r: cellcode.layout(r).nbytes)


if __name__ == '__main__':
    if len(sys.argv) == 4:
        one(*sys.argv[1:])
        sys.exit()
    codes = []
    with tempfile.TemporaryDirectory() as d:
        for folder, rung, where in FIRST + [('.', r, 'ladder') for r in ladder()]:
            out = os.path.join(d, 'code.png')
            c = json.loads(subprocess.run([sys.executable, __file__, folder, rung, out], capture_output=True, text=True, check=True).stdout.splitlines()[-1])
            codes.append(dict(c, folder=folder, where=where, png='data:image/png;base64,' + base64.b64encode(open(out, 'rb').read()).decode()))
    src = open(os.path.join(HERE, 'show.src.html')).read()
    assert src.count('/*CODES*/[]') == 1
    out = src.replace('/*CODES*/[]', json.dumps(codes))
    open(os.path.join(HERE, 'show.html'), 'w').write(out)
    print(f'show.html: {len(codes)} codes, {len(out)} bytes')

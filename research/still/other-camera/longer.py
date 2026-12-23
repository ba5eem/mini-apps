"""../nearer/read.py, allowed to go on for more than its 14 rounds.  Everything else is the same.

    ROUNDS=60 python3 longer.py photo.heic out.bin

It still stops by itself when three rounds in a row bring nothing (../focus/read.py, finish()).
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('nearer_read', os.path.join(HERE, '..', 'nearer', 'read.py'))
nearer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nearer)
if __name__ == '__main__':
    out = sys.argv.pop()
    n = int(os.environ.get('ROUNDS', '60'))
    data, facts = nearer.Reader(sys.argv[1], log=print).read(rounds=n) if len(sys.argv) == 2 else nearer.read_several(sys.argv[1:], log=print, rounds=n)
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    open(out, 'wb').write(data)

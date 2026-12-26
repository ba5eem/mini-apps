"""Runs a reader and has it say, after each round, what share of the known cells' bits it carries.

    python3 say.py FOLDER_OF_READER photo [photos] out.bin
"""
import os, sys
where = os.path.abspath(sys.argv.pop(1))
assert os.path.exists(where + '/read.py'), where
sys.path.insert(0, where)
if os.path.basename(where) == "nearer":                                # that reader is ../focus with a few changes
    sys.path[1:1] = [os.path.join(where, "..", "mac")] * (os.environ.get("GLASS", "0") == "1") + [os.path.join(where, "..", "focus")]
import read, talk                                                # noqa: E402


def again(self, *a, **k):
    out = real(self, *a, **k)
    try:
        print(f'carried: {self.score(out):.4f} (rate {self.lay.rate})', flush=True)
    except Exception as e:                                             # a reader that keeps its guesses another way
        print('no score:', repr(e)[:100], flush=True)
    return out


if hasattr(talk.Talk, 'next'):                                        # ../focus goes round by this one
    real = talk.Talk.next
    talk.Talk.next = again
else:
    talk.Talk.again = again
out = sys.argv.pop()
data, facts = read.Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read.read_several(sys.argv[1:], log=print)
print(facts)
if data is not None:
    open(out, 'wb').write(data)

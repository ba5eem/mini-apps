#!/usr/bin/env python3
"""Which of numpy's sums never come back if a matrix holds something that is no number?  MEASURED on this computer.    python3 hang.py > hang.txt

Each is tried in a program of its own that is ended after ten seconds.  500 x 3 numbers by chance, one line of them or 293 lines set to nan ("not a number") or to infinity.
"""
import subprocess, sys
TRY = '''
import faulthandler, sys, threading, time, os
faulthandler.dump_traceback_later(10, exit=True)
import numpy as np
np.seterr(all='ignore')
what, v, lines = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
A, b = np.random.default_rng(0).normal(size=(500, 3)), np.random.default_rng(1).normal(size=500)
A[7:7 + lines, :2] = v
S = A.T @ A
sums = dict(lstsq=lambda: np.linalg.lstsq(A, b, rcond=None), svd=lambda: np.linalg.svd(A), eigh=lambda: np.linalg.eigh(S), solve=lambda: np.linalg.solve(S, A.T @ b), inv=lambda: np.linalg.inv(S),
            cholesky=lambda: np.linalg.cholesky(S), slogdet=lambda: np.linalg.slogdet(S), polyfit=lambda: np.polyfit(A[:, 0], b, 1))
def dog():                                       # does Python itself still run meanwhile?
    time.sleep(5)
    os.write(1, b'(Python runs on) ')
if what == 'names':
    print(*sums); os._exit(0)
threading.Thread(target=dog, daemon=True).start()
try:
    sums[what]()
    print('comes back')
except Exception as e:
    print('says', type(e).__name__)
sys.stdout.flush(); os._exit(0)
'''
if __name__ == '__main__':
    import numpy
    def ask(*a):
        said = [l.strip() for l in subprocess.run([sys.executable, '-c', TRY, *a], capture_output=True, text=True).stdout.splitlines() if 'DLASCL' not in l]      # a library's own complaints
        said = ' '.join(l for l in said if l)
        return 'NEVER, and Python stands still' if not said else 'NEVER' if said == '(Python runs on)' else said
    print(f'MEASURED.  numpy {numpy.__version__}, {numpy.show_config("dicts")["Build Dependencies"]["lapack"]["name"]} {numpy.show_config("dicts")["Build Dependencies"]["lapack"]["version"]}')
    for what in ask('names', '0', '0').split():
        print(f'{what:9s}', '; '.join(f'{v}, {n} line{"s" * (n != "1")}: {ask(what, v, n)}' for v in ('nan', 'inf') for n in ('1', '293')))

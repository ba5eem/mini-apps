"""The decoder of ../final/read.py (Correct) in C: some five times faster in all, a pass takes a third of the time and it needs half as many (results/speed.txt).

It takes any code with k, n, chk, var, starts as ../../wave/ldpc.py has them.  run() gives the same three things as Correct.run().
If there is no C compiler, Correct itself does the work.
"""
import ctypes, os, shutil, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
W = 16
Slow = None                                                               # ../final/read.py's Correct, for a computer without a C compiler


def compiled():
    src, own = os.path.join(HERE, 'sums.c'), tempfile.mkdtemp()
    try:
        subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp-simd', '-shared', '-fPIC', src, '-o', own + '/sums.so', '-lm'], check=True, capture_output=True)
        lib = ctypes.CDLL(own + '/sums.so')
    except (OSError, subprocess.CalledProcessError):
        return None
    finally:
        shutil.rmtree(own, ignore_errors=True)
    f, i = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float32, np.int32))
    lib.run.argtypes, lib.run.restype = [ctypes.c_long, ctypes.c_int, i, f, f, ctypes.c_int], None
    lib.odd.argtypes, lib.odd.restype = [ctypes.c_long, ctypes.c_int, i, f], ctypes.c_long
    return lib


LIB = compiled()


class Fast:
    def __init__(self, code):
        self.code, self.passes = code, 0
        m, n = len(code.starts), code.n
        size = np.diff(np.r_[code.starts, len(code.chk)])
        self.deg, self.blocks = int(size.max()), -(-m // W)
        # sum number s sits in lane s // blocks, block s % blocks
        self.var = np.full((self.blocks, self.deg, W), n, np.int32)
        s = code.chk
        slot = np.arange(len(s)) - np.repeat(code.starts, size)
        self.var[s % self.blocks, slot, s // self.blocks] = code.var
        self.back = np.zeros((self.blocks, self.deg, W), np.float32)

    def run(self, llr, passes, every=5):
        """llr > 0 means the bit is more likely 0.  -> data bits, whether every sum holds, what the code adds."""
        n, k = self.code.n, self.code.k
        base = np.append(np.asarray(llr, np.float32), np.float32(1e6))
        flat = self.var.ravel()
        total = (base + np.bincount(flat, weights=self.back.ravel(), minlength=n + 1)).astype(np.float32)
        total[n], good, left = 1e6, False, passes
        while left and not good:
            now = min(left, every)
            LIB.run(self.blocks, self.deg, self.var, total, self.back, now)
            left -= now
            self.passes += now
            good = LIB.odd(self.blocks, self.deg, self.var, total) == 0
        return (total[:k] < 0).astype(np.uint8), good, total[:n] - base[:n]


def Decoder(code):
    return Fast(code) if LIB is not None or Slow is None else Slow(code)

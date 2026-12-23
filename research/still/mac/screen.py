"""Pretend photos of a Mac that shrinks its picture by other rules than the one ../../chart/pretend.py guesses.  SIMULATION ONLY.

A Mac at its usual setting draws the page big and shrinks it to its real pixels.  How it blends is not published
(sources.txt), so a reader must not be built round one guess.  real_screen(rule) gives a stand-in for pretend.py's screen()
in which one thing is changed: how each real pixel is made of the drawn ones around it.

  rule   KERNEL-DOMAIN[-START]
  KERNEL linear    a straight line between the two nearest, each way (pretend.py's guess)
         cubic     Catmull-Rom, four each way, not widened
         lanczos   Lanczos of 3, widened by the shrinking, as good software does it
         area      each real pixel takes what lies under it
  DOMAIN numbers   the numbers the page wrote are blended (pretend.py's guess), cut off at 0 and 255
         light     the light they stand for is blended
  START  where on the screen's own pixels the picture starts, 0 to 1 of a pixel, both ways (0 in pretend.py)
"""
import inspect
import numpy as np


def weights(kernel, n, scale, start=0.0, first=0):
    """(real pixels, drawn pixels): what each real pixel takes of each drawn one."""
    at = (np.arange(int(round(n * scale))) + 0.5 + start) / scale - 0.5
    d = np.abs(at[:, None] - np.arange(n)[None])
    if kernel == 'linear':
        w = np.clip(1 - d, 0, None)
    elif kernel == 'cubic':
        w = np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1, np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
    elif kernel == 'lanczos':
        x = d * scale
        w = np.where(x < 3, np.sinc(x) * np.sinc(x / 3), 0)
    elif kernel == 'area':
        w = np.clip((1 / scale + 1) / 2 - d, 0, min(1, 1 / scale))
    else:
        raise ValueError(kernel)
    return w / w.sum(1, keepdims=True)


def real_screen(rule):
    """pretend.py's screen() with another rule for the blending: its three lines of blending are replaced."""
    import pretend
    if rule in (None, '', 'linear-numbers'):
        return pretend.screen
    kernel, domain, start = (rule.split('-') + ['0'])[:3]
    text = inspect.getsource(pretend.screen)
    a, b = text.index("        rows, cols = [(np.arange"), text.index("    light = (LO + (HI - LO) * decode(drawn))")
    space = dict(vars(pretend), weights=weights, kernel=kernel, start=float(start))
    new = ("        down, across = [weights(kernel, n, rescale, start) for n in drawn.shape[:2]]\n"
           + ("        drawn = decode(drawn)\n" if domain == 'light' else '')
           + "        drawn = np.stack([down @ drawn[:, :, c] @ across.T for c in range(3)], -1)\n"
           + ("        drawn = encode(np.clip(drawn, 0, 1)) * 255\n" if domain == 'light' else "        drawn = np.clip(drawn, 0, 255)\n"))
    exec(text[:a] + new + text[b:], space)
    return space['screen']

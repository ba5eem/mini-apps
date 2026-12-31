#!/usr/bin/env python3
"""What trial.py's pretend cameras see from the nearest they focus.  COMPUTED from the numbers in trial.py; nothing here is measured.   python3 sizes.py > sizes.txt

The sums are those of trial.py and ../nearer/close.py: camera pixels to a cell = focal length in pixels x cell / distance.  That leaves out that a lens moves away from
the sensor when it focuses near, which would give 3 to 4% more pixels at 20 cm (sources.txt, part 5, has 6.5 to 6.6 where this has 6.35).  So trial.py is a little harsh there."""
import importlib.util, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('zt', os.path.join(HERE, 'trial.py'))
zt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zt)
spec = importlib.util.spec_from_file_location('close', os.path.join(HERE, '..', 'nearer', 'close.py'))
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)
CELL = dict({k: v['cell'] for k, v in close.SCREENS.items()}, **{k: v['cell'] for k, v in zt.SCREENS.items()})
NAMES = dict(exact='MacBook, exact setting', usual='MacBook, usual setting', tablet='tablet', phone='phone', laptop='15.6-inch laptop, 1080p at 125%', desk24='24-inch monitor, 1080p')
print('COMPUTED from the numbers in trial.py.  Nothing here is measured.  "Fine pixel": one photosite of the 48-megapixel sensor, which is one pixel of a 2x photo.\n')
for kind, near in (('pro', 200), ('plain', 200), ('plain', 150)):
    f = zt.FINE[kind]
    cam = zt.CAMERAS[kind + '2']
    print(f"{'14 Pro, 15 Pro, 16 Pro, 17 Pro' if kind == 'pro' else '15, 16, 17, Air'}: focal length {f} fine pixels, opening {cam['open']} mm, photosite {cam['site']} um, phone no nearer than {near} mm"
          + (' (a guess)' if near == 150 else ''))
    print(f"  {'screen':34s} {'cell mm':>7s} {'at 2x':>6s} {'at 24 MP':>8s} {'at 1x':>6s}   {'stands at mm':>12s}  {'the 2x photo shows, mm':>22s}  {'corner of the code':>18s}")
    for s, name in NAMES.items():
        m = min(zt.CAP, f * CELL[s] / near)
        d = f * CELL[s] / m
        print(f"  {name:34s} {CELL[s]:7.4f} {m:6.2f} {m / 2 ** .5:8.2f} {m / 2:6.2f}   {d:12.0f}  {4032 * d / f:9.0f} x {3024 * d / f:3.0f}{'':9s}  {np.degrees(np.arctan(187.5 * 2 ** .5 * m / f)):12.0f} degrees")
    print('  (trial.py then lets the hand stand up to 10% farther, and farther still until the code and 10 cells round it are in the 2x photo)')
    print(f"  the code is {375 * CELL['exact']:.0f} mm wide on a MacBook at its exact setting, {375 * CELL['usual']:.0f} at its usual one, {375 * CELL['tablet']:.0f} on a tablet, {375 * CELL['phone']:.0f} on a phone, "
          f"{375 * CELL['laptop']:.0f} on the laptop, {375 * CELL['desk24']:.0f} on the monitor")
    blur = lambda z, zf, ff: cam['open'] / 4 * ff * abs(1 / z - 1 / zf)
    print(f"  out of focus, as a blur (sigma) in fine pixels, phone at {near} mm: 5 mm off {blur(near - 5, near, f):.2f}, 10 mm off {blur(near - 10, near, f):.2f}, 20 mm off {blur(near - 20, near, f):.2f}.  "
          f"In pixels of a 1x photo: half of that")
    edge = 187.5 * 2 ** .5 * CELL['tablet']
    print(f"  phone tipped by 10 degrees: a corner of the code on a tablet is {edge * np.sin(np.radians(10)):.0f} mm nearer or farther, a blur of {blur(near - edge * np.sin(np.radians(10)), near, f):.2f} fine pixels there")
    n = close.noise_of(200, .0083, cam['stop'], cam['site'])
    print(f"  noise of one photosite for a white of 200 nits and 1/120 s: {n:.4f} of white.  Of a 1x pixel (four joined): {n / 2:.4f}.  At 100 nits {close.noise_of(100, .0083, cam['stop'], cam['site']):.4f}, "
          f"at 50 nits {close.noise_of(50, .0083, cam['stop'], cam['site']):.4f}")
    print(f"  the hand at 5 mm a second for 1/120 s smears by {5 * .0083 / CELL['tablet'] * min(zt.CAP, f * CELL['tablet'] / near):.2f} fine pixels on a tablet, half as many 1x pixels\n")
print("""The 0.5x camera, if the phone changes to it by itself (Macro Control on): focal length 1586 pixels of its 12-megapixel photo (../nearer/close.py).
  From 200 mm that is """ + ', '.join(f"{1586 * CELL[s] / 200:.1f} ({NAMES[s].split(',')[0]}{', usual' if s == 'usual' else ''})" for s in ('exact', 'usual', 'tablet', 'phone')) + """ true pixels to a cell.  Not tried here: nothing has been read below 3.""")

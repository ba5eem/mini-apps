"""Makes harsh.txt from harsh.jsonl:  python3 table.py > harsh.txt"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
print("SIMULATION ONLY.  Whole reads by ../read.py of pretend close-ups with things put in that ../close.py leaves out (harsh.py).  Every trial, in the order made.")
print("Unless given otherwise: 100,128 bytes (p100, needs 0.67), one HEIC, held as in ../count40.jobs (m 5.9 within 4%, tipped up to 10 degrees, 300 to 500 nits, 1/40 s, 2 to 8 mm/s).")
print("The same seed is the same bytes, hold, light, hand and noise.  carried: when first judged, and at best.  wrong: known cells wrongly guessed at first (red, green, blue).\n")
print("seed screen camera        put in                                                            read  carried      rounds  seconds  wrong at first        how it was held")
usual = {'hold=10', 'm=5.9', 'nits=400', 'time=.025', 'speed=5', 'vary=1'}
for l in open(os.path.join(HERE, 'harsh.jsonl')):
    r = json.loads(l)
    m = r['made'][0]
    say = re.search(r'from (\d+) mm, m ([\d.]+)', m), re.search(r'noise ([\d.]+), tilt ([-\d.]+) ([-\d.]+)', m), re.search(r'smear ([\d.]+)', m), re.search(r'file (\d+)', m)
    put = ' '.join(x for x in r['changed'] if x not in usual) or 'nothing (as in the count)'
    print(f"{r['seed']}  {r['screen']:6s} {r['camera']:13s} {put:65s} {r['read']:4s}  {r['carried'] and '%.2f  %.2f' % tuple(r['carried']) or '-':11s} {r['rounds']:4d}   {r['seconds']:5d}    {(r['wrong'] or ['-'])[0]:21s} "
          f"{say[0][1]} mm, m {say[0][2]}, noise {float(say[1][1]):.1%}, tipped {(float(say[1][2]) ** 2 + float(say[1][3]) ** 2) ** .5:.0f}, smear {say[2][1]} px, {int(say[3][1]) / 1e6:.1f} MB {r['trouble'][-80:]}")
print("""
What this says
  Each thing alone (seeds 101 and 102, usual Mac).  Scattered light of 3%, a second tone curve in dark parts and a leftover bend of 4 pixels cost little.
    A lens that darkens as cos^4 and an LCD that darkens as cos^6, as most iPads do at 30 degrees, cost some (0.74 to 0.69 at first).
    Noise reduction with softer red and blue, which "careful" has in ../../realcam/trial.py and has not in ../close.py, brings the first guesses from 0.74 and 0.73 down to
    0.61 and 0.59.  Both were still read, after 8 and 11 rounds instead of 3 and 4.
    1/120 s in place of 1/40 s, everything else the same: 0.69 at first in place of 0.74, and read as well.  A clean pair, but only one.
  A leftover bend of 12 pixels (half a per cent of the way to the photo's corner) was not read, where the same photo without it was.  One pair.  Letting the reader bend its map further
    (deeper/read.py, order 7 and 8) did not change the first guesses (0.328, 0.300, 0.349 wrong), and that read was stopped after six rounds, at 0.685.  The cause is not known.
  All together: an exact Mac, a phone and a tablet were read in 3 rounds; the usual Mac (seed 104) was not.  It was stopped after 420 s and 13 rounds; 14.5% of the bits were unsure then, and falling slowly.
  All together on the usual Mac from further back (seed 106, m 4.8 and not 5.9): the last line above.
How big these things are in a real iPhone photo is a guess in every case.  They were chosen before the first read, but for the second
tone curve and the darker lens, which were added after the third.  Other programs shared the computer, so the seconds are too long, perhaps by half.""")

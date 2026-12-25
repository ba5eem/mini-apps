#!/usr/bin/env python3
"""The first look colour by colour, for every trial whose transcript is still there:   python3 colours.py FOLDER_OF_TRANSCRIPTS > colours.txt

trial.py keeps what the reader said only if SAID= names a folder, and the .jsonl files hold its last six lines.  The reader (../desk/read.py) says at its first look how
much of their bits the known cells carry, and the same for red, green and blue apart.  This pulls that line out of each transcript.  The transcripts are scratch files
and are not kept in the repository, so colours.txt is the record.  SIMULATED, like the photos."""
import glob, os, re, sys
print('SIMULATED.  First look: the share of the known cells\' bits that came back, all colours and red, green, blue apart.  p100 needs 0.668 over all, k100 0.751.')
print('One line a trial (three photos: one line each).  Names are seed-code-screen-camera-photos-words, as in the .jobs files.  "-": the code was not found.\n')
print(f"{'trial':66s} {'all':>6s} {'red':>6s} {'green':>6s} {'blue':>6s}")
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.txt'))):
    t = open(f).read()
    got = re.findall(r'first look: the known cells carry ([\d.]+) of their bits; red, green, blue \[([\d.]+), ([\d.]+), ([\d.]+)\]', t)
    name = os.path.basename(f)[:-4]
    for g in got or [('-',) * 4]:
        print(f'{name:66s} ' + ' '.join(f'{float(x):6.3f}' if x != '-' else f'{x:>6s}' for x in g))

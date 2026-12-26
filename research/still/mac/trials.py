"""Whole reads, from the photo files alone, of fresh pretend photos.  SIMULATION ONLY.

    python3 trials.py RESULTS.jsonl SCREEN CAMERA RUNG COUNT RULE READER [READER ...]

SCREEN, CAMERA and RUNG as in ../realcam/trial.py, whose settings are used.  COUNT photos are taken of one code of fresh random
bytes.  RULE is how the Mac blends (screen.py), or "-" for pretend.py's own.  A SCREEN may end in @0.7778: a Mac that shrinks
by that much.  READER is a folder: .. or ../focus or . (this one).  Each reader is a program of its own and is given the photos
and nothing else.  One line is added to RESULTS.jsonl for each read; what the reader said goes beside it, in logs/.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'realcam'))
import trial                                                      # noqa: E402


def photos_of(work, screen, camera, rung, count, rule):
    """Takes the photos with ../check2/make.py, the Mac's blending changed if asked for."""
    base, _, shrink = screen.partition('@')
    words = trial.SCREENS[base]
    if shrink:
        words = re.sub(r'--rescale [\d.]+', f'--rescale {shrink}', words)
    words = (words + ' ' + trial.CAMERAS[camera]).split()
    ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
    names = [f'{work}/{i}.{ext}' for i in range(count)]
    fx, opts = [w for w in words if re.match(r'[a-z]+=', w)], [w for w in words if not re.match(r'[a-z]+=', w)]
    made = subprocess.run([sys.executable, __file__, 'make', rule, rung, ','.join(names), work + '/truth'] + fx + ['--'] + opts, capture_output=True, text=True)
    if made.returncode:
        sys.exit(made.stderr)
    return names


def make_them(rule, args):
    sys.path[:0] = [os.path.join(H, '..', 'check2'), os.path.join(H, '..'), os.path.join(H, '..', '..', 'chart')]
    import make
    import importlib.util
    spec = importlib.util.spec_from_file_location('mac_screen', os.path.join(H, 'screen.py'))
    glass = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(glass)
    make.real_screen = glass.real_screen('' if rule == '-' else rule)
    sys.argv = ['make.py'] + args
    make.main()


def main():
    results, screen, camera, rung, count, rule, readers = *sys.argv[1:5], int(sys.argv[5]), sys.argv[6], sys.argv[7:]
    keep = os.environ.get('WORK')
    work = tempfile.mkdtemp(dir=keep)
    names = photos_of(work, screen, camera, rung, count, rule)
    want = open(work + '/truth', 'rb').read()
    os.makedirs(os.path.join(H, 'results', 'logs'), exist_ok=True)
    for reader in readers:
        out, t = work + '/out.bin', time.time()
        if os.path.exists(out):
            os.remove(out)
        ran = subprocess.run([sys.executable, os.path.join(H, '..', 'realcam', 'say.py'), os.path.join(H, reader)] + names + [out], capture_output=True, text=True)
        said = ran.stdout + ran.stderr
        got = open(out, 'rb').read() if os.path.exists(out) else None
        rounds = re.search(r"'rounds': (\d+)", said)
        old, field, glass = (re.findall(p, said) for p in (r'carried: ([\d.]+)', r'judged together: ([\d.]+)', r'real pixels: ([\d.]+)'))
        line = dict(screen=screen, camera=camera, rung=rung, bytes=len(want), photos=count, rule=rule, reader=os.path.basename(os.path.abspath(os.path.join(H, reader))),
                    verdict='not read' if got is None else 'read' if got == want else 'WRONG BYTES', rounds=rounds and int(rounds[1]),
                    one_by_one=[float(c) for c in old[1:2]], together=[float(c) for c in field], through_pixels=[float(c) for c in glass],
                    seconds=round(time.time() - t), photo=os.path.basename(work))
        found = re.search(r'the screen: (.*)', said)
        if found:
            line['screen_found'] = found[1]
        if 'rounds' not in said:
            line['said'] = said[-300:]
        print(json.dumps(line), flush=True)
        with open(os.path.join(H, 'results', results), 'a') as f:
            f.write(json.dumps(line) + '\n')
        with open(os.path.join(H, 'results', 'logs', f'{line["photo"]}-{line["reader"]}.txt'), 'w') as f:
            f.write(json.dumps(line) + '\n' + re.sub(r'\S*/(\w+)/(\d\.\w+)', r'\1/\2', said))
    if not keep:
        shutil.rmtree(work)


if __name__ == '__main__':
    make_them(sys.argv[2], sys.argv[3:]) if sys.argv[1] == 'make' else main()

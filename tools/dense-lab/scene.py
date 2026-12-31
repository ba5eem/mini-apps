"""A pretend photo of the laptop showing the /color/ page, the phone held upright and pointed at the code.

  python3 scene.py d3.png out.rgb distance_cm settings_json [aim_x aim_y]  -> prints width height

The scene is made in CSS pixels: the screenshot on a dark laptop, on a desk, with the code (at 128..503 across and
about 262..637 down in the screenshot) in the middle of what the phone sees, off by aim_x, aim_y CSS pixels.
Then cam.py photographs it. A phone's main camera sees about 55 degrees across when held upright.
"""
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image
shot, out, cm, settings = sys.argv[1], sys.argv[2], float(sys.argv[3]), json.loads(sys.argv[4])
aim = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (0, 0)
MM = .197                                             # one CSS pixel of a MacBook Air's screen
across = 2 * cm * 10 * math.tan(math.radians(27.5)) / MM   # CSS pixels the photo spans, side to side
W, H = int(across), int(across * 4 / 3)
page = Image.open(shot).convert('RGB'); pw, ph = page.size
scene = Image.new('RGB', (W, H), (70, 62, 55))        # a desk
cx, cy = 128 + 375 / 2 + aim[0], 262 + 375 / 2 + aim[1]
ox, oy = int(W / 2 - cx), int(H / 2 - cy); bezel = 36
lap = Image.new('RGB', (pw + 2 * bezel, ph + 2 * bezel), (8, 8, 9)); lap.paste(page, (bezel, bezel))
keys = Image.new('RGB', (pw + 2 * bezel, 700), (150, 152, 156))            # the laptop's body under the screen
scene.paste(keys, (ox - bezel, oy + ph + bezel)); scene.paste(lap, (ox - bezel, oy - bezel))
tmp = out + '.scene.png'; scene.save(tmp)
dpr = settings.get('dpr', 1.741); zoom = 3024 / (W * dpr)
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), '../dense-cam.py'), json.dumps({**settings, 'png': tmp, 'out': out + '.sq', 'px': 1, 'page': 0, 'dpr': dpr, 'zoom': zoom, 'desk': .05})], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr)
size = json.loads(r.stdout); w, h = size['w'], size['h']
sq = np.frombuffer(open(out + '.sq', 'rb').read(), np.uint8).reshape(h, w, 3)
x0 = y0 = (w - 4032) // 2                              # cam.py puts the picture's top left corner here
crop = sq[max(0, y0):max(0, y0) + 4032, max(0, x0):max(0, x0) + 3024]
full = np.zeros((4032, 3024, 3), np.uint8) + 30; full[:crop.shape[0], :crop.shape[1]] = crop
open(out, 'wb').write(full.tobytes()); os.remove(out + '.sq'); os.remove(tmp)
Image.fromarray(full).resize((756, 1008)).save(out.replace('.rgb', '-look.jpg')); print(3024, 4032)

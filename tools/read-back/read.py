# Step 2 of 3 (see run.sh). Reads every code in every photographed frame with zxing, each tile and each colour by itself.
import json, sys, numpy as np, zxingcpp
from PIL import Image
d = sys.argv[1]; meta = json.load(open(d + 'meta.json')); out = {}
GRID = {'careful': (1, 1, True), 'normal': (2, 2, True), 'fast': (3, 2, True), 'plain': (2, 1, False)}
codes = 0
for key, m in meta.items():
    if not isinstance(m, dict): continue
    across, down, colour = GRID[key.split('-')[0]]; texts = []; l, t, w, h = m['box']
    for shot in m['shots']:
        im = np.array(Image.open(d + shot).convert('RGB'))[t:t + h, l:l + w]
        for ty in range(down):
            for tx in range(across):
                tile = im[ty * h // down:(ty + 1) * h // down, tx * w // across:(tx + 1) * w // across]
                for ch in ([0, 1, 2] if colour else [0]):
                    got = zxingcpp.read_barcodes(Image.fromarray(tile[:, :, ch]), formats=zxingcpp.BarcodeFormat.QRCode)
                    codes += 1
                    if len(got) != 1: print('MISSED', shot, tx, ty, ch, len(got))
                    texts += [g.text for g in got]
    out[key] = texts
json.dump(out, open(d + 'texts.json', 'w')); print('codes looked at:', codes)

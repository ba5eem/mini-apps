# Results of the place test

`place.py` says whether a file says where it was taken. `place-test.py` tests it. Nothing here is a measurement of a code: these are file tests with no camera in them.

| File | What it is |
|---|---|
| `place-test.txt`, `place-test.json` | The last full run, against the `place.py` that is in this folder's parent. 0 things not as expected. The `.json` has a fingerprint (SHA-256) of every borrowed file in which a place was found, so the same files can be found again. |
| `before-the-second-read.txt` | A wrong turn, kept. The first version of `place.py` passed all 90 of its first cases. It was then read again, line by line, for ways a file could slip past. Eleven new cases were written from that reading, and the rule that no video is passed. This is the test run against the first version with those in it: 13 things not as expected. It let through a photo in a folder whose name starts with a dot, a position hanging off the seventieth list of details, details that could not be followed when they were not announced by the letters "Exif", notes written in four-byte letters, a position where music players keep their notes, a file made like a Canon RAW file, and every video with no position. That version was never committed. |

## Running it again

```bash
pip install -r research/chart/requirements.txt          # to make the files; place.py itself needs nothing
python3 research/chart/place-test.py --exiftool exiftool --python python3.9 \
  --others pillow-13.0.0/Tests/images pillow_heif-1.9.0/tests/images piexif-1.1.3/tests/images \
  --others-are "one line saying what those folders are"
```

Without `--exiftool` it tests the made files only. Without `--others` it leaves other people's files out. With both it took three to six minutes here.

## The borrowed files

They are other people's, and they are not copied here. The run in this folder used the pictures in the source packages of three imaging libraries, downloaded from PyPI on 22 December 2026:

| Package | Folder used | Files | SHA-256 of the package |
|---|---|---|---|
| `pillow-13.0.0.tar.gz` | `Tests/images` | 1,060 | `cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510` |
| `pillow_heif-1.9.0.tar.gz` | `tests/images` | 76 | `8a13d15106c9dbbd66a65966edee2ee0de3950c18dc3ea42912442cda803ea4c` |
| `piexif-1.1.3.zip` | `tests/images` | 17 | `83cb35c606bf3a1ea1a8f0a25cb42cf17e24353fd82e87ae3884e74a302a5f1b` |

exiftool was version 13.69, from the npm package `exiftool-vendored.pl` 13.69.0 (SHA-256 of the package `08ec5f47d41a37662f31e084608e1ba3888c907eb5883ee350b393b67d3e7c6b`), run with Perl.

Nothing was run from the packages: their pictures were unpacked and read, and that is all.

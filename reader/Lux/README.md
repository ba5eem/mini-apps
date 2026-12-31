# The Lux reader

Reads a Lux code: one still picture of 380 x 380 pixels that holds up to about 34,000 bytes in the size Bitzy uses. The format, the reader and how it was tested are in [ba5eem/100kb](https://github.com/ba5eem/100kb) (`still/FORMAT.md`). This is a copy, so that the app builds from this repository alone.

| Folder | What | Copied from, at commit `469ba24` |
|---|---|---|
| `Sources/CLux` | finds the picture, learns the camera, corrects the errors (C) | `still/core`, unchanged |
| `Sources/Lux` | the Swift side of it; `PictureScan` is the way in | `still/swift/Lux`, unchanged |
| `Sources/AGQRKit` | the envelope inside a picture: name, type, SHA-256 | four files of `ios/AGQRKit`, unchanged, and two helpers in `Frame.swift` |
| `Sources/LuxCapture` | the camera, set up the way that read 32 KB on a real iPhone, and saved photos | `ios/AirGapQR`, shortened for Bitzy |

`tools/lux/` holds the other half, the maker, and the same reader compiled for Node. Don't change one side alone: make the change in 100kb, where the tests are, and copy it here again. `npm run lux-test` checks that the two still understand each other.

There is one reader in the app and it works on one queue, `LuxReader.shared.queue`.

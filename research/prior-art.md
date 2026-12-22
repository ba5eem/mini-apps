# Prior art and sources

Everything outside this repository that the research leans on, with what it was used for and how far to trust it. Found by web searches on 22 December 2026 unless noted. Figures are the sources' own; none was reproduced here. Add to this file whenever a new source is used.

## Dense codes read by phones

| Source | What it shows | Trust |
|---|---|---|
| [HiQ: Robust and Fast Decoding of High-Capacity Color QR Codes for Mobile Applications](https://arxiv.org/abs/1704.06447), Yang, Xu, Deng, Loy and Lau, IEEE Transactions on Image Processing 27(12), 2018 | 2,900, 7,700 and 8,900 bytes printed in 26, 38 and 42 mm squares and decoded by a phone within 3 seconds. The best still colour code found. | Peer reviewed. The authors' own tests. |
| [libcimbar](https://github.com/sz3/libcimbar) ([README](https://raw.githubusercontent.com/sz3/libcimbar/master/README.md)) | An animated colour code: 7,500 bytes per 1,024 × 1,024 frame after error correction, about 106 KB a second from monitor to phone camera. That is about 0.06 bits per screen pixel per frame; 100 KB in 375 × 375 needs 5.7. | The project's own figures. Animated, so not usable here. |
| [JAB Code](https://en.wikipedia.org/wiki/JAB_Code), ISO/IEC 23634:2022 | A standard colour code with four or eight colours. | Encyclopaedia entry. Whether higher colour counts were dropped from the standard was not confirmed. |
| [Decimen optical transfer](https://betterstack.com/community/guides/tools/decimen-optical/) and similar animated-QR tools | About 128 KB a second handheld on an iPhone, by showing many codes in a row. | Secondary write-up. Animated. |

## Screen-to-camera research

| Source | What it shows | Trust |
|---|---|---|
| [FOCUS: Robust Visual Codes for Everyone](https://researchr.org/publication/HermansMSRVN16), Hermans and others, MobiSys 2016 | Data placed on spatial frequencies, so a blurred or distant photo still reads part of it. | Peer reviewed. Only the abstract was read. |
| Strata: Layered Coding for Scalable Visual Communication, Hu and others, MobiCom 2014 | Layers of big and small cells for different distances. | Citation only; not read. |
| PixNet, Perli, Ahmed and Katabi, 2010 | An earlier frequency design for screens and cameras. | From memory; not checked. |
| [Capacity of screen-camera communications under perspective distortions](https://www.winlab.rutgers.edu/~gruteser/papers/aashok_PerCom2014.pdf), Ashok and others, PerCom 2014 | A capacity model in which perspective is the main loss. | Peer reviewed. Only the summary was read. |
| [StegaStamp: Invisible Hyperlinks in Physical Photographs](https://arxiv.org/abs/1904.05343), Tancik and others, CVPR 2020 | Data hidden in a picture that survives being photographed: 100 bits per picture, 56 after error correction. It cites another method at 1,109 bits per megapixel from a screen. | Peer reviewed. Used to rule the idea out for capacity. |

## The iPhone camera

| Source | What it shows | Trust |
|---|---|---|
| [Apple: Capturing photos in RAW and Apple ProRAW formats](https://developer.apple.com/documentation/avfoundation/capturing-photos-in-raw-and-apple-proraw-formats.md) | Apps can capture Bayer RAW, which skips the photo processing. ProRAW is processed. | Apple's documentation. |
| [Apple developer forum: How to capture 48 MP Apple ProRAW?](https://developer.apple.com/forums/thread/715452) | A developer on an iPhone 15 still got 12-megapixel Bayer RAW after asking for more. | One developer's report. |
| [Apple developer forum: full-resolution Quad Bayer RAW capture path](https://developer.apple.com/forums/thread/853978) | Claims plain RAW is only the 12-megapixel binned picture. | Unofficial and unverified. Check on the device. |
| [Apple: AVCapturePhotoBracketSettings](https://developer.apple.com/documentation/avfoundation/avcapturephotobracketsettings.md) | Several RAW photos can be taken in one capture. How many depends on the phone and format. | Apple's documentation. |
| [MacRumors forum post on closest focus](https://spy.macrumors.com/threads/the-iphone-air-has-a-better-camera-than-17-pro-hear-me-out.2468574) | Main camera focuses to about 10 cm on an iPhone Air and 15 cm on a 17 Pro Max. | One user's ruler. Apple publishes no figure ([forum question](https://developer.apple.com/forums/thread/769268)). |
| [Handheld Multi-Frame Super-Resolution](https://arxiv.org/abs/1905.03277v2), Wronski and others, 2019 | A shaking hand gives each photo in a burst a slightly different view, which can be combined into a sharper one. | Peer reviewed. The idea behind "several photos of the same still code". |

## Screens

| Source | What it shows | Trust |
|---|---|---|
| [Measuring and Correcting MicroLED Display Uniformity](https://www.automate.org/vision/tech-papers/measuring-and-correcting-microled-display-uniformity) | Factories measure the brightness of each sub-pixel with a camera, using several camera pixels per screen pixel. | A vendor's paper. No accuracy figure was found. |
| [IEC 62977-3-9:2023](https://www.vde-verlag.de/iec-standards/251949/iec-62977-3-9-2023.html) | A standard way to measure the sparkle of matte screen coatings. | No typical value was found, so sparkle is an open risk. |
| [Apple Community: Scaling MacBook Air internal display without changing the resolution](https://discussions.apple.com/thread/256083056) | On a 13-inch MacBook Air (2,560 × 1,664 real pixels) the setting that "looks like 1470 × 956" is drawn 2,940 × 1,912 and scaled down to fit. Only 2,560 × 1,664 and "looks like 1280 × 832" put one drawn pixel on one real pixel. | Users' answers, as a search summarised them. The page itself was not read. Used for `chart/rescale.py` (log entry E16). |
| [BetterDisplay wiki: MacOS scaling, HiDPI, LoDPI explanation](https://github.com/waydabber/BetterDisplay/wiki/MacOS-scaling,-HiDPI,-LoDPI-explanation) | The same: a Mac draws at twice the size it "looks like" and scales that to the screen's real pixels. | A developer's write-up, from a search summary. Two searches found nothing that names the blend a Mac uses when it scales, so `chart/pretend.py` guesses. |

## Keeping photos in a public repository

| Source | What it shows | Trust |
|---|---|---|
| [GitHub Docs: About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) | GitHub warns about a file over 50 MiB, blocks one over 100 MiB, and takes at most 25 MiB through the browser. It recommends a repository stays under 1 GB, and strongly under 5 GB. | GitHub's own page, read on 22 December 2026. |
| [GitHub Docs: About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) | A file attached to a release must be under 2 GiB, with no limit on a release's total size. | GitHub's own page, read on 22 December 2026. Not tried. |
| [ExifTool](https://exiftool.org/) 13.69, by Phil Harvey, as packaged in `exiftool-vendored.pl` on npm | The second opinion and the second writer in `chart/place-test.py`. It cannot take a position out of every part of every HEIC file (E21). Its list of what an iPhone keeps in its own private notes (`lib/Image/ExifTool/Apple.pm`, 42 names) has nothing about a place in it. | The program most people use for this. Run here, not only read about. The list is what its author has worked out, not Apple's word. |
| The test pictures of [Pillow](https://pypi.org/project/pillow/) 13.0.0, [pillow-heif](https://pypi.org/project/pillow-heif/) 1.9.0 and [piexif](https://pypi.org/project/piexif/) 1.1.3 (their source packages on PyPI) | 1,153 files, among them photos with a position from an iPhone XS, an iPhone 13 Pro, an Apple Vision Pro, a Samsung Galaxy S25 Ultra, a Xiaomi and a Google Pixel 6, one from a Samsung Galaxy S24 Ultra with its position left blank, and one from a Xiaomi Redmi Note 9S with an empty GPS list. Used to test `chart/place.py`. | Other people's real files. They are not copied into this repository; `chart/results/place/place-test.json` has the fingerprint of each one that matters. |

## Needing fewer bytes

| Source | What it shows | Trust |
|---|---|---|
| [PICO-8 cartridge picture format](https://pico-8.fandom.com/wiki/P8PNGFileFormat?oldid=2075) and [manual](https://www.lexaloffle.com/dl/docs/pico-8_manual.html) | A whole game hidden in a 160 × 205 picture of a cartridge: 32,800 bytes in the lowest two bits of each pixel. Compressed code is limited to 15,360 bytes. The picture is passed as a file, not photographed. | Community wiki and the maker's manual. |
| [.kkrieger](https://en.wikipedia.org/wiki/.kkrieger) | A 3D shooter in 97,280 bytes, by generating its textures and models when it starts. | Encyclopaedia entry. |
| [ts_zip](https://bellard.org/ts_zip/), Fabrice Bellard | A neural compressor: about 1.02 bits per byte on Linux source where xz gets 1.44. Needs a 169-million-parameter model and a graphics card. | The author's own figures. |

## Inside this repository

- `tools/color-sim.py` and `tools/site/color-tests.json`: the first colour-code tests on pretend photos.
- `reader/TESTING.md` rows C1 to C16 and `NEXT.md`: what a real iPhone has read.
- `docs/research-and-positioning.md`: market research and what the site may claim.

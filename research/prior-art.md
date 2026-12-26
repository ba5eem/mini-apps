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

## Blur as part of the channel: the mathematics (gathered 22 December 2026)

Two readers were sent to look, and their reports are summarised here. "Abstract" means only the abstract or a search summary was read.

| Source | What it shows | Trust |
|---|---|---|
| [Forney, "Shannon meets Wiener II"](https://arxiv.org/abs/cs/0409011), 2004 | Decoding one piece of data at a time, with the earlier ones taken away, collects all the information a blurred channel carries. Blur costs strength, not information, when the reader treats it as known. | Theory. Full text read. |
| [Cioffi, Dudevoir, Eyuboglu, Forney, "MMSE decision-feedback equalizers and coding"](https://dblp.org/rec/journals/tcom/CioffiDEF95a), 1995 | The same in engineering terms, and that writing the data on many separate frequencies ("multicarrier", as DSL modems do) does as well. | Theory. Abstract. |
| [Siegel, "Information-theoretic limits of two-dimensional optical recording channels"](https://cmrr-star.ucsd.edu/static/pubs/info_limits_2D.pdf), 2006, with Chen and Siegel 2006 | How much a two-dimensional blurred recording can hold, for cells that are on or off. Readers that go round several times between detecting and decoding come within half a decibel of the best possible; a plain inverse filter is "substantially inferior". | Theory and simulation. Survey read in full. |
| [Singla and O'Sullivan](https://arxiv.org/abs/cs/0509010), 2005 | The cheapest step up from a one-pass filter: a filter that is told what the code believes so far, run a few times. | Simulation, on-off cells. Full text. |
| TwoDOS (Philips, 2003 to 2005), [summary](https://pure.ul.ie/en/publications/signal-processing-and-coding-for-two-dimensional-optical-storage/) | An optical disc with data packed in two dimensions so tightly that the spots overlap, read with joint detection. About twice Blu-ray's capacity with the same optics. | Their measurement. Abstracts. |
| [PixNet](https://dspace.mit.edu/handle/1721.1/61553), Perli, Ahmed and Katabi, 2010 | Data on a screen written as waves and filmed by a camera across a room. The closest published thing to the wave code of E24, for video and from far away. | Their measurement. Abstract. |
| [Ashok and others, "Capacity of screen-camera communications"](https://www.winlab.rutgers.edu/~gruteser/papers/aashok_PerCom2014.pdf), 2014 | The one published estimate of what a camera can carry from a screen. It counts blur as noise, which E22 shows undercounts. It measured a lens blur of half a camera pixel, and found the codes of the day 2.5 to 7 times short of its estimate. | A model fitted to measurements with a tablet camera. Full text. |
| [Böcherer, Steiner and Schulte](https://arxiv.org/abs/1502.02733), 2015, and [Wiegart and others](https://arxiv.org/abs/2005.12428), 2020 | How close ordinary codes get to the limit with many-level signals (about one decibel), and that a signal held between a darkest and a brightest value gains little from fancier level choices. | Simulation. Abstracts. |

Not found by either reader: any published code that works where blur is about a cell wide and reads the cells jointly, and any figure for bytes in a single still photo. Every screen-and-camera system found uses blocks of five or six screen pixels and avoids blur.

## What an iPhone camera can do up close (gathered 22 December 2026)

| Source | What it shows | Trust |
|---|---|---|
| [Lux: iPhone 14 Pro camera preview](https://lux.camera/iphone-14-pro-camera-preview-the-hardware-changes/) and [Apple, WWDC21](https://developer.apple.com/videos/play/wwdc2021/10047/) | The main camera of a Pro iPhone cannot focus closer than about 20 cm (13 Pro: 15 cm; 12 Pro: 12 cm). Apple publishes no figure for newer phones. | Read from the phone by an app maker; Apple's own talk. |
| [Apple developer forums](https://developer.apple.com/forums/thread/853978) | An app can get the sensor's raw picture only at 12 megapixels. At 48 megapixels it gets a processed picture. | An Apple engineer's reply. |
| [Samsung, Hot Chips 2021](https://www.hc33.hotchips.org/assets/program/conference/day2/(Final)Hotchips2021_CIS_Samsung_ISOCELL_GN2.pdf) | Sensors of this class hold 6,000 to 8,000 electrons a pixel, which makes the noise about 1% in a 12-megapixel pixel at mid grey. | A maker's figures for a comparable sensor, not Apple's. |
| [Notebookcheck: MacBook Air 13 M3](https://www.notebookcheck.net/Apple-MacBook-Air-13-M3-review-A-lot-faster-and-with-Wi-Fi-6E.811129.0.html) | 225 pixels to the inch, 525 nits, no flicker found. | Independent measurement. |

Worked out from these, not measured: at 20 cm a 12-megapixel photo gives about 1.65 camera pixels to each real pixel of a 13-inch MacBook Air, so about 3.3 to a page pixel at the exact display setting and 2.9 at the usual one. A well-focused photo should have a blur of 0.5 to 0.9 camera pixels, or up to 1.3 with slight tilt, which is sharper than the 1.5 this folder's model assumes and far sharper than the 3.5 that the dense-code results suggested (E19). Nobody has published a sharpness measurement for these phones at this distance.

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

## How sharp and how clean real iPhone photos are (E37 to E39, E43, E44)

None of these photos is kept here. They are other people's.

| Source | What it was used for | Trust |
|---|---|---|
| [UHDM](https://arxiv.org/abs/2207.09935), photos of screens with the pictures that were shown | 52 photos from an iPhone XR or 13: how soft a focused photo of a screen is, and how rough its even parts are | Good for softness: full camera size, not warped. Saved again as JPG, no camera data, taken on a gimbal, chosen because they show false stripes. |
| [DCID](https://arxiv.org/abs/2506.08361), the same kind | 24 photos from an iPhone 14 Pro | The same, cropped. The shown picture was lined up by the authors, which may add a little softness. |
| [raw.pixls.us](https://raw.pixls.us) | Untouched raw files of older iPhones: noise and edges | High as camera files. One a phone, not of screens. |
| Zenodo [21805039](https://zenodo.org/records/21805039), [7627409](https://zenodo.org/records/7627409), [24024692](https://zenodo.org/records/24024692), [17640511](https://zenodo.org/records/17640511) | 14 Pro photos at 24 and 48 mm; raw files from the 7 to the 13 Pro; 48-megapixel raw from a 16 Pro Max; untouched HEIC files. Blur at 1× and 2×. | High as files. The subjects are rooms, streets, soil and plants. |
| Zenodo [17196298](https://zenodo.org/records/17196298) (SapBark-64) | 44 close-ups of bark from an iPhone 16 Pro Max at about 10 cm: how sharp the close-up camera is, middle to sides | High as files. Bark is not flat. |
| Public sets of labels, receipts, notes and leaves on Hugging Face (CC BY 4.0) | About 115 more close-ups, from a 13 Pro Max, 15 Pro, 16 Pro and 17 Pro Max | Medium. Most had been made smaller. |
| Sample HEIC files straight from an iPhone X, 12 mini, 15 Pro and 17 Pro Max | How coarsely an iPhone saves: about the same as quality 60 here | Good. Whether any had been edited is not known. |
| [A chart photographed with a 14 Pro](https://dprevived.com/t/full-field-mtf-of-the-48mp-camera-of-iphone-14-pro/2043), a forum member's test | The lens's own share of the blur | Medium to low: one phone, a home-made chart, over-sharpened by the author's own account. |

## The close-up camera (E44)

| Source | What it shows | Trust |
|---|---|---|
| Apple's specifications ([13 Pro](https://support.apple.com/en-us/111871), [17 Pro](https://support.apple.com/en-us/125090) and the pages beside them) | Which phones have a wide camera that focuses, its aperture and megapixels | High for what they state. |
| [A WebKit bug report](https://bugs.webkit.org/show_bug.cgi?id=260327) | What an iPhone 13 Pro says of itself: the wide camera focuses from 2 cm, the main one from 15 cm. A plain 13's wide camera names no distance. | High. |
| [Apple: AVCaptureDevice](https://developer.apple.com/documentation/avfoundation/avcapturedevice), [AVCapturePhotoOutput](https://developer.apple.com/documentation/avfoundation/avcapturephotooutput), [WWDC21, 10047](https://developer.apple.com/videos/play/wwdc2021/10047/) | How an app picks that camera, asks for near focus, for raw and for several photos in one go | High. Which raw sizes it offers has to be asked of a phone. |
| DisplayMate's tests of [iPads](https://www.displaymate.com/iPad_Pro9_ShootOut_1.htm) and [iPhones](https://www.displaymate.com/iPhone_13Pro_ShootOut_1M.htm) | An LCD loses about half its light seen from 30 degrees to the side, an iPhone's screen about a quarter | Good laboratory numbers, some old. Nothing on MacBooks, nothing beyond 30 degrees. |

How steady a hand is and how much light there is (E46): [tremor in microsurgery](https://pmc.ncbi.nlm.nih.gov/articles/PMC3989364/) (50 to 200 micrometres, mostly 8 to 12 times a second, hands that hold a small tool) and [how a phone moves in the hand](https://arxiv.org/abs/2111.13738) (just under 6 mm in 2 seconds, 10 people). Nobody found has measured a phone held 5 cm from a screen. The noise is worked out from the light in `still/nearer/light.py`, good to about a third. An app's read-out of an iPhone 15 Pro says its wide camera goes from ISO 32 to 3072, seen in a public gist and not checked further.

## Reading a chain of codes (E41)

Seen as search summaries after the code was built, and no number here rests on them: [spatially coupled codes on channels where neighbours mix](https://arxiv.org/abs/1107.3253), and [the same with simpler detectors](https://arxiv.org/abs/2404.10348). The second is worth reading in full.

## Inside this repository

- `tools/color-sim.py` and `tools/site/color-tests.json`: the first colour-code tests on pretend photos.
- `reader/TESTING.md` rows C1 to C16 and `NEXT.md`: what a real iPhone has read.
- `docs/research-and-positioning.md`: market research and what the site may claim.

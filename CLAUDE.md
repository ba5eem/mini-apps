# Bitzy (repository: mini-apps)

Tiny apps, under 2 KB each once packed, put whole into a QR code, plus the website that shows them. The iPhone reader that opens them is being renamed from Mini Reader to **Bitzy**. Its source is in `reader/`.

## Layout

- `apps/` one HTML file per tiny app, `catalog.json` (the library list), `previews/` (phone screenshots)
- `apps/color/` the Plus games, too big to want in a black-and-white code. `<id>-plus.html` is a bigger version of `apps/<id>.html`; a file without `-plus` would be a game that only comes as a Plus game (there are none now), and its name must not be in the catalog too. Ten such games came out on 22 December 2026 with codes 101 to 105 squares wide, and the owner could open only one on a phone, so they were rebuilt under 2 KB and moved to `apps/`; all ten then opened. Of the ten `-plus` games, seven opened on that phone and Snake, Doubles and Mines Plus didn't, until their packed text was split between the three layers in different places (`move` in `apps/plus.json`, used by `layers()` in `tools/color.js`). The cause isn't known and isn't size: Doubles and Mines were 97 squares wide, and several that open are 105. So any change to a Plus game makes a new code that must be scanned on a phone before it ships; if it doesn't read, try another `move`. Make new games ordinary nano apps, under 2 KB, unless the owner asks for a Plus game. The build gives each a colour code. They are listed in `apps/plus.json`, not in the catalog, so the claims about nano apps (under 2 KB, one QR code) and the counts on the home page leave them out. They are the Plus category, first in the library (version 3 only) and in Explore. Test one with `npm run smoke -- color/<name>`. After adding one, run `npm run previews`, the build, and `node tools/readme-plus.js`, which writes the Plus table in the README. More ideas are in `docs/plus-game-ideas.md`. None may need a colour code wider than 105 squares, about 2.9 KB (`WIDEST` in `tools/build-site.js`): on 22 December 2026 a real iPhone did not read Sky Defense Plus at 8.5 KB (a 177-square colour code) or at 5 KB (a dense code). The owner doesn't want moving codes for games.
- `apps/beam/arcade.html` the ten Plus games that are bigger versions of library games behind one menu, as one nano app. New Plus games stay out of it. `tools/arcade.js` makes it and the build runs that, so don't edit it by hand. It is too big for any one code and travels as a moving code.
- `tools/beam.js` makes moving codes: colour codes shown one after another on a screen, each of the three codes in a frame carrying one packet, so a nano app of up to 100,000 bytes can be gathered in any order. An experiment. `Beam.swift` and `BeamView.swift` in the reader read them, so change both together. `tools/site/color-beam.js` plays one on the `/color/` page.
- `tools/pack.js` packs an app into `miniapp:` text (Brotli, written in 41 characters a QR code stores tightly), 2,854 bytes at most. `MiniApp.swift` in the reader undoes it, so change both together.
- `tools/make-qr.js` makes a code as PNG, or a printable SVG sheet. With `--color` it makes a colour code.
- `tools/color.js` makes colour codes: three QR codes on top of each other in cyan, magenta and yellow, holding 8,578 bytes. An experiment. `ColorCode.swift` in the reader reads them, so change both together. `tools/color-sim.py` tests them on pretend photos and writes `tools/site/color-tests.json`, which the `/color/` page shows.
- `tools/dense.js` makes dense codes: a square of colour cells that is not built from QR codes, each colour at 2, 4, 8 or 16 strengths spaced by the light they give, with known cells to learn the camera from and LDPC error correction with soft decisions. An experiment: a real iPhone has read them from a laptop's screen by pointing, quickly, at 3 and 6 bits a cell with cells 3 pixels across and at 3 bits a cell with cells 2 pixels across (6.0 KB, the most from one code). It has not read 6 bits a cell with cells 2 pixels across from a hand's length, nor 9 or 12 bits a cell (one read once, after several tries). The reader finds the frame in light and measures the cells two ways, as light and as the picture's numbers: a lens blurs light, and a phone then smooths the colour of its picture, which it does to the numbers. It tries first the way the cells of known colour say carries more. The second way is a guess at why the phone's pictures put red and blue about twice as far from their strengths as green; on the phone, every code has read that way or come nearer that way. The error-correcting decoder is sum-product: the min-sum one before it needed a picture to carry far more than a code's rate when many bits were weak, as red and blue are. With it, pretend photos made to carry what the phone's pictures did read the 9.1 KB code and, only just, the 7.8 KB one, and no phone has tried that. So the codes on the `/color/` page stop at 6 bits a cell. `Dense.swift` in the reader is its decoder step for step (`DensePicture.swift` is the Core Image part), so change both together. Which looks at a photograph get the long sums is in `Dense.swift` alone: a picture that only might read is tried once, with every pixel, and a second picture only if it carries more. `tools/dense-sim.js` tests it on pretend photos from `tools/dense-sim-photo.py` and writes `tools/dense-tests.json`, which the `/color/` page shows; it takes about an hour. `tools/dense-cam.js` and `dense-cam.py` are a slower, physical pretend camera (a screen's stripes, a lens, a sensor) for looking into a miss, and nothing on the site uses them. The live camera only notices QR codes, so a dense code can carry a very small one in its middle (a marker, `miniapp:*` and four hex digits) that holds nothing but says a dense code is there; the reader then takes still pictures and reads it. The picture button looks for one too. The dense codes on the `/color/` page must each hold a different nano app: the reader answers a marker it has seen from memory.
- `tools/dense-lab/` works on the dense reader without a Mac or a phone: runs `DenseTests.swift` on Linux, type-checks `ScannerView.swift` against stand-ins, and reads a ladder of pretend photos smoothed like a phone's. Nothing on the site uses it. See its README.
- `tools/nest.js`, `tools/pic.js` two more experiments, each with a `-sim` test on pretend photos and a `-tests.json` of results: a code inside a code (a normal QR code whose squares carry a second, bigger payload up close), and a picture that hides an app. Research only: nothing on the site or in the reader uses them, and no real camera has read one.
- `tools/build-site.js` builds `site/` from `tools/site/*.html` and the catalog. It also writes `reader/MiniReader/Explore.json`, the library the iPhone app carries for its Explore screen, so commit that too.
- `site/` built output, committed, deployed to GitHub Pages
- `reader/` the iPhone app (Xcode project, SwiftUI, iOS 18, no packages). Needs a Mac to build. `reader/TESTING.md` is the phone checklist. Debug builds are optimised (`-O`): the dense reader is arithmetic, and ran 7 to 9 times slower without.
- `docs/` research, positioning and the design direction. `docs/code-research.md` is the write-up of the bigger-codes research (colour, moving, dense, nested, picture) and where to pick it up: read it before touching any of those, and keep it current.

## Commands

```bash
npm install
npm run build
npm run qr -- apps/orbit.html orbit.png
npm test          # checks every app, then runs each in a phone-sized browser (needs Playwright)
npm run deploy
```

## Rules

- Edit `tools/site/`, never `site/`. Run `npm run build` and commit both.
- No framework, no bundler and no new dependencies for the site. The one exception is the copy of Three.js that library version 3 uses.
- The reader's name comes from `readerName` in `package.json` (now Bitzy). Templates say "Mini Reader" and the build replaces it. What it opens is a "nano app".
- The library has two versions, and `libraryVersion` in `package.json` picks the one that is built (now 3). To go back to version 2, set it to 2, run `npm run build`, delete `site/library3*` and `site/three/`, and commit.
  - Version 3 (`tools/site/library3.html`, `library3.css`, `library3.js`, `library3d.js`): a 3D cube of small cubes, four per app, that scrolling turns into a wall of app tiles. It uses Three.js, copied into `tools/site/three/` with its licence; nothing is loaded from another site. Without WebGL the page falls back to the search and the list by name.
  - Version 2 (`library2.*`): one flat code, a square per app, made by `library()` in `tools/build-site.js`.
  - Both: each app's QR code is written to `site/library/a/<id>.json` and drawn only when the app is opened. Keep them working with a keyboard and with reduced motion.
- The mosaic on the home page is drawn by `mosaic()` in `tools/build-site.js` from the catalog. It shows at most 500 apps, so its squares stay big enough to press. The site says how many apps there are roughly (`{{MANY}}`, now 1000+), never the exact count. After adding apps, run `node tools/make-art.js` to redraw the link preview picture (needs Playwright).
- Every number on the site comes from the build. Don't type sizes or counts into templates.
- Keep the `miniapp:` prefix and the `/get/` page address. Printed codes depend on both.
- The `/idea/` page sends nothing itself. It opens GitHub's own form (`.github/ISSUE_TEMPLATE/app-idea.yml`, label `app idea`) with the answers filled in; keep the field names in the page and the form the same. Anything that posts for the visitor would need a server and a secret, so ask first.
- Colour codes are research. Say so wherever they appear, and keep the `/color/` page's "Not known yet" list true.
- Only claim what works today. See "What it must not claim yet" in `docs/research-and-positioning.md`.
- No analytics, cookies, trackers or third-party scripts on the site.
- iPhone app: Explore reads only the bundled `Explore.json`; it must not fetch anything. Keep the bundle identifier, the `miniapp:` address and the saved-data keys. Don't weaken the network block in `PlayerView.swift`. No outside packages.
- Tiny apps: no network, no outside files, top 120 px left clear, `localStorage` wrapped in `try`/`catch`.

## Where things stand

See `ROADMAP.md` for the milestones and `NEXT.md` for the next step.

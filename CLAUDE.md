# Bitzy (repository: mini-apps)

Tiny apps, under 2 KB each once packed, put whole into a QR code, plus the website that shows them. The iPhone reader that opens them is being renamed from Mini Reader to **Bitzy**. Its source is in `reader/`.

## Layout

- `apps/` one HTML file per tiny app, `catalog.json` (the library list), `previews/` (phone screenshots)
- `apps/color/` the Plus games: `<id>-plus.html` is a bigger version of `apps/<id>.html`, too big to want in a black-and-white code. The build gives each a colour code on the `/color/` page. They are not in the catalog, the library or Explore. Test one with `npm run smoke -- color/<id>-plus`.
- `tools/pack.js` packs an app into `miniapp:` text (Brotli, written in 41 characters a QR code stores tightly), 2,854 bytes at most. `MiniApp.swift` in the reader undoes it, so change both together.
- `tools/make-qr.js` makes a code as PNG, or a printable SVG sheet. With `--color` it makes a colour code.
- `tools/color.js` makes colour codes: three QR codes on top of each other in cyan, magenta and yellow, holding 8,578 bytes. An experiment. `ColorCode.swift` in the reader reads them, so change both together. `tools/color-sim.py` tests them on pretend photos and writes `tools/site/color-tests.json`, which the `/color/` page shows.
- `tools/build-site.js` builds `site/` from `tools/site/*.html` and the catalog. It also writes `reader/MiniReader/Explore.json`, the library the iPhone app carries for its Explore screen, so commit that too.
- `site/` built output, committed, deployed to GitHub Pages
- `reader/` the iPhone app (Xcode project, SwiftUI, iOS 18, no packages). Needs a Mac to build. `reader/TESTING.md` is the phone checklist.
- `docs/` research, positioning and the design direction
- `research/` the work on much bigger codes (the goal: 100 KB in one still picture 375 pixels wide). Simulations, a test picture for real screens with a script that reads photos of it, real photos, notes, sources, and a numbered log. Start at `research/README.md`. None of it is built into the site or the app, and none of it is a claim about what Bitzy does today.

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
- The mosaic on the home page is drawn by `mosaic()` in `tools/build-site.js` from the catalog. After adding apps, run `node tools/make-art.js` to redraw the link preview picture (needs Playwright).
- Every number on the site comes from the build. Don't type sizes or counts into templates.
- Keep the `miniapp:` prefix and the `/get/` page address. Printed codes depend on both.
- Colour codes are research. Say so wherever they appear, and keep the `/color/` page's "Not known yet" list true.
- Only claim what works today. See "What it must not claim yet" in `docs/research-and-positioning.md`.
- Research is kept, all of it: scripts, results as they came out, dead ends and sources, in `research/`. Give every experiment a numbered entry in `research/log.md` and say whether each number is measured, simulated or computed. Don't overwrite an old result; add a new one. Photos in `research/photos/` are public, so check them with `research/chart/check.py --facts` before committing: none may say where it was taken.
- No analytics, cookies, trackers or third-party scripts on the site.
- iPhone app: Explore reads only the bundled `Explore.json`; it must not fetch anything. Keep the bundle identifier, the `miniapp:` address and the saved-data keys. Don't weaken the network block in `PlayerView.swift`. No outside packages.
- Tiny apps: no network, no outside files, top 120 px left clear, `localStorage` wrapped in `try`/`catch`.

## Where things stand

See `ROADMAP.md` for the milestones and `NEXT.md` for the next step.

# Bitzy (repository: mini-apps)

Tiny apps, under 2 KB each once packed, put whole into a QR code, plus the website that shows them. The iPhone reader that opens them is being renamed from Mini Reader to **Bitzy**. Its source is in `reader/`.

## Layout

- `apps/` one HTML file per tiny app, `catalog.json` (the library list), `previews/` (phone screenshots)
- `tools/pack.js` packs an app into `miniapp:` text (Brotli, written in 41 characters a QR code stores tightly), 2,854 bytes at most. `MiniApp.swift` in the reader undoes it, so change both together.
- `tools/make-qr.js` makes a code as PNG, or a printable SVG sheet
- `tools/build-site.js` builds `site/` from `tools/site/*.html` and the catalog
- `site/` built output, committed, deployed to GitHub Pages
- `reader/` the iPhone app (Xcode project, SwiftUI, iOS 18, no packages). Needs a Mac to build. `reader/TESTING.md` is the phone checklist.
- `docs/` research, positioning and the design direction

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
- No framework, no bundler and no new dependencies for the site.
- The reader's name comes from `readerName` in `package.json` (now Bitzy). Templates say "Mini Reader" and the build replaces it. What it opens is a "nano app".
- The library is one big code: `library()` in `tools/build-site.js` makes the squares, `tools/site/library.css` and `library.js` run it. Each app's QR code is written to `site/library/a/<id>.json` and drawn only when the app is opened, so the page stays small. Keep it working with a keyboard and with reduced motion.
- The mosaic on the home page is drawn by `mosaic()` in `tools/build-site.js` from the catalog. After adding apps, run `node tools/make-art.js` to redraw the link preview picture (needs Playwright).
- Every number on the site comes from the build. Don't type sizes or counts into templates.
- Keep the `miniapp:` prefix and the `/get/` page address. Printed codes depend on both.
- Only claim what works today. See "What it must not claim yet" in `docs/research-and-positioning.md`.
- No analytics, cookies, trackers or third-party scripts on the site.
- iPhone app: keep the bundle identifier, the `miniapp:` address and the saved-data keys. Don't weaken the network block in `PlayerView.swift`. No outside packages.
- Tiny apps: no network, no outside files, top 120 px left clear, `localStorage` wrapped in `try`/`catch`.

## Where things stand

See `ROADMAP.md` for the milestones and `NEXT.md` for the next step.

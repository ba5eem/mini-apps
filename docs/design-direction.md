# Bitzy: design direction (proposal, awaiting approval)

Milestone 2. Third version, 2026-12-20. Nothing here is built yet. The visual concepts are on the design canvas "Bitzy design direction".

## Approaches considered

1. **Tiles.** Tile blue, an eye for a mark, travel photography first. Turned down.
2. **Show the working.** Ink, one orange, monospace headlines, byte counts and spec sheets. Turned down: the owner saw the same layout with new paint, and no sense that this is a new kind of thing.
3. **Every square is a whole app.** The symbol of Bitzy is a QR code whose squares have come alive, each one a real nano app in its own colour. The site leads with wonder ("Apps so small they fit inside a QR code") and proves it at once.

**Current proposal: every square is a whole app.**

## Naming

- **Bitzy** is the reader and the brand.
- What it opens is a **nano app**.
- What you have scanned is your **collection**.

## Brand

- **Symbol: the mosaic.** A grid shaped like a QR code (11 × 11 at first, growing with the catalog), with three corner marks. Every other square is one real nano app, filled with that app's own `theme-color` and ordered by hue. The filled squares are the apps there are today and the rest are pale, waiting. The build draws it from `apps/catalog.json`, so it grows whenever an app is added.
- **Small icon.** The same picture as the iPhone app's icon, with rounded corners, used for the browser tab and beside the name in the header. The build writes it (`site/icon.svg`). The single corner mark (`mark.svg`) is kept only as a stamp inside the home page.
- **Library (version 3, live).** The code as a solid object. A cube built from small cubes, four for each app, with QR corner marks on its faces, stands on dark glass. Scrolling pulls it apart into a cloud, the pieces regroup in fours into tiles, and the tiles settle into a wall in rainbow order with each app's picture on its tile. On the wall a category or a search dims the rest, and a picked tile opens a full page in the app's colour with its screenshot and its real code. Tile colours are each app's own colour, brightened so dark ones still glow. On a phone the wall is ten tiles across and runs on down the page.
- **Library (version 2, kept).** The mosaic at full size on ink: one code, every square an app, in rainbow order. A line sweeps down as the squares light up. Squares swell under the pointer, a category or a search dims the rest, and a picked square grows to fill the screen in its own colour with its screenshot and its real code. Below it, every app by name.
- **App icon.** Rainbow squares in rows, running off all four edges with no border, thin black lines between them and three white corner marks one square in, the first with the orange centre (the owner's choice, 22 December 2026). The squares are a picture, not real apps. `node tools/make-art.js` draws it for the iPhone app and for the site's home screen icon.
- **Wordmark.** "bitzy" in lower case, Fraunces ExtraBold.
- **Colour.** Bitzy itself is ink `#0B0C0E`, paper white and one orange, `#FF4D1A`, called "the lit one". All other colour comes from the nano apps.
- **Type.** Fraunces, a soft serif, for the big lines, with the last word of a headline in light italic. Martian Mono for every number. The system font for reading.
- **Voice.** Wonder first, then the number. "There's a game in this coaster. It's 1.4 KB."
- **Motion.** One move: a black square takes on a colour and opens.

## Website

Same stack: the existing generator, plain HTML and CSS, GitHub Pages. Same five pages.

Home page:

1. **Hero.** "Apps so small they fit inside a QR code." Beside it, the mosaic, large. Each coloured square is a link to that nano app in the library.
2. **2 KB.** Full-width, on ink. A field of 1,500 small squares with one lit: a phone photo is about 3 MB, room for 1,500 nano apps, and the lit square is a whole game.
3. **"Nobody has to host it. It's already here."** A real, scannable Room Guide code and the one paragraph that explains why this is not a link.
4. **"Now anything you can print on can hold an app."** Four drawn objects, each carrying a real nano app from the library: a coaster (Coffee Match), a hotel key card (Room Guide), a menu (Pizza Rush), a loyalty card (Tap to Collect). Then one line for cafés, hotels and museums, with an email button.
5. **Where it works.** "On a plane. In a tunnel. In a cellar bar. With roaming off. Anywhere." With the one thing to know: Bitzy has to be installed first, and there is no Android version.
6. **"Go and find one."** On orange.

No photographs are needed. The objects are drawn.

Also: Open Graph and Twitter tags with the mosaic as the social image, canonical links and a sitemap. The library, privacy, get and about pages keep their content and take the new look.

## iPhone app

Proposed from what the README and privacy page describe. It will be checked against the real code before anything is built.

- **Your own mosaic.** The collection is a grid of squares. Each nano app you find lights one in its colour, and pale squares wait for the next. This gives a reason to scan the next code, with no account and no server.
- **First launch.** One screen: the mosaic, "Some codes have a whole app inside", and Get started.
- **Home first** (issue 11, replacing "scan is home"). Bitzy opens on the home screen: the name, a big black "Scan a code." card with the one orange button, Paste beside it, then your nano apps as icons. Two tabs, Home and Explore. The camera opens from the card and closes with an X.
- **Explore** (issue 13). The whole library, one nano app to a screen in its own colour: emoji, name, one line, size, Install. Swipe up for the next, in a new order each launch, with a category filter. The library ships inside the app (`reader/MiniReader/Explore.json`, written by the build), so it needs no server and no internet.
- **Found.** The whole screen turns the nano app's colour. Its name is set large, with its size and "all of it was in the code", one Open button, and its number in your collection.
- **Just a web link.** A white card: "No app inside this one", the address, Open in Safari.
- **Running.** The nano app fills the screen. Bitzy adds only the close button.
- **Settings.** One short screen.

## Decisions still open

1. Where the iPhone app's source is.
2. Whether to build new sample nano apps (a two-language café menu, a museum clue hunt).

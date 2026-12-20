# Bitzy: design direction (proposal, awaiting approval)

Milestone 2. Written 2026-12-20. Nothing here is built yet. The visual concepts are on the design canvas "Bitzy design direction".

## Approaches considered

1. **Passport and stamps.** Travel ephemera: stamps, tickets, postmarks. Charming, and common among travel brands. It says "travel" and nothing about what makes Bitzy different.
2. **Pixel and retro game.** 8-bit type and chunky pixels. It suits the games and the 2 KB size, and it would make the hotel guide and the café feel like toys.
3. **Tiles.** A QR code is a grid of squares, and so is a tiled wall in Lisbon, Seville or Naples. A bit is a tile, and tiles make pictures. This ties the technology to the Mediterranean setting with one idea, and it stays calm enough for a hotel.

**Recommended: tiles.**

## Brand

- **Mark.** One corner square of a QR code, drawn as an eye whose pupil has glanced up and to the right, as if it has spotted something. It is the app icon, the Scan button and the stamp on printed cards.
- **Wordmark.** "bitzy" in lower case, Gabarito ExtraBold, tightly spaced.
- **Colour.** Paper white and ink black as the ground, the same as the codes. Tile blue `#2440E6` is the brand colour. Plaster `#F3F1EC` for quiet sections. Spark `#FFC533` only for the moment something is found. Every other colour on screen comes from the tiny app itself, through its `theme-color`, as it does today.
- **Type.** Gabarito for headlines, kept from the current site. The system font for reading text, so the site and the iPhone app match and nothing extra downloads. A monospace face for sizes and facts such as "1.4 KB · works offline".
- **Voice.** Short, plain and a little amused. "There's a game on the cup." No hype words. Every limit stated openly.
- **Motion.** One signature move: the code's tiles gather into the app's colour as it opens. Quick springs under half a second. Nothing moves when Reduce Motion is on.
- **Photography.** Objects in daylight, not people on phones: a coaster, a key card, a wall label, a train table, each with a code in frame.
- **Print.** A white card with the code, the tiny app's name, its size, the mark, and the small "Get Bitzy" code. The existing print tool already lays this out.

## Website

Same stack: the existing generator, plain HTML and CSS, GitHub Pages. Same five pages.

Home page, top to bottom:

1. **Hero.** "There's a whole app inside this code." A photograph of a café table with a real, scannable code on a card. Get Bitzy button.
2. **Not a link.** An ordinary code and a Bitzy code side by side, two sentences each.
3. **Field notes.** Three moments in one day, each with a photograph and a real app from the library: a game on a coffee cup, a room guide on a hotel key card, a game on a train with no signal.
4. **Airplane mode is the whole point.** Dark section. What works offline, how tiny apps are kept from the internet, and the one catch: Bitzy has to be installed first.
5. **The library.** A row of real apps with their sizes, linking to all 76.
6. **For cafés, hotels and museums.** Where to print it, the limits, and an email button. No form, no backend.
7. **Get Bitzy.**

Also: Open Graph and Twitter tags, a social image, canonical links, a sitemap, and the page's own weight printed in the footer.

The library, privacy and get pages keep their content and take the new look. The About page keeps the story and the author's hiring section, and moves out of the main navigation into the footer.

## iPhone app

Proposed from what the README and privacy page describe. It will be checked against the real code before anything is built.

- **First launch.** Three short screens: some codes have a whole app inside; it works offline; no ads, tracking or account. The camera is asked for on the scan screen, at the moment it is needed.
- **Scan is home.** The app opens straight to the camera. There is no tab bar. A sheet at the bottom shows recent discoveries and pulls up into the full collection. Paste a code and Scan a photo sit in the sheet. Torch and Settings are two small buttons at the top.
- **Found a tiny app.** The frame turns Spark yellow, and a card rises in the tiny app's own colour with its name, its size, "works offline" and one Open button. It is already kept in Discoveries.
- **An ordinary link.** A plain white card: "No app inside this one", the address, and Open in Safari. The difference between the two cards is the product explained in one glance.
- **Anything else.** Unreadable, damaged or too-large codes get a plain sentence saying what happened and a Keep scanning button.
- **Running.** The tiny app fills the screen. The only thing Bitzy adds is the close button, in the space apps already leave for it.
- **Discoveries.** A two-column grid of tiles in each app's colour, newest first, with size and date. Touch and hold keeps Delete, Reset Permissions and Save Icon.
- **Settings.** One short screen: privacy, help, about, and delete everything.

## Decisions still open

1. Where the iPhone app's source is, and whether it can be added to this session.
2. Where the photographs come from.
3. Whether to build two or three new sample tiny apps so the travel stories on the site are real: a two-language café menu and a museum clue hunt.

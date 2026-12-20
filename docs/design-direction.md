# Bitzy: design direction (proposal, awaiting approval)

Milestone 2. Second version, 2026-12-20. Nothing here is built yet. The visual concepts are on the design canvas "Bitzy design direction".

## Approaches considered

1. **Tiles.** A QR code as a tiled wall: tile blue, a mark drawn as an eye, travel photography first. Proposed first and turned down by the owner, who asked for something more technical and clever.
2. **Passport and stamps.** Travel ephemera. It says "travel" and nothing about what makes Bitzy different.
3. **Pixel and retro game.** It suits the games and makes the hotel guide feel like a toy.
4. **Show the working.** The clever part of Bitzy is a real number: a whole app in under 2,953 characters. The brand is built from that evidence, with exact sizes, real scannable codes and the app's actual packed text on show.

**Chosen direction: show the working.** The owner asked for the brand look, website and iPhone app to change towards "more techy and clever". The positioning and wording approach were not marked for change.

## Brand

- **Idea.** Show the working. State the number and skip the adjective.
- **Mark.** One corner square of a QR code with its centre switched on. Square corners, no character.
- **Wordmark.** "bitzy" in lower case, Martian Mono ExtraBold, condensed.
- **Colour.** Ink `#0B0C0E` and paper white, like the codes. Mist `#F1F2F4` for quiet sections. One accent, hot bit `#FF4D1A`, marks what is live: the fill of a size bar, the centre of the mark, a code being read. Text on hot bit is always ink. Every other colour comes from the tiny app's own `theme-color`.
- **Type.** Martian Mono, condensed, for headlines, numbers and labels. The system font for anything longer than a line, so the site and the iPhone app read the same and nothing extra downloads. This replaces Gabarito.
- **Three devices used everywhere.**
  - *The size bar*: how much of a code's 2,953 characters an app uses. On every app, on the site, in the iPhone app and on printed cards.
  - *The payload*: an app's real packed text, set small as texture.
  - *The mark.*
- **Motion.** On a scan, the payload counts in and the app appears. Short, and still when Reduce Motion is on.
- **Photography.** A supporting role only: three small pictures of objects carrying a code, in the "found in passing" section.
- **Shape.** Small 6 px corners throughout, straight rules, table rows.

## Website

Same stack: the existing generator, plain HTML and CSS, GitHub Pages. Same five pages.

Home page, top to bottom:

1. **Hero**, on ink. "This app is 1,396 characters." A real, scannable Room Guide code on a card, its size bar, and its packed text as the background.
2. **How it fits.** Four steps with real numbers: one HTML file of 1,674 bytes, 1,396 characters once packed, a 125 × 125 grid, 0 requests.
3. **Airplane mode is the whole point.** An empty network panel: 0 requests, 0 B transferred. The one catch stated openly: Bitzy must be installed first, and there is no Android version.
4. **Where the squares turn up.** Three log rows for one day, each a real app with its size bar and a small photograph: Coffee Match on a cup, Room Guide on a key card, Orbit on a train.
5. **Library.** "76 apps. 131 KB for all of them." Tiles in each app's colour with a size bar.
6. **Software you print once.** A spec sheet for cafés, hotels and museums: hosting none, guest data none, smallest print size 75 mm, what it can't do. An email button, no form.
7. **Get Bitzy**, on hot bit.

Also: Open Graph and Twitter tags, a social image, canonical links, a sitemap, and the page's own weight printed in the footer beside Room Guide's.

The library, privacy and get pages keep their content and take the new look. The About page keeps the story and the author's hiring section, and moves from the main navigation to the footer.

Every number on the site is produced by the build from the real apps, so it can't drift.

## iPhone app

Proposed from what the README and privacy page describe. It will be checked against the real code before anything is built.

- **First launch.** Three short screens. The first: "Some codes aren't links. They're the whole app", with a size bar. No sign-up. The camera is asked for on the scan screen.
- **Scan is home.** Opens straight to the camera, no tab bar. A bottom sheet shows recent discoveries with a count and total size, plus Paste a code and Scan a photo. Torch and Settings sit at the top.
- **App found.** The frame turns hot bit, and a card rises in the tiny app's colour with its name, its size bar, and three facts: unpacked size, internet blocked, and what it needs. One Open button.
- **Just a link.** A white card with the same three-row layout: contains a web address, its length, internet required. Open in Safari. The two cards share a shape so the difference is the content.
- **Anything else.** Unreadable, damaged or too-large codes get one plain sentence and Keep scanning.
- **Running.** The tiny app fills the screen. Bitzy adds only the close button, in the space apps already leave for it.
- **Discoveries.** A list, newest first: colour chip, name, character count, date and size bar. Touch and hold keeps Delete, Reset Permissions and Save Icon.
- **Settings.** One short screen: privacy, help, about, and delete everything.

## Decisions still open

1. Where the iPhone app's source is, and whether it can be added to this session.
2. Where the three photographs come from.
3. Whether to build new sample tiny apps (a two-language café menu, a museum clue hunt) so those stories can be told.

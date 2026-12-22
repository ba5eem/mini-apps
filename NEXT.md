# Next

The website redesign is live, with all 540 nano apps in the mosaic and the library.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Try a moving code on the phone.** Colour codes now read reliably from a screen (down to one screen pixel to a square), and ten Plus games sit on the `/color/` page. The new experiment is a moving code: colour codes shown one after another, carrying Plus Arcade (all ten games, 16.8 KB) to the phone. On 22 December 2026 the app built with the reader's side (`Beam.swift`, `BeamView.swift`) and a real iPhone read the moving code on the first attempt. Still to do: how long it takes, the fastest speed that works (M7), and the rest of the M rows. Build it and do rows M1 to M9 of `reader/TESTING.md`. Still untried from before: nine of the ten Plus games on a phone (C13 to C16), any colour code on paper, and reading from a distance.
   After that, **try the six dense codes on the phone**: rows D1 to D13 in `reader/TESTING.md`. A dense code is a new kind of code that is not a QR code; the `/color/` page has what pretend photos say it holds. On 22 December 2026 a real iPhone opened dense codes on a MacBook's screen by pointing, once each code carried a very small QR code in its middle for the camera to notice: one game at 3 bits a cell and two games at 6. Nothing at 9 or 12 bits a cell opened, before the reader was remade to work in light or after, and none has read from an external display. The cards said why: the phone's picture puts red and blue about twice as far from their strengths as green, near enough for 4 strengths and too far for 8. The reads were also far too slow. Since then, untried on a phone: test builds are optimised, Bitzy takes two pictures at most and does not go round again by itself, every dense read says how long it took, and the page's codes stop at 6 bits a cell, four of them with cells 2 pixels across to hold more in the same square. For each, note the line that starts with `S` on the camera screen after it opens, or the code under the card. Pictures that did not read go in `reader/misses/` (row D8): no real picture of a miss has been looked at yet, and one would show why red and blue come through so rough.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

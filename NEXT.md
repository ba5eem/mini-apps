# Next

The website redesign is live, with every nano app in the catalog in the mosaic and the library.

Newest in the iPhone app, not yet built or tried on a phone: in Explore, swiping right installs and a heart puts an app at the top of Home; on Home, Edit can organize everything by category or by use, and undo it. Rows E8 to E16 of `reader/TESTING.md`.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Try a moving code on the phone.** Colour codes now read reliably from a screen (down to one screen pixel to a square), and ten Plus games sit on the `/color/` page. The new experiment is a moving code: colour codes shown one after another, carrying Plus Arcade (all ten games, 16.8 KB) to the phone. On 22 December 2026 the app built with the reader's side (`Beam.swift`, `BeamView.swift`) and a real iPhone read the moving code on the first attempt. Still to do: how long it takes, the fastest speed that works (M7), and the rest of the M rows. Build it and do rows M1 to M9 of `reader/TESTING.md`. Still untried from before: nine of the ten Plus games on a phone (C13 to C16), any colour code on paper, and reading from a distance.
   After that, **try a dense code on the phone**: a new kind of code with no QR code in it, which held 13.7 KB with margin and 28.8 KB at best in pretend photos, against 8.6 KB for a colour code. Three are on the `/color/` page under "A code with no QR code in it". The app builds with the reader's side (`Dense.swift`), and on 22 December 2026 a real iPhone opened Orbit Plus from the smallest one (3 bits a cell) after a couple of tries. It did not read every time, and never from an external display, so the reader has less margin on a real screen than the pretend photos gave it. The next step is to find out why from real pictures: a card that reports a miss now has a code and a share button, and pictures that did not read go in `reader/misses/`. Two bigger codes holding the Plus Arcade at 6 and 9 bits a cell did not read at all, and were too big on the page; the page now has four codes no wider than the first (the same game at 3, 6 and 9 bits a cell, then the arcade with smaller cells). Rows D1 to D8 in `reader/TESTING.md`.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

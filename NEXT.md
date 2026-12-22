# Next

The website redesign is live, with every nano app in the catalog in the mosaic and the library.

Newest in the iPhone app, not yet built or tried on a phone: in Explore, swiping right installs and a heart puts an app at the top of Home; on Home, Edit can organize everything by category or by use, and undo it. Rows E8 to E16 of `reader/TESTING.md`.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Try a moving code on the phone.** Orbit's small colour code reads from a screen down to one screen pixel to a square, but colour codes 101 to 105 squares wide do not read reliably: of ten new games in them, only Hill Rider opened, and it didn't play properly (why isn't known; it worked in Chromium with real touches). Those ten are now ordinary nano apps under 2 KB (rows C15a to C15c of `reader/TESTING.md`). Ten Plus games are left on the `/color/` page. The new experiment is a moving code: colour codes shown one after another, carrying Plus Arcade (the ten rebuilt library games, 16.8 KB) to the phone. On 22 December 2026 the app built with the reader's side (`Beam.swift`, `BeamView.swift`) and a real iPhone read the moving code on the first attempt. Still to do: how long it takes, the fastest speed that works (M7), and the rest of the M rows. Build it and do rows M1 to M9 of `reader/TESTING.md`. Still untried from before: every Plus game but Orbit Plus on a phone (C13 to C16), any colour code on paper, and reading from a distance.
   After that, **try a dense code on the phone**: a new kind of code that is not a QR code, which held 13.7 KB with margin and 28.8 KB at best in pretend photos, against 8.6 KB for a colour code. On 22 December 2026 a real iPhone opened Orbit Plus from dense codes at 3, 6 and 9 bits a cell on a MacBook's screen, with the picture button, after a wait, and at 9 bits only at the third press. A bigger code with smaller cells did not read, and none has read from an external display. Since then, untried on a phone: each code carries a very small QR code in its middle so that the camera notices it without the button, the reader cuts the code out of the full picture before reading it (quicker, and more pixels to a cell), and the `/color/` page has five codes no wider than the first (one game at 3, 6 and 9 bits a cell, then two games and three games in the first one's size). Rows D1 to D11 in `reader/TESTING.md`. A card that reports a miss has a code and a share button, and pictures that did not read go in `reader/misses/`: no real picture of a miss has been looked at yet.
   Also waiting: **sending megabytes by moving code.** A study of whether a moving code could carry 2 to 3 MB is in `docs/moving-code-file-transfer.md`. Nothing is built. It needs two things from the owner: a speed test run on the phone (a throwaway page kept outside this repository, which needs only the build that already reads moving codes), and a choice between the three ways at the end of that note.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

# Next

The website redesign is live, with all 540 nano apps in the mosaic and the library.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Try a colour code on the phone.** There is a new research page, `/color/`, with a working colour code: three QR codes on top of each other in cyan, magenta and yellow, which holds 8,578 bytes where a black-and-white code holds 2,854. It reads back in tests here. The reader's side was written without a compiler. Do rows C1 to C5 of `reader/TESTING.md` and send back any errors.
   If it works on a screen, the next step is print: real inks are not pure, and the tests say a printed code will need small patches of each ink beside it so the reader can correct the colours.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

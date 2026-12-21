# Next

The website redesign is live, with all 540 nano apps in the mosaic and the library.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Colour codes don't read on the phone yet.** The research page `/color/` is live with a colour code that reads back in tests here. On the phone (21 December 2026) the live camera noticed the code but the still picture never gave all three layers. The reader now tries once, then shows a card saying how many layers it read. To find the cause, do rows C1 to C6 of `reader/TESTING.md` and send back: whether the Xcode tests pass, the number on the card, and the photo from row C4.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

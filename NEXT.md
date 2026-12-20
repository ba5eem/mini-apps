# Next

The website redesign is live, with all 348 nano apps in the mosaic and the library.

Waiting on the owner for:

1. **Build the iPhone app on a Mac** and go through `reader/TESTING.md`. The changes were written without a compiler, so send back any errors. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
   The codes are now packed a new way that makes them about 18% narrower (Brotli, written in characters a QR code stores tightly). The reader's side of that, in `MiniApp.swift`, has never been compiled or run. Run the tests in Xcode, then do rows 16 and 16a of `reader/TESTING.md` on a phone before deploying the site, because the old build can't open the new codes.
2. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
3. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

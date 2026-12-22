# Next

The website redesign is live, with all 540 nano apps in the mosaic and the library.

Waiting on the owner for:

1. **The rest of `reader/TESTING.md` on the phone.** The app builds on the Mac and its tests pass in Xcode. The smaller codes are live and confirmed on a phone on 20 December 2026: Bitzy scans them, and the iPhone's own Camera opens them in Bitzy. No issues found so far. The `qr` folder on the MacBook Air is listed for Remote Control but isn't offered to cloud sessions yet.
2. **Colour codes read on the phone, but not every time.** On 21 December 2026 Bitzy read the colour code on `/color/` from a computer screen and opened the app, then on three more tries got 2 of 3 layers. The reader now keeps the layers it has between pictures and names the missing one. Build it, try rows C2 to C6 of `reader/TESTING.md` a few times, and report how often it works and which layer the card says is missing.
3. **New sample nano apps.** Yes or no to a two-language café menu and a museum clue hunt.
4. **The App Store address**, when there is one. Put it in `readerLink` in `package.json` and rebuild: every "Coming soon" button becomes a download button.

5. **Build the three issue changes on the Mac** (written without a compiler, syntax checked only): the full-colour icon (issue 10), home screen first with a Scan button (issue 11), and the Explore tab (issue 13). Do rows H1 to H6 and E1 to E7 of `reader/TESTING.md` and send back any errors. The library inside the app is as new as the last `npm run build`.

6. **Photos of the test picture.** The research into much bigger codes (`research/README.md`) now turns on one number that no simulation can give: how many levels of each colour a real iPhone can tell apart in one cell of a real screen. `research/chart/chart.html` is a picture made to measure that, and `research/chart/check.py` reads photos of it. It has only read pretend photos so far. Follow `research/photos/README.md`: six photos of the MacBook as it normally is give the first real number, and the photos must not say where they were taken, because the repository is public.

Still to do on the website:

- Scan the Room Guide code on the live home page with the real app.
- Check the site with VoiceOver on an iPhone.
- Try library version 3 on a real iPhone and a real computer: how smooth the scroll is, tapping tiles, the Add button. It has only been run in a test browser. Version 2 is kept; see the library rule in `CLAUDE.md` for how to switch back.

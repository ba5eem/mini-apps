# Trying the Bitzy changes on a Mac and an iPhone

These changes were written without a Mac. The syntax of every Swift file was checked and the new logic was run on Linux, but the app has **not been built**. Expect a few compile errors the first time; send them back and they'll be fixed.

## Build and test

```bash
open reader/MiniReader.xcodeproj
```

1. Choose your iPhone (the Simulator has no camera) and press Run.
2. Press Command-U to run the tests. There were 12; there are now 17.

## What to check on the phone

| # | Do this | Expect |
|---|---|---|
| 1 | Delete the app, install, open | The welcome screen once: mosaic, headline in Fraunces, "Start scanning". The camera question comes after the button, not before. |
| 2 | Home screen | The name is Bitzy and the icon is the black square with the lit orange centre. |
| 3 | Point at a nano app code | A full screen in the app's colour with its name and size. Nothing runs yet. |
| 4 | Tap Open | It plays. Close it. The same code, still in view, does not pop up again. |
| 5 | Move away for a few seconds, point again | The found screen comes back, now saying "You already have". |
| 6 | Scan a new one, tap Keep for later | Back to the camera. The bar at the bottom counts one more. |
| 7 | Scan a new one, tap the X | Back to the camera. The count does not change. |
| 8 | Scan an ordinary web code | A card: "No app inside this one", the address, Open in Safari. |
| 9 | Scan a Wi-Fi code | A card: "No app inside this one". |
| 10 | Tap the bar at the bottom | The collection slides up. Folders, drag to rearrange, Edit and delete work as before. |
| 11 | Collection, gear, Reset All Permissions | An app that had the camera asks again. |
| 12 | Paste a copied `miniapp:` code, from the camera and from the collection | The found screen. |
| 13 | Photo button, pick a picture of a code | The found screen. |
| 14 | With an older build that has apps saved, install over it | No welcome. Every app, folder and saved score is still there. |
| 15 | Shortcuts: "Open Nano App" | Plays the chosen app. Shortcuts made before the rename still work. |
| 16 | Scan a `miniapp:` code with the iPhone's own Camera app | Bitzy opens on the found screen. (Confirmed with the new packing on 20 December 2026.) |
| 16a | Scan a code from the live library, made with the new packing | The found screen, with the same size the website shows. If it says the app is damaged, Brotli unpacking in `MiniApp.swift` is the first place to look. (Scanning confirmed on 20 December 2026.) |
| 17 | Dark mode, and Larger Text in Settings | Everything reads; nothing is cut off. |
| 18 | VoiceOver | The found screen, cards and bar are all read out and reachable. |
| 19 | Look at the logo beside "bitzy" on the scanning screen | The mosaic on a white tile, the same picture as the app icon. If it is blank, the Logo picture is missing from the asset catalog. |
| 20 | Open Pet Rock, tap Rename, type a name, OK | A box asks for the name; the rock shows it. Cancel leaves the old name. |
| 21 | Open an app that asks before deleting (for example Acrostic Builder), delete something | A Cancel/OK question appears; Cancel keeps it, OK deletes it. |

## Colour codes (an experiment)

The colour code is on the website's `/color/` page. `ColorCode.swift` and the changes in `ScannerView.swift` were written without a compiler, so run the tests in Xcode first.

| # | Do this | Should see |
|---|---|---|
| C1 | Run the tests in Xcode | `readsAColorCode` and `joinsColorLayersInAnyOrder` pass. |
| C2 | Open `/color/` on a computer screen and point Bitzy at the big colour code | After a moment, the found screen for the app the page names, with the size the page shows. |
| C3 | If C2 shows nothing at all, take a screenshot of the code, send it to the phone and use the photo button | The found screen. This means reading works and only the live camera does not notice the code. |
| C4 | Scan the colour code with the iPhone's own Camera app | Bitzy opens and says it is one part of a colour code. |
| C5 | Scan an ordinary code straight after | Works as before. |

If C2 fails, the likely causes are, in order: the live camera does not read the magenta layer through the colours (C3 tells you), `capturePhoto` fails, or the three layers do not all read from the still picture (try closer, and a brighter screen).

## What did not change

Pages can now show `alert()`, `confirm()` and `prompt()` (before, WebKit skipped them silently). The network block, per-app storage, the hardware bridge, the bundle identifier, the `miniapp:` address and the saved-data keys.

Reading codes did change: `MiniApp.swift` now unpacks the smaller Brotli packing as well as the older one. Its tests pass in Xcode.

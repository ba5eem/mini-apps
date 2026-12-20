# The iPhone app: audit and plan

Read on 20 December 2026 from `reader/` (2,000 lines of Swift, SwiftUI, iOS 18, Swift 6, no outside packages). Nothing here has been built or run: that needs a Mac with Xcode.

## What the app does today

| Part | File | What it does |
|---|---|---|
| Reading a code | `MiniApp.swift` | Understands `miniapp:` text, `data:` pages, a link carrying a page after `#`, and raw page code. Checks the zlib checksum, so a damaged code is reported and never run. |
| Deciding what a scan is | `MiniApp.swift` (`ScanResult`) | Nano app, ordinary web link, damaged, or something else. A nano app wins over a link in the same view. |
| Camera | `ScannerView.swift`, `ScanView.swift` | Apple's `DataScannerViewController`, QR only. Also reads a code from a saved photo. Shows a link's address before offering Safari. Handles camera off and no camera. |
| Running | `PlayerView.swift` | A `WKWebView` with a rule list that blocks `http`, `https`, `ws`, `wss` and `ftp`. The page is never loaded unless the block compiled. Navigation is limited to the page itself, `about:`, `data:` and `blob:`. |
| Storage | `MiniAppStorage.swift` | Each app gets its own data store, named from a SHA-256 of its exact code. A copycat can't read another app's data. |
| Hardware | `Hardware.swift` | `mini(name, value)` bridge: torch, haptics, Face ID, NFC, location, altitude, steps. Camera, microphone and motion go through WebKit. Each app asks once per sensor; the answer is kept per app. |
| Collection | `HomeView.swift`, `HomeTile.swift`, `HomeEditor.swift`, `Library.swift` | A grid like the iPhone home screen: folders, drag to rearrange, multi-select, delete. Saved in `UserDefaults`. |
| Outside the app | `OpenMiniApp.swift`, `AddToHomeScreenView.swift` | "Open Mini App" in Shortcuts and Siri. Steps to put one on the real home screen. Opens `miniapp:` links from the Camera app and web pages. |
| Tests | `MiniAppTests.swift` | 12 tests: reading codes from pictures, broken codes, the network block, storage, sensors, folders, scan order. |

## What is good and stays

- The way codes are read and run. It is careful and already tested. No changes to parsing, the network block, storage or the hardware bridge.
- Folders, drag to rearrange, Shortcuts, Add to Home Screen, paste, photo scanning.
- The `miniapp:` address, the bundle identifier `dev.cyclebyte.reader` and the saved-data keys, so nothing a person has collected is lost and printed codes keep working.
- No accounts, no analytics, no outside packages. The privacy file declares no tracking and no collected data.

## What falls short of the brief

1. **The name.** "Mini Reader" and "mini app" appear in 39 places in the Swift code, plus the permission texts and the home screen name.
2. **No brand.** Default blue accent, default fonts, gradient icons. Nothing says Bitzy.
3. **Scan is not the centre.** The app opens on the collection. Scan is a button that opens a sheet.
4. **No welcome.** A new person sees "No mini apps yet" and nothing about what a nano app is.
5. **A scanned app runs at once.** There is no moment that says what was found before it opens. The approved design has a Found screen.
6. **Scan messages are plain captions.** "Not a nano app" and "damaged" are one line of grey text over the camera.
7. **No settings.** Permissions can only be reset one app at a time from a long press.

## One correction to the positioning

The app registers the `miniapp:` address, and its code says the iPhone's Camera app can open a `miniapp:` code once the reader is installed. If that holds on a real phone, the site's rule "don't claim it works with the iPhone camera" can soften to "with Bitzy installed, the Camera app opens them too". Test on a phone before saying so.

## Proposed changes

Each one keeps the existing structure and adds no packages.

| # | Change | How |
|---|---|---|
| 1 | Rename to Bitzy and "nano app" | Visible text only: strings, permission texts, home screen name, Shortcuts action ("Open Nano App"). Type names, the Xcode target, bundle identifier, address and storage keys stay. |
| 2 | Brand | Accent colour set to ink in light mode and white in dark mode, orange for the one lit thing on a screen. New app icon from the mark. Fraunces bundled for the wordmark and the few large titles; everything else stays the system font. Icons lose the gradient and border and become flat squares, as in the mosaic. |
| 3 | Scan first | The app opens on the camera. A bar at the bottom shows the collection ("12 found") and opens it as a full page. The collection page is today's `HomeView`, almost untouched, so folders and dragging keep working. Paste and photo scanning move onto the scan screen. |
| 4 | Found screen | After a scan, a full-colour card in the app's own colour: icon, name, size, "works with no internet". Buttons: Open, and Keep for later. Nothing runs until Open is tapped. |
| 5 | Link, damaged, not a code | Same logic, shown as a white card over the camera instead of a caption. "No app inside this one" for links, with the address and Open in Safari. |
| 6 | Welcome | One screen, first launch only: the mosaic, "Apps so small they fit inside a QR code", one button that asks for the camera. |
| 7 | Settings | A short sheet from the collection: reset all permissions, privacy, about, version. |
| 8 | Player | Unchanged apart from the Close button's look. |
| 9 | Tests | Existing 12 keep passing. Add tests for anything with logic: the first-launch flag, keep-for-later, reset all permissions. |

## What needs a Mac

Every change has to be built in Xcode and tried on a phone: the camera, sensors, NFC and Shortcuts don't work in a Linux container, and the Simulator has no camera. This session can write the Swift but can't compile it.

# Trying the Bitzy changes on a Mac and an iPhone

These changes were written without a Mac. The syntax of every Swift file was checked and the new logic was run on Linux, but the app has **not been built**. Expect a few compile errors the first time; send them back and they'll be fixed.

## Build and test

```bash
open reader/MiniReader.xcodeproj
```

1. Choose your iPhone (the Simulator has no camera) and press Run.
2. Press Command-U to run the tests. There were 12; there are now 17.
3. `Explore.json` should be in the app without any setup, because the project adds every file in the `MiniReader` folder. If Explore says "The library is missing", add `Explore.json` to the MiniReader target by hand.

## What to check on the phone

| # | Do this | Expect |
|---|---|---|
| 1 | Delete the app, install, open | The welcome screen once: mosaic, headline in Fraunces, "Get started", then the home screen. The camera question comes the first time you tap "Scan a code", not before. |
| 2 | iPhone home screen | The name is Bitzy and the icon is rainbow squares running off every edge, with thin black lines and three white corner marks. No white border. |
| 3 | Point at a nano app code | A full screen in the app's colour with its name and size. Nothing runs yet. |
| 4 | Tap Open | It plays. Close it. The same code, still in view, does not pop up again. |
| 5 | Move away for a few seconds, point again | The found screen comes back, now saying "You already have". |
| 6 | Scan a new one, tap Keep for later | The camera closes and the home screen shows it as the last icon. |
| 7 | Scan a new one, tap the X | Back to the camera. The count does not change. |
| 8 | Scan an ordinary web code | A card: "No app inside this one", the address, Open in Safari. |
| 9 | Scan a Wi-Fi code | A card: "No app inside this one". |
| 10 | Tap the X on the camera | Back to the home screen. Folders, drag to rearrange, Edit and delete work as before. |
| 11 | Home, gear, Reset All Permissions | An app that had the camera asks again. |
| 12 | Paste a copied `miniapp:` code, from the camera and from the home screen | The found screen. |
| 13 | Photo button, pick a picture of a code | The found screen. |
| 14 | With an older build that has apps saved, install over it | No welcome. Every app, folder and saved score is still there. |
| 15 | Shortcuts: "Open Nano App" | Plays the chosen app. Shortcuts made before the rename still work. |
| 16 | Scan a `miniapp:` code with the iPhone's own Camera app | Bitzy opens on the found screen. (Confirmed with the new packing on 20 December 2026.) |
| 16a | Scan a code from the live library, made with the new packing | The found screen, with the same size the website shows. If it says the app is damaged, Brotli unpacking in `MiniApp.swift` is the first place to look. (Scanning confirmed on 20 December 2026.) |
| 17 | Dark mode, and Larger Text in Settings | Everything reads; nothing is cut off. |
| 18 | VoiceOver | The found screen, cards and bar are all read out and reachable. |
| 19 | Look at the logo beside "bitzy" at the top of the home screen | The same picture as the app icon: colour to every edge, no white border. If it is blank, the Logo picture is missing from the asset catalog. |
| 20 | Open Pet Rock, tap Rename, type a name, OK | A box asks for the name; the rock shows it. Cancel leaves the old name. |
| 21 | Open an app that asks before deleting (for example Acrostic Builder), delete something | A Cancel/OK question appears; Cancel keeps it, OK deletes it. |
| H1 | Open Bitzy | The home screen, not the camera: the logo and the name "bitzy" top left with no grey shape behind them, a black "Scan a code." card with an orange button, Paste under it, then your nano apps. Two tabs at the bottom, Home and Explore. |
| H2 | Tap the card | The camera slides up. X at the top left closes it. |
| H3 | With no apps (fresh install) | A panel with the small mosaic, "Nothing here yet" and "Explore the library", which switches to the Explore tab. |
| H4 | Hold an icon, drag it, drop it on another | Edit mode, moving and folders work as before, with the card hidden while editing. |
| H5 | Scan, tap the X on the found screen | Still in the camera. |
| H6 | Dark mode and Larger Text on the home screen | The card and the heading read; nothing is cut off. |
| E1 | Tap Explore | One nano app fills the screen in its colour: emoji, category, name, a line about it, size, Install. The colour runs behind the status bar and the tab bar. |
| E2 | Swipe up, several times, fast and slow | Exactly one app per swipe. Pages never stop half way or drift. (If they drift, the paging in `ExploreView.swift` is the place to look.) |
| E3 | Tap Install | A tap you can feel; the button becomes Open with "Installed" beside it. The app is the last icon on Home. |
| E4 | Tap Open | It plays. Close it and you are back on the same page. |
| E5 | Top right menu, pick Games | Only games, starting from the first. "Everything" brings all of them back. |
| E6 | Airplane mode, then Explore, Install, Open | All of it works. |
| E7 | Scan the code of an app you installed from Explore | The found screen says "You already have". |
| E8 | Drag a page to the right with your thumb, slowly | The page follows, with a download arrow on black beside it. After about a third of the screen it turns orange and you feel a tap. Let go: it installs and slides back. |
| E9 | Drag a little to the right and let go; drag to the left; swipe up at a slant | The first slides back and installs nothing. The second does nothing. The third changes page as before. |
| E10 | Drag an installed one to the right | It barely moves, with a tick beside it. |
| E11 | Tap the heart on one that isn't installed | The heart fills, the button becomes Open, and the app is the first icon on Home with a small red heart. |
| E12 | On Home, hold an icon in a folder and pick Favorite, then Remove from Favorites | It moves to the top of Home with a heart. Removing takes the heart off and leaves it in place. |
| E13 | Home, Edit, By Category | A folder for each category with two or more apps, in alphabetical order. Favorites stay at the top, and the rest follow the folders. |
| E14 | Edit, Undo Organizing | Everything is back where it was. |
| E15 | Open one app three times and another once, then Edit, Most Used First | No folders. Favorites, then the first, then the second, then the others. Opens are counted from this build on. |
| E16 | Edit, Move or Delete Apps | The icons wiggle and everything from H4 works. |
| E17 | Top right menu in Explore | Plus is the first category under Everything, then the others by name. |
| E18 | Pick Plus, swipe through all of them, Install and Open each | Each one installs and plays with sound. The size on the page is between 2 and 3 KB. |
| E19 | On the website's library, on the phone, open a Plus game and tap Add | Bitzy opens with that game. If not, Copy and then Paste in Bitzy works. |

## Colour codes (an experiment)

The colour code is on the website's `/color/` page. `ColorCode.swift` and the changes in `ScannerView.swift` were written without a compiler, so run the tests in Xcode first.

| # | Do this | Should see |
|---|---|---|
| C1 | Run the tests in Xcode | `readsAColorCode` and `joinsColorLayersInAnyOrder` pass. |
| C2 | Open `/color/` on a computer screen and point Bitzy at the big colour code | One shutter sound, then the found screen for the app the page names. If it can't read the code, one card saying how many of the 3 layers it has and which is missing, with Try again. A second picture should usually finish it. It must not keep taking pictures by itself. |
| C3 | Take a screenshot of the code on the computer, send it to the phone and use the photo button | The found screen. This shows whether reading works on a perfect picture. |
| C4 | Photograph the code on the screen with the iPhone's Camera app, then pick that photo with the photo button | The found screen, or the damaged card. |
| C5 | Scan the colour code with the iPhone's own Camera app | Bitzy opens and says it is one part of a colour code. |
| C6 | Scan an ordinary code straight after | Works as before. |

On a phone, 21 December 2026: the first build kept taking pictures and never read the code. The second read it and opened the app on the first try, then on three more tries got 2 of 3 layers each time. The iPhone's Camera handed its one layer to Bitzy, as it should (C5).

The third build keeps the layers it has between pictures, counts the layer the live camera already read, tries each colour again with the other two taken away, and names the missing layer on the card. If one ink is always the missing one, that is the thing to report.

Later the same day, with the third build: it opens the app, but the camera does not always notice a colour code by itself. Sometimes nothing happens until the phone is pointed away and back. Two possible causes, not yet told apart: the code was just closed and Bitzy stays quiet about it for three seconds (as it does for any code), or the live camera only sometimes reads the one layer it can see. The fourth build adds a button at the top of the scanning screen (three overlapping circles) that takes a picture and reads a colour code from it without waiting for the camera to notice.

| C7 | When the camera does nothing with a colour code in view, tap the three-circles button (now at the bottom right) | One shutter sound, then the found screen or the card. |

With the fourth build: from a fresh start the camera noticed the colour code every time. After closing the app with the code still in view, nothing happened, and the button didn't open it either. So the cause was the quiet rule, not the live camera: the button's picture was read, then thrown away as "just closed". The fifth build lets the button and "Try again" open the app whatever was just closed, and shows a card when a just-closed code is still in view (this is for ordinary codes too).

| C8 | Open a code's app, close it without keeping it, and keep the camera on the code | A card: "You just closed …", with "Open it again". No shutter sound. |
| C9 | On that card, tap "Open it again" | The found screen opens. |
| C10 | On that card, tap Dismiss and keep the camera on the code | The card stays away. Point away for three seconds and back: the app opens. |
| C11 | After closing a colour code's app, tap the three-circles button with the code in view | One shutter sound, then the found screen. |

With the fifth build the cards and the button work. Orbit as a colour code (65 squares across, against 109 in black and white) opened from a computer screen at 3, 2 and 1 screen pixels to a square. It did not read at 1.5 pixels to a square, which a screen draws blurred.

| C12 | Scan the Orbit Plus colour code on the colour codes page | The found screen says Orbit Plus. It plays with sound, three hearts at the top left under the Close button, and a top-five table after losing. |

The Plus shelf on the colour codes page has ten games, all bigger versions of library games. Ten more came out on 22 December 2026 and only Hill Rider opened on the phone, so those are now small games with ordinary black-and-white codes (rows C15a to C15c). On 22 December 2026 all of them opened on the phone, Snake Plus, Doubles Plus and Mines Plus only after their codes were redrawn. All ten of the small games opened too.

| C13 | Open each game on the Plus shelf in turn and scan its code | The found screen names that game. It plays, with sound, and nothing to tap sits under the Close button. |
| C14 | In Mines Plus, hold a square | A flag appears after about a third of a second. |
| C15 | In Drop Blocks Plus and Doubles Plus, swipe on the board | Pieces and tiles follow the swipe; the page itself does not scroll or bounce. |
| C15a | Scan the library codes for Fruit Merge, Block Fit, Gem Swap, Klondike, Hill Rider, Rock Splitter, Pocket Dungeon, Peg Shot, Five Dice and Sungka | Each opens from its black-and-white code and plays. |
| C15b | In Hill Rider, tap to start, then hold the right side of the screen | The car drives off. Holding the left side brakes, then backs up. |
| C15c | In Klondike, use the buttons along the bottom | They sit above the home bar and are easy to hit. Undo also takes back New game. |
| C15d | Scan the library codes for Eight-Ball, Chess and Backgammon | Each opens. They are the biggest of the 50 games added on 22 December 2026, at 149 squares, as wide as the widest codes already in the library. |
| C15e | In Tilt Maze Deep and Shake the Safe, tap to play and allow motion, then turn the phone | The ball rolls the way the phone tilts, and the dial turns with the phone. Dragging with a finger works too. |
| C15f | In FreeCell, Spider, Tiny Farm and Idle Mine, play a little, close the game and open it again | The game is where you left it. |
| C16 | Keep a Plus game, close Bitzy, open it again and play | Its best scores are still there. |

## Moving codes (an experiment)

On 22 December 2026 the app built with the moving-code reader and a phone read the Plus Arcade's moving code on the first attempt (M1 and M2). M3 to M9 are still to do, and the time it took was not noted.

A moving code is colour codes shown one after another, for a nano app too big for one code. The colour codes page plays one for Plus Arcade, which is the ten rebuilt library games in one nano app. Everything below is untested: the Swift was written without a Mac. The packet sums in `Beam.swift` were compiled and run on Linux against packets from `tools/beam.js`; the camera in `BeamView.swift` was not.

Open the colour codes page on a computer, find "A code that moves" and press Start.

| # | Do this | It should |
|---|---|---|
| M1 | Point Bitzy at the moving code | Within a second or two the card "Reading a moving code" appears with a bar, and the camera picture carries on (it may blink once as the camera changes). |
| M2 | Hold steady | The bar fills and the found screen says Plus Arcade. Note how long it took. |
| M3 | Open it and play a game, then tap "All games" | The game fills the screen above a bar at the bottom. The menu comes back and says "Played 1 time". |
| M4 | Close it without keeping it, with the code still playing in view | The card "You just closed Plus Arcade". "Open it again" opens it at once, without reading the code again. |
| M5 | Start again, and half-way point the phone away for ten seconds, then back | The card goes and the ordinary camera returns. Pointing back carries on from where the bar was. |
| M6 | Start again and tap Cancel | The card goes, and stays away while the code is in view. Point away for three seconds and back: it starts again from nothing. |
| M7 | Press Faster on the page a few times, and Slower | Find the fastest speed that still fills the bar, and note it. |
| M8 | Point the iPhone's own Camera at the moving code and open the link | Bitzy says it is one frame of a moving code. |
| M9 | Scan an ordinary code and a colour code afterwards | Both still open as before. |

If the new camera reads nothing for six seconds, Bitzy goes back to the ordinary camera and gathers the code with that alone. It still finishes, about a third as fast, and the picture no longer blinks. If that is what you see, say so: it means the new camera isn't working.

If M1 never shows the card, the ordinary camera isn't reading a frame: try Slower, or make the page bigger. If the card shows but the bar never moves or crawls, say which, and how far it got.

## A file by moving code (an experiment)

Nothing in this part has been built or tried: the Swift was written without a Mac. The packets, the sums and the gatherer (`Beam.swift`, `BeamFile.swift`, `BeamGatherer.swift`) were compiled and run on Linux against packets from `tools/beam.js`, with stand-ins for Apple's unsqueezing and SHA-256. The camera in `BeamView.swift` was compiled against stand-ins for Apple's types, which checks the language and nothing else. `ScanScreen.swift` and `FileFoundView.swift` were not compiled at all, so the first build may stop on errors: send them back.

First, in Xcode, run the tests. The new ones are at the end of `BeamTests.swift` and need `beam-file-packets.txt` in the test bundle beside the other test files.

Then open the sending page on a computer: `/send/` on the site, or the copy its "Save this page" link makes. Choose a file of about 100 kB first, such as a photo made small. The page shows the file's name, its size and its fingerprint.

| # | Do this | It should |
|---|---|---|
| S1 | With Careful chosen, press Start and point Bitzy at the code | The card "Receiving a file" appears with a bar, the size, and after a few seconds the kB a second and the time left. |
| S2 | Hold steady until the bar is full | A dark screen says "You received", the file's name and its size. Note the kB a second the card showed. |
| S3 | Compare the fingerprint on the phone with the one on the sender's page | The same eight groups of eight. |
| S4 | Tap "Look at it" | Apple's preview shows the file. |
| S5 | Tap "Save or share" and save to Files | The file is in Files with its name, and opens there. |
| S6 | Close the screen with the code still playing in view | The camera comes back and nothing starts again while the code stays in view. Point away for three seconds and back: it starts again from nothing. |
| S7 | Start again, and half-way point the phone away for ten seconds, then back | The card goes and the ordinary camera returns. Pointing back carries on from where the bar was. |
| S8 | Start again and tap Cancel | The card goes, and stays away while the code is in view. |
| S9 | Choose Normal on the page and send the same file | It arrives. Note the kB a second, or how far the bar got. |
| S10 | The same with Fast | As S9. |
| S11 | The same with Plain | As S9. The codes are black and white. |
| S12 | Put the iPhone in aeroplane mode with Wi-Fi and Bluetooth off, and send a file on the best setting so far | It arrives just the same. |
| S13 | Send a file of 1 MB, then 3 MB, then one close to 5 MB, on the best setting | Each arrives with the right fingerprint. Note the time each took, and whether the phone got warm or the kB a second fell away. |
| S14 | Send a text file, a PDF and a web page (`.html`) | The first two can be looked at. For the web page Bitzy says it doesn't show web pages that arrive as files, and Save or share still works. |
| S15 | On the page, choose a file bigger than 5 MB that doesn't squeeze, such as a video or a zip | The page says the most it can send and Start stays off. |
| S16 | While a file is arriving, leave the phone alone for a minute | The screen stays awake. After the file screen is closed the phone dims and locks as usual. |
| S17 | Do M1 and M2 again, and scan an ordinary code and a colour code | Plus Arcade still opens from its moving code, and the others open as before. |

For each of S9 to S11 that doesn't finish, write down the phone, how far the bar got, the kB a second if it showed, the size of the computer's screen, and how far the phone was from it. The line under the code says how many frames the page drew late, when there are any: note that number too, because a sender that can't keep up looks the same from the phone as a reader that can't.

If a file arrives and Bitzy says "The file didn't arrive whole" with the code F1, what was gathered didn't match the fingerprint in its own header. That should not happen, because every packet is checked on its own: say so if it does, with the setting and the file's size.

## Dense codes (an experiment)

On 22 December 2026 the app built with the dense reader and D1 passed on a phone: Orbit Plus opened from its dense code on a MacBook's own screen at about a hand's length, though not every time, and never from an external display. Two bigger codes of the Plus Arcade, at 6 and 9 bits a cell, did not read at all; they were found too big on the page as well, and D2 to D4 below replaced them.

Since then the button takes up to three pictures by itself before giving up, a card says "Reading the picture" while it works, and a card that reports a miss has a code under it and a "Share the picture" button. When a dense code does not read, note the code, and send the picture: share it to the Mac, put it in `reader/misses/` and push it. A picture that did not read is worth more than any description of it.

Later the same day four smaller codes were tried on the MacBook's screen, each with the button: Orbit Plus opened at 3 and 6 bits a cell at the first press and at 9 bits a cell at the third, each after a wait, and the Plus Arcade at 9 bits a cell with smaller cells did not open. None opened by pointing alone, because nothing in them was a QR code for the camera to notice.

Since then three things changed, and none has been on a phone yet:

- Each dense code has a very small QR code in its middle. It holds no part of the nano app: the camera notices it, and Bitzy then takes still pictures by itself and reads the cells round it. The button still works.
- Bitzy finds the code in a small copy of the picture and reads only that part of the full picture. This should be quicker, and it gives the reader every pixel the camera took of the code.
- The codes on the page are new: D1 to D3 are Orbit Plus at 3, 6 and 9 bits a cell, D4 is two games and D5 is three, both in D1's size.

Open `site/color/index.html` on a computer and scroll to "A code that isn't a QR code". Each code is labelled D1 to D5, and none is wider than D1.

| | Do this | Expect |
|---|---|---|
| D1 | Open the code labelled D1 (Orbit Plus, 3 bits a cell). Point the camera at it, filling most of the phone's screen, and don't press anything | The card "Reading the picture" and up to three shutter sounds, then the found screen says Orbit Plus. A build run from Xcode is slower than a released one. If nothing happens in five seconds, tap the three-circles button at the bottom right and note that the camera did not notice the code. |
| D2 | The same with D2 (Orbit Plus, 6 bits a cell, a smaller code) | The found screen says Orbit Plus, or a card with a code. |
| D3 | The same with D3 (Orbit Plus, 9 bits a cell, smaller again) | The found screen says Orbit Plus, or a card with a code. |
| D4 | The same with D4 (Plus Pair: two games, 6 bits a cell, D1's size) | The found screen says Plus Pair, or a card with a code. |
| D5 | The same with D5 (Plus Trio: three games, 9 bits a cell, D1's size) | The found screen says Plus Trio, or a card with a code. |
| D6 | Close a nano app that opened from a dense code, with the code still in view | It stays shut, and a card offers to open it again. Out of view for three seconds and back, it opens without a new picture. |
| D7 | For any that did not read: tap "Try again" on the card, closer, further, and with the page zoomed in one step | Note what, if anything, makes it read. Tap "Share the picture" on one miss and send it (see above). |
| D8 | Take a screenshot of a code on the computer, send it to the phone, and open it with the photo button | The found screen names the nano app. This tests the reader without the camera. |
| D9 | Tap the three-circles button while pointing at a desk | The card "No code in that picture", code D1. |
| D10 | Point the iPhone's own Camera at a dense code and tap the link if one is offered | Bitzy says it is the marker in the middle of a dense code, and to point Bitzy's camera at the whole code. |
| D11 | Scan an ordinary code, a colour code and the moving code afterwards | All still open as before. |

On 22 December 2026 a 5 KB game in a dense code 105 cells across, at 6 bits a cell, did not read on a phone. The error code was not noted.

Write down for each of D1 to D5: opened by pointing, opened with the button, or not, the code on the card if not, and how far the phone was from the screen.

## Lux codes, 32 KB in one still picture (an experiment)

On 31 December 2026 an iPhone read a 32 KB test file from one still picture of 380 by 380 pixels, off a Mac's screen at full brightness with True Tone off, in 1.6 seconds. That was the scanner app of the research repository, not Bitzy. Bitzy now has the same reader and the same camera settings, and nobody has tried it on a phone yet.

Open `site/color/index.html` on a computer and scroll to "32 KB in one still picture". Zoom 100 %, brightness all the way up, Night Shift and True Tone off.

| | Do this | Expect |
|---|---|---|
| L1 | Point the camera at the code labelled L1 (Plus Arcade), with the small QR code under it in view. When a square appears, fit the picture in it, all four corners, about a hand's length away, and hold still | The card "Reading a Lux code" with a bar, then the found screen says Plus Arcade. Note how long it took. The first build from Xcode takes longer to compile, because the reader is always optimised. |
| L2 | The same with L2 (Big Arcade, over 32 KB) | The found screen says Big Arcade. This is the 32 KB test. |
| L3 | Open Big Arcade and play a few of its games | Each opens above the bar at the bottom, and "All games" goes back to the menu. |
| L4 | Close it without keeping it, with the code still in view | It stays shut, and a card offers to open it again. Out of view for three seconds and back, it opens at once. |
| L5 | While the card is up, switch between 1× and 2× and come closer or move back | The bar moves on. Note which of the two reads first, and from how far. |
| L6 | Tap Cancel with the code still in view | The ordinary camera comes back and leaves this code alone until it has been out of view for three seconds. |
| L7 | Cover the small QR code with your hand, point at the picture and tap the three-circles button | The found screen, or the square appears and reads on. |
| L8 | Take a screenshot of a Lux code on the computer (not a photo), send it to the phone whole, and open it with the photo button | The found screen. This tests the reader without the camera. |
| L9 | Point the iPhone's own Camera at the small QR code and open the link | Bitzy says it is the small code beside a Lux code. |
| L10 | Scan an ordinary code, a colour code, a dense code and the moving code afterwards | All still open as before. |

Write down for L1 and L2: read or not, the seconds it took, the code on the card if not, the iPhone, and the screen.

### The codes under the cards

| Code | The card | What it means |
|---|---|---|
| `A1` | This code is damaged | The text was a nano app's, and it did not unpack. |
| `F1` | The file didn't arrive whole | A file came by moving code and every packet was gathered, but the whole did not match the fingerprint in its header, so it was thrown away. |
| `P1` | No QR code in that photo | A saved picture held no QR code, no colour code and no dense code. |
| `C2-Y` | Couldn't read this colour code | The first number is how many of the three layers were read. The letters are the inks still missing: M, C, Y. |
| `D1` | No code in that picture | The picture button found no colour code, and nothing that looked like a dense code's black frame. |
| `D2-117-6` | Couldn't read this dense code | A frame was found, but no header inside it. Then: how many cells across it seemed to be, and how many pixels to a cell in the part of the picture that was read. |
| `D3-117-6-120-12-15-30` | Couldn't read this dense code | The header read and the data did not. After the cells and pixels: bits a channel and the rate run together (`120` is 1 bit, rate 20/32), then how far the known cells landed from where they should for red, green and blue, as a percentage of the gap between two strengths. Under 20 reads easily; the bigger the number, the worse that colour came through. |
| `L4-4.3-62` | Reading a Lux code, or Couldn’t read this Lux code | The size of the code (4 holds 32 KB, 5 is easier), how many camera pixels each of its pixels gets (below about 3 is too few: come closer), and how much of what is needed came through, as a percentage. |
| `L0` | The same | No Lux code was seen. |
| `L1` | Couldn’t read this Lux code | A saved picture held one, and that one picture was not enough. |
| `L2` | No app inside this one | A Lux code that was read and holds another kind of file. |
| `LC` | Couldn’t read this Lux code | The camera for Lux codes did not start, or something stopped it. |

## What did not change

Pages can now show `alert()`, `confirm()` and `prompt()` (before, WebKit skipped them silently). The network block, per-app storage, the hardware bridge, the bundle identifier, the `miniapp:` address and the saved-data keys.

Reading codes did change: `MiniApp.swift` now unpacks the smaller Brotli packing as well as the older one. Its tests pass in Xcode.

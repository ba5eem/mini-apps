# Picking up the moving code later

Written 31 December 2026, when the work was paused. Start here. This says what exists, what is known, what isn't, and what to do first.

## Where it stopped

The aim is air-gapped transfer: a file of up to 5 MB goes from a computer's screen to an iPhone's camera, with no Wi-Fi, no Bluetooth, no signal and nothing plugged in. It is for people in the United States first.

**Everything is written, and it has never been tried on a phone.**

| Part | State |
|---|---|
| The study: what others have done, what limits the speed | Done |
| The design | Done, approved by the owner |
| Packets and sums for a file (`tools/beam.js`) | Done and tested |
| The sending page (`site/send/index.html`) | Done and tested in a browser. Not on the live site |
| The iPhone reader | Written. **Never built in Xcode**, never run on a phone |
| Real speeds | None measured |

One earlier thing did work on a real iPhone, on 22 December 2026: it read the Plus Arcade's moving code, 16.8 KB, on the first try at 6 frames a second. How long it took wasn't noted. That was the reader before these changes.

## Do this first

The main branch now holds iPhone code that has not been compiled. The last commit whose reader is known to be free of it is `6ca1683`.

1. Build it. `ScanScreen.swift` and `FileFoundView.swift` have been through no compiler at all, so expect errors there first.

   ```bash
   open reader/MiniReader.xcodeproj
   ```

   Pick a real iPhone (the Simulator has no camera), Command-R to run, Command-U for the tests.

2. Open the sending page from the disk.

   ```bash
   open site/send/index.html
   ```

3. Send a file of about 100 kB on Careful. It takes at least 17 seconds. The phone should show "Receiving a file", then "You received", with the same fingerprint as the page.
4. Send the same file on Normal, Fast and Plain, and fill in the table below. The kB a second is on the phone's card.
5. If one works well, repeat it in aeroplane mode, then try 1, 3 and 5 MB.

The full list is rows S1 to S17 in `reader/TESTING.md`.

| Setting | Offered | Arrived? | kB a second on the card | Late frames on the page | Phone, screen, distance |
|---|---|---|---|---|---|
| Careful: 1 colour code, 6 frames a second | 6 kB/s | | | | |
| Normal: 4 colour codes, 10 frames a second | 40 kB/s | | | | |
| Fast: 6 colour codes, 15 frames a second | 91 kB/s | | | | |
| Plain: 2 black-and-white codes of 177 squares, 15 frames a second | 85 kB/s | | | | |

## What the results decide

| If | Then |
|---|---|
| Even Careful doesn't finish | Check that Plus Arcade's moving code on the `/color/` page still opens (rows M1 and M2). If it doesn't, the new camera code broke something: look at `BeamView.swift` first |
| Careful works, Normal and Fast don't | The phone can't read several colour codes at once. Try Plain, then fewer or bigger codes. The settings live in `tools/site/send.js` and need no new build of the app |
| Plain beats Fast | Colour is being lost in the video. Drop colour from the page, or read the camera's own brightness picture in place of the converted one |
| Every setting gets the same low speed | The phone is slow at reading each picture. Next step: look only where the codes were last time, or a 4K picture |
| Something reaches about 100 kB a second | That was the target: 3 MB in half a minute. Make it the page's usual setting, write the speed down, and decide what the site may say |

## What the research found

The full study, with every source, is `docs/moving-code-file-transfer.md`. In short:

- **It can be done.** Other tools report 50 to 400 kB a second into an iPhone and one reports 1,700. Nearly all are the authors' own best runs, checked by nobody else. The best reviewed paper got 50 kB a second, on Android phones.
- **Several codes on the screen at once is the biggest gain.** One tool went from 64 to 422 kB a second by going from one code to six.
- **Take pictures at least twice as fast as the code changes.** A camera at 60 pictures a second can follow about 30 new frames a second.
- **Colour gains less than it promises on video**, because iPhone video keeps colour at half the detail of brightness.
- **Mixing blocks beats repeating them**, by 4 to 6 times when packets are missed. This was already in the moving code.
- **Cutting a big file into chunks keeps the sums small.** Without it 3 MB took over a minute of work on a computer. With it, 5 MB takes a few seconds in Node. The cost is 5 to 10% more packets.
- **Don't use RaptorQ.** Four of its patents were listed as active until 2027 to 2030.
- **It isn't new.** Decimen, blastQR, libcimbar and TXQR send files this way. What is different here: a sender that is one readable file which can't reach a network, a fingerprint on both screens, and a reader with no outside packages.
- **It only goes one way, and anyone who can see the screen can copy the file.** Strict workplaces often ban camera phones, so it suits a person's own air gap better than an employer's.

## Where everything is

| What | Where |
|---|---|
| The study | `docs/moving-code-file-transfer.md` |
| The design: packet layout, chunks, settings, limits | `docs/moving-code-megabytes-design.md` |
| Packets, chunks, file header, gathering | `tools/beam.js` |
| The sending page | `tools/site/send.html`, `send.js`, `send-core.js`, `qr-make.js`, joined by `sendPage()` in `tools/build-site.js` |
| Reader: packets and sums | `reader/MiniReader/Beam.swift` |
| Reader: opens a file, checks its fingerprint | `reader/MiniReader/BeamFile.swift` |
| Reader: does the sums off the main thread | `reader/MiniReader/BeamGatherer.swift` |
| Reader: camera, card, file screen | `BeamView.swift`, `ScanScreen.swift`, `FileFoundView.swift` |
| Reader's tests | `reader/MiniReaderTests/BeamTests.swift` |
| Phone checklist | `reader/TESTING.md`, "A file by moving code" |

`tools/beam.js`, `send-core.js` and `Beam.swift` are three copies of the same rules. Change them together.

## Checks that run without a phone

| Command | What it proves |
|---|---|
| `node tools/send-test.js` | Files up to 5 MB survive losing three packets in ten, and the page draws the right codes and makes no requests. About a minute. `--quick` skips the biggest files and the browser |
| `tools/read-back/run.sh` | A separate QR reader (ZXing) reads the page's codes and gets the file back. On 31 December: 916 of 916 codes read |
| `tools/swift-check/run.sh` | The reader's sums and gatherer, compiled with Swift on Linux, agree with `tools/beam.js`. It doesn't compile the SwiftUI screens |

`npm test` runs the first one. The other two need extra programs, listed at the top of each script.

## Still open

- **Not tested at all:** flashing. No moving code has had a proper flashing test, so the page never plays by itself and warns first. Do this before promoting it.
- **Not on the live site:** main has the `/send/` page, but the site only changes when `npm run deploy` is run. Deploying makes `/send/` public, linked from `/color/` and labelled as an experiment.
- **Four choices to look at again,** listed at the end of the design: the 5 MB limit, the `/send/` address, the QR maker written here, and not keeping received files.
- **Left out on purpose:** locking the file with a password, several files at once, carrying on after Bitzy is closed, Android, and sending from the phone to a computer.

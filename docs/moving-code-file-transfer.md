# Sending megabytes by moving code

Research, 22 December 2026. **This is the study as it stood before anything was built.** Where it says "today", it means the reader before that work. What came after, and where to start again, is in `docs/moving-code-pick-up.md`. The moving code is an experiment, and so is everything here. Speeds marked "measured here" were measured in this repository on a computer. Every other speed comes from someone else's write-up, and most of those are the authors' own figures that nobody has checked. kB means 1,000 bytes and MB means 1,000,000.

The question: is it worth growing the moving code into a way to send files of 2 to 3 MB or more to an iPhone with no radio at all? No Wi-Fi, no Bluetooth, no mobile signal, nothing plugged in: the only thing that crosses the gap is light. The owner's aim is air-gapped transfer, for people in the United States first. A design for the first step is in `docs/moving-code-megabytes-design.md`.

## The short answer

- **It can be done.** Other people's tools already send megabytes from a screen to an iPhone's camera: in about 30 to 60 seconds with one careful code at a time, and in 2 to 16 seconds, by their authors' figures, with several codes on the screen at once and the camera at 60 frames a second.
- **Today's moving code can't do it.** It offers 1,008 bytes a frame at 2 to 15 frames a second, so 15 kB a second at the very best, and the reader stops at 100,000 bytes. 3 MB would mean holding a phone still for between 3 and 25 minutes.
- **The gap is roughly 10 to 100 times, and most of it is not in the code's design.** In order of gain: several codes in every frame, a camera at 60 frames a second with its focus and exposure locked, quicker reading of each frame, and sums that still work with thousands of blocks.
- **The reader that is already built may do part of this.** Read from its code and not yet tried on a phone: it takes several codes in one frame, any size of QR code, and plain black-and-white codes. So a web page alone can find out what the phone manages today. That page has been made. See "The test to run first".
- **Sending a file by camera is not new.** The tools in the table below do it, and two of them are on the App Store. What Bitzy can do differently is in "Is it worth it": a sender that is one file a person can read, proof that the file arrived whole, and a reader that can't reach a network while it looks.
- **A fair target is 100 kB a second.** That is 3 MB in half a minute, about as long as people will hold a phone up, going by one study.

## What exists today

`tools/beam.js` cuts a packed nano app into blocks of 336 bytes. Every frame is three QR codes, 65 squares across, on top of each other in cyan, magenta and yellow, and each of the three carries one packet. The first packets hold one block each. Every later packet holds about half of all the blocks XORed together, so the reader needs no particular packet and no order. The `/color/` page plays the frames at 2 to 15 a second and starts at 6.

What a real iPhone has done: on 22 December 2026 it read an earlier version of the Plus Arcade code (16.8 kB then; today's is 17,355 bytes in 52 blocks, shown as 72 frames) on the first attempt, at 6 frames a second. How long it took wasn't noted, and no faster speed has been tried.

What the reader's code already allows. This comes from reading `Beam.swift`, `BeamView.swift` and `ColorCode.swift`, and none of it has been tried on a phone:

- **Several codes in one frame.** The camera step keeps every moving-code packet that Apple's QR finder returns, however many there are.
- **Any size of QR code.** The collector takes its block size from the first packet it sees. Nothing ties it to 65 squares.
- **Plain black-and-white codes.** The reader looks at each frame three times, once for each colour of light. A black-and-white code looks the same in all three, and a packet seen twice is counted once.
- **Room in the packet.** A packet gives the length in three bytes, enough for 16 MB. Only the limit of 100,000 bytes (`BeamCollector.limit`, `BEAM_LIMIT`) and the cost of the sums stand in the way.

What holds the reader back, also read from the code: it asks the camera for 1920 × 1080 and sets no frame rate, so it gets the ordinary 30 pictures a second; it asks for a colour format the camera has to convert to; it leaves focus and exposure to the camera; it runs Apple's QR finder three times on every picture; and it drops any picture that arrives while it is still busy. It does already use the one wide camera, so it can't jump to the close-up lens on the phones that have one.

## What other people get

| Tool | How it shows the data | What was reported | 3 MB at that speed | Who says |
|---|---|---|---|---|
| Bitzy's moving code today | Three colour layers, 65 squares, 2 to 15 frames a second | 2 to 15 kB a second offered. Read on an iPhone at 6 frames a second, time not noted | 3.3 to 25 minutes | This repository |
| Hardware wallets ([BC-UR](https://github.com/BlockchainCommons/Research/blob/master/papers/bcr-2020-005-ur.md), [BBQr](https://github.com/coinkite/BBQr/blob/master/BBQr.md)) | One small QR code, a few a second | A few kB a second, slow on purpose | 12 minutes or more | Their specifications |
| [Fath and others, 2014](https://doi.org/10.1364/PRJ.2.000150) | Three QR codes in red, green and blue, 13 a second | 120 kbit/s (15 kB/s) to an iPhone 4 held in the hand, against 54 kbit/s in black and white | 3.3 minutes | Reviewed paper |
| [TXQR](https://divan.dev/posts/fountaincodes/), 2018 | One plain QR code | About 26 kB a second in a short burst | About 2 minutes | Its author |
| [AirQR](https://github.com/Thunzyy/AirQR/blob/main/docs/blog/airqr-animated-qr-transfer.mdx), 2026 | One QR code, plain or in colours, web app | iPhone 17 Pro: 37 kB/s plain, 53 kB/s with four colours, at 30 frames a second. iPhone 12 in Safari: 4 to 8 kB/s | 57 to 81 seconds | Its author |
| [RescQR, 2024](https://hhannuaa.github.io/papers/tmc2024_hhan.pdf) | Three QR codes in red, green and blue, 31 a second, camera at 60 | 402 kbit/s (50 kB/s) to Android phones on a stand, 45 to 50 cm away | 60 seconds | Reviewed paper, the best one found |
| [libcimbar](https://github.com/sz3/libcimbar/blob/master/PERFORMANCE.md) | Its own grid of small coloured shapes, 7,500 bytes a frame | 4.69 MB in 44 seconds (106 kB/s) to an older Android phone. On an iPhone, [86.4 KiB/s](https://github.com/sz3/libcimbar/issues/189) through someone else's port | 28 to 34 seconds | Its author, and one other person |
| [RaptorQR](https://github.com/infrost/RaptorQR), 2026 | Four plain QR codes at once (137 squares), 30 frames a second, Safari | 6.5 MB in 36 seconds (about 184 kB/s) to an iPhone 16 | 16 seconds | Its author |
| [Decimen](https://github.com/bashalarmistalt/decimen-optical-transfer), 2026 | One to six plain QR codes at once (177 squares), up to 60 frames a second, Safari | iPhone 17 Pro Max: 418.5 KB/s from a 49-inch monitor with four codes, 199.2 KB/s from another phone with two. Each is its best single run of 1 MB | 7 to 15 seconds | Its author, with [the run's record](https://github.com/bashalarmistalt/decimen-optical-transfer/blob/main/benchmarks/runs/2026-08-09T04-12-41-run.json) published |
| [blastQR](https://codeberg.org/blast/blastqr), 2026 | One to twelve plain QR codes at once, its own apps | iPhone 17, a 2.6 MB file, best of four tries: 64 kB/s with one code at 25 frames a second, 422 kB/s with six, 1,044 kB/s with six at 60, 1,704 kB/s with twelve at 60 | 2 to 47 seconds | Its author |

No reviewed paper reports a file of several megabytes with a time, and none measures an iPhone newer than the iPhone 11 Pro. The iPhone speeds above are all from the people who made the tools.

What their results teach, in order of how much each gained:

1. **A mix of blocks in every packet, not a loop.** TXQR's time for 13 kB fell from 1.4 seconds to 0.5 when it stopped looping. Bitzy already does this.
2. **Several codes at once.** On one iPhone at 25 frames a second, blastQR's one code gave 64 kB/s and six codes gave 422. Nothing else comes close to that gain. A code that the camera catches half-changed is lost by itself, and the others in the frame still count.
3. **A fast camera and a slower code.** The rule in the papers is to take pictures at least twice as fast as the code changes, because a phone camera reads its picture line by line and catches the screen half-way through a change. RescQR got its best at 31 codes a second with the camera at 60, and nothing at all from about 40.
4. **Big packets and the lowest error correction.** AirQR's packets of about 2,700 bytes took half the time of packets of about 500. Bitzy already uses the lowest level.
5. **Colour gains less than it promises.** AirQR's four colours added 44% on an iPhone 17 Pro, eight and sixteen colours added less, and libcimbar dropped its eight-colour mode as unreliable. Three colour layers did give 2.2 times on the 2014 iPhone held close, and in RescQR colour lost 20 to 60% of its speed between 50 and 80 cm.
6. **The camera is the limit more often than the processor**, says libcimbar's author. Holding the phone costs too: one system, [ChromaCode](https://www.cs.purdue.edu/homes/chunyi/pubs/mobicom18-zhang.pdf), fell from 120 to 70 kbit/s when the phone left its stand.

## What sets the speed

**1. How much one camera picture can hold.** A QR reader needs each square to cover about 3 camera pixels ([found in a simulation with three readers, none of them Apple's](https://www.mdpi.com/1424-8220/22/19/7230)). iPhone video keeps colour at half the detail of brightness: Apple's [note on pixel formats](https://developer.apple.com/documentation/technotes/tn3121-selecting-a-pixel-format-for-an-avcapturevideodataoutput) says the camera's own formats are of that kind and the one Bitzy asks for is converted from them. So a square that carries data in colour very likely needs about twice the width. That fits what the phone has shown: colour codes of 65 squares read well, 101 to 105 are unreliable, and 177 failed.

Sums done here for a 1920 × 1080 camera picture filled edge to edge by a grid of codes, with a quiet edge of four squares round each (a hand never fills the picture this well):

| Codes in the frame | Bytes in the frame | Camera pixels to a square | For colour detail |
|---|---|---|---|
| 1 colour code, 65 squares | 1,008 | 14.8 | 7.4 |
| 4 colour codes | 4,032 | 7.4 | 3.7 |
| 6 colour codes | 6,048 | 7.4 | 3.7 |
| 12 colour codes | 12,096 | 4.9 | 2.5 |
| 6 plain codes, 117 squares | 7,284 | 4.3 | |
| 2 plain codes, 177 squares | 5,684 | 5.2 | |
| 4 plain codes, 177 squares | 11,368 | 2.9 | |

So a picture of that size holds about 6 to 7 kB with some margin, whichever way it is cut, and about 12 kB right at the edge of what reads. A 4K picture has twice the pixels each way. Decimen's record run sits below that edge: four codes of 177 squares in a picture 960 × 1280, with a quarter of them missed.

**2. How many new frames a second.** By the twice-as-fast rule, a camera at 30 pictures a second can follow 15 new frames, which is where the `/color/` page's fastest setting already is. At 60 it can follow 30. The iPhone 12, the iPhone 17 and every Pro model since the 12 Pro record 4K at 60 frames a second (other models weren't checked), and [an Apple engineer confirmed 4K at 120](https://developer.apple.com/forums/thread/773071) reaching an app on an iPhone 16 Pro. The screen has limits of its own. Safari redraws at most 60 times a second, and 30 in Low Power Mode ([WebKit's tracker](https://bugs.webkit.org/show_bug.cgi?id=173434)). A [MacBook Pro's mini-LED screen](https://www.notebookcheck.net/Apple-MacBook-Pro-14-2024-review-The-M4-Pro-and-matte-display-are-massive-upgrades.914597.0.html) takes 44 thousandths of a second to light a pixel and 27 to darken it, when a frame at 60 lasts 17, so on those laptops the screen may give out before the phone does. An OLED screen changes fast but [flickers about 240 times a second when dimmed](https://www.notebookcheck.net/Apple-MacBook-Pro-OLED-PWM-flickering-causes-headaches-for-many-users.1451736.0.html), so it should be at full brightness.

**3. How long the phone takes to read a picture.** Apple publishes no timings for its QR finder. The one test found, [by a company that sells a rival](https://dynamsoft.com/codepool/ios-barcode-scanner-benchmark-app-swiftui.html), gave 30 to 40 thousandths of a second a picture on an iPhone 11. Three of those for every frame would allow 8 to 11 frames a second. Newer phones will be quicker, by how much isn't known. Apple's finder does [find several codes in one go](https://developer.apple.com/videos/play/wwdc2022/10024/). The fastest tools use their own reader, which follows each code from one picture to the next and skips the search.

**4. The hand.** Focus that hunts, blur and tilt all cost. The calls that lock [focus](https://developer.apple.com/documentation/avfoundation/avcapturedevice/setfocusmodelocked(lensposition:completionhandler:)), [exposure](https://developer.apple.com/documentation/avfoundation/avcapturedevice/setexposuremodecustom(duration:iso:completionhandler:)) and [white balance](https://developer.apple.com/documentation/avfoundation/avcapturedevice/setwhitebalancemodelocked(with:completionhandler:)) are all documented, and the reader uses none of them yet. Nothing documented turns off whatever sharpening an iPhone applies to video.

**5. The sums.** Today's mix wastes almost nothing, but its cost grows with the square of the number of blocks. See the next part.

## Measured here

**What today's moving code offers**, if every packet is read: 2 kB a second at 2 frames a second, 6 at 6, and 15 at 15. 100 kB takes 17 seconds at 6 frames a second. 3 MB takes 8.3 minutes at 6 and 3.3 minutes at 15.

**Today's sums on bigger things.** `beam.collector()` as it stands, run in Node on a cloud computer, with random bytes cut into blocks of 336 and three packets in ten thrown away. One run of each:

| Size | Blocks | Packets needed beyond the block count | Taking packets in | Working it out | Most memory used |
|---|---|---|---|---|---|
| 100 kB | 298 | 3 | 0.04 s | 0.01 s | 66 MB, nearly all of it Node |
| 500 kB | 1,489 | 4 | 0.5 s | 0.4 s | 159 MB |
| 1 MB | 2,977 | 2 | 2.3 s | 2.0 s | 165 MB |
| 2 MB | 5,953 | 2 | 14 s | 8 s | 265 MB |
| 3 MB | 8,929 | 1 | 52 s | 17 s | 373 MB |

Every one came back whole. So the method is sound and wastes nothing, about 1 MB is comfortable, and 3 MB in blocks of 336 bytes is too heavy for a phone. The sender pays as well: making one packet for 3 MB took 1.5 thousandths of a second, too slow to make hundreds a second. No time has been measured in Swift or on a phone.

**How many packets must be shown** before a reader that misses some has all of a 3 MB file (8,929 blocks), from a model with 60 tries of each. The numbers are times the block count:

| How the packets are arranged | 1 in 10 missed | 1 in 4 missed | 4 in 10 missed |
|---|---|---|---|
| The least possible | 1.11 | 1.33 | 1.67 |
| No mixing, the blocks shown round and round | 4.4 | 7.1 | 10.7 |
| Today's mix of all the blocks | 1.11 | 1.33 | 1.67 |
| The file in chunks of 256 blocks, each mixed by itself | 1.17 | 1.44 | 1.83 |
| Chunks of 1,024 blocks | 1.17 | 1.41 | 1.77 |

So the mixing is worth 4 to 6 times by itself, and cutting the file into chunks of a few hundred blocks costs 5 to 10% more packets while making the sums small again. Bigger packets do the same job from the other side: codes of 177 squares cut 3 MB into 1,056 blocks, which today's sums handle easily.

A second route was looked up and tried: a mix that only takes blocks from a narrow run of the file ([Studholme and Blake, 2006](https://www.cs.toronto.edu/~cvs/coding/window_code.pdf)). It needs about two packets beyond the block count, like today's mix, and a 73-line trial in JavaScript worked 3 MB out in under half a second. It must not be combined with plain blocks sent in file order: in the trial that cost 39 to 65% more packets. Both routes are XOR only. The well-known alternative, RaptorQ, is best left alone: Google Patents shows four Qualcomm patents on it as active until 2027 to 2030, and Qualcomm's [promise not to enforce them](https://datatracker.ietf.org/ipr/2554/) leaves out devices with a mobile radio, which is every iPhone. That is a reading of public records, not legal advice.

## How long 2 to 3 MB takes

| Bytes that get through each second | 1 MB | 2 MB | 3 MB | Where that speed has been seen |
|---|---|---|---|---|
| 6 kB | 2.8 minutes | 5.6 minutes | 8.3 minutes | Today's moving code at its starting speed, if nothing is missed |
| 15 kB | 67 s | 2.2 minutes | 3.3 minutes | Today's fastest setting, if nothing is missed |
| 50 kB | 20 s | 40 s | 60 s | The best reviewed paper, and AirQR on an iPhone 17 Pro |
| 100 kB | 10 s | 20 s | 30 s | libcimbar |
| 200 kB | 5 s | 10 s | 15 s | RaptorQR, and Decimen from phone to phone |
| 400 kB | 2.5 s | 5 s | 7.5 s | The best runs of Decimen and blastQR with four to six codes |

The 2014 paper took 30 seconds as what a person will put up with. By that measure 3 MB needs 100 kB a second, and 1 MB needs 33.

A sum to set against that: 6 kB a frame (six colour codes, or six plain codes of 117 squares) at 15 new frames a second is 90 kB a second if every packet is read, and at 30 frames a second it is 180. Whether Bitzy on a real iPhone gets near either is the thing nobody knows.

## What would have to change

Nothing here is designed yet. This is the list a design would start from, with the biggest gains first.

In the page that sends:

1. Several codes in every frame, laid out to suit the screen, with every square a whole number of screen pixels.
2. Packets made as it plays, not a sheet of frames drawn beforehand. 3 MB would be thousands of frames.
3. Each frame held for a whole number of screen redraws.
4. A start button with a warning about flashing, a slower setting, and no playing by itself. See "Risks".

In the reader (`Beam.swift` and `BeamView.swift`, changed together with `tools/beam.js`):

1. The limit raised from 100,000 bytes, with sums that cope: bigger blocks, chunks, or the narrow mix.
2. The camera at 60 pictures a second, with focus, exposure and white balance locked once packets arrive.
3. Less work on each picture: one search for all the codes, or looking only where the codes were last time.
4. A card made for a longer wait: bytes so far, time left, and what has been gathered kept if the phone looks away, as now.
5. Somewhere for the result to go. Today a moving code can only carry a nano app.

Later, if those are not enough: reading the camera's own picture format, where brightness has full detail; a 4K picture; and a code made for video, with Bitzy's own reader, as the dense code has.

## Is it worth it

**What it is.** Air-gapped transfer: a file leaves a computer and lands on an iPhone, and no radio takes part. That rules out comparing it with AirDrop, Quick Share, Bluetooth or NFC, which are all radio and are exactly what an air gap forbids. The fair comparisons are the things people use across an air gap now: a USB stick, a burned disc, typing it in by hand, and a single QR code.

**Where light wins over those.**

- Nothing is plugged in. A USB stick is a well-known way for malware to cross an air gap, in either direction, and a screen can't be infected by being looked at.
- It goes one way only, and the person can see the whole channel.
- The sender needs nothing installed and nothing paired: one saved web page, opened from the disk.
- The phone can be in aeroplane mode from start to finish.
- A single QR code stops at about 3 kB. This carries a thousand times more.

**Where it is weak, said plainly.**

- **It only goes out.** A screen to a phone moves data off the computer. Putting data on to an air-gapped computer would need the phone to show the code and the computer to have a camera, which is a different project.
- **Many places with a strict air gap don't let a camera phone into the room.** The research found that, and found that security teams tend to see a tool like this as a way to leak data, not as a help. It suits a person's own air gap far better than an employer's.
- **Anyone who can see the screen can copy the file.** Nothing is hidden unless the file was locked before it was sent.
- It needs a steady hand for the whole time, it is slow next to a cable, and there is no reader for Android.

**Who uses moving codes now.** One group, every day: people signing Bitcoin payments on a device kept off every network, and what they send is under 100 kB. They are the nearest thing to a ready audience, and megabytes are not what they are missing. No lab, hospital, law office, factory or newsroom was found using one, which may mean nobody has offered them a good one or may mean they don't want one. The tools in the table drew a burst of attention each (Decimen has about 7,000 stars on GitHub and a headline in [Tom's Hardware](https://www.tomshardware.com/networking/streaming-qr-codes-at-60-fps-achieves-nearly-190-kb-s-data-rate-in-phone-to-phone-tests-browser-based-method-requires-no-app-no-networking-no-pairing-and-no-permissions-beyond-camera-access)), and the same replies every time: it already exists, how big and how fast, and it didn't work on my phone.

**What 2 to 3 MB holds that 100 kB doesn't:** a signed report or a log, a PDF of a few dozen pages, a photo at full size, a quarter of an hour of speech, a set of keys or settings with room to spare.

**What Bitzy could do that the file tools don't.**

- A sender that is one small file with no outside parts, which blocks its own network access and can be read from top to bottom before it is trusted.
- The file's fingerprint shown on both screens, so the person can see that what arrived is what was sent.
- A reader that takes no outside packages and blocks the network for everything it opens.

Ideas for showing it, none of them tried:

- One take on video: a laptop with its Wi-Fi off, a phone in aeroplane mode with its status bar in view, a timer and a byte count on the screen, and at the end the file opens on the phone and the two fingerprints match.
- The sender saved to a disk and opened on a computer that has never been online.
- Playing the code from a recorded video or over a screen share. Video squeezes fine detail, so this needs testing before anyone is told it works.

Not games. The owner has said moving codes aren't for games, and games stay ordinary nano apps under 2 KB.

## Risks

- **Flashing.** A code that changes 10 to 60 times a second is inside the range that [the web's accessibility rule](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) and epilepsy charities warn about. The rule lets a flashing thing pass if it is small on the screen or if it is a fine, even pattern of very small squares, which a dense code on a laptop probably is and a big code on a projector probably isn't. Nobody has published a proper test of any moving code. Until Bitzy's has one: never play by itself, warn before starting, keep the frame's overall brightness steady, offer a slower setting, and respect the reduced-motion setting.
- **It fails on somebody's phone.** A slower setting that always finishes is worth more in public than a fast one that sometimes doesn't.
- **"This already exists."** It does. Name TXQR, libcimbar, Decimen and blastQR, and say what is different.
- **It is a way out of an air gap.** That is the point of it and also what a security team will object to. Say plainly what it does, never sell it as a way round anybody's rules, and keep the fingerprint and the one-way limit in view.
- **Distrust of codes.** People are being told not to scan unknown codes: [Microsoft counted 146% more phishing by QR code](https://www.techradar.com/pro/security/qr-code-phishing-surges-146-percent-as-microsoft-detects-and-analyzes-8-3-billion-phishing-threats-in-q1-2026-attackers-are-changing-tactics-to-bypass-security) over the first three months of 2026. The answer is the one Bitzy already has, said plainly: what arrives can't reach the network or the rest of the phone. The reader should also say what it got, and how big, before opening it.
- **The App Store.** Receiving a plain file through the camera has a precedent there (blastQR's app). Receiving something and running it comes under [guideline 4.7](https://developer.apple.com/app-store/review/guidelines/), which asks for a way to filter and report what is offered, an index of it, and an age check. That would apply to Bitzy as it is, and a 3 MB app may be looked at harder than a 2 KB one. This is a reading of the rules, not legal advice.
- **Heat and battery.** The reports of phones overheating are from transfers of 20 MB and more that ran for minutes. Nothing is known for Bitzy.
- **Other people's code.** Decimen and blastQR are under the AGPL licence and libcimbar under MPL 2.0. The reader takes no outside packages in any case, so anything used would be written here from the idea, not copied.

## Three ways to take it

**A. Stretch today's moving code.** Keep the colour codes of 65 squares and today's packets. Put several in each frame, raise the limit to about 1 MB, which today's sums manage on a computer (they haven't been timed on a phone), and tune the camera. The smallest change, and the reader may already read such frames. What it reaches depends on whether a phone reads four or six colour codes at once: 20 to 60 kB a second is a hope, not a finding. 1 MB in half a minute would be a good result.

**B. Plain codes, many at once, with a fast camera.** What the fastest tools do: black-and-white codes of 117 to 177 squares, two to six in a frame, the camera at 60 pictures a second. It has the best evidence behind it, 180 to 430 kB a second into an iPhone's browser by the authors' figures. It needs the camera work and the reading work in full, and it leaves colour out of the moving code. Apple's QR finder may be too slow for it, and writing a QR reader by hand is a large job.

**C. A code made for video.** A grid of Bitzy's own, read by Bitzy's own reader, with fine detail in brightness and coarse detail in colour, as libcimbar does. The most data in each frame and no need for a very fast camera. Also the most work and the least certain: today's dense code reads slowly on a real iPhone, and not every time.

**Recommended: A first, as the first step of B.** They share everything except what a frame looks like, and the reader already takes either. Which kind of frame to use, colour or plain, should be settled by the phone and not by argument. Leave C until it is known how far Apple's QR finder can be pushed.

What to send was a separate choice, and the owner has made it: any file, for air-gapped transfer. That needs a new screen in the reader and a label in the code saying what the file is. The design is in `docs/moving-code-megabytes-design.md`.

## The test to run first

A page was made with this note to measure what the phone does today. It needs the Bitzy build that already reads moving codes and nothing else. It is a throwaway, kept outside this repository, and it is not part of the site.

It plays a 98 kB picture as a moving code in four kinds of frame (today's colour code, and plain codes of 65, 117 and 177 squares), with 1 to 12 codes in a frame, at 5 to 30 frames a second. It makes a fresh code for every run, so the phone always starts from nothing. "One pass" shows every block once and holds the last few back, so that the picture never opens and the percent on Bitzy's card says what share was caught. That gives the bytes a second. "Send it all" plays until the picture opens.

The page lists eleven runs, about a quarter of an hour in all. What each answer decides:

| If | Then |
|---|---|
| Four, six or twelve colour codes in a frame fill the bar nearly as well as one | Way A works with the reader as built, and the first step is cheap |
| Four plain codes of 65 squares do much better than four colour codes | Colour is being lost in the video. Go plain, or mend how the reader gets its colours |
| Plain codes of 177 squares read, one or two at a time | Big packets are open: 3 MB becomes about a thousand blocks and today's sums will do |
| The percent falls away between 6, 15 and 30 frames a second | That is the reader's time for each picture, or the screen. The place where it falls is the speed to design for |
| The still code doesn't reach the percent the page names | The phone can't read that layout even standing still: too small, too close or out of focus |

What the page was checked for: 629 pictures of its frames were read back by a different QR reader and compared with packets made separately from `tools/beam.js`, and every run was gathered with `beam.collector()`. That shows the page plays what it should. It doesn't show that a phone can read it.

What it can't tell: how fast a better reader would be. It measures the reader as built, so its numbers are the floor.

## Not known yet

- How many bytes a second today's reader takes in on a real iPhone, at any setting.
- Whether the reader as built reads several codes in one frame, a plain code, or a code wider than 65 squares, when they come as a moving code. Its code says it should.
- Whether Apple's QR finder reads codes of 117 or 177 squares from video, how many codes it will find in one picture, and how long it takes on a current iPhone.
- Whether colour layers lose more than plain codes on an iPhone's video. Others' results point both ways.
- What a current iPhone's camera gives an app at 60 pictures a second and above, model by model. It has to be read on the phone.
- How long the sums take in Swift on a phone.
- Whether a moving code passes a flashing test.
- Whether one survives a recorded video, a video call or a projector.
- How far away it can be read, and how many phones can share one screen.
- Whether the people who keep an air gap want it. The interest seen so far is in the demonstration.

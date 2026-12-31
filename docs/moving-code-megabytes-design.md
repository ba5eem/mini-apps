# Design: a file by moving code, with no radio

22 December 2026. The owner said yes the same day, and steps 1 to 4 of "The order of work" are written. **The reader's side has not been built on a Mac and no iPhone has received a file**, so this is still a design in the part that matters most. It follows `docs/moving-code-file-transfer.md`, which has the research and the reasons. Where what was built differs from what was planned, the text below says what was built.

## What it is for

Air-gapped transfer. A person has a file on a computer that is kept off every network, or that they simply don't want to connect. They open one saved web page on it, pick the file, and hold an iPhone up to the screen. The file arrives on the phone. No Wi-Fi, no Bluetooth, no mobile signal and no cable takes part, and the phone can be in aeroplane mode the whole time. The first audience is in the United States.

The aim of this first step is a file of up to 5 MB, with 100 kB a second as the speed to reach for. What a real iPhone manages is not known, so the design keeps a slow setting that matches what a phone has already done.

## What a person does

On the computer:

1. Opens `bitzy-send.html` from the disk. It is one file. It loads nothing and can't reach a network.
2. Drops a file on it. The page shows the file's name, its size, its fingerprint and how long the sending should take.
3. Reads the warning that the code flashes, and presses Start. The code plays until they press Stop. The page can't know when the phone has finished, because nothing comes back from the phone.

On the phone:

1. Opens Bitzy's camera and points it at the code. A card says "Receiving a file", with the size, a bar, the speed and the time left.
2. Keeps the code in view. Looking away keeps what was gathered, as it does today.
3. When the file is whole, Bitzy checks its fingerprint and shows a screen with the name, the size and the fingerprint, and two buttons: look at it, and save or share it. Nothing is opened or saved until the person chooses.
4. Compares the fingerprint with the one on the computer if they want proof that the two files are the same.

## The parts

| Part | Where | What changes |
|---|---|---|
| The packets | `tools/beam.js` and `Beam.swift`, changed together | A mark for "this is a file", a small header in front of the file, and big files cut into chunks |
| The sums | The same two files | One collector for each chunk, where today there is one for the whole thing |
| The sender | New: `tools/site/send.html`, built into `site/send/index.html` | A page that makes and plays the code in the browser |
| A QR maker for the browser | New: `tools/site/qr-make.js`, put inside the sender by the build | Written here, small, tested against the `qrcode` package the build already uses |
| The camera | `BeamView.swift` | 60 pictures a second, focus and exposure held, less work on each picture |
| The gathering | New: `BeamGatherer.swift`; `ScanScreen.swift` uses it | Moved off the main thread, with speed and time left |
| The file screen | New: `FileFoundView.swift` | Name, size, fingerprint, look, save or share |
| The checks | `tools/check.js`, a new `tools/send-test.js`, `reader/TESTING.md` | See "How it is checked" |

Two things stay as they are: the `miniapp:` prefix, and every moving code that exists today. A code under 1,025 blocks is made and read exactly as now, so Plus Arcade's code doesn't change by one square.

## The packets

A packet today, written in the packing alphabet after `miniapp:/`:

```
2 bytes   which stream this is (a CRC-16 of everything being sent)
3 bytes   how many bytes are being sent
3 bytes   the packet's number
n bytes   a block, or several blocks XORed together
2 bytes   a CRC-16 of everything before
```

**One change to the layout.** The top bit of the three length bytes now means "this is a file, not a nano app". The other 23 bits are the length, which leaves room for 8.3 MB. A reader built before this change sees a length far over its limit and ignores the packet, which is the right thing for it to do.

**The limit.** 5,000,000 bytes sent, for a file. A nano app keeps its limit of 100,000 bytes and its ceiling on unpacking. The numbers live in `tools/pack.js` and `Beam.swift` as now.

**What is sent for a file** is a header and then the file:

```
1 byte    1, the header's version
1 byte    1 if the file was squeezed with deflate, 0 if it was sent as it is
32 bytes  the SHA-256 fingerprint of the file as it was before squeezing
4 bytes   the file's length before squeezing
1 byte    how many bytes the name takes, 200 at most
          the name
          the file, squeezed or not
```

The sender squeezes the file with the browser's own deflate when the browser has one and the result is smaller. The reader undoes it with Apple's Compression framework, which it already uses, and refuses anything that would unpack to more than 25 MB.

**Chunks.** With K blocks in all:

- Up to 1,024 blocks there is one chunk and nothing changes.
- Over that, there are C chunks, where C is K ÷ 512 rounded up. Chunk c holds the blocks from ⌊c × K ÷ C⌋ up to, not including, ⌊(c + 1) × K ÷ C⌋, so the chunks are the same size to within one block.
- Packet number s belongs to chunk s mod C, and inside that chunk it is packet ⌊s ÷ C⌋. From there it is today's rule, with the chunk in place of the whole file: a packet numbered below the chunk's size holds that one block, and every later one holds a mix of about half of the chunk's blocks, picked by today's random-number maker from the packet's number in the chunk.

So counting the packet number up by one visits every chunk in turn, the sender needs no plan, and it never shows the same packet twice. In the study's model, chunks of this size cost 5 to 10% more packets than the least possible. In return the sums for 3 MB are a few hundred small jobs and not one job of 8,929 blocks, which took a minute and 370 MB on a server.

What that makes of a 3 MB file:

| Kind of code | Bytes in a packet | Blocks | Chunks |
|---|---|---|---|
| Today's colour code, 65 squares | 336 | 8,929 | 18 of about 496 |
| Plain, 117 squares | 1,214 | 2,472 | 5 of about 494 |
| Plain, 177 squares | 2,842 | 1,056 | 3 of 352 |

## The sender

One HTML file with its style and script inside it. It is built from `tools/site/send.html` like any other page, lives on the site at `/send/`, and has a button that saves a copy as `bitzy-send.html`.

- **It can't phone home.** Its first lines carry a content security policy that forbids every kind of loading and sending. It uses the computer's own fonts. A careful person can read the whole file before trusting it, and the page says so.
- **It makes the code as it plays.** No frames are drawn beforehand. It prepares about a second of frames ahead in short slices between redraws, counts any frame that came late, and shows that count.
- **A frame is a grid of codes**, each a different packet, with a white edge four squares wide round each. Every square is a whole number of screen pixels. Each frame is held for a whole number of screen redraws.
- **Two kinds of code**: today's three colour layers at 65 squares, and plain black-and-white codes at 117 or 177 squares. The reader takes either without being told, so the sender's settings can change later with no new build of the app.
- **The fingerprint** comes from the browser's own SHA-256. The page carries a small one of its own for a browser that doesn't offer it to a page opened from the disk.
- **A fixed QR mask.** Everything in a packet is squeezed or mixed and so looks random, which is what a mask is for, and fixing it makes each code much quicker to draw.
- **It never plays by itself.** Start is a button under a plain warning about flashing. If the computer asks for reduced motion, the page starts on its slowest setting and says why.

The settings, with the bytes a second each one offers if every packet is read. Chunks add 5 to 10% to the times.

| Setting | Codes in a frame | New frames a second | Offered | 3 MB takes |
|---|---|---|---|---|
| Careful | 1 colour code | 6 | 6 kB/s | 8.3 minutes |
| Normal | 4 colour codes | 10 | 40 kB/s | 74 seconds |
| Fast | 6 colour codes | 15 | 91 kB/s | 33 seconds |
| Plain | 2 plain codes of 177 squares | 15 | 85 kB/s | 35 seconds |

Careful is the only one a real iPhone has read, so it is where the page starts until a phone says otherwise. Which of the others becomes the usual one is decided on the phone.

**The QR maker.** The build makes QR codes with the `qrcode` package, which doesn't run in a browser as it comes, and the site takes no new dependencies and no bundler. So the page gets a small maker of its own: the packing alphabet's kind of text only, the lowest error correction only, any size from 25 to 177 squares, one mask. A test makes the same codes with the package, with the same mask, and they must match square for square.

## The reader

**The camera** (`BeamView.swift`):

- Ask for a 1920 × 1080 format that gives 60 pictures a second, and fall back to today's setting where there isn't one.
- Once packets are arriving, hold focus, exposure and white balance where they are. Let them go again after a second and a half with nothing read.
- Turn off the video mode that blends two exposures into one picture.
- Keep the one wide camera, as now.

**Less work on each picture:**

- Read the three colours of a picture at the same time, not one after another.
- Notice a plain code: when all three colours give the very same packets, the code is black and white, and from then on one look at each picture is enough. Go back to three looks when a second passes with nothing read.

**Gathering** (`BeamGatherer.swift`): the sums leave the main thread. The camera's queue turns each text into a packet and hands it to a gatherer that owns one collector for each chunk. The gatherer tells the screen where it has got to about ten times a second. When every chunk is whole it joins them, undoes the squeezing, works out the fingerprint and compares it with the header's. A file that doesn't match is thrown away and the person is told it didn't arrive whole. The collector keeps each row as packed bits and XORs eight bytes at a time, so that 90 packets a second is light work. Nano apps go through the same gatherer and then open as they do today, and the rules about a code that was just closed or turned down stay as they are.

**The card:** "Receiving a file", the size, the bar, the bytes a second over the last three seconds, the time left, and Cancel. The screen stays awake while it shows. The bytes a second on this card is also how the settings above get measured on a real phone.

**The file screen** (`FileFoundView.swift`): the name, with anything that could be a folder path taken out, the size, and the fingerprint in eight groups of eight. Two buttons: Look, which is Apple's own preview, and Save or share, which is Apple's share sheet and includes Files. Look isn't offered for a web page (HTML, XML, SVG, a web archive), because a preview draws it as a page and a page can ask a network for things; it can still be saved. The file sits in Bitzy's temporary folder and is removed when the screen is closed. It is never run, never added to the collection and never opened as a nano app, whatever its name ends in.

Nothing here needs an outside package, and the network block in `PlayerView.swift` isn't touched.

## What the person is told

- On the sender: that it goes one way, that anyone who can see the screen can copy the file, and to lock the file first if that matters.
- On the phone: that Bitzy uses no network to receive, and that aeroplane mode can stay on.
- On the site: that this is an experiment, until a real iPhone has received a file and the time has been written down. `/send/` is linked from the `/color/` page only until then, and that page's "Not known yet" list gains the new unknowns.

## How it is checked

Here, without a phone:

- **Old codes don't change.** Every packet of Plus Arcade's moving code is compared before and after.
- **The sums.** Files of 100 kB, 1 MB, 3 MB and 5 MB, in all three packet sizes, are sent through the collector in Node with three packets in ten thrown away, in a shuffled order, and must come back the same, fingerprint included. The time and the memory are printed.
- **The edges.** A file of nothing, a file of one byte, a file exactly at the limit and one byte over, a name of 200 bytes, a name with a path in it, a header that lies about the length or the fingerprint.
- **The QR maker** against the `qrcode` package, square for square, at every size used.
- **The page**, in a test browser: frames at each setting, at three screen densities, are photographed with the clock stopped, and every square of every code must be the square the `qrcode` package draws for the packet `tools/beam.js` makes. That is the check that stays, in `tools/send-test.js`. Once, by hand, the page was also played at all four settings and read back by a separate QR reader (ZXing): 916 codes photographed, all read, and the file came back whole each time.
- **The page sends nothing.** The test browser records every request the page tries to make, and there must be none.

On the Mac and the phone, by the owner, because the app can't be built or run here: rows S1 to S17 in `reader/TESTING.md` for each setting, for the fingerprint, for looking away and coming back, for Cancel, for a file that is too big, for aeroplane mode, and for the old moving code still opening. The reader's packets, sums and gatherer were compiled with Swift on Linux and run against packets from the Node tool, files of up to 5 MB included, with stand-ins for Apple's unsqueezing and SHA-256. The camera code was compiled against stand-ins for Apple's types. The two screens were not compiled at all, so the first build may throw up errors to send back.

## The order of work

1. The packets and the sums in `tools/beam.js`, with their checks. Everything after depends on this.
2. The QR maker and the sender page, with their checks.
3. The reader: packets and sums first, then the gatherer and the file screen, then the camera changes.
4. The rows in `reader/TESTING.md`, the notes in `CLAUDE.md`, `NEXT.md` and `ROADMAP.md`, and the experiment's place on the site.
5. After the phone has spoken: pick the usual setting, write the real speeds down, and decide what to say in public.

Steps 1 and 2 can be finished and proved here. Step 3 is finished only when it has been built on the Mac and tried on the phone.

## Left out of this step, on purpose

- Sending from the phone to a computer, which is what putting data on to an air-gapped machine would need.
- Locking the file. The person can do that before sending.
- A 4K picture, reading the camera's own picture format, and a QR reader written here. They come next if Apple's QR finder turns out to be the limit.
- The narrow mix from the study. Chunks are simpler, and both sides already have their sums.
- More than one file at a time, a list of files received, carrying on after Bitzy is closed, and Android.
- Bigger nano apps. A nano app by moving code stays at 100,000 bytes.

## What could go wrong

- **A phone doesn't read several codes in a frame, or not fast enough.** Then Careful is all there is, and 3 MB takes 8 minutes. The card's speed shows it at once, and the next step is the camera work that was left out.
- **The Swift doesn't build first time.** Expected. Errors come back and get fixed.
- **Flashing.** The page never plays by itself and warns first. No proper flashing test has been done on any moving code, and this design doesn't include one.
- **A security team sees a leak.** The page and the site say plainly what this does. Nothing calls it a way round anybody's rules.
- **App Store review.** Receiving a plain file by camera has a precedent there, and received files are never run.

## Choices made here that the owner may want to change

1. **5 MB** as the limit.
2. **`/send/`** as the address, linked only from `/color/` until a phone has done it.
3. **A QR maker written here**, not a copy of the `qrcode` package put inside the page. Copying would be less work and would need an exception to the rule about dependencies.
4. **Files are not kept.** They stay only while the file screen is open.

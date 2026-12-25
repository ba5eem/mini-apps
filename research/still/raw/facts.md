# What an iPhone hands to an app when the app asks for the bare sensor numbers

Collected on 25 December 2026 from what others publish. **No phone was in our hands and no raw photo of our code exists.** Each fact, its link, the words it
rests on and how far to trust it are in [`sources.txt`](sources.txt); the numbers in square brackets point there. "Computed" means worked out here, by
[`falloff.py`](falloff.py) (result: [`falloff.txt`](falloff.txt)).

Two words first.

- **Plain raw** (Apple says "Bayer RAW"): one number for each light-catching square of the sensor, a *photosite*. Each photosite sits behind a red, a green or a blue
  filter. One single photo. Nobody has filled in the missing colours yet, so nobody has smoothed them.
- **ProRAW**: Apple's own format. The file ends in `.dng` too, but the colours are already filled in, often from several photos put together. Only the Pro phones have it.

## The short answer

- **Yes.** An app can get plain raw from the main camera (since iOS 10) and from the 0.5x camera (since iOS 15, iPhone 12 and later). No Pro phone is needed. [1, 2, 3]
- It is always **12 megapixels** (4032 x 3024), also on the 48-megapixel cameras, which join four photosites into one before the app gets anything. No app gets plain raw at
  48 megapixels, or with the 2x button. [2, 3, 4]
- Only phones whose 0.5x camera can focus can use it at 2 to 6 cm: **13 Pro, 14 Pro, 15 Pro, 16, 16 Plus, 16 Pro, 17, 17 Pro, 18 Pro and Duo**. On the others the 0.5x raw exists but is
  out of focus that near, or there is no 0.5x camera. [5]
- An app may take a burst of plain raw photos in one press: Apple's own example is three, and one iPhone 15 Pro allowed **eight**, a thirtieth of a second apart. [4, 6]
- The app can lock the time, the sensitivity and the focus. If it opens the 0.5x camera itself, the phone has nothing to change to. [7]
- The numbers can stay in the app's memory. Saving to the photo library is a separate step that the app may leave out. [8]
- **Anyone can try it today, free, without a line of code**: the app Bayer Cam. The steps are below. [9]
- The weak spot: **we found no measurement of a plain raw photo taken from 2 to 6 cm.** The makers of Halide write that it works; a user and Adobe say that Lightroom's camera failed there. This is the first thing to try on a phone. [10]

## Phone by phone

All plain raw is 12 megapixels. "Near" means sharp at 2 to 6 cm. The Max, Plus and mini phones go with their smaller or larger brother.

| Phone | 0.5x camera, plain raw | Near? | Main camera (1x), plain raw | ProRAW too? | How sure |
| --- | --- | --- | --- | --- | --- |
| 12, 12 mini | yes, iOS 15 | no, it cannot focus | yes; nearest focus not found | no | good: an app maker names the phone, Adobe lists files from this camera |
| 12 Pro, 12 Pro Max | yes, iOS 15 (Lightroom's camera could not) | no | yes, from 12 cm (Pro) or 15 cm (Pro Max) | yes | good, but Adobe and another maker disagree on 0.5x |
| 13, 13 mini | yes, iOS 15 | no | yes; nearest focus not found | no | good, as for the 12 |
| 13 Pro, 13 Pro Max | yes, iOS 15 | **yes** | yes, from 15 cm | yes | good for raw; middle for raw *and* near |
| 14, 14 Plus | yes | no | yes; nearest focus not found | no | middle to good: Adobe's list |
| 14 Pro, 14 Pro Max | yes | **yes** | yes, joined from 48; from 20 cm | yes | middle: follows from Apple's rules |
| 15, 15 Plus | yes | no | yes, joined from 48 | no | middle |
| **15 Pro**, 15 Pro Max | **yes, measured by another app maker** | **yes** | **yes, measured**; from 20 cm | yes | best known phone; one phone, one tester |
| 16, 16 Plus | yes | **yes** | yes, joined from 48 | no | middle to good: Adobe's list; near and raw together not seen |
| 16 Pro, 16 Pro Max | yes, joined from 48 | **yes** | yes, joined from 48 | yes | middle |
| 16e, 17e | no such camera | | yes, joined from 48 | no | good |
| Air | no such camera | | yes, joined from 48; focuses nearer than the 17 Pro's | no | good |
| 17 | yes, joined from 48 | **yes** | yes, joined from 48 | no | middle to good |
| 17 Pro, 17 Pro Max | yes, joined from 48 | **yes** | yes, joined from 48; one app maker's tests on this phone | yes | middle |
| 18 Pro, 18 Pro Max | yes, joined from 48 | **yes** | yes, joined from 48; the lens opening can be set (f/1.48 to f/4) | yes | middle |
| Duo (2026) | yes, joined from 48 | **yes** | yes, joined from 48 | no | middle to good: "only support native, Bayer RAWs" |

"Joined from 48" on the 0.5x camera is Apple's general rule applied to these phones. We found nobody who opened such a file from a 16 Pro, 17, 18 Pro or Duo and said so.

The app itself can ask the phone and need not trust this table: it reads the list of raw formats, the nearest focus in millimetres and the largest burst from the phone.

## The six questions

**1. Plain raw from 0.5x close up, and from 1x?** [1, 2, 3, 10] Yes for both, with the gap named above: near and raw *together* rests on what app makers write, not on a file we could look at. Halide locks its Macro Mode at the nearest focus and says pure raw works
in it. Adobe's Indigo builds its photos from raw ones and has a macro button. Against that, a 13 Pro owner wrote in 2022 that Lightroom's camera saved nothing when he went near in raw, and Adobe called it "a platform issue". Apple gives plain raw only from
a single camera, never from the joined one that changes between 0.5x and 1x by itself. That may be why Lightroom failed when the phone wanted to change. This is our guess.

**2. Is ProRAW already cleaned?** [11] Yes. Apple: "already demosaiced" (the colours are filled in), "low noise", "may be generated from multiple" photos. The files say it themselves: they carry a mark
"noise reduction applied: 0.95" on a scale where 1 is all that is needed. A plain raw file leaves that mark at "unknown". In one dark test on a 17 Pro Max the grain of ProRAW was a tenth of that of one plain raw photo (0.0013 against 0.0127). Part of that is more light, part is smoothing; it cannot be split. The makers of Halide: "there is a baseline level of processing and noise reduction you can't control".
**How much finer colour detail is lost in ProRAW: nobody we found has measured it.** So ProRAW is second best: ask for plain raw.

**3. Several at once?** [4, 6] Yes. Apple gives no number and says to ask the phone. Measured by others: 15 Pro, eight in one press on each of the three cameras, 33 thousandths of a second apart (or as long as one photo is open, if longer), eight in 0.3 s; one after the other without a burst, 0.23 to 0.5 s each.
17 Pro Max, another app: three in 0.27 s after the press, 0.1 to 0.25 s apart. So **six photos take somewhere between a fifth of a second and a second and a half.**

**4. Lock time and focus, and stop the phone changing cameras?** [4, 7] Yes to all. Shortest time on the 15 Pro: 1/66,000 to 1/71,000 s; longest 1 s. For us the *shortest* is not wanted: light is what is short (E46). Lowest sensitivity and about 1/40 s is.
Each photo of a burst may have its own time. The app must ask for "speed" rather than "quality", or the phone may not keep the locked time. The phone changes cameras only behind a *joined* camera; an app that opens the 0.5x camera itself has none.

**5. Never write a photo?** [8] Yes. The photo arrives in memory, as bare numbers or as the bytes of a `.dng`. 25.5 MB for one, 153 MB for six (computed), so read and drop them one by one if memory is short.

**6. Which apps today?** Next part.

## Try it without code

Prices and versions as the US App Store showed them on 25 December 2026. [9]

| App | Price | Plain raw from | Sets time and ISO by hand | Holds the focus | Note |
| --- | --- | --- | --- | --- | --- |
| **Bayer Cam** | free, no limit; a single payment opens extra settings we don't need | each camera, 0.5x too | yes, free | yes | takes nothing but plain raw and saves only the `.dng`. iOS 15 on. **Best first choice** |
| Truly Simple RAW Camera | free | 0.5x, 1x and so on | no | yes, hold a finger on the picture | iOS 18 on |
| Halide | 7 days free, then paid | each camera, with a macro mode that says it works in raw | yes | yes | pick Process Zero, or "RAW-Only", not "Pro" |
| M-MODE | $12.99 | its maker keeps "the DNG exactly as shot" in the Files app | yes | not checked | iOS 26 on; its ProRAW choice must be off |
| Reeflex, ProCamera, Simple RAW Camera | free to try, or with advertising | each camera on the 12 and later (Reeflex, ProCamera say so) | yes for the first two | yes for the first two | leave ProRAW off |
| Project Indigo (Adobe) | free | yes, but several photos already put together, with noise and dark corners treated | | | not untouched: not for this |
| Lightroom's camera | free | fails near on 0.5x, by its users and Adobe | | | not for this |
| Apple's Camera | with the phone | never: ProRAW only, and only on Pro phones | | | |

**The steps, with Bayer Cam and a phone marked "yes" under Near.** Nobody has done this with our code; the times are computed.

1. When the app asks for your place, say no. A `.dng` can carry where it was taken.
2. Put the code on a laptop or tablet screen in a dim room, full brightness, Night Shift and True Tone off. Wipe the lens.
3. In Bayer Cam press the camera button until it shows the 0.5x camera (its opening is f/2.2; the picture gets very wide).
4. Hold the phone flat over the screen, **5 to 6 cm away**, so that the whole code is in the picture with a little room. Not nearer: at the nearest focus of 2 cm the code no longer fits.
5. Tap the middle of the code to focus. When it is sharp, tap the focus number once: the focus is now held.
6. Slide ISO to its lowest and the time to 1/40. Take six photos without moving much. Then six at 1/80, in case the white burned out.
7. Again with the 1x camera from about 20 cm, ISO lowest, **1/125 and 1/250** (at 1/40 its white would burn out). On a 12 Pro go to 12 cm, on a 12 Pro Max or 13 Pro to 15 cm.
8. For comparison one photo with Apple's own Camera app from the same place.

**Getting the file out unharmed.** [12] Do not touch "Edit": an edited raw photo leaves the phone as a JPG.

- **Cable, Mac:** open Image Capture, pick the photos, Download. **Windows:** import with the Photos app. If a JPG arrives, look in the phone's settings for Photos under "Transfer to Mac or PC" and choose Keep Originals (a user's tip, not checked).
- **No cable, Mac:** AirDrop. In the share sheet tap Options first: turn on All Photos Data, and choose Current as the format, not Most Compatible.
- **From Photos on a Mac:** File, Export, **Export Unmodified Original**. The ordinary Export makes a new picture.
- **Not by Mail or a messenger**: Mail turns it into a small JPG.
- **Don't open and save it anywhere on the way.** Whatever shows a raw photo fills in and cleans the colours first. Apple's newest way of doing so (iOS 27 and macOS 27, for apps that choose it) always cleans the colour noise; an app cannot turn that off. We need the file, not the picture of it.
- **Check it:** the name ends in `.dng`, and it has about 12 MB (one app maker's figure). A file of 25 or 75 MB is likely ProRAW. The free tool ExifTool settles it: "Color Filter Array" is plain raw, "Linear Raw" is ProRAW.

Apple's words on this are about ProRAW files. That they hold for the plain ones too is our reading: it is the same kind of file, and an app maker's page and users say the same.
A raw file must not be put into this public repository. The line in `.gitignore` only covers `research/photos/`, not this folder.

## How our own app would do it

iOS 18, which Bitzy asks for already, has all of this. No special permission but the camera. The names are Apple's.

1. Ask for the 0.5x camera itself, `.builtInUltraWideCamera`, through a `DiscoverySession`. Never a joined one (`.builtInDualWideCamera`, `.builtInTripleCamera`). If its `minimumFocusDistance` is -1 or above about 60 mm, take `.builtInWideAngleCamera`.
2. Session preset `.photo`; leave the zoom at 1.0. On the 15 Pro another zoom was accepted without a word and then **ended the app** at the photo.
3. In `availableRawPhotoPixelFormatTypes` pick one for which `isBayerRAWPixelFormat` is true. Leave ProRAW switched off.
4. `setFocusModeLocked(lensPosition:)` after one autofocus, and `setExposureModeCustom(duration:iso:)` with the lowest ISO.
5. `AVCapturePhotoBracketSettings` with that raw format and three to six `AVCaptureManualExposureBracketedStillImageSettings`, no more than `maxBracketedCapturePhotoCount`. Set `photoQualityPrioritization` to `.speed`. `setPreparedPhotoSettingsArray` beforehand, so that the first press isn't slow.
6. In the callback read `photo.pixelBuffer`: bare numbers in memory. Or `fileDataRepresentation()`: the bytes of a `.dng`, to keep only when the user asks. Never call the photo library, and the app needs no permission for it.
7. Tell the reader for each photo: which colour is first (it differs between cameras), the dark level, where the picture begins in the buffer, the time and the ISO.

**The smallest first step** is a screen that prints, for each camera of the phone: the raw formats, the nearest focus, the largest burst, the lowest ISO and the longest time. It would replace most of the "middle" above by facts, phone by phone.

## Traps

Measured by others on one 15 Pro unless said otherwise. [4, 13]

- **48 joined to 12.** The fine pixels of the 48-megapixel cameras never reach the app as plain raw. What `../nearer/close.py` calls `crop` (the middle of a 48-megapixel 0.5x photo) can be had only as ProRAW or an ordinary photo.
  With plain raw all these phones are its `wide` camera: 12 megapixels, the code large, its corners far out.
- **The corners are very dark.** The phone brightens them in an ordinary photo; in plain raw it leaves this to the reader and writes down how. In the corners of the 0.5x photo the light is **7.4** times weaker, in those of the main camera 4.2 times (computed from the numbers in the file).
  At the corner of our code: 3.9 times when the code fills the photo, 2.1 from a little further back. Our pretend 0.5x camera takes 2.4 and 1.7. **So our pretend raw photos are too kind there: the noise in the code's corners should be about 1.3 and 1.1 times what we gave it.** Those numbers were written for photos of any distance; near ones may differ. Another app maker saw the correction change between iOS 26 and iOS 27.
- **Colours tinted towards the sides.** On a 17 Pro Max red and blue were 1.5 times too strong against green at the sides of the telephoto photo, uncorrected. Not measured for 0.5x. The known cells must be used place by place, not once for the whole photo.
- **The bend of the wide lens is left in.** Apple says raw is never straightened. The file carries a recipe for the 0.5x camera, but the published copy of it is not complete enough to work out how strong the bend is.
- **Black isn't zero.** Dark is 528 on each camera, not 0. The file says that white is 4095, but the main camera stopped at 3567. A white that has burned out can't be told by the file's word.
- **A rim of nothing.** The stored picture is 4224 wide with 4032 of real picture; on the 0.5x camera it starts at column 96. The rest is empty.
- **The colour order differs.** The main camera begins with blue, the 0.5x and telephoto cameras with red.
- **Raw red isn't our red.** The filters overlap: a pure red cell also lights the green photosites. The phone's ordinary photo undoes this; a raw reader must learn it from the known cells. Undoing it makes noise a little stronger. (Common knowledge of cameras; the file carries the table for it.)
- **Fewer red and blue samples.** Only one photosite in four is red and one in four blue. Computed for a laptop screen: from 5.5 cm at 0.5x a cell covers 6.5 x 6.5 photosites, so about 11 red, 21 green, 11 blue. At 1x from 20 cm it is only 2.5 red and 2.5 blue. Raw gives back what the smoothing took; it does not give more light.
- **Photosites used for focusing.** Taken apart by a chip laboratory: on the 13 Pro and 14 Pro some photosites of the 0.5x and main cameras are half covered by metal to measure focus, and on the 14 Pro each photosite is split in two as well. Apple says "100% Focus Pixels" of some cameras, "Hybrid Focus Pixels" of others. A half-covered photosite is darker than its neighbours. Whether the phone mends them before handing out plain raw: **not found**.
- **One tiny lens over four photosites.** Said of the 18 Pro Max's sensor ("four shared pixels"), not clearly of a lens. It matters little: what an app gets is the sum of the four.
- **High ISO is empty.** Above 8 to 9 times the lowest ISO the phone only multiplies the numbers.
- **White balance does nothing to the numbers.** It is only a note in the file.
- **A broken picture is possible.** On a 17 Pro makers of an app saw a light band at the left of plain raw telephoto photos.
- **A newer road, not bare.** 17 Pro and 18 Pro can stream 12-megapixel sensor pictures as video (ProRes RAW), 60 a second. One app maker found them already cleaned across time, softer, and with white balance applied. Not a replacement.

## A road worth a trial: 1x on the 12 and 13 Pro families

Not asked for, but it falls out of the numbers. Apple says that the main camera of the 12 Pro focuses from 12 cm and that of the 12 Pro Max from 15 cm; the 13 Pro's does from 15 cm. Computed: that is 5.7 and 4.6 raw pixels to a cell of a laptop screen, against 3.2 from 20 cm on the 14 Pro and later.
The code then sits in the calm middle of a better lens. Not simulated here.

## Not found

- A plain raw photo from an iPhone's 0.5x camera taken at 2 to 6 cm, or anyone who measured one: sharpness, dark corners, colour tint.
- Any measurement of how much fine colour ProRAW loses.
- How many raw photos in one go on any phone but the 15 Pro. Apple gives no list.
- Anyone who opened a plain raw file from the 0.5x camera of a 16, 16 Pro, 17, 18 Pro or Duo and wrote down its size. The table rests on Apple's rule and Adobe's list of cameras.
- The nearest focus of the main camera of the 12, 13, 14, 16, 16e, 17, 17e, 18 Pro and Duo.
- Whether focusing photosites are mended in plain raw, and whether anything else is done to the numbers. Apple says "minimally processed", not "untouched".
- Whether Bayer Cam, Truly Simple and the others hold up at 5 cm. Their pages show no close-up in raw.
- Pages that refused an automatic reader were left alone: Apple's developer forum, a help page of ProCamera, a photo trade site and two Apple support pages. Of the forum only what others quote is used.

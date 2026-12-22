# Photos of the test picture

Real photos of `../chart/chart.html`, taken with a real iPhone from a real screen, and what `../chart/check.py` measured from each. This is the only place in `research/` where a number can be called **measured**.

There are no photos yet. Everything the checker has read so far was a pretend photo (`../chart/results/v2/selftest.txt`). What the model expects of rows 1 to 3 below was written down before any photo was taken, in `../chart/results/v2/expect.txt`.

The first thing to look at in the first real result is its "Sharpness" line. The model has assumed a blur of 1.5 camera pixels. The one real result so far, a phone only just reading dense codes, looks more like 3.5, and that difference is worth a factor of three to five in what a picture holds (E19 in `../log.md`).

## What one session looks like

```
research/photos/
  2026-12-23-macbook-air-13/     the day, then the screen
    notes.md                     what was photographed and how (template below)
    IMG_0412.HEIC ...            the photos, exactly as the phone saved them
    checked/                     what check.py wrote for each photo
```

Photos are never edited, cropped, renamed or re-saved. A second look at the same screen on another day is a new folder.

## Before the first photo

1. **Turn off the place.** This repository is public, and an iPhone writes where each photo was taken into the file. On the iPhone: Settings › Privacy & Security › Location Services › Camera › Never. Turn it back on afterwards if you use it.
2. **Clear what is around the screen.** The picture fills about a third of the photo. The rest shows the screen's edge and whatever is next to it.
3. **Open the page** on the screen you will photograph: `research/chart/chart.html`, straight from the folder. It needs no network. The page was tested in Chromium, which Chrome is built on. Safari should do the same, and the grey squares in step 5 tell you whether it did.
4. **Set the screen.** Wipe it. Brightness all the way up. True Tone and Night Shift off (System Settings › Displays). Plug the laptop in so it doesn't dim. Browser zoom at 100% (Command 0).
5. **Read what the page says about the screen.** Under "This screen" it says how many screen pixels it has for each page pixel and warns when the Mac is re-scaling what it draws. Then look at the four grey squares: on a screen that draws exact pixels all four look the same flat grey.

## Taking the photos

1. On the page choose the shape and the cells (table below) and press **Show the picture**. It fills the screen on white.
2. Dim the room, or turn so that no lamp or window reflects in the screen.
3. Use the ordinary Camera app at **1×**. Flash off, Live Photo off. Hold the phone parallel to the screen, facing the picture square on, and move in until the picture is as big as it gets while still sharp: about a hand's length away, 15 to 20 cm. Keep the whole picture in the photo, with some of the white around it. If a small flower appears, the phone has switched to its close-up lens: tap the flower to switch that off, or back away a little. The pictures with bigger cells (row 2) are twice as wide on the screen, so for those back away until the whole picture is in the photo.
4. Tap the picture to focus. If the white looks washed out, drag the little sun beside the focus box down a bit.
5. Take **three photos**. Then, if the Camera shows a **2×** button, three more at 2×. Don't use the zoom wheel in between.
6. Press Esc on the computer to come back, choose the next row, and repeat.

The four corner marks in the picture tell the checker which picture it is, which way up, and what the page said about the screen. So there is nothing to write down for each photo, and photos can be in any order.

### What to photograph, most useful first

| | Screen | On the page | Photos | What it answers |
|---|---|---|---|---|
| 1 | The Mac as it normally is | Square · One to a page pixel | 3 at 1×, 3 at 2× | The main question, for this Mac as most people have it: what a picture 375 pixels wide holds when its cells are as small as a page normally draws |
| 2 | The same | Square · Three page pixels to a cell, then Square · Two page pixels to a cell | 3 of each at 1× | What bigger cells carry. Three is the size at which a real iPhone has read a dense code at 8 strengths of each colour, and two the size at which it missed one (E17 in `../log.md`). The checker says how many bits such a cell really carried, so this shows how much the dense codes leave unused, and whether smaller cells with fewer colours hold more. |
| 3 | The Mac at the exact setting the page names (System Settings › Displays) | Square · One to a page pixel | 3 + 3 | What the Mac's re-scaling costs. In the model it costs a third of what the screen can carry (`../chart/results/v2/rescale.txt`), and the model guesses how a Mac does it. |
| 4 | The Mac as it normally is | Tall · One to a page pixel | 3 + 3 | Whether a taller code needs as few colours as the simulation says |
| 5 | The exact setting | Square · One to a real screen pixel | 3 at 2× | The finest this screen can show. Needs the sharpest photo the phone can take. |
| 6 | Rows 1 to 3 again | The same | 3 RAW each | What the sensor saw before the phone tidied the picture |
| 7 | Another screen: a desk monitor, a second phone | Square · One to a page pixel | 3 | Whether the answer is about this Mac or about screens |

**Row 1 alone gives the first real number, and rows 1 and 2 together are the most useful half hour.** Everything after them is worth having and none of it is needed to start.

On a 13-inch laptop the two pictures of row 2 only fit as squares, and the page says so if one doesn't fit.

Row 6 needs RAW files. On an iPhone Pro: Settings › Camera › Formats, turn on ProRAW (12 MP if it asks), then tap RAW in the Camera. On other iPhones a camera app that saves RAW (DNG) does it. The checker may not open a RAW file saved with JPEG XL compression. If it can't, it says so and the ordinary photo still counts.

If the Camera offers 48 MP photos (HEIF Max), three of row 1 that way are worth having too. More camera pixels to a cell is the one thing the simulation says matters most.

For row 7 with a second phone as the screen, the phone has to load the page from somewhere. From `research/chart/` on the Mac, run `python3 -m http.server 8000`, then on the phone open `http://<the Mac's name>.local:8000/chart.html` on the same Wi-Fi. The page has not been tried on a phone yet.

## Getting them here whole

Chat apps and some ways of sharing shrink photos or turn them into JPEGs, and a shrunk photo measures the shrinking.

1. AirDrop the photos to the Mac, or use a cable with **Keep Originals** chosen under Transfer to Mac or PC in the iPhone's Photos settings.
2. Put them in a new folder here, named as above, and add `notes.md`:

   ```markdown
   # (the day), (the screen)

   - Screen: (maker, model, size, year). Brightness: . True Tone: . Night Shift: .
   - Display settings used: (what the page said the screen was, for each)
   - Browser:
   - Phone: (model, iOS version). Camera app: . RAW app, if any:
   - Room:
   - Rows photographed:
   - Anything odd:
   ```

3. Check the files before they go anywhere public. This is quick, and it reads only whether a place is there, never the place:

   ```bash
   python3 research/chart/check.py --facts research/photos/2026-12-23-macbook-air-13/*
   ```

   It lists each file's size, camera and exposure, so a shrunk or converted photo shows up at once. It fails if any file says where it was taken. One way to take the place out and change nothing else is `exiftool -gps:all= -overwrite_original FILE` (`brew install exiftool`). Don't do it by re-saving the photo in Preview or Photos: that compresses the photo again.
4. Commit the folder and push it, or tell Claude it is there.

Setting up Python for step 3 is in `../chart/README.md`. If you'd rather not, leave step 3 out, make sure of step 1 of "Before the first photo", and Claude runs the checker in its own session.

Size: an ordinary iPhone photo is 2 to 5 MB, a 48 MP one up to 10 MB, a RAW file 12 to 75 MB. GitHub refuses files over 100 MB. The repository is about 50 MB today, so a few sessions of ordinary photos are fine and a habit of RAW files is not. If this folder grows past a few hundred MB, the originals should move to their own repository and this folder keep the results.

## Checking them

```bash
python3 research/chart/check.py research/photos/2026-12-23-macbook-air-13/IMG_* \
  --out research/photos/2026-12-23-macbook-air-13/checked
```

About a minute a photo. For each one it writes three files into `checked/`: a few plain lines (`.check.txt`), every number (`.check.json`), and a picture of the photo straightened beside what was shown and where the reading went wrong (`.check.png`). How to read them is in `../chart/README.md`.

A photo the checker can't read is still worth keeping. It says why it failed, and the script has only ever met pretend photos, so the first real ones may well find something it gets wrong.

## Afterwards

Each session gets an entry in `../log.md` marked **measured**, with the screen, the phone, the bits a cell for each kind of cell, and the files. The "not known" row in `../README.md`'s table of where things stand changes only then.

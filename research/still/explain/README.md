# What went wrong with this photo?

`explain.py` looks at one photo of a code on `../show.html` and says in plain words what the phone, the hand and the screen did to it: whether the code is there and whole, how soft and how grainy the photo is in each part, what is blown out, what lies in front of the code, where the bits were lost, and what to change in the next photo. It is meant above all for a photo that `../nearer/read.py` could not read.

**Tested on pretend photos only.** There is no real photo of these codes yet. What was set and what the tool measured is in `results.txt`. A second person's try at misleading it is in `check/results.txt`: the measurements held, the verdict was right on 6 photos of 13. The verdict was then rewritten, and what it said of new photos is in `results-2.txt`: it named the true fault of all 15, and in two of the 15 answers something else was amiss. Two more photos were then made to try answers that none of the 15 had called for, and the tool was wrong on both; that has been mended since. That is a kinder test than the second person's: the same hand made the tool and the photos, and the kinds of fault were known beforehand.

From this folder's parent, `research/still`:

```bash
python3 explain/explain.py photo.heic                       # about a minute a photo
python3 explain/explain.py a.heic b.heic --json out.json    # everything it measured, too
python3 explain/explain.py photo.heic --read                # also runs nearer/read.py: 2 minutes more, or many if it struggles
python3 explain/explain.py photo.heic --failed              # you ran the reader already, and it was not read
python3 explain/explain.py photo.heic --corners 890,300,3150,430,3020,2560,900,2560
```

Use `--failed` (or `--read`) for a photo that was not read. The tool then never says that all is well: it names the nearest cause as a guess, or says where something is that it can't name.

`--corners` is for a code that you can see and the tool can't find. Give its four corners in camera pixels from the photo's top left, going round. About ten pixels off is fine, and they may lie outside the photo.

## How it can tell

The page's bytes are made from seed 1, so the true colour of every cell is known. The tool takes the pictures out of `show.html`, finds where every cell lies in the photo, and in 25 places works out which blur, which mix of colours and which grain turn the true cells into the camera pixels that are there. The steps are at the top of `explain.py`.

It uses the truth to measure, never to claim that a photo can be read. It says "read" only if `nearer/read.py`, which is not told the truth, gave the bytes back (`--read`).

## How it comes to a verdict

In this order:

1. **Can the reader find the code?** The reader's own finder (`../nearer/front.py`, as `../nearer/read.py` uses it) is run on the photo and told nothing. If it doesn't find the code, or its known cells agree badly, that comes first, whatever the bits say, with the likeliest reason and the edges that can't be seen. In the JSON: `reader_finds`, and `frame_found`, which is true only if one of the frames it found lies on the code.
2. **Is it the page's code?** If the finder's known cells agree but the true cells don't, it is the same kind of code with other bytes than the page's. The tool says so, and can measure nothing more.
3. **Does something lie in front of it?** The picture is cut into 25 x 25 blocks. For each, the tool works out how much light there is, and how much of the difference between the cells is left, against what the blocks round about lead one to expect. A smooth surface through all of them stands for the lens and the slant. What stands off it is named by what it does to the light:

   | Light | Difference between the cells | Name |
   |---|---|---|
   | more | any | a lamp or a window mirrored in the screen |
   | as expected | less | finger marks or grease |
   | less, or as expected | hardly any | something in front of the code, such as a finger |
   | less | kept | a darker patch of the screen |
   | anything else | | something I can't name |

   It says where, in words, as the code stands in the photo ("the top right corner"). The bits and the softness of 25 parts are compared too, and a part that carries much less than the others lead one to expect is reported even if nothing above explains it.
4. **Is anything past its limit?** Too far, soft, shaken, blown out, grainy and so on, as before. Several can be named together, because one hides another: a smear hides what is blown out. The advice fits all of them, so a photo that is too bright is never told to use a brighter screen. A small file whose code fills enough of the photo was made smaller by an app, and the tool asks for the original.

## How to read what it says

- **Bits carried.** Two numbers. The first judges each cell by itself. The second is what it would be if the colours of the cells around it were known. The reader judges cells together, but has to learn the camera from the known cells alone: it came out between the two once (0.83, where the tool said 0.65 to 0.93) and under the first once (0.32, where it said 0.36 to 0.71). Both numbers are learnt from the true colours of about eight times as many cells as the reader has, so the first is a little high: 0.02 to 0.04 above the reader's own first count on three photos (`check/results.txt`). p100 needs 0.67.
- **Soft.** How far a point of light spreads, in camera pixels, along the worst direction and across it. If it is longer the same way in every part, that is the hand. If it grows towards the corners, that is the lens.
- **Grain.** What is left over once blur and colour are accounted for, as a share of white. Saving the photo leaves about 0.05 by itself.
- **How sure.** "Sure", "likely", "a guess", or "not sure at all" when it can't tell. The limits it goes by are quoted from the log, and all of them come from pretend photos.
- **A pretend photo like this one.** The settings with which `../nearer/close.py` makes a photo with the same flaws, so that trials can be run with a real camera's numbers.

## Before a photo is committed

The tool says whether the file holds a position, never which, and says it before the photo is opened. If the file's name itself looks like a position, the photo is called "photo 1" and so on. `../../chart/place.py` is the check that counts, and it doesn't look at names.

A file that can't be opened is reported in a line, and the next photo is looked at.

## What it can't do

- **Without `--read` the verdict is a forecast.** The two numbers of bits are far apart when a photo is soft, shaken or far, and the reader has come out between them and also a little below. The first number alone is too gloomy: a photo with a smear of 19 camera pixels carried 0.65 by that count, and the reader read it.
- **It has never seen a real photo.** The limits for "too soft", "too dark" and the rest were set with the same pretend photos it was then tested on. Only the ones from `../other-camera/camera.py`, a camera someone else wrote, are a small check from outside. Expect to move the limits after the first real photo.
- **Something it has no name for.** That answer was tried on one photo, with strong grain in one patch. At first the tool called it grease; a rule now tells the two apart. There will be other things that it calls by the wrong name.
- **A rougher screen or phone.** In pretend photos the light is so smooth that a block of cells is within 2 or 3% of its surroundings where nothing is wrong. With the second pretend camera it was up to 13% in one corner, just too few blocks to be reported. A real phone evens out light by itself, and a real screen has spots. If the tool sees things that aren't there, the limits in `in_front` (10% of the light, 13% of the difference between the cells) are too low.
- **A little shake.** A smear under 3 camera pixels looks like a lens that is softer one way.
- **Where shake becomes too much.** The log only knows shaken photos that were read. The limit here is set above the worst of them and is a guess.
- **A little too bright.** It sees clipping by the brightest cells coming out alike. White that has only just reached the top is not called blown. The share of pixels at the very top of the scale is printed too, but says little by itself: it was 0% in the photo that was blown the most, whose white came out flat a little below the top.
- **Slow bands.** Bands more than about half the photo's height apart are taken for light falling off, and weak ones (under 2% from dark to bright) are not reported, nor any in a photo with a smear of more than 6 camera pixels, which leaves stripes of its own. One strong case was tried.
- **The phone repainting small colours.** It compares small steps between cells with big ones, and has met only one invented kind of repainting. Nothing in the log says how much of that a code stands, so the verdict is never more than "a guess".
- **What lies in front, if it is big or faint.** The surroundings are the measure, so something that covers a third of the code or more is only reported as uneven light, without a place, and something that changes the light by less than about 10% or the difference between the cells by less than about 13%, isn't seen. Neither is a dirty lens that spreads the light alike everywhere: that comes out as softness.
- **What it was.** It names things by what they do to the light. A grey window over the code does the same as a finger, and a wet spot the same as a greasy one.
- **Whether such a photo is still read.** The bits say how much is left on the whole. The reader isn't told that a part is spoilt and may be misled by it.
- **Codes other than p100.** One photo each of k100 (by the first version only) and four200 was tried, and the right code was named. m and two100 have not been tried. For the finer codes, with 750 cells a side, no bits are counted. `--read` knows p100 alone, and `../nearer/close.py` doesn't know the finer codes, so no pretend photo is suggested for them.
- **Finding a code whose frame can't be seen.** It looks for sizes from 2.2 to 12 camera pixels to a cell, turned by up to 15 degrees from upright, sideways or upside down, and gives up after a minute of its own computing. A match counts only if the true cells round about are there too. Then it says so and asks for `--corners`.

## Files

| File | What it is |
|---|---|
| `explain.py` | The tool |
| `pretend_page.py` | Makes the first pretend photos it was tested on, and the table |
| `results.txt` | Set against measured, for every one of them. From the first version |
| `check/` | Someone else's try at misleading the first version, and what came of it |
| `photos2.py` | Makes the pretend photos for the mended verdict: lamps, fingers and grease in other places and sizes |
| `results-2.txt` | What the mended tool said of them |
| `check-2/` | Someone else's second try at misleading it, and what was mended after that |

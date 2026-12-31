# Two ideas for soft colour, worked out and put away

**Computed, nothing simulated or measured.** One cell by itself, no neighbours, no photo. The noise is small along brightness and large along the two colour differences, as in a photo whose colour is softer than its brightness.

The check of the 2× button (`../zoom/check/`) showed that soft colour is what stops a code first. Two ideas came from that. Neither is worth building.

1. **Judge red, green and blue of a cell together, all 512 mixtures at once.** The reader judges each colour by itself and passes on what it learnt until nothing changes. If the errors of the three go together, judging them together could know more. It does not: over the whole way from the first look to the last, the two differ by 0.021 of the bits at most in the 16 cases, and mostly by less than 0.005, which is no more than the sums themselves are rough by (`area.py`, `area.txt`). So the reader loses nothing there.
2. **Choose other colours.** The best mixture of colours for such noise was worked out on a grid of the whole colour cube and set beside p100 (8, 8 and 8 strengths) and k100 (4 red, 16 green, 4 blue) (`shape.py`, `shape.txt`). The best is 0.1 to 0.5 bits a cell better than p100 and 0 to 0.3 better than k100. The code needs 6.0 bits a cell. Where colour is soft, k100 is 0.1 to 0.2 better than p100, which costs nothing.

So the code and the reader are close to what such a photo can give. What is left to gain is in the photo: nearer, raw, or more than one.

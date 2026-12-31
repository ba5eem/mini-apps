"""../focus/talk.py with one more way of judging: glass.py, when the photo shows a screen that shrinks the page.

It is tried when a repeat stands out, and used if the known cells do not say it is worse.  On a screen that draws the page
exactly nothing here is used, and the reader is the one in ../focus/.
"""
import importlib.util, os, sys
import numpy as np
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'focus')
if F not in sys.path:
    sys.path.append(F)                                      # field.py is there
_spec = importlib.util.spec_from_file_location('focus_talk', os.path.join(F, 'talk.py'))
focus_talk = importlib.util.module_from_spec(_spec)
sys.modules['focus_talk'] = focus_talk
_spec.loader.exec_module(focus_talk)
squeeze, find_phase, two_halves, windows = focus_talk.squeeze, focus_talk.find_phase, focus_talk.two_halves, focus_talk.windows


class Talk(focus_talk.Talk):
    ROUNDS = int(os.environ.get('ROUNDS', 7))               # of glass.py, before the error-correcting code is asked

    def __init__(self, photos, lay, T, say):
        self.readers, self.repeats = photos, []

        def noted(*a):
            self.repeats.append(find_phase(*a))
            return self.repeats[-1]
        focus_talk.find_phase = noted                       # a faint repeat is worth a trial: the known cells say if it was one
        super().__init__(photos, lay, T, say)

    def together(self, say):
        same = sorted(p for p in self.phase if p) or sorted(f for f, far in self.repeats if far > 1.8)
        if not same:
            return super().together(say)
        import glass
        self.alone, old = self.first, self.score(self.first)
        x = self.levels(self.first)
        v, p = self.spread(self.first, x), glass.chances_of(self.first, self.lay)
        say(f'the known cells carry {old:.3f} of their bits, judged one by one')
        self.grid, _ = glass.choose(self.readers, self.lay, self.Z, x, v, p, same[len(same) // 2], self.score, say)
        f = glass.Glass(self.lay, self.Z, self.readers, self.grid)
        f.start(x, v, p)
        best = 0
        for r in range(self.ROUNDS):
            cells = f.round()
            now = self.score(cells)
            say(f'judged through the real pixels: {now:.4f}, spreads off by {f.scale.round(1).tolist()}')
            stuck, best = r > 2 and now < best + 0.001, max(best, now)
            if stuck or now > self.lay.rate + 0.06:         # getting nowhere by itself, or plenty
                break
            if r < self.ROUNDS - 1:
                f.pass_on()
                if r == 1:                                  # the guesses are better now, so the screen can be made out better
                    better = glass.again(self.readers, self.lay, self.Z, f, self.score, say)
                    if better:
                        f.move(better)
        if best > old + 0.005:
            self.field, self.first = f, cells
        else:
            say('no better than one by one: left')
            super().together(say)

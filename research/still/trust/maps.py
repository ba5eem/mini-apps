"""Two fairer votes about the map, for ../reader/places.py.  A part of read.py.

  net     what the net was judged by were known cells that had helped to make the map underneath it.  What the other cells wanted was then away from where the
          judges had pulled the map, and the vote was a no before it started.  Now the smooth map underneath is fitted anew without the judges, for the old map
          and for the new one alike, and each part keeps the net that was made without it.
  settled the two times that the map is moved by guesses had no vote at all.  Now the known cells say whether they fit the better for it.  The map of before
          forgets them first, or it would always win: it was made by them.

OFF="net settled" in the environment leaves them out.
"""
import os
import sys
import numpy as np
places = sys.modules['places']
frame, FOLDS, LOOSE = places.frame, places.FOLDS, places.LOOSE
OFF = os.environ.get('OFF', '').split()


class Known(places.Known):
    apart = None                                                        # how far each part's own net is from the one of all, at the known cells

    def __init__(self, reader, lay):
        super().__init__(reader, lay)
        reader.known = self

    def without(self, pl):
        """For each part: who is in it, what the known cells leave over on this map after its smooth part was fitted anew without them, and the slopes."""
        P = frame.terms(self.a, self.b, pl.order)
        for h in range(FOLDS):
            q = self.part == h
            res, G = self.slopes(pl, ~q)
            if self.apart is not None:
                res = res - np.einsum('ncpk,nk->nc', G, self.apart[h])
            d = self.surface(res, G, ~q, pl.order)
            yield q, res - np.einsum('ncpk,pkm,nm->nc', G, d, P, optimize=True), G

    def surfaces_without(self, pl, order, apart=None):
        self.apart = apart
        return super().surfaces_without(pl, order, apart)

    def follow_net(self, pl, rounds=4):
        if 'net' in OFF:
            return super().follow_net(pl, rounds)
        for r in range(rounds):
            parts = [(q, res, G, *self.sums(res, G, ~q)) for q, res, G in self.without(pl)]
            old, all_ = np.empty(len(self.u)), np.ones(len(self.u), bool)
            for q, res, *_ in parts:
                old[q] = self.size(res[q])
            tried = []
            for loose in LOOSE:
                nets, new = [self.net(AA, Ab, loose) for *_, AA, Ab in parts], np.empty(len(self.u))
                for (q, res, G, *_), d in zip(parts, nets):
                    new[q] = self.size(res[q] - self.shifted(G[q], self.B[q], d))
                tried.append((new.mean(), loose, nets, new))
            _, loose, nets, new = min(tried, key=lambda t: t[0])
            d = self.net(*self.sums(*self.slopes(pl, all_), all_), loose)
            moved = np.sqrt(((self.B @ d.reshape(2, -1).T) ** 2).sum(1).mean())
            if not self.better(f'net, loose {loose}, moved {moved:.4f} cells', old, new):
                break
            pl = pl.copy(d)
            gone = self.apart or [0] * FOLDS
            self.apart = [a + self.B @ (n - d).reshape(2, -1).T for a, n in zip(gone, nets)]
            if moved < .004:
                break
        return pl

    def settled(self, old, new, T, sure):
        """After the map was moved by guesses: is it better?"""
        if 'settled' in OFF:
            return True
        self.img, self.seen = self.rd.img, [None]
        self.guesses(T, sure)
        was, now = np.empty(len(self.u)), np.empty(len(self.u))
        for q, res, _ in self.without(old):
            was[q] = self.size(res[q])
        for h in range(FOLDS):
            q = self.part == h
            now[q] = self.size(self.slopes(new, ~q)[0][q])
        self.seen = [None]
        return self.better('moved by the guesses', was, now, 0.0)

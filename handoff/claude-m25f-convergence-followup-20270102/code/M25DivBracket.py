"""SPE M-25f follow-up (research switch, default OFF): SPE_M25F_DIVBRACKET=1.

Solver only.  The bank dividend limit is one unknown g of the yearly fixed point g = F(g), where
F(g) = min(rule limit, own cash(g)).  While the bank can still pay every claim, F(g) = g + constant, so the
generic step only creeps along a flat segment.  When that is detected, the same equation is solved for this
one unknown by bracketing; the other unknowns keep the ordinary accelerated step.  Tolerances, iteration
ceiling, convergence test and model equations are unchanged, and nothing is accepted that the existing
convergence test does not accept."""
import numpy as np
from Finance import FixedPointStep

START = 100      # the ordinary step is left alone until well past the usual 60-70 iterations
WINDOW = 10      # the residual of g must stay positive, above tolerance and constant (1 %) this long
FIRST_WIDTH = .05  # trillion yen; only sets how the upper end of the bracket is searched


class DividendBracket:
    def __init__(self, index, tol):
        self.k, self.tol = index, tol
        self.reset()

    def reset(self):
        self.recent, self.active = [], False

    def step(self, i, guess, errors):
        """Next trial vector, or None while the ordinary step applies."""
        r = float(errors[self.k])
        if not self.active:
            self.recent = (self.recent + [r])[-WINDOW:]
            if not (i >= START and len(self.recent) == WINDOW and min(self.recent) > self.tol
                    and max(self.recent) - min(self.recent) <= .01 * min(self.recent)):
                return None
            self.active, self.value = True, float(guess[self.k])
            self.lower, self.upper, self.width = None, [], FIRST_WIDTH
            self.rest = FixedPointStep()
        x = np.asarray(guess, dtype=float)
        others = np.delete(np.asarray(errors, dtype=float), self.k)
        # Only a residual measured with the other unknowns settled may move the bracket.
        if abs(r) > self.tol and np.max(np.abs(others)) <= max(self.tol, .01 * abs(r)):
            g = float(x[self.k])
            if r > 0:
                self.lower = g if self.lower is None else max(self.lower, g)
                self.upper = [p for p in self.upper if p[0] > g]
            else:
                self.upper = (self.upper + [(g, r)])[-2:]
            self.value = self.next_value()
            self.rest = FixedPointStep()
        return np.insert(np.asarray(self.rest.update(np.delete(x, self.k), others)), self.k, self.value).tolist()

    def next_value(self):
        if not self.upper:
            value = self.lower + self.width
            self.width *= 2.
            return value
        top = min(p[0] for p in self.upper)
        low = top - self.width if self.lower is None else self.lower
        if len(self.upper) == 2 and self.upper[0][1] != self.upper[1][1]:
            (g1, r1), (g2, r2) = self.upper       # both on the sloped side: secant
            root = g2 - r2 * (g2 - g1) / (r2 - r1)
            if low < root < top:
                return root
        return .5 * (low + top)

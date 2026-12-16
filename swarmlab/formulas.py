"""Fresh integer tasks for the Python track. The first two cases are public."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Formula:
    instruction: str
    cases: tuple[tuple[int, int], ...]

    @property
    def examples(self):
        return self.cases[:2]

    @property
    def hidden(self):
        return self.cases[2:]


TASKS = {
    "parking": Formula(
        "Parking minutes x >= 0. The first 15 minutes are free. Charge 250 cents per "
        "started hour after that, capped at 1200 cents. Return cents.",
        ((10, 0), (76, 500), (15, 0), (16, 250), (75, 250), (255, 1000), (256, 1200))),
    "backoff": Formula(
        "For retry index x >= 0 return 3 seconds times 2 to the power x, capped at 90 seconds.",
        ((0, 3), (3, 24), (1, 6), (4, 48), (5, 90), (6, 90), (12, 90))),
    "commission": Formula(
        "Sales x in whole dollars, nonnegative. Earn 4 percent on the first 800 dollars "
        "and 7 percent on the rest. Return total commission in cents.",
        ((100, 400), (900, 3900), (0, 0), (799, 3196), (800, 3200), (801, 3207), (1500, 8100))),
    "batches": Formula(
        "Pack x >= 0 samples into boxes of 12. Each nonempty shipment needs one "
        "additional empty box. Return number of boxes shipped.",
        ((0, 0), (13, 3), (1, 2), (11, 2), (12, 2), (24, 3), (121, 12))),
    "timezone": Formula(
        "x is a signed minute offset from midnight. Return the hour of day on a "
        "24-hour clock after adding 330 minutes, wrapping across days.",
        ((0, 5), (1200, 1), (-331, 23), (-330, 0), (29, 5), (30, 6), (2550, 0))),
    "discount": Formula(
        "x is a nonnegative price in cents. For x >= 2000 subtract 15 percent of x "
        "rounded down to whole cents, with discount capped at 500 cents. Return price paid.",
        ((1000, 1000), (3000, 2550), (1999, 1999), (2000, 1700), (2001, 1701),
         (3333, 2834), (5000, 4500))),
    "heartbeat": Formula(
        "Return seconds until the next strictly later multiple of 45 seconds, "
        "given elapsed seconds x >= 0.",
        ((10, 35), (50, 40), (0, 45), (44, 1), (45, 45), (89, 1), (180, 45))),
    "slices": Formula(
        "x is the nonnegative number of guests. Each needs 3 slices. Order whole "
        "8-slice pizzas, plus one extra pizza for every complete group of 10 guests.",
        ((4, 2), (12, 6), (0, 0), (8, 3), (9, 4), (10, 5), (20, 10))),
}

"""Offline rounding checks on printed inputs transcribed from atlas_extra_pairs.PAIRS."""
from fractions import Fraction

from scripts.atlas_extra_pairs import PAIRS
from scripts.research_reconcile import interval


def difference(left, right, factor=1):
    if factor < 0:
        raise ValueError("Use a nonnegative multiplier")
    low, high = interval(left)
    lo, hi = interval(right)
    return low - factor * hi, high - factor * lo


def reverses(a, b):
    """Strictly opposite signs even under independent half-unit rounding."""
    return a[1] < 0 < b[0] or b[1] < 0 < a[0]


def corroborate(bounds, printed_delta):
    a,b = interval(printed_delta)
    lo,hi = max(a,bounds[0]), min(b,bounds[1])
    return (lo,hi) if lo <= hi else None


def upside(price):
    a, b = interval("31.00")
    lo, hi = interval(price)
    return 100 * (a / hi - 1), 100 * (b / lo - 1)


def stress():
    return {
        "Personalis": (difference("640","639"), difference("-91","-107")),
        "ReNew": (difference("4.1","4.1"), difference("2520","2517")),
        "WideOpenWest": (difference("45.0","40.7"), difference("45.0","45.5")),
        "Baldwin": (upside("30.68"), upside("30.26")),
        "Sapiens": (difference("1463","1431"), difference("1519","1487")),
        "Mister Car Wash": (difference("1052","1053"), difference("1057","1053")),
        "European Wax Center": (difference("107","96"), difference("96","107",Fraction(1,2))),
        "TELUS International": (difference("5.6","6.6"), difference("5.6","5.1")),
    }


if __name__ == '__main__':
    for (name, (a, b)), (left, right, *_) in zip(stress().items(), PAIRS, strict=True):
        print(name, left, right, *[(float(lo),float(hi)) for lo,hi in [a,b]], reverses(a,b))

    a,b = stress()['Mister Car Wash']
    print('Mister Car Wash with printed deltas', corroborate(a,'-1'), corroborate(b,'4'))

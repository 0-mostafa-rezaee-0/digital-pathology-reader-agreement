"""A small random number generator that gives the same numbers in Python and in the browser.

It is mulberry32. Each draw depends only on the seed and the position of the draw, so a whole array
can be made at once. It is good enough for resampling and must not be used for secrets.
"""

import numpy as np

_MASK = np.uint64(0xFFFFFFFF)
_STEP = 0x6D2B79F5


def uniform(seed: int, count: int, start: int = 0) -> np.ndarray:
    """Return `count` numbers in [0, 1), beginning at draw number `start`."""
    position = np.arange(start + 1, start + count + 1, dtype=np.uint64)
    t = (np.uint64(seed % 2**32) + position * np.uint64(_STEP)) & _MASK
    t = ((t ^ (t >> np.uint64(15))) * (t | np.uint64(1))) & _MASK
    t ^= (t + (((t ^ (t >> np.uint64(7))) * (t | np.uint64(61))) & _MASK)) & _MASK
    return ((t ^ (t >> np.uint64(14))) & _MASK).astype(float) / 2**32

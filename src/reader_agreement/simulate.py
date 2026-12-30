"""Invented readers with known habits. Everything made here is simulated and must be labelled so.

Each case has a hidden true value. A reader sees it with a personal shift (some people score high)
and with random error, then turns it into a category with shared cut points.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

CUTS = (-0.4, 0.4, 1.3)


@dataclass(frozen=True)
class Habit:
    shift: float = 0.0
    noise: float = 0.45
    stretch: float = 1.0


def draw_habits(rng, readers: int, shift_sd: float = 0.3, noise: float = 0.45) -> list[Habit]:
    return [Habit(shift=float(s), noise=noise) for s in rng.normal(0, shift_sd, readers)]


def hidden_values(rng, cases: int) -> np.ndarray:
    return rng.normal(0, 1, cases)


def score(rng, truth, habit: Habit, cuts=CUTS) -> np.ndarray:
    seen = habit.stretch * truth + habit.shift + rng.normal(0, habit.noise, len(truth))
    return np.searchsorted(cuts, seen).astype(float) if cuts is not None else seen


def panel(rng, truth, habits, cuts=CUTS) -> np.ndarray:
    return np.column_stack([score(rng, truth, h, cuts) for h in habits])


def people(shift_sd: float = 0.3, noise: float = 0.45) -> list[Habit]:
    """A population of readers whose shifts follow a bell curve."""
    # Averaged over people, a bell-shaped shift acts like extra noise, so one habit stands for all.
    return [Habit(noise=float(np.hypot(shift_sd, noise)))]


# Two schools: two thirds of the readers score a bit high, one third scores clearly low.
CAMPS = [Habit(shift=0.35, noise=0.35), Habit(shift=0.35, noise=0.35), Habit(-0.7, noise=0.35)]


def _shares(population, cuts):
    """Average chance of each category, for a grid of true values (categories x grid)."""
    z = np.linspace(-6, 6, 4001)
    edges = np.array([-np.inf, *cuts, np.inf])
    total = 0
    for h in population:
        total = total + np.diff(norm.cdf((edges[:, None] - h.stretch * z - h.shift) / h.noise), axis=0)
    return total / len(population), norm.pdf(z) / norm.pdf(z).sum()


def true_index(algorithm: Habit, population=None, cuts=CUTS) -> float:
    """The index that endless cases and endless readers would give this algorithm."""
    readers, weight = _shares(population or people(), cuts)
    candidate, _ = _shares([algorithm], cuts)
    return float((((candidate - readers) * readers).sum(0) * weight).sum())


def algorithm_with_index(target: float, population=None, noise: float = 0.45) -> Habit:
    """An algorithm whose only fault is a high shift, chosen so that its true index is `target`."""

    def gap(shift):
        return true_index(Habit(shift=shift, noise=noise), population) - target

    return Habit(shift=float(brentq(gap, 0.2, 3)), noise=noise)

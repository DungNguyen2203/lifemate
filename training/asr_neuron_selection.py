"""Decision rules for the preregistered single-neuron experiment (#401)."""

from __future__ import annotations

from math import comb

import numpy as np


def effect_score(errors, correct):
    if len(errors) == 0 or len(correct) == 0:
        raise ValueError("both natural errors and controls are required")
    return float(np.mean(errors) + np.mean(np.minimum(correct, 0)))


def choose_on_v(rows):
    eligible = [
        row
        for row in rows
        if row["fixed"] > row["broken"] and row["wer_pp"] <= 0.30 and row["delta_margin"] > 0
    ]
    return min(
        eligible,
        key=lambda r: (r["broken"] - r["fixed"], r["wer_pp"], r["dose"], r["side"], r["layer"], r["channel"]),
        default=None,
    )


def exact_mcnemar(fixed, broken):
    n = fixed + broken
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(fixed, broken) + 1)) / 2**n)


def matched_controls(rms, freq, unit, excluded, seed):
    rms = np.asarray(rms, dtype=float)
    freq = np.asarray(freq, dtype=float)
    dist = ((rms - rms[unit]) / max(rms.std(), 1e-9)) ** 2
    dist += ((freq - freq[unit]) / max(freq.std(), 1e-9)) ** 2
    available = [int(i) for i in np.argsort(dist, kind="stable") if i not in excluded and i != unit]
    if len(available) < 20:
        raise ValueError("insufficient matched channels")
    nearest = available[: min(80, len(available))]
    chosen = np.random.default_rng(seed).choice(nearest, size=20, replace=False).tolist()
    return sorted(chosen, key=lambda i: (abs(rms[i] - rms[unit]), dist[i], i))

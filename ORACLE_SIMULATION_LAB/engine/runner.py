"""Run an experiment spec and package the outcome as a Result."""
from __future__ import annotations

import time
from datetime import datetime

import numpy as np

from engine.experiments import KINDS
from engine.result import Result


def new_seed() -> int:
    return int(np.random.SeedSequence().entropy % (2 ** 32))


def _running(indicator: np.ndarray, points: int = 700):
    n = len(indicator)
    cum = np.cumsum(indicator, dtype=np.int64)
    idx = np.unique(np.concatenate([np.geomspace(1, n, points).astype(np.int64), [n]])) - 1
    return idx + 1, cum[idx] / (idx + 1)


def run_spec(spec: dict, seed: int | None = None) -> Result:
    kind = spec.get("kind")
    if kind not in KINDS:
        raise ValueError(f"Unknown experiment kind {kind!r}.")
    params = dict(spec.get("params", {}))
    if seed is None:
        seed = params.get("seed")
        seed = int(seed) if seed not in (None, "") else new_seed()
    rng = np.random.default_rng(seed)
    t0 = time.perf_counter()
    sim = KINDS[kind](params, rng)
    elapsed = time.perf_counter() - t0
    trials = len(sim.codes)
    counts = np.bincount(sim.codes, minlength=len(sim.categories)).astype(np.int64)
    successes = int(counts[sim.event_mask].sum())
    p_theory = sim.p_theory if sim.p_theory is not None else float(sim.theory[sim.event_mask].sum())
    rx, ry = _running(sim.event_mask[sim.codes])
    extra = dict(sim.extra)
    if extra.get("pi"):
        extra["pi_estimate"] = 4.0 * successes / trials
    return Result(kind=kind, title=sim.title, params=params, seed=seed, trials=trials, categories=sim.categories,
                  values=sim.values, counts=counts, theory=sim.theory, event=sim.event_label, successes=successes,
                  p_theory=p_theory, running_x=rx, running=ry, elapsed=elapsed, extra=extra,
                  timestamp=datetime.now().isoformat(timespec="seconds"))

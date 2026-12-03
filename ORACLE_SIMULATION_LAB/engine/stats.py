"""Statistics: moments, confidence intervals, goodness of fit, CI coverage."""
from __future__ import annotations

import numpy as np
from scipy import stats as sps

METHODS = ("Wald", "Wilson", "Clopper-Pearson")


# ---------------------------------------------------------------- moments
def distribution_moments(values, probs) -> dict:
    """Exact E[X], E[X^2], Var(X), SD(X) of a discrete distribution."""
    v = np.asarray(values, dtype=float)
    p = np.asarray(probs, dtype=float)
    if v.shape != p.shape or v.size == 0:
        raise ValueError("Values and probabilities must have the same, non-zero length.")
    if np.any(p < 0):
        raise ValueError("Probabilities cannot be negative.")
    if abs(p.sum() - 1.0) > 1e-6:
        raise ValueError(f"Probabilities must sum to 1 (they sum to {p.sum():.6f}).")
    ev = float(np.sum(v * p))
    ex2 = float(np.sum(v * v * p))
    var = max(ex2 - ev * ev, 0.0)
    return {"mean": ev, "ex2": ex2, "var": var, "sd": var ** 0.5}


def sample_moments(values, counts) -> dict:
    """Sample mean/variance/SD from category values and observed counts."""
    v = np.asarray(values, dtype=float)
    c = np.asarray(counts, dtype=float)
    n = c.sum()
    if n <= 0:
        raise ValueError("No observations.")
    mean = float(np.sum(v * c) / n)
    ss = float(np.sum(c * (v - mean) ** 2))
    var_pop = ss / n
    var_s = ss / (n - 1) if n > 1 else float("nan")
    return {"n": int(n), "mean": mean, "var_pop": var_pop, "var": var_s,
            "sd_pop": var_pop ** 0.5, "sd": var_s ** 0.5 if n > 1 else float("nan")}


def mean_ci(values, counts, level: float = 0.95):
    """t-interval for the mean from grouped data. Returns (lo, hi) or None."""
    m = sample_moments(values, counts)
    if m["n"] < 2 or not np.isfinite(m["sd"]):
        return None
    t = sps.t.ppf(0.5 + level / 2, m["n"] - 1)
    half = t * m["sd"] / m["n"] ** 0.5
    return m["mean"] - half, m["mean"] + half


# ---------------------------------------------------------------- proportion CIs
def ci_proportion(k, n, level: float = 0.95, method: str = "Wilson"):
    """Confidence interval for a binomial proportion. k may be an array (vectorised)."""
    if method not in METHODS:
        raise ValueError(f"Unknown method {method!r}")
    if not 0 < level < 1:
        raise ValueError("Confidence level must be between 0 and 1.")
    k = np.asarray(k, dtype=float)
    n = float(n)
    alpha = 1 - level
    z = sps.norm.ppf(1 - alpha / 2)
    p = k / n
    if method == "Wald":
        half = z * np.sqrt(p * (1 - p) / n)
        lo, hi = p - half, p + half
    elif method == "Wilson":
        denom = 1 + z * z / n
        centre = (p + z * z / (2 * n)) / denom
        half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
        lo, hi = centre - half, centre + half
    else:
        with np.errstate(invalid="ignore"):
            lo = np.where(k > 0, sps.beta.ppf(alpha / 2, np.maximum(k, 1e-12), n - k + 1), 0.0)
            hi = np.where(k < n, sps.beta.ppf(1 - alpha / 2, k + 1, np.maximum(n - k, 1e-12)), 1.0)
    lo, hi = np.clip(lo, 0.0, 1.0), np.clip(hi, 0.0, 1.0)
    if lo.ndim == 0:
        return float(lo), float(hi)
    return lo, hi


# ---------------------------------------------------------------- goodness of fit
def chi_square_gof(counts, theory, min_expected: float = 5.0):
    """Chi-square goodness of fit. Categories with expected count < min_expected are pooled.
    Returns dict(stat, dof, p, bins) or None if fewer than 2 usable bins."""
    obs = np.asarray(counts, dtype=float)
    p = np.asarray(theory, dtype=float)
    n = obs.sum()
    exp = p * n
    order = np.argsort(exp)
    pooled_o, pooled_e, small_o, small_e = [], [], 0.0, 0.0
    for i in order:
        if exp[i] >= min_expected:
            pooled_o.append(obs[i]); pooled_e.append(exp[i])
        else:
            small_o += obs[i]; small_e += exp[i]
    if small_e > 0:
        if small_e >= min_expected or not pooled_e:
            pooled_o.append(small_o); pooled_e.append(small_e)
        else:  # merge leftovers into the smallest regular bin
            if pooled_e:
                pooled_o[0] += small_o; pooled_e[0] += small_e
    if len(pooled_e) < 2:
        return None
    o, e = np.array(pooled_o), np.array(pooled_e)
    e = e * (o.sum() / e.sum())  # guard against rounding
    stat, pval = sps.chisquare(o, e)
    return {"stat": float(stat), "dof": len(o) - 1, "p": float(pval), "bins": len(o)}


# ---------------------------------------------------------------- coverage demonstration
def coverage_study(p: float, n: int, level: float, reps: int, rng: np.random.Generator, show: int = 40) -> dict:
    """Repeat a Binomial(n, p) experiment `reps` times and report how often each CI contains p."""
    k = rng.binomial(n, p, size=reps)
    out = {"p": p, "n": n, "level": level, "reps": reps, "coverage": {}, "examples": {}}
    for m in METHODS:
        lo, hi = ci_proportion(k, n, level, m)
        out["coverage"][m] = float(np.mean((lo <= p) & (p <= hi)))
        out["examples"][m] = (lo[:show], hi[:show])
    return out

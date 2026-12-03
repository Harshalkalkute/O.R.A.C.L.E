"""Monte Carlo experiments. Every simulation is vectorised NumPy; every one has an exact theoretical answer."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import stats as sps

MAX_TRIALS = 5_000_000
OPS = ("==", ">=", "<=")
_CHUNK_ELEMS = 4_000_000

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["Spades", "Hearts", "Diamonds", "Clubs"]


def _build_classes() -> dict:
    idx = np.arange(52)
    rank, suit = idx % 13, idx // 13
    classes = {"Aces": rank == 0, "Kings": rank == 12, "Queens": rank == 11, "Jacks": rank == 10,
               "Face cards (J,Q,K)": rank >= 10, "Number cards (2-10)": (rank >= 1) & (rank <= 9),
               "Hearts": suit == 1, "Spades": suit == 0, "Diamonds": suit == 2, "Clubs": suit == 3,
               "Red cards": (suit == 1) | (suit == 2), "Black cards": (suit == 0) | (suit == 3)}
    return classes


CARD_CLASSES = _build_classes()


@dataclass
class Sim:
    title: str
    categories: list
    values: list
    theory: np.ndarray
    codes: np.ndarray
    event_mask: np.ndarray
    event_label: str
    p_theory: float | None = None
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- validation helpers
def _int(params: dict, key: str, lo: int, hi: int, label: str | None = None) -> int:
    label = label or key
    try:
        raw = params[key]
        val = int(raw) if float(raw) == int(float(raw)) else None
    except (KeyError, TypeError, ValueError):
        val = None
    if val is None or not lo <= val <= hi:
        raise ValueError(f"{label}: enter a whole number between {lo:,} and {hi:,}.")
    return val


def _float(params: dict, key: str, lo: float, hi: float, label: str | None = None) -> float:
    label = label or key
    try:
        val = float(params[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"{label}: enter a number between {lo} and {hi}.")
    if not (lo <= val <= hi) or math.isnan(val):
        raise ValueError(f"{label}: enter a number between {lo} and {hi}.")
    return val


def _trials(params: dict) -> int:
    return _int(params, "trials", 1, MAX_TRIALS, "Trials")


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


def event_mask(values, op: str, k: float) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    if op == "==":
        m = np.abs(v - k) < 1e-9
    elif op == ">=":
        m = v >= k - 1e-9
    elif op == "<=":
        m = v <= k + 1e-9
    else:
        raise ValueError(f"Unknown comparison {op!r}.")
    if not m.any():
        raise ValueError(f"No possible outcome satisfies the event (value {op} {_fmt(k)}). "
                         f"Possible values: {_fmt(v.min())} to {_fmt(v.max())}.")
    return m


def _event(params: dict, values, name: str, default_op: str, default_k: float):
    op = params.get("op", default_op)
    if op not in OPS:
        raise ValueError("Comparison must be ==, >= or <=.")
    k = _float({"k": params.get("k", default_k)}, "k", -1e12, 1e12, "Event value")
    sym = {"==": "=", ">=": "≥", "<=": "≤"}[op]
    return event_mask(values, op, k), f"{name} {sym} {_fmt(k)}"


def _chunks(total: int, per_trial: int):
    size = max(1, _CHUNK_ELEMS // max(per_trial, 1))
    done = 0
    while done < total:
        c = min(size, total - done)
        yield c
        done += c


# ---------------------------------------------------------------- coin
def sim_coin(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    flips = _int(params, "flips", 1, 1000, "Flips per trial")
    p = _float(params, "p_heads", 0.0, 1.0, "P(heads)")
    values = list(range(flips + 1))
    theory = sps.binom.pmf(values, flips, p)
    parts = []
    for c in _chunks(n, flips):
        parts.append((rng.random((c, flips)) < p).sum(axis=1, dtype=np.int32))
    codes = np.concatenate(parts)
    if flips == 1:
        cats = ["Tails", "Heads"]
        mask, label = _event(params, values, "Heads", "==", 1)
        if params.get("op", "==") == "==" and float(params.get("k", 1)) == 1:
            label = "Heads"
        title = f"Coin toss (p={p:g})"
    else:
        cats = [str(v) for v in values]
        mask, label = _event(params, values, "Heads", ">=", flips / 2 if flips % 2 == 0 else (flips + 1) / 2)
        title = f"{flips} coin flips per trial (p={p:g})"
    return Sim(title, cats, values, theory, codes, mask, label)


# ---------------------------------------------------------------- dice
def dice_sum_pmf(dice: int, sides: int) -> np.ndarray:
    """Exact pmf of the sum of `dice` fair `sides`-sided dice, by repeated convolution."""
    single = np.full(sides, 1.0 / sides)
    pmf = single.copy()
    for _ in range(dice - 1):
        pmf = np.convolve(pmf, single)
    return pmf  # index 0 corresponds to sum == dice


def sim_dice(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    dice = _int(params, "dice", 1, 20, "Number of dice")
    sides = _int(params, "sides", 2, 100, "Sides per die")
    values = list(range(dice, dice * sides + 1))
    theory = dice_sum_pmf(dice, sides)
    parts = []
    for c in _chunks(n, dice):
        parts.append(rng.integers(1, sides + 1, size=(c, dice), dtype=np.int32).sum(axis=1) - dice)
    codes = np.concatenate(parts)
    name = "Sum" if dice > 1 else "Face"
    default_k = (dice + dice * sides) // 2 if dice > 1 else 1
    mask, label = _event(params, values, name, "==", default_k)
    title = f"{dice}d{sides} dice roll"
    return Sim(title, [str(v) for v in values], values, theory, codes, mask, label)


# ---------------------------------------------------------------- birthday
def birthday_probability(people: int, days: int = 365) -> float:
    """Exact P(at least two of `people` share a birthday)."""
    if people > days:
        return 1.0
    if people < 2:
        return 0.0
    i = np.arange(people)
    return float(1.0 - np.prod((days - i) / days))


def _has_duplicate(samples: np.ndarray) -> np.ndarray:
    s = np.sort(samples, axis=1)
    return (s[:, 1:] == s[:, :-1]).any(axis=1)


def sim_birthday(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    people = _int(params, "people", 2, 2000, "Group size")
    params = {**params, "days": params.get("days", 365)}
    days = _int(params, "days", 2, 3650, "Days in year")
    parts = [_has_duplicate(rng.integers(0, days, size=(c, people), dtype=np.int32)) for c in _chunks(n, people)]
    codes = np.concatenate(parts).astype(np.int32)
    p = birthday_probability(people, days)
    return Sim(f"Birthday paradox ({people} people, {days} days)", ["No shared birthday", "Shared birthday"], [0, 1],
               np.array([1 - p, p]), codes, np.array([False, True]), "At least one shared birthday")


def birthday_curve(max_people: int, days: int, trials: int, rng: np.random.Generator) -> dict:
    ns = np.arange(2, max_people + 1)
    theory = np.array([birthday_probability(int(k), days) for k in ns])
    sim = np.array([_has_duplicate(rng.integers(0, days, size=(trials, int(k)), dtype=np.int32)).mean() for k in ns])
    first = next((int(k) for k, t in zip(ns, theory) if t >= 0.5), None)
    return {"people": ns, "theory": theory, "simulated": sim, "trials": trials, "days": days, "first_over_half": first}


# ---------------------------------------------------------------- cards
def _draw(rng: np.random.Generator, count: int, draw: int):
    """Yield index arrays of shape (c, draw): `draw` distinct cards per row."""
    for c in _chunks(count, 52):
        r = rng.random((c, 52))
        yield np.argpartition(r, draw - 1, axis=1)[:, :draw] if draw < 52 else np.argsort(r, axis=1)


def sim_cards(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    mode = params.get("mode", "count")
    if mode == "blackjack":
        ace, ten = CARD_CLASSES["Aces"], np.isin(np.arange(52) % 13, [9, 10, 11, 12])
        parts = []
        for idx in _draw(rng, n, 2):
            a, b = idx[:, 0], idx[:, 1]
            parts.append(((ace[a] & ten[b]) | (ace[b] & ten[a])).astype(np.int32))
        p = (4 * 16) / math.comb(52, 2)
        return Sim("Blackjack (2-card 21)", ["Not blackjack", "Blackjack"], [0, 1], np.array([1 - p, p]),
                   np.concatenate(parts), np.array([False, True]), "Dealt a blackjack")
    if mode == "flush":
        suit = np.arange(52) // 13
        parts = []
        for idx in _draw(rng, n, 5):
            s = suit[idx]
            parts.append((s == s[:, :1]).all(axis=1).astype(np.int32))
        p = 4 * math.comb(13, 5) / math.comb(52, 5)
        return Sim("5-card flush (incl. straight flush)", ["No flush", "Flush"], [0, 1], np.array([1 - p, p]),
                   np.concatenate(parts), np.array([False, True]), "Dealt a flush")
    if mode != "count":
        raise ValueError(f"Unknown card experiment {mode!r}.")
    draw = _int(params, "draw", 1, 52, "Cards drawn")
    target = params.get("target", "Aces")
    if target not in CARD_CLASSES:
        raise ValueError(f"Unknown card group {target!r}.")
    mask52 = CARD_CLASSES[target]
    K = int(mask52.sum())
    lo, hi = max(0, draw - (52 - K)), min(draw, K)
    values = list(range(lo, hi + 1))
    theory = sps.hypergeom.pmf(values, 52, K, draw)
    parts = [(mask52[idx].sum(axis=1, dtype=np.int32) - lo) for idx in _draw(rng, n, draw)]
    short = target.split(" (")[0].lower()
    ev, label = _event(params, values, f"Number of {short}", ">=", max(lo, 1))
    return Sim(f"Draw {draw} card(s): count of {short}", [str(v) for v in values], values, theory,
               np.concatenate(parts), ev, label)


# ---------------------------------------------------------------- custom
def parse_custom(text: str, normalize: bool = False):
    """Parse lines of `label, probability[, value]`. Returns (labels, probs, values)."""
    labels, probs, values = [], [], []
    for lineno, line in enumerate([ln.strip() for ln in (text or "").splitlines() if ln.strip()], 1):
        parts = [p.strip() for p in line.replace(";", ",").split(",")]
        if len(parts) < 2:
            raise ValueError(f"Line {lineno}: use  label, probability[, value]")
        try:
            pr = float(eval_fraction(parts[1]))
            val = float(eval_fraction(parts[2])) if len(parts) > 2 and parts[2] else float(len(labels) + 1)
        except ValueError:
            raise ValueError(f"Line {lineno}: probability and value must be numbers (fractions like 1/6 are fine).")
        if pr < 0:
            raise ValueError(f"Line {lineno}: probability cannot be negative.")
        labels.append(parts[0] or f"Outcome {len(labels) + 1}"); probs.append(pr); values.append(val)
    if len(labels) < 2:
        raise ValueError("Enter at least two outcomes.")
    p = np.array(probs)
    total = p.sum()
    if total <= 0:
        raise ValueError("Probabilities must add up to more than 0.")
    if abs(total - 1) > 1e-6:
        if not normalize:
            raise ValueError(f"Probabilities sum to {total:.6g}, not 1. Fix them or tick 'normalise'.")
        p = p / total
    return labels, p, values


def eval_fraction(text: str) -> float:
    """Safe number parser supporting 'a/b' fractions (no eval)."""
    text = text.strip()
    if "/" in text:
        a, b = text.split("/", 1)
        den = float(b)
        if den == 0:
            raise ValueError("division by zero")
        return float(a) / den
    return float(text)


def sim_custom(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    labels, p, values = parse_custom(params.get("outcomes", ""), bool(params.get("normalize", False)))
    codes = rng.choice(len(labels), size=n, p=p).astype(np.int32)
    mask, label = _event(params, values, "Value", ">=", max(values))
    return Sim(params.get("name") or "Custom experiment", labels, values, p, codes, mask, label)


# ---------------------------------------------------------------- Monte Carlo engine experiments
def sim_pi(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    parts = []
    for c in _chunks(n, 2):
        xy = rng.random((c, 2))
        parts.append(((xy * xy).sum(axis=1) <= 1.0).astype(np.int32))
    p = math.pi / 4
    return Sim("Estimate π (quarter circle)", ["Outside circle", "Inside circle"], [0, 1], np.array([1 - p, p]),
               np.concatenate(parts), np.array([False, True]), "Point inside quarter circle", extra={"pi": True})


def sim_monty(params: dict, rng: np.random.Generator) -> Sim:
    n = _trials(params)
    strategy = params.get("strategy", "switch")
    if strategy not in ("switch", "stay"):
        raise ValueError("Strategy must be 'switch' or 'stay'.")
    car = rng.integers(0, 3, n)
    pick = rng.integers(0, 3, n)
    other = (pick + 1 + rng.integers(0, 2, n)) % 3      # used only when the player picked the car
    host = np.where(pick == car, other, 3 - pick - car)  # host opens a goat door
    final = pick if strategy == "stay" else 3 - pick - host
    win = (final == car).astype(np.int32)
    p = 2 / 3 if strategy == "switch" else 1 / 3
    return Sim(f"Monty Hall ({strategy})", ["Goat", "Car"], [0, 1], np.array([1 - p, p]), win,
               np.array([False, True]), "Win the car")


KINDS = {"coin": sim_coin, "dice": sim_dice, "birthday": sim_birthday, "cards": sim_cards,
         "custom": sim_custom, "pi": sim_pi, "monty": sim_monty}

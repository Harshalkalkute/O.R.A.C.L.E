"""Result container shared by every experiment."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

MAX_STORED_POINTS = 400


@dataclass
class Result:
    kind: str
    title: str
    params: dict
    seed: int
    trials: int
    categories: list
    values: list
    counts: np.ndarray
    theory: np.ndarray | None
    event: str
    successes: int
    p_theory: float | None
    running_x: np.ndarray
    running: np.ndarray
    elapsed: float
    extra: dict = field(default_factory=dict)
    id: int = 0
    timestamp: str = ""

    @property
    def p_hat(self) -> float:
        return self.successes / self.trials if self.trials else float("nan")

    @property
    def throughput(self) -> float:
        return self.trials / self.elapsed if self.elapsed > 0 else float("inf")

    @property
    def label(self) -> str:
        return f"#{self.id}  {self.title}  ({self.trials:,} trials)"

    def to_dict(self) -> dict:
        idx = np.unique(np.linspace(0, len(self.running_x) - 1, min(MAX_STORED_POINTS, len(self.running_x))).astype(int)) \
            if len(self.running_x) else np.array([], dtype=int)
        return {
            "id": self.id, "timestamp": self.timestamp, "kind": self.kind, "title": self.title,
            "params": self.params, "seed": int(self.seed), "trials": int(self.trials),
            "categories": [str(c) for c in self.categories], "values": [float(v) for v in self.values],
            "counts": [int(c) for c in self.counts],
            "theory": None if self.theory is None else [float(t) for t in self.theory],
            "event": self.event, "successes": int(self.successes),
            "p_theory": None if self.p_theory is None else float(self.p_theory),
            "running_x": [int(x) for x in self.running_x[idx]], "running": [float(x) for x in self.running[idx]],
            "elapsed": float(self.elapsed), "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Result":
        return cls(kind=d["kind"], title=d["title"], params=d.get("params", {}), seed=d.get("seed", 0),
                   trials=d["trials"], categories=d["categories"], values=d["values"],
                   counts=np.asarray(d["counts"], dtype=np.int64),
                   theory=None if d.get("theory") is None else np.asarray(d["theory"], dtype=float),
                   event=d.get("event", ""), successes=d["successes"], p_theory=d.get("p_theory"),
                   running_x=np.asarray(d.get("running_x", []), dtype=np.int64),
                   running=np.asarray(d.get("running", []), dtype=float), elapsed=d.get("elapsed", 0.0),
                   extra=d.get("extra", {}), id=d.get("id", 0), timestamp=d.get("timestamp", ""))

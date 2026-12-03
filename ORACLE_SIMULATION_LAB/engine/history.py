"""Simulation history (JSON) and CSV export."""
from __future__ import annotations

import csv
import json
import os
import tempfile
import threading
from pathlib import Path

from engine.result import Result
from engine.stats import ci_proportion, sample_moments

MAX_HISTORY = 300
SUMMARY_FIELDS = ["id", "timestamp", "experiment", "kind", "parameters", "seed", "trials", "event", "successes",
                  "experimental_p", "theoretical_p", "abs_error", "wilson_95_low", "wilson_95_high",
                  "sample_mean", "sample_sd", "elapsed_seconds", "trials_per_second"]


class HistoryStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self.results: list[Result] = []
        self._load()

    def _load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.results = [Result.from_dict(d) for d in raw]
        except FileNotFoundError:
            self.results = []
        except (ValueError, KeyError, TypeError):
            try:
                os.replace(self.path, self.path.with_suffix(".json.bak"))
            except OSError:
                pass
            self.results = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump([r.to_dict() for r in self.results], fh)
        os.replace(tmp, self.path)

    def add(self, r: Result) -> Result:
        with self._lock:
            r.id = max((x.id for x in self.results), default=0) + 1
            self.results.append(r)
            del self.results[:-MAX_HISTORY]
            self._save()
            return r

    def all(self) -> list[Result]:
        with self._lock:
            return list(self.results)

    def get(self, rid: int) -> Result | None:
        return next((r for r in self.all() if r.id == rid), None)

    def delete(self, rid: int) -> None:
        with self._lock:
            self.results = [r for r in self.results if r.id != rid]
            self._save()

    def clear(self) -> None:
        with self._lock:
            self.results = []
            self._save()


# ---------------------------------------------------------------- CSV
def _summary_row(r: Result) -> dict:
    lo, hi = ci_proportion(r.successes, r.trials, 0.95, "Wilson")
    try:
        m = sample_moments(r.values, r.counts)
        mean, sd = round(m["mean"], 6), round(m["sd"], 6)
    except ValueError:
        mean = sd = ""
    return {"id": r.id, "timestamp": r.timestamp, "experiment": r.title, "kind": r.kind,
            "parameters": json.dumps({k: v for k, v in r.params.items() if k != "outcomes"}, sort_keys=True),
            "seed": r.seed, "trials": r.trials, "event": r.event, "successes": r.successes,
            "experimental_p": round(r.p_hat, 8),
            "theoretical_p": "" if r.p_theory is None else round(r.p_theory, 8),
            "abs_error": "" if r.p_theory is None else round(abs(r.p_hat - r.p_theory), 8),
            "wilson_95_low": round(lo, 8), "wilson_95_high": round(hi, 8), "sample_mean": mean, "sample_sd": sd,
            "elapsed_seconds": round(r.elapsed, 6),
            "trials_per_second": "" if r.elapsed <= 0 else round(r.throughput)}


def export_summary_csv(path, results: list[Result]) -> int:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=SUMMARY_FIELDS)
        w.writeheader()
        for r in results:
            w.writerow(_summary_row(r))
    return len(results)


def export_detail_csv(path, r: Result) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow([f"# {r.title}", f"seed={r.seed}", f"trials={r.trials}", f"event={r.event}"])
        w.writerow(["outcome", "value", "observed_count", "observed_probability", "theoretical_probability",
                    "difference"])
        for i, c in enumerate(r.categories):
            obs = r.counts[i] / r.trials
            th = None if r.theory is None else float(r.theory[i])
            w.writerow([c, r.values[i], int(r.counts[i]), round(obs, 8), "" if th is None else round(th, 8),
                        "" if th is None else round(obs - th, 8)])


def export_convergence_csv(path, r: Result) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["trial", "running_estimate", "theoretical_probability"])
        for x, y in zip(r.running_x, r.running):
            w.writerow([int(x), round(float(y), 8), "" if r.p_theory is None else round(r.p_theory, 8)])

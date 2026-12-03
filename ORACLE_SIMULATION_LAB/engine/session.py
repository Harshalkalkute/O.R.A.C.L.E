"""Session: runs experiments, records them in history, remembers the latest result."""
from __future__ import annotations

from pathlib import Path

from engine.history import HistoryStore
from engine.result import Result
from engine.runner import run_spec

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class Session:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = Path(data_dir or DATA_DIR)
        self.history = HistoryStore(self.data_dir / "history.json")
        self.last: Result | None = self.history.all()[-1] if self.history.all() else None

    def run(self, spec: dict, record: bool = True, seed: int | None = None) -> Result:
        r = run_spec(spec, seed)
        if record:
            self.history.add(r)
            self.last = r
        return r

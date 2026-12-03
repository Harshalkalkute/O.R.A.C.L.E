"""Monte Carlo Simulation Engine page."""
from __future__ import annotations

import customtkinter as ctk

from ui import theme
from ui.widgets import ExperimentPage, Field

EXPERIMENTS = {
    "Estimate π (random points in a square)": ("pi", {}),
    "Monty Hall: always switch": ("monty", {"strategy": "switch"}),
    "Monty Hall: always stay": ("monty", {"strategy": "stay"}),
    "Engine benchmark (fair coin flips)": ("coin", {"flips": 1, "p_heads": 0.5}),
}


class MonteCarloPage(ExperimentPage):
    title = "Monte Carlo Simulation Engine"
    subtitle = "vectorised NumPy sampling  ·  every estimate is compared with its exact answer"
    run_label = "Run simulation"

    def build_controls(self, parent) -> None:
        self.group(parent, "Simulation")
        self.choice = ctk.StringVar(value=list(EXPERIMENTS)[0])
        self.add(theme.option_menu(parent, list(EXPERIMENTS), variable=self.choice, width=280))
        self.trials = self.add(Field(parent, "Trials", "1,000,000", "max 5,000,000"))
        self.seed = self.add(Field(parent, "Seed", "", "blank = random"))
        self.group(parent, "Compare")
        self.add(theme.button(parent, "Monty Hall: switch vs stay", self.compare))
        self.group(parent, "About")
        theme.label(parent, "π: the fraction of random points in the unit square that land inside the quarter circle "
                    "estimates π/4.\n\nMonty Hall: the host really opens a goat door each trial; switching wins 2/3 "
                    "of the time, staying 1/3.", 11, muted=True, wraplength=280, justify="left", anchor="w").pack(anchor="w", padx=8)

    def collect_spec(self) -> dict:
        kind, extra = EXPERIMENTS[self.choice.get()]
        params = {"trials": self.trials.integer(1, 5_000_000), **extra}
        seed = self.seed.optional_integer()
        if seed is not None:
            params["seed"] = seed
        return {"kind": kind, "params": params}

    def compare(self) -> None:
        try:
            trials = self.trials.integer(1, 5_000_000)
        except ValueError as exc:
            self.say(str(exc), True)
            return
        self.say("Running switch strategy…")
        first = {"kind": "monty", "params": {"trials": trials, "strategy": "switch"}}
        second = {"kind": "monty", "params": {"trials": trials, "strategy": "stay"}}

        def after_first(r1):
            self.app.run_experiment(second, lambda r2: self._compared(r1, r2), self._failed)

        self.app.run_experiment(first, after_first, self._failed)

    def _compared(self, r1, r2) -> None:
        self.result = r2
        self.say(f"Switch won {r1.p_hat:.4f} (theory 0.6667)   Stay won {r2.p_hat:.4f} (theory 0.3333)")
        self.show_result(r2)

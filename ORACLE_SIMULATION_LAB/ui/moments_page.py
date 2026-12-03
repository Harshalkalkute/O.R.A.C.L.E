"""Expected value, variance and standard deviation."""
from __future__ import annotations

import customtkinter as ctk
import numpy as np

from engine import stats
from engine.experiments import dice_sum_pmf
from ui import plots, theme
from ui.colors import C
from ui.widgets import Field, Page, PlotPanel

FAIR_DIE = "\n".join(f"{v}, 1/6" for v in range(1, 7))


def parse_distribution(text: str):
    """Lines of `value, probability` (fractions allowed)."""
    from engine.experiments import eval_fraction
    values, probs = [], []
    for n, line in enumerate([l.strip() for l in text.splitlines() if l.strip()], 1):
        parts = [p.strip() for p in line.replace(";", ",").split(",")]
        if len(parts) != 2:
            raise ValueError(f"Line {n}: use  value, probability")
        try:
            values.append(eval_fraction(parts[0])); probs.append(eval_fraction(parts[1]))
        except ValueError:
            raise ValueError(f"Line {n}: value and probability must be numbers (1/6 is fine).")
    if len(values) < 2:
        raise ValueError("Enter at least two lines.")
    return values, probs


class MomentsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        theme.page_title(self, "Expected Value, Variance & Standard Deviation",
                         "E[X] = Σ x·p     Var(X) = E[X²] − E[X]²     SD = √Var").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        side = theme.card(self, width=330)
        side.grid(row=1, column=0, sticky="nsw", padx=(0, 12))
        side.grid_propagate(False)
        theme.section_header(side, "Distribution  (value, probability)").pack(anchor="w", padx=14, pady=(12, 4))
        self.box = ctk.CTkTextbox(side, height=200, fg_color=C.BG, text_color=C.TEXT, border_width=1, border_color=C.BORDER_HI,
                                  font=theme.font(12, mono=True), corner_radius=4)
        self.box.pack(fill="x", padx=14)
        self.box.insert("1.0", FAIR_DIE)
        row = ctk.CTkFrame(side, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=8)
        theme.button(row, "Fair die", lambda: self.load(FAIR_DIE), height=28, width=70).pack(side="left", padx=(0, 4))
        theme.button(row, "2 dice", self.load_two_dice, height=28, width=70).pack(side="left", padx=(0, 4))
        theme.button(row, "Last run", self.load_last, height=28, width=80).pack(side="left")
        theme.button(side, "Compute exact values", self.compute, primary=True, height=36).pack(fill="x", padx=14, pady=(4, 10))
        theme.section_header(side, "Check by simulation").pack(anchor="w", padx=14, pady=(8, 4))
        self.n_field = Field(side, "Number of draws", "100,000")
        self.n_field.pack(fill="x", padx=14)
        theme.button(side, "Simulate & compare", self.simulate, height=34).pack(fill="x", padx=14, pady=10)
        self.status = theme.label(side, "", 11, mono=True, muted=True, anchor="w", wraplength=300, justify="left")
        self.status.pack(anchor="w", padx=14)

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        self.out = ctk.CTkTextbox(right, height=230, fg_color=C.PANEL, text_color=C.TEXT, border_width=1, border_color=C.BORDER,
                                  font=theme.font(12, mono=True), corner_radius=4, state="disabled")
        self.out.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.plot = PlotPanel(right, (7, 3.6))
        self.plot.grid(row=1, column=0, sticky="nsew")
        self.theory = None

    def say(self, text, error=False):
        self.status.configure(text=text, text_color=C.DANGER if error else C.SUBTEXT)

    def load(self, text: str) -> None:
        self.box.delete("1.0", "end")
        self.box.insert("1.0", text)
        self.compute()

    def load_two_dice(self) -> None:
        pmf = dice_sum_pmf(2, 6)
        self.load("\n".join(f"{v}, {int(round(p * 36))}/36" for v, p in zip(range(2, 13), pmf)))

    def load_last(self) -> None:
        r = self.session.last
        if r is None or r.theory is None:
            self.say("Run an experiment first.", True)
            return
        self.load("\n".join(f"{v:g}, {t:.10g}" for v, t in zip(r.values, r.theory)))

    def _write(self, text: str) -> None:
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("1.0", text)
        self.out.configure(state="disabled")

    def compute(self, sim=None) -> None:
        try:
            values, probs = parse_distribution(self.box.get("1.0", "end"))
            m = stats.distribution_moments(values, probs)
        except ValueError as exc:
            self.say(str(exc), True)
            return
        self.say("")
        lines = [f"{'x':>8} {'p(x)':>10} {'x·p':>10} {'x²·p':>10}"]
        for v, p in zip(values, probs):
            lines.append(f"{v:>8g} {p:>10.5f} {v * p:>10.5f} {v * v * p:>10.5f}")
        lines.append("-" * 41)
        lines.append(f"{'':>8} {sum(probs):>10.5f} {m['mean']:>10.5f} {m['ex2']:>10.5f}")
        head = f"\n  E[X] = {m['mean']:.6f}    E[X²] = {m['ex2']:.6f}\n  Var(X) = {m['var']:.6f}    SD(X) = {m['sd']:.6f}\n"
        text = "\n".join(lines) + "\n" + head
        counts = None
        if isinstance(sim, dict):
            s = sim["moments"]
            text += (f"\n  Simulated ({s['n']:,} draws)         theory      simulated     difference\n"
                     f"  mean      {'':10}{m['mean']:>12.5f}{s['mean']:>14.5f}{s['mean'] - m['mean']:>14.5f}\n"
                     f"  variance  {'':10}{m['var']:>12.5f}{s['var']:>14.5f}{s['var'] - m['var']:>14.5f}\n"
                     f"  std dev   {'':10}{m['sd']:>12.5f}{s['sd']:>14.5f}{s['sd'] - m['sd']:>14.5f}\n")
            counts = sim["counts"]
        self._write(text)
        self.plot.draw(plots.draw_moments, values, probs, m["mean"], m["sd"], counts)

    def simulate(self) -> None:
        try:
            values, probs = parse_distribution(self.box.get("1.0", "end"))
            stats.distribution_moments(values, probs)
            n = self.n_field.integer(2, 5_000_000)
        except ValueError as exc:
            self.say(str(exc), True)
            return
        outcomes = "\n".join(f"{v:g}, {p!r}, {v!r}" for v, p in zip(values, probs))
        spec = {"kind": "custom", "params": {"trials": n, "outcomes": outcomes, "normalize": True, "name": "Moment check",
                                             "op": ">=", "k": max(values)}}
        self.say("Simulating…")

        def done(r):
            self.say(f"✓ Run #{r.id} recorded in history")
            self.compute({"moments": stats.sample_moments(r.values, r.counts), "counts": r.counts})

        self.app.run_experiment(spec, done, lambda e: self.say(str(e), True))

    def on_show(self) -> None:
        if self.theory is None:
            self.theory = True
            self.compute()

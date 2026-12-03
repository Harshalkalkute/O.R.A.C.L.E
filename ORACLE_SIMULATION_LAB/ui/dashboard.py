"""Probability Experiment Dashboard."""
from __future__ import annotations

from datetime import datetime

import customtkinter as ctk

from ui import theme
from ui.colors import C
from ui.widgets import Page, ResultView, StatCards

QUICK = [
    ("Flip 100,000 coins", {"kind": "coin", "params": {"trials": 100_000, "flips": 1, "p_heads": 0.5}}),
    ("Roll 2 dice: sum = 7", {"kind": "dice", "params": {"trials": 200_000, "dice": 2, "sides": 6, "op": "==", "k": 7}}),
    ("Birthday paradox: 23 people", {"kind": "birthday", "params": {"trials": 100_000, "people": 23, "days": 365}}),
    ("Draw 5 cards: at least one ace", {"kind": "cards", "params": {"trials": 200_000, "mode": "count", "draw": 5, "target": "Aces", "op": ">=", "k": 1}}),
    ("Monty Hall: switch", {"kind": "monty", "params": {"trials": 200_000, "strategy": "switch"}}),
    ("Estimate π: 1,000,000 points", {"kind": "pi", "params": {"trials": 1_000_000}}),
]


class DashboardPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        head = theme.page_title(self, "Probability Experiment Dashboard", "ORACLE Simulation Lab  ·  Monte Carlo experiments with exact theory to check against")
        head.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        self.cards = StatCards(self, ["Experiments run", "Trials simulated", "Last experiment", "Last |error|"])
        self.cards.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        side = theme.card(self, width=320)
        side.grid(row=2, column=0, sticky="nsw", padx=(0, 12))
        side.grid_propagate(False)
        theme.section_header(side, "Quick experiments").pack(anchor="w", padx=14, pady=(12, 6))
        self.buttons = []
        for text, spec in QUICK:
            b = theme.button(side, f"▸  {text}", lambda s=spec: self.quick(s), anchor="w", height=34)
            b.pack(fill="x", padx=14, pady=3)
            self.buttons.append(b)
        self.status = theme.label(side, "", 11, mono=True, muted=True, anchor="w", wraplength=290, justify="left")
        self.status.pack(anchor="w", padx=14, pady=(6, 4))
        theme.section_header(side, "Recent runs").pack(anchor="w", padx=14, pady=(8, 4))
        self.recent = ctk.CTkFrame(side, fg_color="transparent")
        self.recent.pack(fill="both", expand=True, padx=14)

        self.view = ResultView(self)
        self.view.grid(row=2, column=1, sticky="nsew")

    def quick(self, spec: dict) -> None:
        self.status.configure(text="Simulating…", text_color=C.SUBTEXT)
        for b in self.buttons:
            b.configure(state="disabled")
        self.app.run_experiment(spec, self._done, self._failed)

    def _enable(self) -> None:
        for b in self.buttons:
            b.configure(state="normal")

    def _done(self, r) -> None:
        self._enable()
        self.status.configure(text=f"✓ Run #{r.id}: {r.elapsed:.3f}s")
        self.view.show(r)

    def _failed(self, exc) -> None:
        self._enable()
        self.status.configure(text=str(exc), text_color=C.DANGER)

    def on_show(self) -> None:
        self.on_history_changed()
        if self.session.last:
            self.view.show(self.session.last)

    def on_history_changed(self) -> None:
        runs = self.session.history.all()
        last = runs[-1] if runs else None
        self.cards.set({"Experiments run": f"{len(runs):,}", "Trials simulated": f"{sum(r.trials for r in runs):,}",
                        "Last experiment": last.title if last else "—",
                        "Last |error|": f"{abs(last.p_hat - last.p_theory):.5f}" if last and last.p_theory is not None else "—"})
        for ch in self.recent.winfo_children():
            ch.destroy()
        if not runs:
            theme.label(self.recent, "Nothing yet — try a quick experiment.", 11, mono=True, muted=True, wraplength=280, justify="left").pack(anchor="w")
        for r in reversed(runs[-6:]):
            row = ctk.CTkFrame(self.recent, fg_color="transparent")
            row.pack(fill="x", pady=1)
            try:
                t = datetime.fromisoformat(r.timestamp).strftime("%H:%M")
            except ValueError:
                t = ""
            theme.label(row, t, 10, mono=True, color=C.MUTED, width=42, anchor="w").pack(side="left")
            theme.label(row, f"{r.title}", 11, anchor="w").pack(side="left")

"""Confidence intervals."""
from __future__ import annotations

import customtkinter as ctk
import numpy as np

from engine import stats
from ui import plots, theme
from ui.async_util import run_async
from ui.colors import C
from ui.widgets import Field, Page, PlotPanel, RunPicker


class CIPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        theme.page_title(self, "Confidence Intervals",
                         "Wald, Wilson and Clopper-Pearson intervals for the tracked event  ·  plus a coverage experiment").grid(row=0, column=0, sticky="w", pady=(0, 10))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="w", pady=(0, 8))
        self.picker = RunPicker(bar, self.session, self.refresh, width=380)
        self.picker.pack(side="left")
        theme.label(bar, "   LEVEL", 10, "bold", mono=True, muted=True).pack(side="left")
        self.level = ctk.StringVar(value="95%")
        theme.option_menu(bar, ["90%", "95%", "99%"], command=lambda _: self.refresh(), variable=self.level, width=80).pack(side="left", padx=8)
        self.out = ctk.CTkTextbox(self, height=150, fg_color=C.PANEL, text_color=C.TEXT, border_width=1, border_color=C.BORDER,
                                  font=theme.font(12, mono=True), corner_radius=4, state="disabled")
        self.out.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_columnconfigure((0, 1), weight=1, uniform="p")
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=1)
        self.plot_ci = PlotPanel(left, (5, 3.2))
        self.plot_ci.grid(row=0, column=0, sticky="nsew")
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        cov = theme.card(right)
        cov.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        row = ctk.CTkFrame(cov, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=8)
        self.reps = Field(row, "Repeats", "5,000")
        self.reps.pack(side="left", padx=(0, 8))
        self.n_each = Field(row, "Trials each", "100")
        self.n_each.pack(side="left", padx=(0, 8))
        self.p_true = Field(row, "True p", "0.3")
        self.p_true.pack(side="left", padx=(0, 8))
        theme.button(row, "Coverage test", self.coverage, primary=True, height=32).pack(side="left", pady=(14, 0))
        self.cov_msg = theme.label(cov, "", 11, mono=True, muted=True, anchor="w")
        self.cov_msg.pack(anchor="w", padx=10, pady=(0, 6))
        self.plot_cov = PlotPanel(right, (5, 3.2))
        self.plot_cov.grid(row=1, column=0, sticky="nsew")
        self.plot_cov.message("Coverage test: repeat an experiment many times and\ncount how often each interval contains the true p.")

    def _level(self) -> float:
        return float(self.level.get().rstrip("%")) / 100

    def on_show(self) -> None:
        self.picker.refresh()
        self.refresh()

    def on_history_changed(self) -> None:
        self.picker.refresh(self.session.last)
        self.refresh()

    def _write(self, text: str) -> None:
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("1.0", text)
        self.out.configure(state="disabled")

    def refresh(self) -> None:
        r = self.picker.selected()
        if r is None:
            self._write("No run selected yet. Run any experiment, then come back.")
            self.plot_ci.message("No run selected.")
            return
        lvl = self._level()
        intervals = {m: stats.ci_proportion(r.successes, r.trials, lvl, m) for m in stats.METHODS}
        lines = [f"{r.title}   —   {r.event}", f"  {r.successes:,} successes in {r.trials:,} trials: p̂ = {r.p_hat:.5f}"
                 + ("" if r.p_theory is None else f",  true p = {r.p_theory:.5f}"), ""]
        for m, (lo, hi) in intervals.items():
            inside = "" if r.p_theory is None else ("   ✓ contains true p" if lo <= r.p_theory <= hi else "   ✗ misses true p")
            lines.append(f"  {m:<16} [{lo:.5f}, {hi:.5f}]  width {hi - lo:.5f}{inside}")
        mci = stats.mean_ci(r.values, r.counts, lvl)
        if mci and len(set(r.values)) > 2:
            mm = stats.sample_moments(r.values, r.counts)
            lines.append(f"  Mean (t-interval) [{mci[0]:.5f}, {mci[1]:.5f}]   sample mean {mm['mean']:.5f}")
        self._write("\n".join(lines))
        self.plot_ci.draw(plots.draw_intervals, r, intervals, lvl)
        if r.p_theory is not None:
            self.p_true.set(f"{r.p_theory:.6g}")

    def coverage(self) -> None:
        try:
            reps, n, p = self.reps.integer(100, 200_000), self.n_each.integer(1, 1_000_000), self.p_true.number(0.0001, 0.9999)
        except ValueError as exc:
            self.cov_msg.configure(text=str(exc), text_color=C.DANGER)
            return
        lvl = self._level()
        self.cov_msg.configure(text="Running…", text_color=C.SUBTEXT)
        run_async(lambda: stats.coverage_study(p, n, lvl, reps, np.random.default_rng()), self._cov_done,
                  lambda e: self.cov_msg.configure(text=str(e), text_color=C.DANGER))

    def _cov_done(self, cov: dict) -> None:
        c = cov["coverage"]
        self.cov_msg.configure(text="  ".join(f"{m}: {v * 100:.1f}%" for m, v in c.items()) + f"   (nominal {cov['level'] * 100:.0f}%)",
                               text_color=C.SUBTEXT)
        self.plot_cov.draw(plots.draw_coverage, cov)

"""Theoretical vs experimental probability."""
from __future__ import annotations

import math

import customtkinter as ctk

from engine import stats
from ui import plots, theme
from ui.colors import C
from ui.widgets import Page, PlotPanel, RunPicker, make_tree


class TheoryPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        theme.page_title(self, "Theoretical vs Experimental Probability",
                         "compare every outcome with its exact probability  ·  chi-square goodness-of-fit test").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.picker = RunPicker(self, self.session, self.refresh)
        self.picker.grid(row=1, column=0, sticky="w", pady=(0, 8))
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=2, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=3)
        top.grid_columnconfigure(1, weight=2)
        tbl = theme.card(top)
        tbl.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.tree = make_tree(tbl, [("outcome", "Outcome", 90, "w"), ("count", "Count", 80, "e"), ("obs", "Experimental", 100, "e"),
                                    ("th", "Theoretical", 100, "e"), ("diff", "Difference", 90, "e"), ("z", "z-score", 70, "e")], height=7)
        self.tree.tag_configure("bad", foreground=C.DANGER)
        self.verdict = ctk.CTkTextbox(top, height=190, fg_color=C.PANEL, text_color=C.TEXT, border_width=1, border_color=C.BORDER,
                                      font=theme.font(12, mono=True), corner_radius=4, state="disabled")
        self.verdict.grid(row=0, column=1, sticky="nsew")
        self.plot = PlotPanel(self, (8, 4.2))
        self.plot.grid(row=3, column=0, sticky="nsew", pady=(8, 0))

    def on_show(self) -> None:
        self.picker.refresh()
        self.refresh()

    def on_history_changed(self) -> None:
        self.picker.refresh(self.session.last)
        self.refresh()

    def _say(self, text: str) -> None:
        self.verdict.configure(state="normal")
        self.verdict.delete("1.0", "end")
        self.verdict.insert("1.0", text)
        self.verdict.configure(state="disabled")

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        r = self.picker.selected()
        if r is None or r.theory is None:
            self._say("No run selected yet.\n\nRun any experiment, then come back.")
            self.plot.message("No run selected.")
            return
        for i, cat in enumerate(r.categories):
            obs, th = r.counts[i] / r.trials, float(r.theory[i])
            se = math.sqrt(th * (1 - th) / r.trials)
            z = (obs - th) / se if se > 0 else 0.0
            self.tree.insert("", "end", values=(cat, f"{int(r.counts[i]):,}", f"{obs:.5f}", f"{th:.5f}", f"{obs - th:+.5f}", f"{z:+.2f}"),
                             tags=("bad",) if abs(z) > 3 else ())
        text = [f"{r.title}", f"Event: {r.event}", f"  experimental P = {r.p_hat:.5f}"]
        if r.p_theory is not None:
            se = math.sqrt(r.p_theory * (1 - r.p_theory) / r.trials)
            z = (r.p_hat - r.p_theory) / se if se > 0 else 0.0
            text += [f"  theoretical  P = {r.p_theory:.5f}", f"  |error| = {abs(r.p_hat - r.p_theory):.5f}  ({z:+.2f} standard errors)"]
        gof = stats.chi_square_gof(r.counts, r.theory)
        if gof:
            ok = gof["p"] >= 0.05
            text += ["", f"Chi-square test ({gof['bins']} bins):", f"  χ² = {gof['stat']:.3f}, df = {gof['dof']}, p = {gof['p']:.4f}",
                     "  ✓ consistent with theory" if ok else "  ✗ unusually far from theory (p < 0.05)",
                     "  (a correct simulator still fails ~5% of runs)"]
        self._say("\n".join(text))
        self.plot.draw(plots.draw_theory_vs_experiment, r)

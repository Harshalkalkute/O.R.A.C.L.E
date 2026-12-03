"""Probability distribution and convergence graphs."""
from __future__ import annotations

import customtkinter as ctk

from engine.runner import new_seed, run_spec
from ui import plots, theme
from ui.async_util import run_async
from ui.colors import C
from ui.widgets import Page, PlotPanel, RunPicker

VIEWS = ["Distribution", "Convergence", "Independent runs"]


class GraphsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        theme.page_title(self, "Probability Distribution & Convergence Graphs",
                         "law of large numbers: running estimates settle on the true probability").grid(row=0, column=0, sticky="w", pady=(0, 10))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.picker = RunPicker(bar, self.session, self.draw, width=400)
        self.picker.pack(side="left")
        self.view = ctk.StringVar(value=VIEWS[0])
        seg = ctk.CTkSegmentedButton(bar, values=VIEWS, variable=self.view, command=lambda _: self.draw(),
                                     selected_color=C.ACCENT, selected_hover_color=C.ACCENT_HOVER, unselected_color=C.BG,
                                     unselected_hover_color=C.PANEL_HI, text_color=C.TEXT, fg_color=C.BG, font=theme.font(12))
        seg.pack(side="left", padx=14)
        self.msg = theme.label(bar, "", 11, mono=True, muted=True)
        self.msg.pack(side="left")
        self.plot = PlotPanel(self, (9, 5))
        self.plot.grid(row=2, column=0, sticky="nsew")
        self._overlay_cache: dict = {}

    def on_show(self) -> None:
        self.picker.refresh()
        self.draw()

    def on_history_changed(self) -> None:
        self.picker.refresh(self.session.last)
        self.draw()

    def draw(self) -> None:
        r = self.picker.selected()
        if r is None:
            self.plot.message("Run an experiment first.")
            return
        v = self.view.get()
        self.msg.configure(text="")
        if v == "Distribution":
            self.plot.draw(plots.draw_distribution, r)
        elif v == "Convergence":
            self.plot.draw(plots.draw_convergence, r)
        else:
            self._overlay(r)

    def _overlay(self, r) -> None:
        if r.id in self._overlay_cache:
            self.plot.draw(plots.draw_convergence, r, self._overlay_cache[r.id])
            return
        self.msg.configure(text="Running 5 independent repeats…")
        spec = {"kind": r.kind, "params": {k: v for k, v in r.params.items() if k != "seed"}}

        def work():
            return [run_spec(spec, seed=new_seed() + i) for i in range(5)]

        def done(runs):
            self._overlay_cache[r.id] = runs
            self.msg.configure(text="5 independent runs, same settings, different seeds")
            if self.view.get() == "Independent runs" and self.picker.selected() is r:
                self.plot.draw(plots.draw_convergence, r, runs)

        run_async(work, done, lambda e: self.msg.configure(text=str(e)))

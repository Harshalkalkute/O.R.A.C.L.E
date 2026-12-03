"""Birthday paradox simulator."""
from __future__ import annotations

import customtkinter as ctk
import numpy as np

from engine.experiments import birthday_curve
from ui import plots, theme
from ui.async_util import run_async
from ui.widgets import ExperimentPage, Field, PlotPanel, ResultView


class BirthdayPage(ExperimentPage):
    title = "Birthday Paradox Simulator"
    subtitle = "P(at least two people share a birthday)  =  1 − ∏ (days − i) / days"
    run_label = "Run simulation"

    def build_controls(self, parent) -> None:
        self.group(parent, "Single experiment")
        self.people = self.add(Field(parent, "People in the room", "23"))
        self.days = self.add(Field(parent, "Days in a year", "365"))
        self.trials = self.add(Field(parent, "Trials", "200,000"))
        self.seed = self.add(Field(parent, "Seed", "", "blank = random"))
        self.group(parent, "Probability curve")
        self.max_people = self.add(Field(parent, "Largest group", "60", "2-200"))
        self.curve_trials = self.add(Field(parent, "Trials per point", "5,000"))
        self.add(theme.button(parent, "Plot probability curve", self.curve))

    def build_view(self, parent) -> None:
        bar = ctk.CTkSegmentedButton(parent, values=["Simulation result", "Probability curve"], command=self._tab,
                                     selected_color=theme.C.ACCENT, selected_hover_color=theme.C.ACCENT_HOVER,
                                     unselected_color=theme.C.BG, unselected_hover_color=theme.C.PANEL_HI,
                                     text_color=theme.C.TEXT, fg_color=theme.C.BG, font=theme.font(12))
        bar.set("Simulation result")
        self.bar = bar
        bar.grid(row=0, column=0, sticky="w", pady=(0, 8))
        parent.grid_rowconfigure(0, weight=0)
        parent.grid_rowconfigure(1, weight=1)
        self.view = ResultView(parent)
        self.view.grid(row=1, column=0, sticky="nsew")
        self.curve_plot = PlotPanel(parent, (8, 4))
        self.curve_plot.grid(row=1, column=0, sticky="nsew")
        self.curve_plot.message("Click 'Plot probability curve'.")
        self.view.tkraise()

    def _tab(self, name: str) -> None:
        (self.view if name == "Simulation result" else self.curve_plot).tkraise()

    def collect_spec(self) -> dict:
        params = {"trials": self.trials.integer(1, 5_000_000), "people": self.people.integer(2, 2000),
                  "days": self.days.integer(2, 3650)}
        seed = self.seed.optional_integer()
        if seed is not None:
            params["seed"] = seed
        return {"kind": "birthday", "params": params}

    def show_result(self, r) -> None:
        super().show_result(r)
        self.bar.set("Simulation result")
        self._tab("Simulation result")

    def curve(self) -> None:
        try:
            mx, tr, days = self.max_people.integer(2, 200), self.curve_trials.integer(100, 200_000), self.days.integer(2, 3650)
        except ValueError as exc:
            self.say(str(exc), True)
            return
        self.say("Computing curve…")
        self.app.set_status("Computing curve…")
        seed = self.seed.optional_integer()

        def work():
            return birthday_curve(mx, days, tr, np.random.default_rng(seed))

        def done(c):
            self.app.set_status("Ready")
            self.curve_plot.draw(plots.draw_birthday_curve, c)
            self.bar.set("Probability curve")
            self.curve_plot.tkraise()
            first = c["first_over_half"]
            self.say(f"First group size with P ≥ 50%: {first}" if first else "Probability never reaches 50% in this range.")

        def fail(exc):
            self.app.set_status("Ready")
            self.say(str(exc), True)

        run_async(work, done, fail)

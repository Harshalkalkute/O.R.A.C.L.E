"""Custom probability experiments."""
from __future__ import annotations

import customtkinter as ctk

from ui import theme
from ui.widgets import EventField, ExperimentPage, Field

DEFAULT = "Loss, 0.5, -1\nBreak even, 0.3, 0\nSmall win, 0.15, 2\nJackpot, 0.05, 10"


class CustomPage(ExperimentPage):
    title = "Custom Probability Experiments"
    subtitle = "define your own discrete distribution  ·  one outcome per line:  label, probability, value"

    def build_controls(self, parent) -> None:
        self.group(parent, "Experiment")
        self.name = self.add(Field(parent, "Name", "My experiment", mono=False))
        theme.label(parent, "OUTCOMES   label, probability[, value]", 10, "bold", mono=True, muted=True, anchor="w").pack(anchor="w", padx=8, pady=(6, 0))
        self.box = ctk.CTkTextbox(parent, height=150, fg_color=theme.C.BG, text_color=theme.C.TEXT, border_width=1,
                                  border_color=theme.C.BORDER_HI, font=theme.font(12, mono=True), corner_radius=4)
        self.box.pack(fill="x", padx=8, pady=4)
        self.box.insert("1.0", DEFAULT)
        self.normalize = ctk.BooleanVar(value=False)
        self.add(theme.switch(parent, "Normalise probabilities to sum to 1", self.normalize))
        self.trials = self.add(Field(parent, "Trials", "100,000", "max 5,000,000"))
        self.event = self.add(EventField(parent, "value"))
        self.event.entry.insert(0, "2")
        self.seed = self.add(Field(parent, "Seed", "", "blank = random"))
        theme.label(parent, "Fractions such as 1/6 are accepted. If a value is omitted it defaults to the line "
                    "number (1, 2, 3…).", 11, muted=True, wraplength=280, justify="left", anchor="w").pack(anchor="w", padx=8, pady=6)

    def collect_spec(self) -> dict:
        params = {"trials": self.trials.integer(1, 5_000_000), "outcomes": self.box.get("1.0", "end"),
                  "normalize": bool(self.normalize.get()), "name": self.name.text(), **self.event.params()}
        seed = self.seed.optional_integer()
        if seed is not None:
            params["seed"] = seed
        return {"kind": "custom", "params": params}

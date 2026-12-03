"""Card probability experiments."""
from __future__ import annotations

import customtkinter as ctk

from engine.experiments import CARD_CLASSES
from ui import theme
from ui.widgets import EventField, ExperimentPage, Field

MODES = {"Count a card group": "count", "Blackjack (2 cards)": "blackjack", "5-card flush": "flush"}


class CardsPage(ExperimentPage):
    title = "Card Probability Experiments"
    subtitle = "52-card deck, drawn without replacement  ·  theory from the hypergeometric distribution"

    def build_controls(self, parent) -> None:
        self.group(parent, "Experiment")
        self.mode = ctk.StringVar(value="Count a card group")
        self.add(theme.option_menu(parent, list(MODES), command=lambda _: self._mode(), variable=self.mode, width=280))
        self.trials = self.add(Field(parent, "Trials", "200,000", "max 5,000,000"))
        self.count_box = ctk.CTkFrame(parent, fg_color="transparent")
        self.draw = Field(self.count_box, "Cards drawn", "5")
        self.draw.pack(fill="x", padx=8, pady=4)
        theme.label(self.count_box, "CARD GROUP TO COUNT", 10, "bold", mono=True, muted=True, anchor="w").pack(anchor="w", padx=8)
        self.target = ctk.StringVar(value="Aces")
        theme.option_menu(self.count_box, list(CARD_CLASSES), variable=self.target, width=280).pack(padx=8, pady=4, anchor="w")
        self.event = EventField(self.count_box, "count")
        self.event.entry.insert(0, "1")
        self.event.pack(fill="x", padx=8, pady=4)
        self.seed = Field(parent, "Seed", "", "blank = random")
        self.seed.pack(fill="x", padx=8, pady=(10, 4))
        self.info = theme.label(parent, "", 11, muted=True, wraplength=280, justify="left", anchor="w")
        self.info.pack(anchor="w", padx=8, pady=6)
        self._mode()

    def _mode(self) -> None:
        mode = MODES[self.mode.get()]
        self.count_box.pack_forget()
        if mode == "count":
            self.count_box.pack(fill="x", before=self.seed)
            self.info.configure(text="Counts how many cards of the chosen group appear in the hand.")
        elif mode == "blackjack":
            self.info.configure(text="Two cards: one Ace plus one ten-value card (10, J, Q, K). Exact P = 64/1326.")
        else:
            self.info.configure(text="Five cards of the same suit (straight flushes included). Exact P = 5148/2,598,960.")

    def collect_spec(self) -> dict:
        mode = MODES[self.mode.get()]
        params = {"trials": self.trials.integer(1, 5_000_000), "mode": mode}
        if mode == "count":
            params.update(draw=self.draw.integer(1, 52), target=self.target.get(), **self.event.params())
        seed = self.seed.optional_integer()
        if seed is not None:
            params["seed"] = seed
        return {"kind": "cards", "params": params}

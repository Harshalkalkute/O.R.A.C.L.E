"""Coin toss and dice experiments."""
from __future__ import annotations

import customtkinter as ctk

from ui import theme
from ui.widgets import EventField, ExperimentPage, Field


class CoinDicePage(ExperimentPage):
    title = "Coin Toss & Dice Experiments"
    subtitle = "binomial and dice-sum distributions  ·  exact theory by convolution"

    def build_controls(self, parent) -> None:
        self.mode = ctk.StringVar(value="Coin")
        seg = ctk.CTkSegmentedButton(parent, values=["Coin", "Dice"], variable=self.mode, command=self._switch,
                                     selected_color=theme.C.ACCENT, selected_hover_color=theme.C.ACCENT_HOVER,
                                     unselected_color=theme.C.BG, unselected_hover_color=theme.C.PANEL_HI,
                                     text_color=theme.C.TEXT, fg_color=theme.C.BG, font=theme.font(12))
        seg.pack(fill="x", padx=8, pady=(8, 4))
        self.coin_box = ctk.CTkFrame(parent, fg_color="transparent")
        self.dice_box = ctk.CTkFrame(parent, fg_color="transparent")
        self.coin_trials = self._f(self.coin_box, Field, "Trials", "100,000")
        self.flips = self._f(self.coin_box, Field, "Flips per trial", "1", "1 = single flip")
        self.p_heads = self._f(self.coin_box, Field, "P(heads)", "0.5")
        self.coin_event = self._f(self.coin_box, EventField, "heads")
        self.dice_trials = self._f(self.dice_box, Field, "Trials", "100,000")
        self.dice = self._f(self.dice_box, Field, "Number of dice", "2")
        self.sides = self._f(self.dice_box, Field, "Sides per die", "6")
        self.dice_event = self._f(self.dice_box, EventField, "sum")
        self.dice_event.entry.insert(0, "7")
        self.dice_event.op.set("==")
        self.seed = Field(parent, "Seed", "", "blank = random")
        self.seed.pack(fill="x", padx=8, pady=(10, 4))
        self._switch("Coin")

    @staticmethod
    def _f(box, cls, *args):
        w = cls(box, *args)
        w.pack(fill="x", padx=8, pady=4)
        return w

    def _switch(self, mode: str) -> None:
        self.coin_box.pack_forget()
        self.dice_box.pack_forget()
        (self.coin_box if mode == "Coin" else self.dice_box).pack(fill="x", before=self.seed)

    def collect_spec(self) -> dict:
        seed = self.seed.optional_integer()
        extra = {} if seed is None else {"seed": seed}
        if self.mode.get() == "Coin":
            params = {"trials": self.coin_trials.integer(1, 5_000_000), "flips": self.flips.integer(1, 1000),
                      "p_heads": self.p_heads.number(0, 1), **self.coin_event.params(), **extra}
            return {"kind": "coin", "params": params}
        params = {"trials": self.dice_trials.integer(1, 5_000_000), "dice": self.dice.integer(1, 20),
                  "sides": self.sides.integer(2, 100), **self.dice_event.params(), **extra}
        return {"kind": "dice", "params": params}

"""Left navigation sidebar."""
from __future__ import annotations

import customtkinter as ctk
from PIL import Image

from ui import theme
from ui.colors import C

APP_VERSION = "2.0.0"
ASSETS = __import__("pathlib").Path(__file__).resolve().parent.parent / "assets"

NAV = [
    ("Dashboard", "◧"), ("Monte Carlo Engine", "∑"), ("Coin & Dice", "⚄"), ("Birthday Paradox", "◔"),
    ("Card Experiments", "♠"), ("Custom Experiments", "✎"), ("Expected Value & Variance", "μ"),
    ("Theory vs Experiment", "≈"), ("Confidence Intervals", "⟷"), ("Distribution & Convergence", "∿"),
    ("History & Export", "▤"),
]
PAGES = [n for n, _ in NAV]


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_select):
        super().__init__(master, fg_color=C.PANEL, corner_radius=0, width=252, border_width=0)
        self.on_select = on_select
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.pack_propagate(False)
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=16, pady=(18, 12))
        logo = ASSETS / "icons" / "oracle_logo.png"
        if logo.exists():
            try:
                with Image.open(logo) as im:
                    img = im.copy()
                self._logo = ctk.CTkImage(light_image=img, dark_image=img, size=(36, 36))
                ctk.CTkLabel(brand, text="", image=self._logo).pack(side="left")
            except Exception:
                pass
        box = ctk.CTkFrame(brand, fg_color="transparent")
        box.pack(side="left", padx=(10, 0))
        theme.label(box, "ORACLE", 20, "bold", color=C.ACCENT, anchor="w").pack(anchor="w")
        theme.label(box, "SIMULATION LAB", 9, mono=True, muted=True, anchor="w").pack(anchor="w")
        ctk.CTkFrame(self, height=1, fg_color=C.BORDER).pack(fill="x", padx=16, pady=(0, 8))
        for name, glyph in NAV:
            b = ctk.CTkButton(self, text=f" {glyph}   {name}", anchor="w", height=34, corner_radius=4, fg_color="transparent",
                              hover_color=C.PANEL_HI, text_color=C.SUBTEXT, border_width=1, border_color=C.PANEL,
                              font=theme.font(12), command=lambda n=name: self.on_select(n))
            b.pack(fill="x", padx=10, pady=1)
            self.buttons[name] = b
        theme.label(self, f"v{APP_VERSION}  ·  LOCAL ONLY", 10, mono=True, muted=True, anchor="w").pack(side="bottom", anchor="w", padx=16, pady=12)

    def set_active(self, name: str) -> None:
        for n, b in self.buttons.items():
            if n == name:
                b.configure(fg_color=C.PANEL_HI, text_color=C.ACCENT, border_color=C.BORDER_HI)
            else:
                b.configure(fg_color="transparent", text_color=C.SUBTEXT, border_color=C.PANEL)

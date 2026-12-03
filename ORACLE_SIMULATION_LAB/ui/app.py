"""Main application window."""
from __future__ import annotations

import logging
from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

from engine.session import Session
from ui import theme
from ui.async_util import pump, run_async
from ui.colors import C
from ui.sidebar import APP_VERSION, PAGES, Sidebar

log = logging.getLogger("oracle")
ASSETS = __import__("pathlib").Path(__file__).resolve().parent.parent / "assets"


def _page_classes() -> dict:
    from ui.birthday_page import BirthdayPage
    from ui.cards_page import CardsPage
    from ui.ci_page import CIPage
    from ui.coin_dice_page import CoinDicePage
    from ui.custom_page import CustomPage
    from ui.dashboard import DashboardPage
    from ui.graphs_page import GraphsPage
    from ui.history_page import HistoryPage
    from ui.moments_page import MomentsPage
    from ui.montecarlo_page import MonteCarloPage
    from ui.theory_page import TheoryPage
    return {"Dashboard": DashboardPage, "Monte Carlo Engine": MonteCarloPage, "Coin & Dice": CoinDicePage,
            "Birthday Paradox": BirthdayPage, "Card Experiments": CardsPage, "Custom Experiments": CustomPage,
            "Expected Value & Variance": MomentsPage, "Theory vs Experiment": TheoryPage,
            "Confidence Intervals": CIPage, "Distribution & Convergence": GraphsPage, "History & Export": HistoryPage}


class OracleApp(ctk.CTk):
    def __init__(self, session: Session):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=C.BG)
        self.session = session
        self.title("ORACLE — Probability & Monte Carlo Simulation Lab")
        self.geometry("1360x840")
        self.minsize(1160, 720)
        ico = ASSETS / "icons" / "oracle.ico"
        if ico.exists():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self, self.navigate)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=22, pady=(18, 8))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self._build_status_bar()
        self.pages: dict = {}
        self.current: str | None = None
        self._classes = _page_classes()
        pump(self)
        self.navigate("Dashboard")
        self._tick()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    # -- services used by pages
    def log(self, text: str) -> None:
        log.info(text)

    def run_experiment(self, spec: dict, done=None, error=None, record: bool = True) -> None:
        self.set_status("Simulating…")

        def ok(result):
            self.set_status("Ready")
            self.history_changed()
            if done:
                done(result)

        def bad(exc):
            self.set_status("Ready")
            if error:
                error(exc)
            else:
                messagebox.showerror("ORACLE", str(exc))

        run_async(lambda: self.session.run(spec, record=record), ok, bad)

    def history_changed(self) -> None:
        for page in self.pages.values():
            page.on_history_changed()
        self._tick_counts()

    # -- navigation
    def navigate(self, name: str) -> None:
        if name not in PAGES:
            return
        if name not in self.pages:
            try:
                page = self._classes[name](self.content, self)
                page.grid(row=0, column=0, sticky="nsew")
                self.pages[name] = page
            except Exception:
                log.exception("Could not build page %s", name)
                self.set_status(f"Error building {name} (see data/oracle.log)")
                return
        self.current = name
        self.pages[name].tkraise()
        self.pages[name].on_show()
        self.sidebar.set_active(name)

    # -- status bar
    def _build_status_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=C.PANEL, corner_radius=0, height=30, border_width=0)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)
        self.clock = theme.label(bar, "", 11, mono=True, muted=True)
        self.clock.grid(row=0, column=0, padx=14, pady=5)
        self.status = theme.label(bar, "● Ready", 11, mono=True, color=C.ACCENT)
        self.status.grid(row=0, column=1, pady=5)
        self.counts = theme.label(bar, "", 11, mono=True, muted=True)
        self.counts.grid(row=0, column=2, padx=14)
        theme.label(bar, f"ORACLE Simulation Lab v{APP_VERSION}", 11, mono=True, muted=True).grid(row=0, column=3, padx=(0, 14))
        self._tick_counts()

    def _tick_counts(self) -> None:
        runs = self.session.history.all()
        self.counts.configure(text=f"{len(runs)} runs · {sum(r.trials for r in runs):,} trials saved")

    def set_status(self, text: str) -> None:
        self.status.configure(text=f"● {text}", text_color=C.ACCENT if text == "Ready" else C.WARN)

    def _tick(self) -> None:
        self.clock.configure(text=datetime.now().strftime("%a %d %b %Y  %H:%M:%S"))
        self.after(1000, self._tick)

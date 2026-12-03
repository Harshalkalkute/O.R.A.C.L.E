"""Shared widgets: pages, form fields, stat cards, plot panel, result view, run picker."""
from __future__ import annotations

import math
from tkinter import ttk

import customtkinter as ctk

from engine import stats
from engine.result import Result
from ui import plots, theme
from ui.colors import C


class Page(ctk.CTkFrame):
    """Base class for every content page."""

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.session = app.session

    def on_show(self) -> None:
        pass

    def on_history_changed(self) -> None:
        pass


# ------------------------------------------------------------------ form fields
class Field(ctk.CTkFrame):
    def __init__(self, master, label: str, default: str = "", hint: str = "", mono: bool = True):
        super().__init__(master, fg_color="transparent")
        self.label = label
        theme.label(self, label.upper() + (f"   {hint}" if hint else ""), 10, "bold", mono=True, muted=True, anchor="w").pack(anchor="w")
        self.entry = theme.entry(self, mono=mono, height=32)
        self.entry.pack(fill="x", pady=(2, 0))
        if default != "":
            self.entry.insert(0, str(default))

    def text(self) -> str:
        return self.entry.get().strip()

    def set(self, value) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, str(value))

    def number(self, lo: float, hi: float) -> float:
        t = self.text().replace(",", "").replace("_", "")
        try:
            v = float(t)
        except ValueError:
            raise ValueError(f"{self.label}: enter a number between {lo:g} and {hi:g}.")
        if math.isnan(v) or not lo <= v <= hi:
            raise ValueError(f"{self.label}: enter a number between {lo:g} and {hi:g}.")
        return v

    def integer(self, lo: int, hi: int) -> int:
        v = self.number(lo, hi)
        if v != int(v):
            raise ValueError(f"{self.label}: enter a whole number between {lo:,} and {hi:,}.")
        return int(v)

    def optional_integer(self) -> int | None:
        if not self.text():
            return None
        return self.integer(0, 2 ** 32 - 1)


class EventField(ctk.CTkFrame):
    """Pick the event to track: <value> == / >= / <= k. Leave blank for the experiment's default."""

    def __init__(self, master, name: str = "value"):
        super().__init__(master, fg_color="transparent")
        theme.label(self, f"EVENT TO TRACK   (blank = default)", 10, "bold", mono=True, muted=True, anchor="w").pack(anchor="w")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=(2, 0))
        theme.label(row, name, 12, mono=True, muted=True).pack(side="left", padx=(0, 6))
        self.op = ctk.StringVar(value=">=")
        theme.option_menu(row, ["==", ">=", "<="], variable=self.op, width=70).pack(side="left")
        self.entry = theme.entry(row, "k", mono=True, height=32, width=90)
        self.entry.pack(side="left", padx=(8, 0))

    def params(self) -> dict:
        t = self.entry.get().strip()
        return {} if not t else {"op": self.op.get(), "k": t}


class StatCards(ctk.CTkFrame):
    def __init__(self, master, titles: list[str]):
        super().__init__(master, fg_color="transparent")
        self.values: dict[str, ctk.CTkLabel] = {}
        for i, t in enumerate(titles):
            self.grid_columnconfigure(i, weight=1, uniform="s")
            c = theme.card(self)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 4, 0))
            theme.label(c, t.upper(), 9, "bold", mono=True, muted=True, anchor="w").pack(anchor="w", padx=10, pady=(8, 0))
            v = theme.label(c, "—", 14, "bold", mono=True, anchor="w", color=C.ACCENT if i in (2, 3) else C.TEXT, wraplength=170, justify="left")
            v.pack(anchor="w", padx=10, pady=(0, 8))
            self.values[t] = v

    def set(self, mapping: dict) -> None:
        for k, v in mapping.items():
            self.values[k].configure(text=v)


# ------------------------------------------------------------------ plots
class PlotPanel(ctk.CTkFrame):
    def __init__(self, master, figsize=(8, 4)):
        super().__init__(master, fg_color=C.PANEL, border_width=1, border_color=C.BORDER, corner_radius=4)
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from matplotlib.figure import Figure
        self.fig = Figure(figsize=figsize, dpi=100, facecolor=C.PANEL)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=C.PANEL, highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=3, pady=3)
        self.message("Run an experiment to see results here.")

    def draw(self, fn, *args, **kwargs) -> None:
        try:
            fn(self.fig, *args, **kwargs)
        except Exception as exc:  # a plotting problem must never crash the app
            plots.draw_message(self.fig, f"Could not draw plot:\n{exc}")
        self.canvas.draw_idle()

    def message(self, text: str) -> None:
        plots.draw_message(self.fig, text)
        self.canvas.draw_idle()


def metrics_for(r: Result, level: float = 0.95) -> dict:
    lo, hi = stats.ci_proportion(r.successes, r.trials, level, "Wilson")
    err = "—"
    if r.p_theory is not None:
        se = math.sqrt(r.p_theory * (1 - r.p_theory) / r.trials) if 0 < r.p_theory < 1 else 0
        z = f"  ({(r.p_hat - r.p_theory) / se:+.2f}σ)" if se > 0 else ""
        err = f"{abs(r.p_hat - r.p_theory):.5f}{z}"
    return {"Event": r.event, "Trials": f"{r.trials:,}", "Experimental P": f"{r.p_hat:.5f}",
            "Theoretical P": "n/a" if r.p_theory is None else f"{r.p_theory:.5f}", "Abs. error": err,
            f"{level * 100:.0f}% CI (Wilson)": f"[{lo:.4f}, {hi:.4f}]"}


def footer_for(r: Result) -> str:
    text = f"seed {r.seed}   ·   {r.elapsed:.3f} s   ·   {r.throughput:,.0f} trials/s"
    if "pi_estimate" in r.extra:
        import math as _m
        text += f"   ·   π ≈ {r.extra['pi_estimate']:.5f}  (true {_m.pi:.5f})"
    return text


class ResultView(ctk.CTkFrame):
    TITLES = ["Event", "Trials", "Experimental P", "Theoretical P", "Abs. error", "95% CI (Wilson)"]

    def __init__(self, master, figsize=(8, 4)):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.cards = StatCards(self, self.TITLES)
        self.cards.grid(row=0, column=0, sticky="ew")
        self.footer = theme.label(self, "", 11, mono=True, muted=True, anchor="w")
        self.footer.grid(row=1, column=0, sticky="w", pady=(6, 6))
        self.plot = PlotPanel(self, figsize)
        self.plot.grid(row=2, column=0, sticky="nsew")

    def show(self, r: Result) -> None:
        self.cards.set(metrics_for(r))
        self.footer.configure(text=footer_for(r))
        self.plot.draw(plots.draw_overview, r)


# ------------------------------------------------------------------ run picker
class RunPicker(ctk.CTkFrame):
    def __init__(self, master, session, on_change=None, width=420):
        super().__init__(master, fg_color="transparent")
        self.session, self.on_change = session, on_change
        self._by_label: dict[str, Result] = {}
        self.var = ctk.StringVar(value="(no runs yet)")
        theme.label(self, "RUN", 10, "bold", mono=True, muted=True).pack(side="left", padx=(0, 8))
        self.menu = theme.option_menu(self, ["(no runs yet)"], command=self._changed, variable=self.var, width=width)
        self.menu.pack(side="left")

    def refresh(self, prefer: Result | None = None) -> None:
        runs = list(reversed(self.session.history.all()))
        self._by_label = {r.label: r for r in runs}
        labels = list(self._by_label) or ["(no runs yet)"]
        current = self.var.get()
        self.menu.configure(values=labels)
        if prefer is not None and prefer.label in self._by_label:
            self.var.set(prefer.label)
        elif current not in self._by_label:
            last = self.session.last
            self.var.set(last.label if last and last.label in self._by_label else labels[0])

    def selected(self) -> Result | None:
        return self._by_label.get(self.var.get())

    def _changed(self, _value) -> None:
        if self.on_change:
            self.on_change()


# ------------------------------------------------------------------ tables
def make_tree(parent, columns: list[tuple[str, str, int, str]], height: int = 8):
    """columns: (id, heading, width, anchor). Returns the ttk.Treeview (already packed with a scrollbar)."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("Lab.Treeview", background=C.BG, fieldbackground=C.BG, foreground=C.TEXT, borderwidth=0,
                    rowheight=24, font=(theme.MONO, 10))
    style.configure("Lab.Treeview.Heading", background=C.PANEL_HI, foreground=C.ACCENT, relief="flat",
                    font=(theme.MONO, 10, "bold"))
    style.map("Lab.Treeview", background=[("selected", C.MUTED)], foreground=[("selected", C.BG)])
    style.map("Lab.Treeview.Heading", background=[("active", C.BORDER_HI)])
    wrap = ctk.CTkFrame(parent, fg_color="transparent")
    wrap.pack(fill="both", expand=True)
    tree = ttk.Treeview(wrap, style="Lab.Treeview", columns=[c[0] for c in columns], show="headings", height=height)
    for cid, head, width, anchor in columns:
        tree.heading(cid, text=head, anchor=anchor)
        tree.column(cid, width=width, anchor=anchor, stretch=True)
    sb = ctk.CTkScrollbar(wrap, command=tree.yview, button_color=C.BORDER_HI, button_hover_color=C.MUTED)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return tree


# ------------------------------------------------------------------ experiment page base
class ExperimentPage(Page):
    title = ""
    subtitle = ""
    run_label = "Run experiment"

    def __init__(self, master, app):
        super().__init__(master, app)
        self.result: Result | None = None
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        theme.page_title(self, self.title, self.subtitle).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        side = theme.card(self, width=330)
        side.grid(row=1, column=0, sticky="nsw", padx=(0, 12))
        side.grid_propagate(False)
        side.grid_rowconfigure(0, weight=1)
        side.grid_columnconfigure(0, weight=1)
        self.controls = theme.scroll_frame(side, width=300)
        self.controls.grid(row=0, column=0, sticky="nsew", padx=6, pady=(8, 0))
        foot = ctk.CTkFrame(side, fg_color="transparent")
        foot.grid(row=1, column=0, sticky="ew", padx=14, pady=12)
        self.run_btn = theme.button(foot, self.run_label, self.run, primary=True, height=38)
        self.run_btn.pack(fill="x")
        self.status = theme.label(foot, "", 11, mono=True, muted=True, anchor="w", wraplength=290, justify="left")
        self.status.pack(anchor="w", pady=(8, 0))

        self.right = ctk.CTkFrame(self, fg_color="transparent")
        self.right.grid(row=1, column=1, sticky="nsew")
        self.right.grid_columnconfigure(0, weight=1)
        self.right.grid_rowconfigure(0, weight=1)
        self.build_controls(self.controls)
        self.build_view(self.right)

    # -- to override
    def build_controls(self, parent) -> None:
        raise NotImplementedError

    def collect_spec(self) -> dict:
        raise NotImplementedError

    def build_view(self, parent) -> None:
        self.view = ResultView(parent)
        self.view.grid(row=0, column=0, sticky="nsew")

    def show_result(self, r: Result) -> None:
        self.view.show(r)

    # -- helpers
    def group(self, parent, title: str):
        theme.section_header(parent, title).pack(anchor="w", padx=8, pady=(10, 4))

    def add(self, widget):
        widget.pack(fill="x", padx=8, pady=4)
        return widget

    def say(self, text: str, error: bool = False) -> None:
        self.status.configure(text=text, text_color=C.DANGER if error else C.SUBTEXT)

    def run(self) -> None:
        try:
            spec = self.collect_spec()
        except ValueError as exc:
            self.say(str(exc), True)
            return
        self.say("Simulating…")
        self.run_btn.configure(state="disabled")
        self.app.run_experiment(spec, self._done, self._failed)

    def _done(self, r: Result) -> None:
        self.run_btn.configure(state="normal")
        self.result = r
        self.say(f"✓ Run #{r.id} finished in {r.elapsed:.3f}s")
        self.show_result(r)

    def _failed(self, exc: Exception) -> None:
        self.run_btn.configure(state="normal")
        self.say(str(exc), True)

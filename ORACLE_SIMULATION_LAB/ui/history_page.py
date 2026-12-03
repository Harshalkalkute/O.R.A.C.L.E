"""Simulation history and CSV export."""
from __future__ import annotations

from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from engine import history as hist
from ui import theme
from ui.colors import C
from ui.widgets import Page, make_tree


class HistoryPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        theme.page_title(self, "Simulation History & CSV Export", "every run is saved in data/history.json  ·  export to CSV for Excel or Sheets").grid(
            row=0, column=0, sticky="w", pady=(0, 10))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        theme.button(bar, "Export all runs (CSV)", self.export_all, primary=True).pack(side="left", padx=(0, 6))
        theme.button(bar, "Export selected: outcomes", self.export_detail).pack(side="left", padx=(0, 6))
        theme.button(bar, "Export selected: convergence", self.export_conv).pack(side="left", padx=(0, 6))
        theme.button(bar, "View graphs", self.view_graphs).pack(side="left", padx=(0, 6))
        theme.button(bar, "Clear all", self.clear, danger=True).pack(side="right")
        theme.button(bar, "Delete selected", self.delete, danger=True).pack(side="right", padx=6)
        card = theme.card(self)
        card.grid(row=2, column=0, sticky="nsew")
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree = make_tree(inner, [("id", "#", 40, "e"), ("time", "Time", 130, "w"), ("exp", "Experiment", 240, "w"),
                                      ("trials", "Trials", 90, "e"), ("event", "Event", 190, "w"), ("pe", "Experimental", 95, "e"),
                                      ("pt", "Theoretical", 95, "e"), ("err", "|Error|", 80, "e")], height=14)
        self.empty = theme.label(card, "No simulations yet.\nRun an experiment and it will appear here.", 12, mono=True, muted=True)
        self.msg = theme.label(self, "", 11, mono=True, muted=True, anchor="w")
        self.msg.grid(row=3, column=0, sticky="w", pady=(6, 0))

    def on_show(self) -> None:
        self.refresh()

    def on_history_changed(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        runs = list(reversed(self.session.history.all()))
        for r in runs:
            try:
                t = datetime.fromisoformat(r.timestamp).strftime("%b %d %H:%M:%S")
            except ValueError:
                t = r.timestamp
            th = "" if r.p_theory is None else f"{r.p_theory:.5f}"
            err = "" if r.p_theory is None else f"{abs(r.p_hat - r.p_theory):.5f}"
            self.tree.insert("", "end", iid=str(r.id), values=(r.id, t, r.title, f"{r.trials:,}", r.event, f"{r.p_hat:.5f}", th, err))
        if runs:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.45, anchor="center")

    def _selected(self):
        sel = self.tree.selection()
        r = self.session.history.get(int(sel[0])) if sel else None
        if r is None:
            self._say("Select a run in the table first.", True)
        return r

    def _say(self, text: str, error: bool = False) -> None:
        self.msg.configure(text=text, text_color=C.DANGER if error else C.SUBTEXT)

    def _save_path(self, default: str) -> str:
        return filedialog.asksaveasfilename(defaultextension=".csv", initialfile=default, filetypes=[("CSV files", "*.csv")])

    def _export(self, default: str, writer) -> None:
        path = self._save_path(default)
        if not path:
            return
        try:
            writer(path)
            self._say(f"✓ Saved {path}")
            self.app.log(f"exported {path}")
        except OSError as exc:
            messagebox.showerror("Export failed", f"Could not write the file:\n{exc}\n\nIs it open in another program?")

    def export_all(self) -> None:
        runs = self.session.history.all()
        if not runs:
            self._say("Nothing to export yet.", True)
            return
        self._export("oracle_simulation_history.csv", lambda p: hist.export_summary_csv(p, runs))

    def export_detail(self) -> None:
        r = self._selected()
        if r:
            self._export(f"run_{r.id}_outcomes.csv", lambda p: hist.export_detail_csv(p, r))

    def export_conv(self) -> None:
        r = self._selected()
        if r:
            self._export(f"run_{r.id}_convergence.csv", lambda p: hist.export_convergence_csv(p, r))

    def view_graphs(self) -> None:
        r = self._selected()
        if r:
            self.session.last = r
            self.app.navigate("Distribution & Convergence")

    def delete(self) -> None:
        r = self._selected()
        if r and messagebox.askyesno("Delete run", f"Delete run #{r.id} ({r.title})?"):
            self.session.history.delete(r.id)
            if self.session.last and self.session.last.id == r.id:
                runs = self.session.history.all()
                self.session.last = runs[-1] if runs else None
            self.app.history_changed()

    def clear(self) -> None:
        if self.session.history.all() and messagebox.askyesno("Clear history", "Delete ALL saved simulation runs?\nThis cannot be undone."):
            self.session.history.clear()
            self.session.last = None
            self.app.history_changed()

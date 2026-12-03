"""Exercises every page and the main window against a *stub* GUI toolkit (Tk and CustomTkinter are replaced by
fakes that remember entry text, textbox contents and table rows). Matplotlib and the engine run for real, and plot
errors are NOT swallowed. This checks wiring, navigation and logic - it does not render real windows.
Skipped automatically when a real Tk/CustomTkinter is installed (then launch the app to check visually).
"""
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
ROOT = Path(__file__).resolve().parent.parent

OLD_PAGES = {"Command Center", "System Monitor", "Application Launcher", "File Manager", "Mission Control",
             "Local Memory", "Settings"}
EXPECTED_PAGES = ["Dashboard", "Monte Carlo Engine", "Coin & Dice", "Birthday Paradox", "Card Experiments",
                  "Custom Experiments", "Expected Value & Variance", "Theory vs Experiment", "Confidence Intervals",
                  "Distribution & Convergence", "History & Export"]


class Dummy:
    def __init__(self, *a, **k):
        self._v = k.get("value", "")
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: Dummy()
    def get(self, *a):
        return self._v
    def set(self, v):
        self._v = v
    def __iter__(self):
        return iter(())


class FakeEntry(Dummy):
    def __init__(self, *a, **k):
        self._v = ""
    def insert(self, idx, text):
        self._v = text
    def delete(self, *a):
        self._v = ""
    def get(self, *a):
        return self._v


class FakeText(FakeEntry):
    def insert(self, idx, text):
        self._v = text
    def get(self, *a):
        return self._v + "\n"


class FakeTree(Dummy):
    def __init__(self, *a, **k):
        self.rows = []
    def insert(self, parent, index, iid=None, values=(), **k):
        self.rows.append(values)
    def delete(self, *a):
        self.rows = []
    def get_children(self):
        return list(range(len(self.rows)))
    def selection(self):
        return []


def install_stubs():
    ctk = types.ModuleType("customtkinter")
    def getattr_(name):
        if name in ("StringVar", "BooleanVar", "DoubleVar", "IntVar"):
            return type(name, (Dummy,), {})
        if name == "CTkEntry":
            return FakeEntry
        if name == "CTkTextbox":
            return FakeText
        return type(name, (Dummy,), {})
    ctk.__getattr__ = getattr_
    tk = types.ModuleType("tkinter")
    tk.TclError = type("TclError", (Exception,), {})
    ttk = types.ModuleType("tkinter.ttk"); ttk.Style = Dummy; ttk.Treeview = FakeTree
    fd = types.ModuleType("tkinter.filedialog"); mb = types.ModuleType("tkinter.messagebox")
    tk.ttk, tk.filedialog, tk.messagebox = ttk, fd, mb
    tkagg = types.ModuleType("matplotlib.backends.backend_tkagg"); tkagg.FigureCanvasTkAgg = Dummy
    sys.modules.update({"customtkinter": ctk, "tkinter": tk, "tkinter.ttk": ttk, "tkinter.filedialog": fd,
                        "tkinter.messagebox": mb, "matplotlib.backends.backend_tkagg": tkagg})


def real_gui_present() -> bool:
    try:
        import tkinter  # noqa: F401
        import customtkinter  # noqa: F401
        return True
    except ImportError:
        return False


class UiSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if real_gui_present():
            raise unittest.SkipTest("real GUI toolkit present; smoke test uses stubs only")
        import matplotlib
        matplotlib.use("Agg")
        install_stubs()
        from ui import widgets
        def strict_draw(self, fn, *a, **k):          # do not swallow plotting errors in tests
            fn(self.fig, *a, **k)
        widgets.PlotPanel.draw = strict_draw
        cls.tmp = tempfile.TemporaryDirectory()
        from engine.session import Session
        cls.session = Session(Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def make_app(self):
        from ui.app import OracleApp
        return OracleApp(self.session)

    # ---------------------------------------------------------------- navigation
    def test_old_interface_is_gone(self):
        from ui.sidebar import NAV, PAGES
        self.assertEqual(PAGES, EXPECTED_PAGES)
        self.assertEqual(len(NAV), 11)
        self.assertFalse(OLD_PAGES & set(PAGES))
        for old in ("command_panel", "system_page", "launcher_page", "file_page", "mission_page", "memory_page",
                    "settings_page"):
            self.assertFalse((ROOT / "ui" / f"{old}.py").exists(), old)
        for old in ("core", "modules"):
            self.assertFalse((ROOT / old).exists(), old)
        text = "".join(p.read_text(encoding="utf-8") for p in list((ROOT / "ui").glob("*.py")) + [ROOT / "main.py"])
        for word in ("psutil", "app_launcher", "file_manager", "task_manager", "local_memory", "command_engine"):
            self.assertNotIn(word, text)

    def test_app_builds_all_pages(self):
        app = self.make_app()
        self.assertEqual(list(app.sidebar.buttons), EXPECTED_PAGES)
        for name in EXPECTED_PAGES:
            app.navigate(name)
            self.assertIn(name, app.pages, name)
            self.assertEqual(app.current, name)

    # ---------------------------------------------------------------- experiment pages
    def run_page(self, name):
        app = self.make_app()
        def run_experiment(spec, done=None, error=None, record=True):
            try:
                r = app.session.run(spec, record=record)
            except Exception as exc:
                if error:
                    error(exc)
                return
            app.history_changed()
            if done:
                done(r)
        app.run_experiment = run_experiment
        app.navigate(name)
        page = app.pages[name]
        page.run()
        return app, page

    def test_every_experiment_page_runs_with_defaults(self):
        for name in ("Monte Carlo Engine", "Coin & Dice", "Birthday Paradox", "Card Experiments", "Custom Experiments"):
            app, page = self.run_page(name)
            self.assertIsNotNone(page.result, f"{name} produced no result")
            r = page.result
            self.assertGreater(r.trials, 0)
            self.assertIn(len(page.view.plot.fig.axes), (2,), name)       # distribution + convergence axes

    def test_invalid_input_is_reported_not_raised(self):
        app, page = self.run_page("Birthday Paradox")
        page.people.set("1")
        before = len(self.session.history.all())
        page.run()
        self.assertEqual(len(self.session.history.all()), before)        # nothing recorded
        page.people.set("abc")
        page.run()                                                       # must not raise
        page.people.set("23"); page.trials.set("0")
        page.run()
        self.assertEqual(len(self.session.history.all()), before)

    def test_coin_dice_both_modes_and_cards_modes(self):
        app, page = self.run_page("Coin & Dice")
        page.mode.set("Dice"); page.run()
        self.assertEqual(page.result.kind, "dice")
        app, cards = self.run_page("Card Experiments")
        for mode in ("Blackjack (2 cards)", "5-card flush"):
            cards.mode.set(mode); cards.run()
            self.assertIn(cards.result.params["mode"], ("blackjack", "flush"))

    def test_custom_page_bad_distribution(self):
        app, page = self.run_page("Custom Experiments")
        n = len(self.session.history.all())
        page.box.insert("1.0", "a, 0.5\nb, 0.2")
        page.run()
        self.assertEqual(len(self.session.history.all()), n)

    # ---------------------------------------------------------------- analysis pages
    def test_analysis_pages_use_real_results(self):
        app, _ = self.run_page("Coin & Dice")
        app.run_experiment({"kind": "dice", "params": {"trials": 50_000, "dice": 2, "sides": 6, "op": "==", "k": 7}}, lambda r: None)
        for name in ("Theory vs Experiment", "Confidence Intervals", "Distribution & Convergence", "History & Export",
                     "Expected Value & Variance", "Dashboard"):
            app.navigate(name)
        theory = app.pages["Theory vs Experiment"]
        theory.picker.refresh(self.session.last)
        theory.refresh()
        self.assertEqual(len(theory.tree.rows), len(self.session.last.categories))
        self.assertIn("χ²", theory.verdict.get("1.0", "end"))
        ci = app.pages["Confidence Intervals"]
        ci.picker.refresh(self.session.last)
        ci.refresh()
        self.assertIn("Wilson", ci.out.get("1.0", "end"))
        history = app.pages["History & Export"]
        history.refresh()
        self.assertEqual(len(history.tree.rows), len(self.session.history.all()))
        graphs = app.pages["Distribution & Convergence"]
        graphs.picker.refresh(self.session.last)
        for view in ("Distribution", "Convergence"):
            graphs.view.set(view); graphs.draw()
        moments = app.pages["Expected Value & Variance"]
        moments.compute()
        text = moments.out.get("1.0", "end")
        self.assertIn("E[X] = 3.500000", text)
        self.assertIn("Var(X) = 2.916667", text)
        self.assertIn("SD(X) = 1.707825", text)
        moments.load_two_dice()
        self.assertIn("E[X] = 7.000000", moments.out.get("1.0", "end"))
        dash = app.pages["Dashboard"]
        dash.on_show()


if __name__ == "__main__":
    unittest.main()

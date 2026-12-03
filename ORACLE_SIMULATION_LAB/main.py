"""ORACLE Simulation Lab — Probability & Monte Carlo Simulation Lab. Entry point.

    python main.py             start the GUI
    python main.py --selftest  run the headless verification suite (no GUI needed)
"""
import logging
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def selftest() -> int:
    import unittest
    suite = unittest.defaultTestLoader.discover(str(BASE / "tests"), pattern="test_engine.py", top_level_dir=str(BASE))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    data = BASE / "data"
    data.mkdir(exist_ok=True)
    logging.basicConfig(filename=str(data / "oracle.log"), level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    missing = []
    for mod, pkg in (("customtkinter", "customtkinter"), ("numpy", "numpy"), ("scipy", "scipy"),
                     ("matplotlib", "matplotlib"), ("PIL", "Pillow")):
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    if missing:
        print("Missing packages: " + ", ".join(missing) + "\nRun scripts\\install.bat (or: pip install -r requirements.txt)")
        return 1
    try:
        from engine.session import Session
        from ui.app import OracleApp
        OracleApp(Session()).mainloop()
        return 0
    except Exception:
        logging.getLogger("oracle").exception("Fatal error")
        print("ORACLE hit a fatal error. Details were written to data\\oracle.log")
        raise


if __name__ == "__main__":
    sys.exit(main())

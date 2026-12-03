# ORACLE — Probability & Monte Carlo Simulation Lab

Desktop lab for probability experiments (Windows 10/11). Python, CustomTkinter, NumPy, SciPy, Matplotlib.
Every simulation is compared against its **exact theoretical answer**. Fully offline; no server, database or API.
Visual identity: Obsidian Black + Electric Lime.

## Install and launch
1. Install **Python 3.13** (3.10–3.13 should work) from python.org; tick **"Add Python to PATH"**.
2. Extract `ORACLE_SIMULATION_LAB.zip`.
3. Double-click `scripts\install.bat` (needs internet once; creates `.venv`, installs packages, runs the self-test).
4. Double-click `scripts\run.bat`.

Manual: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`, `python main.py`.

## The 11 sections
| Section | What it does |
|---|---|
| Dashboard | Totals, six one-click quick experiments, recent runs, result + graphs |
| Monte Carlo Engine | Estimate π, Monty Hall (switch / stay / compare), engine speed benchmark |
| Coin & Dice | n flips per trial (binomial) with biased coins; any number of dice with any sides (sum distribution) |
| Birthday Paradox | Simulate any group size / year length, plus the full probability curve (23 people → 50.73%) |
| Card Experiments | Count a card group in a drawn hand (hypergeometric), blackjack, 5-card flush |
| Custom Experiments | Type your own outcomes `label, probability[, value]` (fractions like 1/6 allowed) |
| Expected Value & Variance | Exact E[X], E[X²], Var, SD with a step table; simulate to compare |
| Theory vs Experiment | Per-outcome table, z-scores, chi-square goodness-of-fit test |
| Confidence Intervals | Wald, Wilson, Clopper-Pearson (90/95/99%), t-interval for the mean, coverage experiment |
| Distribution & Convergence | Distribution bars, convergence with ±3σ envelope, 5 independent runs overlay |
| History & Export | All runs saved to `data/history.json`; export summary / outcomes / convergence as CSV |

Choose a seed to make a run reproducible; leave it blank for a random one. Up to 5,000,000 trials per run.

## Verification
`python main.py --selftest` (or `python -m unittest discover tests -v`) runs 42 tests:
- exact theory: 2d6 pmf, birthday 23 → 0.507297 / 50 → 0.970374, P(≥1 ace in 5 cards) = 0.341158, blackjack 64/1326, flush 5148/2,598,960, binomial and 3d6 values
- simulations (fixed seeds, 4.5σ tolerance) against those values: coin, biased coin, 10 flips, dice (every sum), birthday, cards, blackjack, flush, Monty Hall (2/3 and 1/3), π, custom distributions
- Wilson and Clopper-Pearson intervals equal SciPy's `binomtest`; interval coverage ≈ nominal; chi-square accepts a correct simulation and rejects a biased one
- history persistence, corrupt-file recovery, CSV export; input validation errors
- `test_ui_smoke.py` builds all pages and the main window against a stub toolkit (skipped when real Tk is present).

## Files
```
main.py   engine/ (experiments, stats, runner, history, session)   ui/ (app, sidebar, one file per page, plots, theme)
data/history.json   assets/   scripts/   tests/
```

## Troubleshooting
| Problem | Fix |
|---|---|
| Missing packages | Run `scripts\install.bat` and start with `scripts\run.bat` |
| `No module named tkinter` | Reinstall Python, Modify → tick "tcl/tk and IDLE" |
| CSV won't save | Close it in Excel first |
| Anything crashes | See `data\oracle.log` |

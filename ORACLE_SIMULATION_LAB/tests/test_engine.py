"""Verification of the simulation engine against known theoretical results.

Statistical checks use fixed seeds and a 4.5-sigma tolerance, so they are deterministic and
(for a correct simulator) fail with probability ~ 7e-6 per check.
Run:  python -m unittest discover tests -v
"""
import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy import stats as sps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import stats
from engine.experiments import (CARD_CLASSES, birthday_curve, birthday_probability, dice_sum_pmf, parse_custom)
from engine.history import HistoryStore, export_convergence_csv, export_detail_csv, export_summary_csv
from engine.runner import run_spec
from engine.session import Session

Z = 4.5


def assert_close_to_theory(tc, r, what=""):
    se = math.sqrt(r.p_theory * (1 - r.p_theory) / r.trials)
    tc.assertLess(abs(r.p_hat - r.p_theory), Z * se,
                  f"{what}: observed {r.p_hat:.5f} vs theory {r.p_theory:.5f} (se {se:.5f})")


class ExactTheory(unittest.TestCase):
    def test_two_dice_pmf(self):
        pmf = dice_sum_pmf(2, 6)
        self.assertAlmostEqual(pmf.sum(), 1.0)
        self.assertAlmostEqual(pmf[0], 1 / 36)       # sum 2
        self.assertAlmostEqual(pmf[5], 6 / 36)       # sum 7
        self.assertAlmostEqual(pmf[10], 1 / 36)      # sum 12

    def test_birthday_known_values(self):
        self.assertAlmostEqual(birthday_probability(23), 0.507297, places=6)
        self.assertAlmostEqual(birthday_probability(50), 0.970374, places=6)
        self.assertAlmostEqual(birthday_probability(57), 0.990122, places=6)
        self.assertEqual(birthday_probability(366), 1.0)

    def test_card_theory_values(self):
        r = run_spec({"kind": "cards", "params": {"trials": 10, "draw": 5, "target": "Aces"}}, seed=1)
        self.assertAlmostEqual(r.p_theory, 1 - math.comb(48, 5) / math.comb(52, 5), places=12)  # 0.341158
        self.assertAlmostEqual(r.p_theory, 0.3411583, places=6)
        self.assertAlmostEqual(r.theory.sum(), 1.0)
        bj = run_spec({"kind": "cards", "params": {"trials": 10, "mode": "blackjack"}}, seed=1)
        self.assertAlmostEqual(bj.p_theory, 64 / 1326)
        fl = run_spec({"kind": "cards", "params": {"trials": 10, "mode": "flush"}}, seed=1)
        self.assertAlmostEqual(fl.p_theory, 5148 / 2598960)

    def test_card_class_sizes(self):
        sizes = {k: int(v.sum()) for k, v in CARD_CLASSES.items()}
        self.assertEqual(sizes["Aces"], 4); self.assertEqual(sizes["Hearts"], 13)
        self.assertEqual(sizes["Face cards (J,Q,K)"], 12); self.assertEqual(sizes["Red cards"], 26)
        self.assertEqual(sizes["Number cards (2-10)"], 36)


class SimulationMatchesTheory(unittest.TestCase):
    def test_fair_coin(self):
        assert_close_to_theory(self, run_spec({"kind": "coin", "params": {"trials": 1_000_000, "flips": 1, "p_heads": 0.5}}, seed=11), "coin")

    def test_biased_coin(self):
        assert_close_to_theory(self, run_spec({"kind": "coin", "params": {"trials": 500_000, "flips": 1, "p_heads": 0.3}}, seed=12), "biased coin")

    def test_ten_flips_binomial(self):
        r = run_spec({"kind": "coin", "params": {"trials": 400_000, "flips": 10, "p_heads": 0.5, "op": ">=", "k": 7}}, seed=13)
        self.assertAlmostEqual(r.p_theory, sps.binom.sf(6, 10, 0.5))     # 176/1024 = 0.171875
        self.assertAlmostEqual(r.p_theory, 176 / 1024)
        assert_close_to_theory(self, r, "P(>=7 heads in 10)")
        self.assertEqual(int(r.counts.sum()), r.trials)

    def test_two_dice_sum_seven(self):
        r = run_spec({"kind": "dice", "params": {"trials": 1_000_000, "dice": 2, "sides": 6, "op": "==", "k": 7}}, seed=14)
        self.assertAlmostEqual(r.p_theory, 1 / 6)
        assert_close_to_theory(self, r, "2d6 = 7")

    def test_three_dice_thresholds(self):
        r = run_spec({"kind": "dice", "params": {"trials": 600_000, "dice": 3, "sides": 6, "op": ">=", "k": 11}}, seed=15)
        self.assertAlmostEqual(r.p_theory, 0.5)          # distribution is symmetric about 10.5
        assert_close_to_theory(self, r, "3d6 >= 11")
        r = run_spec({"kind": "dice", "params": {"trials": 600_000, "dice": 3, "sides": 6, "op": ">=", "k": 10}}, seed=15)
        self.assertAlmostEqual(r.p_theory, 135 / 216)    # 0.625
        assert_close_to_theory(self, r, "3d6 >= 10")

    def test_every_dice_category_matches(self):
        r = run_spec({"kind": "dice", "params": {"trials": 1_000_000, "dice": 2, "sides": 6}}, seed=16)
        for obs, th in zip(r.counts / r.trials, r.theory):
            self.assertLess(abs(obs - th), Z * math.sqrt(th * (1 - th) / r.trials))

    def test_birthday_23_and_50(self):
        for people, seed in ((23, 17), (50, 18), (10, 19)):
            r = run_spec({"kind": "birthday", "params": {"trials": 300_000, "people": people, "days": 365}}, seed=seed)
            assert_close_to_theory(self, r, f"birthday {people}")
        self.assertAlmostEqual(run_spec({"kind": "birthday", "params": {"trials": 5, "people": 23}}, seed=1).p_theory, 0.507297, places=6)

    def test_birthday_curve_first_over_half_is_23(self):
        c = birthday_curve(40, 365, 3000, np.random.default_rng(5))
        self.assertEqual(c["first_over_half"], 23)
        self.assertLess(np.max(np.abs(c["simulated"] - c["theory"])), 0.05)

    def test_cards_aces_hypergeometric(self):
        r = run_spec({"kind": "cards", "params": {"trials": 300_000, "draw": 5, "target": "Aces"}}, seed=20)
        assert_close_to_theory(self, r, "P(>=1 ace in 5)")
        for obs, th in zip(r.counts / r.trials, r.theory):
            self.assertLess(abs(obs - th), Z * math.sqrt(th * (1 - th) / r.trials))

    def test_cards_hearts(self):
        r = run_spec({"kind": "cards", "params": {"trials": 300_000, "draw": 5, "target": "Hearts", "op": "==", "k": 5}}, seed=21)
        self.assertAlmostEqual(r.p_theory, math.comb(13, 5) / math.comb(52, 5))
        assert_close_to_theory(self, r, "5 hearts")

    def test_blackjack_and_flush(self):
        assert_close_to_theory(self, run_spec({"kind": "cards", "params": {"trials": 600_000, "mode": "blackjack"}}, seed=22), "blackjack")
        assert_close_to_theory(self, run_spec({"kind": "cards", "params": {"trials": 1_000_000, "mode": "flush"}}, seed=23), "flush")

    def test_monty_hall(self):
        sw = run_spec({"kind": "monty", "params": {"trials": 600_000, "strategy": "switch"}}, seed=24)
        st = run_spec({"kind": "monty", "params": {"trials": 600_000, "strategy": "stay"}}, seed=25)
        self.assertAlmostEqual(sw.p_theory, 2 / 3); self.assertAlmostEqual(st.p_theory, 1 / 3)
        assert_close_to_theory(self, sw, "monty switch"); assert_close_to_theory(self, st, "monty stay")

    def test_pi_estimate(self):
        r = run_spec({"kind": "pi", "params": {"trials": 2_000_000}}, seed=26)
        assert_close_to_theory(self, r, "pi/4")
        se_pi = 4 * math.sqrt(r.p_theory * (1 - r.p_theory) / r.trials)
        self.assertLess(abs(r.extra["pi_estimate"] - math.pi), Z * se_pi)

    def test_custom_distribution(self):
        r = run_spec({"kind": "custom", "params": {"trials": 500_000, "outcomes": "a,1/5,1\nb,0.3,2\nc,0.5,3", "op": ">=", "k": 2}}, seed=27)
        self.assertAlmostEqual(r.p_theory, 0.8)
        assert_close_to_theory(self, r, "custom")

    def test_law_of_large_numbers(self):
        r = run_spec({"kind": "coin", "params": {"trials": 1_000_000, "flips": 1, "p_heads": 0.5}}, seed=28)
        self.assertEqual(int(r.running_x[-1]), r.trials)
        self.assertAlmostEqual(float(r.running[-1]), r.p_hat)
        self.assertLess(abs(r.running[-1] - 0.5), abs(r.running[5] - 0.5) + 0.01)

    def test_reproducible_seed(self):
        spec = {"kind": "dice", "params": {"trials": 10_000, "dice": 2, "sides": 6}}
        a, b = run_spec(spec, seed=99), run_spec(spec, seed=99)
        self.assertTrue(np.array_equal(a.counts, b.counts))


class StatisticsTests(unittest.TestCase):
    def test_fair_die_moments(self):
        m = stats.distribution_moments([1, 2, 3, 4, 5, 6], [1 / 6] * 6)
        self.assertAlmostEqual(m["mean"], 3.5); self.assertAlmostEqual(m["var"], 35 / 12)
        self.assertAlmostEqual(m["sd"], math.sqrt(35 / 12))

    def test_two_dice_moments(self):
        v = list(range(2, 13))
        m = stats.distribution_moments(v, dice_sum_pmf(2, 6))
        self.assertAlmostEqual(m["mean"], 7.0); self.assertAlmostEqual(m["var"], 35 / 6)

    def test_bad_probabilities_rejected(self):
        with self.assertRaises(ValueError):
            stats.distribution_moments([1, 2], [0.5, 0.6])
        with self.assertRaises(ValueError):
            stats.distribution_moments([1, 2], [-0.1, 1.1])

    def test_sample_moments_match_numpy(self):
        rng = np.random.default_rng(3)
        data = rng.integers(1, 7, 5000)
        counts = np.bincount(data, minlength=7)[1:]
        m = stats.sample_moments(range(1, 7), counts)
        self.assertAlmostEqual(m["mean"], data.mean()); self.assertAlmostEqual(m["var"], data.var(ddof=1))
        self.assertAlmostEqual(m["sd"], data.std(ddof=1)); self.assertAlmostEqual(m["var_pop"], data.var())

    def test_simulated_moments_match_theory(self):
        r = run_spec({"kind": "dice", "params": {"trials": 1_000_000, "dice": 1, "sides": 6}}, seed=31)
        m = stats.sample_moments(r.values, r.counts)
        self.assertLess(abs(m["mean"] - 3.5), Z * math.sqrt(35 / 12 / r.trials))
        self.assertLess(abs(m["var"] - 35 / 12), 0.02)

    def test_intervals_match_scipy(self):
        for k, n in ((37, 100), (0, 50), (50, 50), (500, 1000)):
            for level in (0.90, 0.95, 0.99):
                bt = sps.binomtest(k, n).proportion_ci(confidence_level=level, method="wilson")
                lo, hi = stats.ci_proportion(k, n, level, "Wilson")
                self.assertAlmostEqual(lo, bt.low, places=9); self.assertAlmostEqual(hi, bt.high, places=9)
                ex = sps.binomtest(k, n).proportion_ci(confidence_level=level, method="exact")
                lo, hi = stats.ci_proportion(k, n, level, "Clopper-Pearson")
                self.assertAlmostEqual(lo, ex.low, places=7); self.assertAlmostEqual(hi, ex.high, places=7)

    def test_wald_formula(self):
        lo, hi = stats.ci_proportion(60, 100, 0.95, "Wald")
        half = 1.959964 * math.sqrt(0.6 * 0.4 / 100)
        self.assertAlmostEqual(lo, 0.6 - half, places=5); self.assertAlmostEqual(hi, 0.6 + half, places=5)

    def test_ci_coverage_is_nominal(self):
        cov = stats.coverage_study(0.3, 200, 0.95, 20_000, np.random.default_rng(8))
        for m in ("Wilson", "Clopper-Pearson"):
            self.assertGreater(cov["coverage"][m], 0.94)       # Clopper-Pearson is conservative (>=0.95)
        self.assertLess(abs(cov["coverage"]["Wilson"] - 0.95), 0.015)
        self.assertGreater(cov["coverage"]["Clopper-Pearson"], 0.95 - 0.005)

    def test_true_p_inside_ci_for_big_run(self):
        r = run_spec({"kind": "coin", "params": {"trials": 100_000, "flips": 1, "p_heads": 0.5}}, seed=41)
        lo, hi = stats.ci_proportion(r.successes, r.trials, 0.99, "Wilson")
        self.assertTrue(lo <= 0.5 <= hi)

    def test_mean_ci_contains_true_mean(self):
        r = run_spec({"kind": "dice", "params": {"trials": 100_000, "dice": 1, "sides": 6}}, seed=42)
        lo, hi = stats.mean_ci(r.values, r.counts, 0.99)
        self.assertTrue(lo <= 3.5 <= hi)

    def test_chi_square(self):
        good = run_spec({"kind": "dice", "params": {"trials": 200_000, "dice": 2, "sides": 6}}, seed=43)
        self.assertGreater(stats.chi_square_gof(good.counts, good.theory)["p"], 0.001)
        biased = run_spec({"kind": "coin", "params": {"trials": 100_000, "flips": 1, "p_heads": 0.52}}, seed=44)
        res = stats.chi_square_gof(biased.counts, np.array([0.5, 0.5]))   # claims fair coin
        self.assertLess(res["p"], 1e-6)


class ValidationTests(unittest.TestCase):
    def test_bad_inputs_raise_friendly_errors(self):
        bad = [{"kind": "coin", "params": {"trials": 0, "flips": 1, "p_heads": 0.5}},
               {"kind": "coin", "params": {"trials": 10, "flips": 1, "p_heads": 1.5}},
               {"kind": "dice", "params": {"trials": 10, "dice": 0, "sides": 6}},
               {"kind": "dice", "params": {"trials": 10, "dice": 2, "sides": 6, "op": "==", "k": 99}},
               {"kind": "birthday", "params": {"trials": 10, "people": 1, "days": 365}},
               {"kind": "cards", "params": {"trials": 10, "draw": 60, "target": "Aces"}},
               {"kind": "cards", "params": {"trials": 10, "draw": 5, "target": "Dragons"}},
               {"kind": "custom", "params": {"trials": 10, "outcomes": "a,0.5\nb,0.6"}},
               {"kind": "custom", "params": {"trials": 10, "outcomes": "only one,1"}},
               {"kind": "custom", "params": {"trials": 10, "outcomes": "a,x"}},
               {"kind": "nope", "params": {}}, {"kind": "coin", "params": {"trials": 99_000_000, "flips": 1, "p_heads": 0.5}}]
        for spec in bad:
            with self.assertRaises(ValueError, msg=str(spec)):
                run_spec(spec, seed=1)

    def test_custom_normalise_and_fractions(self):
        labels, p, vals = parse_custom("a, 1, 10\nb, 3, 20", normalize=True)
        self.assertTrue(np.allclose(p, [0.25, 0.75]))
        _, p2, _ = parse_custom("a,1/3\nb,2/3")
        self.assertAlmostEqual(p2.sum(), 1.0)


class HistoryTests(unittest.TestCase):
    def test_history_persists_and_exports(self):
        with tempfile.TemporaryDirectory() as d:
            s = Session(Path(d))
            r1 = s.run({"kind": "coin", "params": {"trials": 5000, "flips": 1, "p_heads": 0.5}}, seed=1)
            r2 = s.run({"kind": "dice", "params": {"trials": 5000, "dice": 2, "sides": 6, "op": "==", "k": 7}}, seed=2)
            self.assertEqual((r1.id, r2.id), (1, 2))
            s2 = Session(Path(d))                              # reload from disk
            self.assertEqual([x.id for x in s2.history.all()], [1, 2])
            self.assertEqual(s2.last.id, 2)
            back = s2.history.get(2)
            self.assertEqual(back.successes, r2.successes); self.assertAlmostEqual(back.p_theory, 1 / 6)
            summary, detail, conv = Path(d) / "s.csv", Path(d) / "d.csv", Path(d) / "c.csv"
            self.assertEqual(export_summary_csv(summary, s2.history.all()), 2)
            export_detail_csv(detail, back); export_convergence_csv(conv, back)
            with open(summary, encoding="utf-8-sig") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 2)
            self.assertAlmostEqual(float(rows[1]["theoretical_p"]), 1 / 6, places=6)
            self.assertAlmostEqual(float(rows[1]["experimental_p"]), r2.p_hat, places=6)
            with open(detail, encoding="utf-8-sig") as fh:
                drows = list(csv.reader(fh))
            self.assertEqual(len(drows), 2 + 11)               # comment + header + 11 sums
            with open(conv, encoding="utf-8-sig") as fh:
                self.assertGreater(len(list(csv.reader(fh))), 10)
            s2.history.delete(1); self.assertEqual(len(s2.history.all()), 1)
            s2.history.clear(); self.assertEqual(Session(Path(d)).history.all(), [])

    def test_corrupt_history_recovers(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "history.json").write_text("{broken")
            self.assertEqual(HistoryStore(Path(d) / "history.json").all(), [])


if __name__ == "__main__":
    unittest.main()

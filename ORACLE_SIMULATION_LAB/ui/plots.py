"""Matplotlib drawing routines (OBSIDIAN CORE styling). Pure functions of (Figure, data) — no Tk needed."""
from __future__ import annotations

import math

import numpy as np

from engine.result import Result
from ui.colors import C


def _style(ax, title: str = "", xlabel: str = "", ylabel: str = "") -> None:
    ax.set_facecolor(C.BG)
    for side in ax.spines.values():
        side.set_color(C.BORDER_HI)
    ax.tick_params(colors=C.SUBTEXT, labelsize=8)
    ax.grid(True, color=C.BORDER, linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=C.TEXT, fontsize=10, loc="left", fontweight="bold")
    ax.set_xlabel(xlabel, color=C.SUBTEXT, fontsize=8)
    ax.set_ylabel(ylabel, color=C.SUBTEXT, fontsize=8)


def _legend(ax, **kw) -> None:
    leg = ax.legend(facecolor=C.PANEL, edgecolor=C.BORDER_HI, fontsize=8, labelcolor=C.TEXT, **kw)
    if leg:
        leg.get_frame().set_alpha(0.95)


def _thin_ticks(ax, labels: list, max_ticks: int = 14) -> None:
    n = len(labels)
    step = max(1, math.ceil(n / max_ticks))
    ax.set_xticks(range(0, n, step))
    ax.set_xticklabels([labels[i] for i in range(0, n, step)], rotation=0 if n <= 12 else 45, ha="center" if n <= 12 else "right")


def _blank(fig, message: str) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    fig.text(0.5, 0.5, message, color=C.SUBTEXT, ha="center", va="center", fontsize=11, family="monospace")


def _distribution(ax, r: Result) -> None:
    x = np.arange(len(r.categories))
    obs = r.counts / r.trials
    ax.bar(x, obs, color=C.ACCENT, width=0.7, alpha=0.9, label="Experimental", zorder=2)
    if r.theory is not None:
        ax.plot(x, r.theory, color=C.TEXT, marker="o", markersize=4, linewidth=1.2, label="Theoretical", zorder=3)
    _thin_ticks(ax, [str(c) for c in r.categories])
    _style(ax, "Probability distribution", "Outcome", "Probability")
    _legend(ax, loc="best")


def _convergence(ax, r: Result, overlays: list | None = None) -> None:
    for o in overlays or []:
        ax.plot(o.running_x, o.running, linewidth=1.0, alpha=0.8, label=f"seed {o.seed}")
    if not overlays:
        ax.plot(r.running_x, r.running, color=C.ACCENT, linewidth=1.6, label="Running estimate")
    if r.p_theory is not None:
        n = r.running_x.astype(float)
        se = np.sqrt(r.p_theory * (1 - r.p_theory) / n)
        ax.fill_between(r.running_x, r.p_theory - 3 * se, r.p_theory + 3 * se, color=C.MUTED, alpha=0.22,
                        label="±3σ envelope", zorder=1)
        ax.axhline(r.p_theory, color=C.TEXT, linestyle="--", linewidth=1.1, label=f"Theory = {r.p_theory:.4f}")
        span = max(0.05, 3.5 * math.sqrt(r.p_theory * (1 - r.p_theory) / min(30, r.trials)))
        ax.set_ylim(max(0, r.p_theory - span), min(1, r.p_theory + span))
    ax.set_xscale("log")
    _style(ax, f"Convergence: {r.event}", "Trials (log scale)", "Running probability")
    _legend(ax, loc="upper right")


def draw_overview(fig, r: Result) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax1, ax2 = fig.subplots(1, 2)
    _distribution(ax1, r)
    _convergence(ax2, r)
    fig.tight_layout(pad=1.4)


def draw_distribution(fig, r: Result) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    _distribution(fig.subplots(1, 1), r)
    fig.tight_layout(pad=1.4)


def draw_convergence(fig, r: Result, overlays: list | None = None) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    _convergence(fig.subplots(1, 1), r, overlays)
    fig.tight_layout(pad=1.4)


def draw_theory_vs_experiment(fig, r: Result) -> None:
    if r.theory is None:
        return _blank(fig, "This experiment has no theoretical distribution.")
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax1, ax2 = fig.subplots(2, 1, gridspec_kw={"height_ratios": [3, 2]}, sharex=True)
    x = np.arange(len(r.categories))
    w = 0.38
    ax1.bar(x - w / 2, r.theory, w, color=C.MUTED, label="Theoretical", zorder=2)
    ax1.bar(x + w / 2, r.counts / r.trials, w, color=C.ACCENT, label="Experimental", zorder=2)
    _style(ax1, "Theoretical vs experimental probability", "", "Probability")
    _legend(ax1, loc="best")
    diff = r.counts / r.trials - r.theory
    band = 2 * np.sqrt(r.theory * (1 - r.theory) / r.trials)
    ax2.bar(x, diff, color=[C.ACCENT if abs(d) <= b else C.DANGER for d, b in zip(diff, band)], width=0.6, zorder=2)
    ax2.plot(x, band, color=C.TEXT, linestyle=":", linewidth=1, label="±2σ")
    ax2.plot(x, -band, color=C.TEXT, linestyle=":", linewidth=1)
    ax2.axhline(0, color=C.BORDER_HI, linewidth=1)
    _style(ax2, "", "Outcome", "Experimental − theory")
    _legend(ax2, loc="best")
    _thin_ticks(ax2, [str(c) for c in r.categories])
    fig.tight_layout(pad=1.2)


def draw_intervals(fig, r: Result, intervals: dict, level: float) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax = fig.subplots(1, 1)
    names = list(intervals)
    for i, name in enumerate(names):
        lo, hi = intervals[name]
        ax.plot([lo, hi], [i, i], color=C.ACCENT, linewidth=4, solid_capstyle="round")
        ax.plot([r.p_hat], [i], marker="D", color=C.BG, markeredgecolor=C.ACCENT, markersize=7)
        ax.text(hi, i + 0.18, f"[{lo:.4f}, {hi:.4f}]", color=C.SUBTEXT, fontsize=8, ha="right")
    if r.p_theory is not None:
        ax.axvline(r.p_theory, color=C.TEXT, linestyle="--", linewidth=1.2, label=f"True P = {r.p_theory:.4f}")
        _legend(ax, loc="best")
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names)
    ax.set_ylim(-0.6, len(names) - 0.3)
    _style(ax, f"{level * 100:.0f}% confidence intervals for P({r.event})", "Probability", "")
    ax.grid(False, axis="y")
    fig.tight_layout(pad=1.4)


def draw_coverage(fig, cov: dict) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax1, ax2 = fig.subplots(1, 2, gridspec_kw={"width_ratios": [2, 3]})
    names = list(cov["coverage"])
    vals = [cov["coverage"][m] * 100 for m in names]
    ax1.bar(names, vals, color=[C.ACCENT, C.MUTED, C.TEXT], width=0.55, zorder=2)
    ax1.axhline(cov["level"] * 100, color=C.DANGER, linestyle="--", linewidth=1.2, label="Nominal")
    for i, v in enumerate(vals):
        ax1.text(i, v + 0.3, f"{v:.1f}%", color=C.TEXT, ha="center", fontsize=8)
    ax1.set_ylim(max(0, min(vals) - 8), 100.5)
    _style(ax1, f"Coverage over {cov['reps']:,} repeats", "", "% intervals containing true p")
    ax1.tick_params(axis="x", labelsize=7)
    _legend(ax1, loc="lower right")
    lo, hi = cov["examples"]["Wilson"]
    for i, (a, b) in enumerate(zip(lo, hi)):
        hit = a <= cov["p"] <= b
        ax2.plot([a, b], [i, i], color=C.ACCENT if hit else C.DANGER, linewidth=1.6)
    ax2.axvline(cov["p"], color=C.TEXT, linestyle="--", linewidth=1.1)
    _style(ax2, "First 40 Wilson intervals (red = missed)", "Probability", "Repeat #")
    fig.tight_layout(pad=1.4)


def draw_birthday_curve(fig, curve: dict) -> None:
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax = fig.subplots(1, 1)
    ax.plot(curve["people"], curve["theory"], color=C.TEXT, linewidth=1.5, label="Theoretical")
    ax.scatter(curve["people"], curve["simulated"], s=14, color=C.ACCENT, zorder=3,
               label=f"Simulated ({curve['trials']:,} trials / point)")
    ax.axhline(0.5, color=C.MUTED, linestyle="--", linewidth=1)
    k = curve["first_over_half"]
    if k:
        ax.axvline(k, color=C.MUTED, linestyle="--", linewidth=1)
        ax.annotate(f"{k} people → ≥ 50%", (k, 0.5), xytext=(k + 2, 0.38), color=C.ACCENT, fontsize=9,
                    arrowprops=dict(arrowstyle="->", color=C.ACCENT))
    _style(ax, f"Birthday paradox: P(shared birthday) vs group size ({curve['days']} days)", "Group size", "Probability")
    _legend(ax, loc="lower right")
    fig.tight_layout(pad=1.4)


def draw_message(fig, message: str) -> None:
    _blank(fig, message)


def draw_moments(fig, values, probs, mean: float, sd: float, sim_counts=None) -> None:
    """Distribution bars with mean and ±1 SD marked; optional simulated frequencies."""
    fig.clear()
    fig.patch.set_facecolor(C.PANEL)
    ax = fig.subplots(1, 1)
    v = np.asarray(values, dtype=float)
    p = np.asarray(probs, dtype=float)
    width = 0.6 * (np.min(np.diff(np.sort(np.unique(v)))) if len(np.unique(v)) > 1 else 1.0)
    if sim_counts is not None:
        sc = np.asarray(sim_counts, dtype=float)
        ax.bar(v + width * 0.2, sc / sc.sum(), width * 0.45, color=C.ACCENT, label="Simulated", zorder=2)
        ax.bar(v - width * 0.2, p, width * 0.45, color=C.MUTED, label="Theoretical", zorder=2)
    else:
        ax.bar(v, p, width, color=C.ACCENT, label="Probability", zorder=2)
    ax.axvspan(mean - sd, mean + sd, color=C.MUTED, alpha=0.2, label=f"mean ± SD ({sd:.3f})")
    ax.axvline(mean, color=C.TEXT, linestyle="--", linewidth=1.2, label=f"E[X] = {mean:.3f}")
    _style(ax, "Distribution, expected value and spread", "Value of X", "Probability")
    _legend(ax, loc="best")
    fig.tight_layout(pad=1.4)

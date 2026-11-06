"""Plot experiments/results/*.json into slide-ready PNGs in experiments/figures/.

Layout per figure: takeaway title on top, chart(s) on the left with the key
points marked, a side panel with three headline numbers on the right, and the
experiment setup in a footer. Headline numbers are computed from the results,
never typed in.

Colors match the presentation deck (purple/blue night theme) and were checked
for colour-blind separation and contrast on the white chart surface.
Requires matplotlib + numpy (see AGENTS.md for the Python 3.13 numpy caveat).
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE / "figures"

INK = "#1F1B4D"  # deck navy, used for all text
MUTED = "#6B6880"
GRID = "#E4E2EE"
PANEL = "#EEEDF6"
BASELINE = "#A3A1B5"
C1, C2, C3 = "#5A47C7", "#1E8FC0", "#D9741A"  # validated categorical order

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"],
    "font.size": 14,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": GRID,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 1,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
    "lines.linewidth": 2.5,
})

# (big number, color, explanation)
Stat = Tuple[str, str, str]


def load(name: str):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def mean_std(values):
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def layout(title: str, footer: str, stats: Sequence[Stat], ncols: int = 1,
           width_ratios: Sequence[float] | None = None) -> Tuple[plt.Figure, List[plt.Axes]]:
    """Figure with takeaway title, `ncols` chart axes on the left and a stat panel on the right."""
    fig = plt.figure(figsize=(16, 7))
    fig.text(0.015, 0.94, title, fontsize=25, fontweight="bold", color=INK, va="center")
    fig.text(0.015, 0.03, footer, fontsize=12, color=MUTED, va="center")

    outer = fig.add_gridspec(1, 2, width_ratios=[2.7, 1], left=0.06, right=0.985, top=0.80, bottom=0.14, wspace=0.08)
    inner = outer[0].subgridspec(1, ncols, width_ratios=width_ratios, wspace=0.12 if ncols == 3 else 0.22)
    axes = [fig.add_subplot(inner[i]) for i in range(ncols)]

    panel = fig.add_subplot(outer[1])
    panel.axis("off")
    panel.add_patch(FancyBboxPatch((0, -0.08), 1, 1.2, boxstyle="round,pad=0,rounding_size=0.04",
                                   transform=panel.transAxes, facecolor=PANEL, edgecolor="none", clip_on=False))
    for i, (big, color, text) in enumerate(stats):
        y = 0.97 - i * 0.38
        panel.text(0.08, y, big, transform=panel.transAxes, fontsize=34, fontweight="bold", color=color, va="top")
        panel.text(0.08, y - 0.15, text, transform=panel.transAxes, fontsize=13, color=INK, va="top",
                   wrap=True, linespacing=1.3)
    return fig, axes


def ring(ax, x, y, color) -> None:
    """Hollow ring around a data point the side panel talks about."""
    ax.plot([x], [y], marker="o", markersize=17, markerfacecolor="none", markeredgecolor=color,
            markeredgewidth=2.5, zorder=5)


def save(fig, name: str) -> None:
    """White rounded card behind everything so the PNG sits cleanly on the deck."""
    fig.patches.append(FancyBboxPatch((0.003, 0.005), 0.994, 0.99, boxstyle="round,pad=0,rounding_size=0.015",
                                      transform=fig.transFigure, facecolor="white", edgecolor="none", zorder=-10))
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=150, transparent=True)
    plt.close(fig)
    print("wrote", FIGURES / f"{name}.png")


def plot_comparison() -> None:
    rows = load("comparison")
    scenarios = [("P08-SKILL-PRIORITY", "Skill priority"), ("P08-SCHEDULE-PRIORITY", "Schedule priority"),
                 ("P08-ROLE-PRIORITY", "Role priority"), ("P08-WEIGHT-TRADEOFF", "Even weights")]

    def key(r):
        return r["algo"] if r["algo"] != "sa" else f"sa_{r['iterations']}"

    groups: Dict[tuple, List[float]] = defaultdict(list)
    seconds: Dict[str, List[float]] = defaultdict(list)
    for r in rows:
        groups[(r["scenario"], key(r))].append(r["J"])
        seconds[key(r)].append(r["seconds"])
    mean = {k: statistics.mean(v) for k, v in groups.items()}
    secs = {k: statistics.mean(v) for k, v in seconds.items()}
    seeds = len(groups[(scenarios[0][0], "hc")])

    cuts = [1 - mean[(sid, "hc")] / mean[(sid, "random")] for sid, _ in scenarios]
    best = max(range(len(scenarios)), key=lambda i: cuts[i])
    sa1k_gap = [mean[(sid, "sa_1000")] / mean[(sid, "hc")] - 1 for sid, _ in scenarios]
    sa20k_gap = max(abs(mean[(sid, "sa_20000")] - mean[(sid, "hc")]) for sid, _ in scenarios)
    speedup = secs["hc"] / secs["sa_20000"]

    fig, (ax,) = layout(
        f"Local search halves the cost; SA matches HC {speedup:.1f}x faster",
        f"60 students · teams of 4 · mean ± std of {seeds} seeds · lower J is better",
        [
            (f"−{cuts[best]:.0%}", C1,
             f"Hill Climbing vs random on {scenarios[best][1].lower()}\n"
             f"(J {mean[(scenarios[best][0], 'random')]:.2f} → {mean[(scenarios[best][0], 'hc')]:.2f});"
             f" at least −{min(cuts):.0%}\nin every scenario"),
            (f"{speedup:.1f}x", C3,
             f"faster: SA 20k steps vs HC\n({secs['sa_20000']:.1f} s vs {secs['hc']:.1f} s per run)\n"
             f"at the same J (≤ {sa20k_gap:.2f} apart)"),
            (f"+{min(sa1k_gap):.0%}–{max(sa1k_gap):.0%}", C2,
             "higher J with only 1k SA steps:\ntoo few steps to cool down"),
        ],
    )
    methods = [("random", "Random baseline", BASELINE), ("hc", "Hill Climbing", C1),
               ("sa_1000", "SA, 1k steps", C2), ("sa_20000", "SA, 20k steps", C3)]
    width = 0.2
    for m, (method, label, color) in enumerate(methods):
        means, stds = zip(*(mean_std(groups[(sid, method)]) for sid, _ in scenarios))
        xs = [i + (m - 1.5) * width for i in range(len(scenarios))]
        ax.bar(xs, means, width - 0.03, yerr=stds, color=color, label=label,
               error_kw={"ecolor": INK, "elinewidth": 1.2, "capsize": 3})
        for x, v, s in zip(xs, means, stds):
            ax.text(x, v + s + 0.006, f"{v:.2f}", ha="center", va="bottom", fontsize=10, color=INK)

    # Highlight: arrow from the random bar down to the HC bar in the best scenario.
    x_rand, x_hc = best - 1.5 * width, best - 0.5 * width
    y_rand, y_hc = mean[(scenarios[best][0], "random")], mean[(scenarios[best][0], "hc")]
    ax.annotate("", xy=(x_hc, y_hc + 0.03), xytext=(x_rand + 0.1, y_rand),
                arrowprops={"arrowstyle": "-|>", "color": C1, "lw": 2.5})
    ax.text(x_hc + 0.08, (y_rand + y_hc) / 2 + 0.02, f"−{cuts[best]:.0%}", color=C1, fontsize=18, fontweight="bold")

    ax.set_xticks(range(len(scenarios)), [name for _, name in scenarios])
    ax.tick_params(axis="x", colors=INK, labelsize=14)
    ax.set_ylabel("Final cost J")
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=13, handlelength=1.2)
    save(fig, "1_comparison")


def plot_weight_sweep() -> None:
    rows = load("weight_sweep")
    terms = [("skill_imbalance", "Skill imbalance", C1), ("schedule_conflict", "Schedule conflict", C2),
             ("role_imbalance", "Role imbalance", C3)]
    curve: Dict[tuple, List[float]] = defaultdict(list)
    for r in rows:
        for term, _, _ in terms:
            curve[(r["swept"], term, r["value"])].append(r["terms"][term])
    avg = {k: statistics.mean(v) for k, v in curve.items()}
    seeds = len(next(iter(curve.values())))

    skill0, skill1 = avg[("w1", "skill_imbalance", 0.0)], avg[("w1", "skill_imbalance", 1.0)]
    sched0, sched1 = avg[("w1", "schedule_conflict", 0.0)], avg[("w1", "schedule_conflict", 1.0)]
    role_floor = min(avg[("w3", "role_imbalance", v / 10)] for v in range(11))
    # Smallest w3 whose role imbalance is within 5% of the floor.
    enough = min(v / 10 for v in range(11) if avg[("w3", "role_imbalance", v / 10)] <= role_floor * 1.05)
    role0 = avg[("w3", "role_imbalance", 0.0)]

    fig, axes = layout(
        "Every weight buys its own term at the cost of the others",
        f"SA 20k steps · mean ± std of {seeds} seeds per point · swept weight from 0 to 1, "
        "the other two share the rest · w4 is always 0",
        [
            (f"−{1 - skill1 / skill0:.0%}", C1, f"skill imbalance as w1 goes 0 → 1\n({skill0:.3f} → {skill1:.3f})"),
            (f"{sched1 / sched0:.1f}x", C2, f"schedule conflict at the same time\n({sched0:.2f} → {sched1:.2f}): "
                                           "balancing skills\nsplits up shared free slots"),
            (f"w3 = {enough:.1f}", C3, f"is enough: role imbalance already\nat its floor ({role0:.2f} → {role_floor:.2f})"),
        ],
        ncols=3,
    )
    panels = [("w1", "Sweep w1 (skill)"), ("w2", "Sweep w2 (schedule)"), ("w3", "Sweep w3 (role)")]
    for ax, (swept, title) in zip(axes, panels):
        for term, label, color in terms:
            xs = [v / 10 for v in range(11)]
            stats = [mean_std(curve[(swept, term, x)]) for x in xs]
            ax.fill_between(xs, [m - s for m, s in stats], [m + s for m, s in stats], color=color, alpha=0.15, lw=0)
            ax.plot(xs, [m for m, _ in stats], color=color, marker="o", markersize=5, label=label)
        ax.set_title(title, loc="left")
        ax.set_xlabel(swept)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.02, 0.78)
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)
    axes[0].set_ylabel("Term value (lower is better)")
    ring(axes[0], 1.0, skill1, C1)
    ring(axes[0], 1.0, sched1, C2)
    axes[2].axvline(enough, color=MUTED, ls="--", lw=1.5)
    axes[2].text(enough + 0.03, 0.74, f"w3 = {enough:.1f}", color=MUTED, fontsize=12, va="top")
    ring(axes[2], enough, avg[("w3", "role_imbalance", enough)], C3)
    axes[0].legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.08), fontsize=13, handlelength=1.2)
    save(fig, "2_weight_sweep")


def plot_sa_parameters() -> None:
    rows = load("sa")
    budget: Dict[int, List[float]] = defaultdict(list)
    t0: Dict[float, List[float]] = defaultdict(list)
    hc: List[float] = []
    for r in rows:
        if r["exp"] == "sa_t0":
            t0[r["t0"]].append(r["J"])
        elif r["algo"] == "sa":
            budget[r["iterations"]].append(r["J"])
        else:
            hc.append(r["J"])
    seeds = len(hc)
    hc_mean, hc_std = mean_std(hc)
    steps = sorted(budget)
    steps_stats = [mean_std(budget[x]) for x in steps]
    first_win = next(x for x, (m, _) in zip(steps, steps_stats) if m < hc_mean)
    temps = sorted(t0)
    temp_stats = [mean_std(t0[x]) for x in temps]
    best_i = min(range(len(temps)), key=lambda i: temp_stats[i][0])
    default_i = min(range(len(temps)), key=lambda i: abs(temps[i] - 0.05))
    hottest = temp_stats[-1][0]

    fig, (ax1, ax2) = layout(
        "SA needs enough steps and a cool start",
        f"Even weights · 60 students, teams of 4 · mean ± std of {seeds} seeds · "
        "right: 20k steps, cooling rate scaled to the step budget",
        [
            (f"{first_win // 1000}k steps", C2,
             f"for SA to beat Hill Climbing\n(J {dict(zip(steps, steps_stats))[first_win][0]:.3f} vs {hc_mean:.3f})"),
            (f"T0 ≈ {temps[best_i]:.3g}", C3,
             f"gives the best J ({temp_stats[best_i][0]:.3f}); the default\n"
             f"T0 = 0.05 gives {temp_stats[default_i][0]:.3f}"),
            (f"+{hottest / temp_stats[best_i][0] - 1:.0%}", C3,
             f"higher J at T0 = 1: a too-hot start\nnever settles down"),
        ],
        ncols=2,
    )
    ax1.axhspan(hc_mean - hc_std, hc_mean + hc_std, color=C1, alpha=0.12, lw=0)
    ax1.axhline(hc_mean, color=C1, ls="--", lw=2, label="Hill Climbing")
    ax1.fill_between(steps, [m - s for m, s in steps_stats], [m + s for m, s in steps_stats], color=C2, alpha=0.15, lw=0)
    ax1.plot(steps, [m for m, _ in steps_stats], color=C2, marker="o", markersize=6, label="Simulated Annealing")
    ring(ax1, first_win, dict(zip(steps, steps_stats))[first_win][0], C2)
    ax1.set_xscale("log")
    ax1.set_xlabel("SA steps (log scale)")
    ax1.set_ylabel("Final cost J")
    ax1.set_title("Step budget", loc="left")
    ax1.legend(loc="upper right", fontsize=13)

    ax2.fill_between(temps, [m - s for m, s in temp_stats], [m + s for m, s in temp_stats], color=C3, alpha=0.15, lw=0)
    ax2.plot(temps, [m for m, _ in temp_stats], color=C3, marker="o", markersize=6)
    ring(ax2, temps[best_i], temp_stats[best_i][0], C3)
    ax2.axvline(0.05, color=MUTED, ls="--", lw=1.5)
    ax2.text(0.05 * 0.85, 0.235, "default\nT0 = 0.05", color=MUTED, fontsize=12, va="top", ha="right")
    ax2.set_xscale("log")
    ax2.set_xlabel("Initial temperature T0 (log scale)")
    ax2.set_title("Initial temperature", loc="left")
    ax1.set_ylim(0.12, 0.24)
    ax2.set_ylim(0.12, 0.24)
    ax2.tick_params(labelleft=False)
    save(fig, "3_sa_parameters")


def best_so_far(values):
    out, best = [], float("inf")
    for v in values:
        best = min(best, v)
        out.append(best)
    return out


def plot_convergence() -> None:
    data = load("convergence")
    full, fixture = data["full"], data["fixture"]
    hc_final, hc_evals, hc_swaps = full["hc"]["J"][-1], full["hc"]["evals"][-1], len(full["hc"]["J"]) - 1
    sa_final = min(full["sa_50000"]["J"])
    fx_hc = fixture["hc"]["J"][0]
    fx_sa = fixture["sa_300"]["J"]
    fx_best = min(fx_sa)
    fx_when = fx_sa.index(fx_best) + 1

    fig, (ax1, ax2) = layout(
        "HC descends steadily; SA explores, then overtakes",
        "Even weights · seed 42 · x = objective evaluations, the shared cost of both methods · "
        "right: P08-HC-LOCAL-OPTIMUM fixture, skill weight only",
        [
            (f"{fx_hc:.3f} → {fx_best:.3f}", C2,
             f"on the fixture SA escapes after\n{fx_when} evaluations; HC never moves"),
            (f"{hc_swaps} swaps", C1, f"for HC to converge (J = {hc_final:.3f}),\n~{hc_evals / 1000:.0f}k evaluations"),
            (f"−{1 - sa_final / hc_final:.0%}", C3,
             f"lower final J for SA 50k steps\n({sa_final:.3f}) at a similar budget"),
        ],
        ncols=2,
        width_ratios=[1.6, 1],
    )
    for key, label, color in (("sa_50000", "SA, 50k steps", C3), ("sa_1000", "SA, 1k steps", C2)):
        ax1.plot(full[key]["evals"], best_so_far(full[key]["J"]), color=color, label=label)
    ax1.plot(full["hc"]["evals"][1:], full["hc"]["J"][1:], color=C1, marker="o", markersize=4,
             label="Hill Climbing")
    ring(ax1, hc_evals, hc_final, C1)
    ring(ax1, len(full["sa_50000"]["J"]), sa_final, C3)
    ax1.set_xscale("log")
    ax1.set_xlabel("Objective evaluations (log scale)")
    ax1.set_ylabel("Best cost J so far")
    ax1.set_title("60 students", loc="left")
    ax1.legend(loc="lower left", fontsize=13)

    ax2.plot(fixture["sa_300"]["evals"], fx_sa, color=C2, lw=1.8, label="SA")
    ax2.plot([1, len(fx_sa)], [fx_hc, fx_hc], color=C1, lw=3, ls="--", label="HC (stuck)")
    ring(ax2, fx_when, fx_best, C2)
    ax2.set_xlabel("Objective evaluations")
    ax2.set_ylabel("Current cost J")
    ax2.set_title("Local-optimum fixture", loc="left")
    ax2.legend(loc="center right", fontsize=13)
    save(fig, "4_convergence")


if __name__ == "__main__":
    plot_comparison()
    plot_weight_sweep()
    plot_sa_parameters()
    plot_convergence()

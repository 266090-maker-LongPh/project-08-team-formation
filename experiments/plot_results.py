"""Plot experiments/results/*.json into slide-ready PNGs in experiments/figures/.

Colors match the presentation deck (purple/blue night theme) and were checked
for colour-blind separation and contrast on the white chart surface.
Requires matplotlib + numpy (see the README note in experiments/).
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path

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
BASELINE = "#A3A1B5"
C1, C2, C3 = "#5A47C7", "#1E8FC0", "#D9741A"  # validated categorical order

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"],
    "font.size": 15,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": GRID,
    "axes.titlesize": 17,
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


def load(name: str):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def mean_std(values):
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def save(fig, name: str) -> None:
    """White rounded card behind the axes so the PNG sits cleanly on the deck."""
    fig.patches.append(FancyBboxPatch((0.004, 0.006), 0.992, 0.988, boxstyle="round,pad=0,rounding_size=0.02",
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

    groups = defaultdict(list)
    seconds = defaultdict(list)
    for r in rows:
        groups[(r["scenario"], key(r))].append(r["J"])
        seconds[key(r)].append(r["seconds"])
    seeds = len(groups[(scenarios[0][0], "hc")])
    methods = [("random", "Random baseline", BASELINE), ("hc", "Hill Climbing", C1),
               ("sa_1000", "SA, 1k steps", C2), ("sa_20000", "SA, 20k steps", C3)]

    fig, ax = plt.subplots(figsize=(14, 6.2))
    width = 0.2
    for m, (method, label, color) in enumerate(methods):
        avg_s = statistics.mean(seconds[method])
        means, stds = zip(*(mean_std(groups[(sid, method)]) for sid, _ in scenarios))
        xs = [i + (m - 1.5) * width for i in range(len(scenarios))]
        legend = label if method == "random" else f"{label} ({avg_s:.1f} s/run)"
        ax.bar(xs, means, width - 0.03, yerr=stds, color=color, label=legend,
               error_kw={"ecolor": INK, "elinewidth": 1.2, "capsize": 3})
        for x, v, s in zip(xs, means, stds):
            ax.text(x, v + s + 0.006, f"{v:.2f}", ha="center", va="bottom", fontsize=11, color=INK)
    ax.set_xticks(range(len(scenarios)), [name for _, name in scenarios])
    ax.tick_params(axis="x", colors=INK, labelsize=15)
    ax.set_ylabel("Cost J (lower is better)")
    ax.grid(axis="x", visible=False)
    fig.suptitle("HC and SA cut J by 50-70% vs random; SA (20k steps) matches HC 2.5x faster",
                 x=0.012, ha="left", fontsize=18, fontweight="bold", color=INK)
    ax.set_title(f"Final cost J, mean ± std over {seeds} seeds · 60 students, teams of 4", loc="left",
                 fontsize=14, fontweight="normal", color=MUTED)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=13)
    fig.tight_layout()
    save(fig, "1_comparison")


def plot_weight_sweep() -> None:
    rows = load("weight_sweep")
    terms = [("skill_imbalance", "Skill imbalance", C1), ("schedule_conflict", "Schedule conflict", C2),
             ("role_imbalance", "Role imbalance", C3)]
    panels = [("w1", "Sweep w1 (skill)"), ("w2", "Sweep w2 (schedule)"), ("w3", "Sweep w3 (role)")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8), sharey=True)
    for ax, (swept, title) in zip(axes, panels):
        for term, label, color in terms:
            by_value = defaultdict(list)
            for r in rows:
                if r["swept"] == swept:
                    by_value[r["value"]].append(r["terms"][term])
            xs = sorted(by_value)
            stats = [mean_std(by_value[x]) for x in xs]
            means = [m for m, _ in stats]
            ax.fill_between(xs, [m - s for m, s in stats], [m + s for m, s in stats], color=color, alpha=0.15, lw=0)
            ax.plot(xs, means, color=color, marker="o", markersize=6, label=label)
        ax.set_title(title, loc="left")
        ax.set_xlabel(f"{swept}  (other two share 1 − {swept})")
        ax.set_xlim(0, 1)
    axes[0].set_ylabel("Term value (lower is better)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=3, loc="lower center", fontsize=14)
    fig.suptitle("Raising one weight improves its own term and worsens the others (SA 20k, 5 seeds, ± std)",
                 x=0.012, ha="left", fontsize=18, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "2_weight_sweep")


def plot_sa_parameters() -> None:
    rows = load("sa")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), sharey=True)

    budget = defaultdict(list)
    hc = []
    for r in rows:
        if r["exp"] == "sa_budget" and r["algo"] == "sa":
            budget[r["iterations"]].append(r["J"])
        elif r["exp"] == "sa_budget":
            hc.append(r["J"])
    xs = sorted(budget)
    stats = [mean_std(budget[x]) for x in xs]
    hc_mean, hc_std = mean_std(hc)
    ax1.axhspan(hc_mean - hc_std, hc_mean + hc_std, color=C1, alpha=0.12, lw=0)
    ax1.axhline(hc_mean, color=C1, ls="--", lw=2)
    ax1.text(xs[0], hc_mean - 0.004, f"Hill Climbing  J = {hc_mean:.3f}", color=C1, va="top", fontsize=13)
    ax1.fill_between(xs, [m - s for m, s in stats], [m + s for m, s in stats], color=C2, alpha=0.15, lw=0)
    ax1.plot(xs, [m for m, _ in stats], color=C2, marker="o", markersize=6, label="Simulated Annealing")
    ax1.set_xscale("log")
    ax1.set_xlabel("SA iterations (log scale)")
    ax1.set_ylabel("Final cost J")
    ax1.set_title("More steps → SA catches up with HC", loc="left")
    ax1.legend(loc="upper right", fontsize=13)

    t0 = defaultdict(list)
    for r in rows:
        if r["exp"] == "sa_t0":
            t0[r["t0"]].append(r["J"])
    xs = sorted(t0)
    stats = [mean_std(t0[x]) for x in xs]
    ax2.fill_between(xs, [m - s for m, s in stats], [m + s for m, s in stats], color=C3, alpha=0.15, lw=0)
    ax2.plot(xs, [m for m, _ in stats], color=C3, marker="o", markersize=6)
    ax2.axvline(0.05, color=MUTED, ls=":", lw=1.5)
    ax2.text(0.05, ax2.get_ylim()[1], " default T0 = 0.05", color=MUTED, va="top", fontsize=12)
    ax2.set_xscale("log")
    ax2.set_xlabel("Initial temperature T0 (log scale), 20k steps")
    ax2.set_title("T0 above ~0.01 hurts; colder is safe", loc="left")
    fig.tight_layout()
    save(fig, "3_sa_parameters")


def best_so_far(values):
    out, best = [], float("inf")
    for v in values:
        best = min(best, v)
        out.append(best)
    return out


def plot_convergence() -> None:
    data = load("convergence")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw={"width_ratios": [1.6, 1]})

    full = data["full"]
    for key, label, color in (("sa_50000", "SA, 50k steps", C3), ("sa_1000", "SA, 1k steps", C2)):
        ax1.plot(full[key]["evals"], best_so_far(full[key]["J"]), color=color, label=label)
    ax1.plot(full["hc"]["evals"][1:], full["hc"]["J"][1:], color=C1, marker="o", markersize=5,
             label="Hill Climbing (1 dot = 1 swap)")
    ax1.set_xscale("log")
    ax1.set_xlabel("Objective evaluations (log scale)")
    ax1.set_ylabel("Best cost J so far")
    ax1.set_title("60 students, even weights", loc="left")
    ax1.legend(loc="lower left", fontsize=13)

    fixture = data["fixture"]
    ax2.plot(fixture["sa_300"]["evals"], fixture["sa_300"]["J"], color=C2, lw=2, label="Simulated Annealing")
    hc_j = fixture["hc"]["J"][0]
    ax2.plot([1, 300], [hc_j, hc_j], color=C1, lw=3, ls="--", label="Hill Climbing (stuck)")
    ax2.set_xlabel("Objective evaluations")
    ax2.set_ylabel("Current cost J (skill only)")
    ax2.set_title("Fixture: HC stuck, SA escapes", loc="left")
    ax2.legend(loc="center right", fontsize=13)
    fig.tight_layout()
    save(fig, "4_convergence")


if __name__ == "__main__":
    plot_comparison()
    plot_weight_sweep()
    plot_sa_parameters()
    plot_convergence()

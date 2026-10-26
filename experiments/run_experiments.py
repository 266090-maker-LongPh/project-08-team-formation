"""Experiments for the Project 08 midterm analysis.

Runs four experiments on the committed synthetic cohort and writes the raw
numbers to experiments/results/*.json (plot them with plot_results.py):

1. weight_sweep  - sweep one weight continuously from 0 to 1 (the other two
                   share the rest) and measure each objective term.
2. sa_budget     - SA final J vs. iteration budget, with Hill Climbing as reference.
   sa_t0         - SA final J vs. initial temperature T0.
3. comparison    - Random vs. HC vs. SA over many seeds on the four scenarios.
4. convergence   - J per objective evaluation for HC and SA (full cohort and
                   the P08-HC-LOCAL-OPTIMUM fixture).

Usage: python experiments/run_experiments.py [--seeds 5] [--workers 8]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "starter"))

import loader  # noqa: E402
import student_core  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parent / "results"
TEAM_SIZE = 4
TERMS = ("w1", "w2", "w3")  # w4 (team size) is always 0: 60 splits evenly and swaps keep sizes.
TERM_NAMES = {"w1": "skill_imbalance", "w2": "schedule_conflict", "w3": "role_imbalance"}

# Default SA schedule (T0=0.05, alpha=0.995 over 1000 steps). For a budget of N
# steps alpha is rescaled to alpha**(1000/N) so the final temperature is the same.
DEFAULT_T0 = 0.05
DEFAULT_ALPHA = 0.995
TUNED_ITERATIONS = 20000

CONFIG = loader.load_config()
STUDENTS = loader.load_students()
BY_ID = loader.students_by_id(STUDENTS)
SCENARIOS = loader.load_scenarios()


def alpha_for(iterations: int) -> float:
    return DEFAULT_ALPHA ** (1000 / iterations)


def terms_of(teams: Dict[str, List[str]]) -> Dict[str, float]:
    """Raw value of each objective term (weight 1 on that term, 0 elsewhere)."""
    out = {}
    for key, name in TERM_NAMES.items():
        one_hot = {w: float(w == key) for w in ("w1", "w2", "w3", "w4")}
        out[name] = student_core.objective(teams, BY_ID, CONFIG, one_hot)
    return out


def run_one(job: dict) -> dict:
    """Run one optimizer job. Top-level so multiprocessing can pickle it."""
    weights = job["weights"]
    baseline = loader.random_baseline(STUDENTS, TEAM_SIZE, seed=job["seed"])
    start = time.perf_counter()
    if job["algo"] == "random":
        teams = baseline
    elif job["algo"] == "hc":
        teams = student_core.hill_climbing(
            STUDENTS, CONFIG, weights, TEAM_SIZE, initial_teams=baseline, seed=job["seed"]
        )
    else:
        iterations = job.get("iterations", 1000)
        teams = student_core.simulated_annealing(
            STUDENTS,
            CONFIG,
            weights,
            TEAM_SIZE,
            initial_teams=baseline,
            max_iterations=iterations,
            seed=job["seed"],
            initial_temperature=job.get("t0", DEFAULT_T0),
            cooling_rate=job.get("alpha", alpha_for(iterations)),
        )
    seconds = time.perf_counter() - start
    return {
        **job,
        "J": student_core.objective(teams, BY_ID, CONFIG, weights),
        "terms": terms_of(teams),
        "seconds": seconds,
    }


def weight_sweep_jobs(seeds: int) -> List[dict]:
    jobs = []
    for swept in TERMS:
        for step in range(11):
            value = step / 10
            others = [t for t in TERMS if t != swept]
            weights = {swept: value, others[0]: (1 - value) / 2, others[1]: (1 - value) / 2, "w4": 0.0}
            for seed in range(seeds):
                jobs.append(
                    {"exp": "weight_sweep", "swept": swept, "value": value, "weights": weights,
                     "algo": "sa", "iterations": TUNED_ITERATIONS, "seed": seed}
                )
    return jobs


def sa_jobs(seeds: int) -> List[dict]:
    weights = find_weights("P08-WEIGHT-TRADEOFF")
    jobs = []
    for iterations in (500, 1000, 2000, 5000, 10000, 20000, 50000):
        for seed in range(seeds):
            jobs.append({"exp": "sa_budget", "weights": weights, "algo": "sa",
                         "iterations": iterations, "seed": seed})
    for seed in range(seeds):
        jobs.append({"exp": "sa_budget", "weights": weights, "algo": "hc", "seed": seed})
    for exponent in range(-16, 1):  # T0 = 10**(-4) .. 10**0 in quarter-decade steps
        t0 = 10 ** (exponent / 4)
        for seed in range(seeds):
            jobs.append({"exp": "sa_t0", "weights": weights, "algo": "sa", "t0": t0,
                         "iterations": TUNED_ITERATIONS, "seed": seed})
    return jobs


def comparison_jobs(seeds: int) -> List[dict]:
    jobs = []
    for scenario_id in ("P08-SKILL-PRIORITY", "P08-SCHEDULE-PRIORITY", "P08-ROLE-PRIORITY", "P08-WEIGHT-TRADEOFF"):
        weights = find_weights(scenario_id)
        for seed in range(seeds):
            for algo, extra in (("random", {}), ("hc", {}), ("sa", {"iterations": 1000}),
                                ("sa", {"iterations": TUNED_ITERATIONS})):
                jobs.append({"exp": "comparison", "scenario": scenario_id, "weights": weights,
                             "algo": algo, "seed": seed, **extra})
    return jobs


def find_weights(scenario_id: str) -> Dict[str, float]:
    scenario = loader.find_scenario(SCENARIOS, scenario_id)
    return scenario.get("example_weights") or scenario["recommended_weights_to_reproduce"]


def convergence() -> dict:
    """J traces, x = number of objective evaluations, so HC and SA share one axis."""
    weights = find_weights("P08-WEIGHT-TRADEOFF")
    baseline = loader.random_baseline(STUDENTS, TEAM_SIZE, seed=42)
    num_teams = len(baseline)
    # One steepest-descent iteration evaluates every 1-for-1 swap between every pair of teams.
    hc_evals_per_step = num_teams * (num_teams - 1) // 2 * TEAM_SIZE * TEAM_SIZE

    hc_history: List[float] = []
    student_core.hill_climbing(STUDENTS, CONFIG, weights, TEAM_SIZE, initial_teams=baseline, history=hc_history)
    traces = {"hc": {"evals": [i * hc_evals_per_step for i in range(len(hc_history))], "J": hc_history}}
    for iterations in (1000, 50000):
        history: List[float] = []
        student_core.simulated_annealing(
            STUDENTS, CONFIG, weights, TEAM_SIZE, initial_teams=baseline, max_iterations=iterations,
            seed=42, history=history, cooling_rate=alpha_for(iterations),
        )
        traces[f"sa_{iterations}"] = {"evals": list(range(1, iterations + 1)), "J": history}

    fixture = loader.find_scenario(SCENARIOS, "P08-HC-LOCAL-OPTIMUM")
    start = fixture["start_assignment"]
    ids = {sid for members in start.values() for sid in members}
    pool = [s for s in STUDENTS if s["student_id"] in ids]
    fw = fixture["recommended_weights_to_reproduce"]
    fixture_traces = {}
    hc_history = []
    student_core.hill_climbing(pool, CONFIG, fw, TEAM_SIZE, initial_teams=start, history=hc_history)
    fixture_traces["hc"] = {"evals": [i * 16 for i in range(len(hc_history))], "J": hc_history}
    history = []
    student_core.simulated_annealing(pool, CONFIG, fw, TEAM_SIZE, initial_teams=start,
                                     max_iterations=300, seed=42, history=history)
    fixture_traces["sa_300"] = {"evals": list(range(1, 301)), "J": history}
    return {"weights": weights, "full": traces, "fixture": fixture_traces}


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=5, help="Seeds per sweep point (comparison uses 2x).")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    experiments = {
        "weight_sweep": weight_sweep_jobs(args.seeds),
        "sa": sa_jobs(args.seeds),
        "comparison": comparison_jobs(args.seeds * 2),
    }
    with Pool(args.workers) as pool:
        for name, jobs in experiments.items():
            start = time.perf_counter()
            results = pool.map(run_one, jobs, chunksize=1)
            (RESULTS_DIR / f"{name}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
            print(f"{name}: {len(jobs)} runs in {time.perf_counter() - start:.0f}s", flush=True)

    start = time.perf_counter()
    (RESULTS_DIR / "convergence.json").write_text(json.dumps(convergence()), encoding="utf-8")
    print(f"convergence: done in {time.perf_counter() - start:.0f}s", flush=True)


if __name__ == "__main__":
    main()

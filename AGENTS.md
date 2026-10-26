# AGENTS.md

## Project overview

Smart Team Formation Optimizer — Project 08 of course **61FIT3AIN (Artificial Intelligence)**.
Partition 60 synthetic students into teams of 3–4 by minimizing a weighted cost
`J = w1·skill_imbalance + w2·schedule_conflict + w3·role_imbalance + w4·team_size_penalty`
with Local Search (Hill Climbing, Simulated Annealing). Python + Streamlit.

- `starter/student_core.py` — graded AI core: `objective`, `hill_climbing`, `simulated_annealing`. All optimization logic lives here.
- `starter/loader.py` — infrastructure: data loaders and `random_baseline`. No optimization logic.
- `starter/app.py` — Streamlit dashboard; calls only `loader` and `student_core`.
- `data/` — `config.json`, `scenarios.json` (5 benchmark scenarios), `students_seed42.csv`, `SHA256SUMS`. See `data/README.md`.
- `scripts/generate_students.py` — deterministic data generator.
- `experiments/` — `run_experiments.py` (weight sweep, SA budget/T0 sweep, multi-seed comparison, convergence) and `plot_results.py` (slide-ready charts). Uses the optional `history=`, `initial_temperature=`, `cooling_rate=` arguments of the core.
- Known env issue: the pinned `numpy==1.26.4` has no Python 3.13 wheel; in the 3.13 venv it crashes on import, so plotting needs Python 3.11 or a newer numpy/matplotlib.
- `tests/test_project_08_sanity.py` — data/fixture sanity tests.
- `PROJECT_OVERVIEW.md` — human-readable overview (Vietnamese), current status and known gaps.
- `project-08-team-formation/` is a local virtualenv, not source. Never edit or search inside it.

All student records are synthetic educational data.

## Setup commands

- Create venv: `python -m venv .venv` (README targets Python 3.11; the existing local venv `project-08-team-formation/` is 3.13)
- Activate (Windows): `.venv\Scripts\activate` — (macOS/Linux): `source .venv/bin/activate`
- Install deps: `pip install -r requirements.txt`
- Run app: `streamlit run starter/app.py`
- Run experiments (pure Python, ~5 min, writes `experiments/results/*.json`): `python experiments/run_experiments.py --workers 8`
- Plot experiment figures (needs working numpy/matplotlib, writes `experiments/figures/*.png`): `python experiments/plot_results.py`
- Regenerate committed data (byte-identical): `python scripts/generate_students.py --seed 42`
- Regenerate checksums: `python scripts/generate_students.py --seed 42 --write-sha256sums`

## Testing instructions

- Run all tests from the repo root: `pytest tests/`
- Single test: `pytest tests/test_project_08_sanity.py -k local_optimum`
- Tests load modules by file path (`_load_module`), not via `import student_core`; follow that pattern in new tests.
- Core tests pin hand-computed objective values (skill term normalizer is 13.5), HC staying stuck and SA escaping on `P08-HC-LOCAL-OPTIMUM`, and valid/no-worse partitions on a 12-student subset (kept small because steepest-descent HC on all 60 takes ~10 s).
- All tests must pass. If you change an objective formula, update the hand-computed expectations deliberately.

## Code style

- `from __future__ import annotations` and type hints on every signature; `Dict`/`List`/`Optional` from `typing`.
- Imports at the top of the file.
- `pathlib.Path` for paths.
- Randomness only via `random.Random(seed)` instances, never the global `random` module, so runs are reproducible.
- Team assignment is `Dict[str, List[str]]` (`{team_id: [student_id, ...]}`); weights are `{"w1".."w4": float}`.
- Objective is **lower-is-better**; keep each term normalized to roughly [0, 1] so weights are comparable.
- Preserve existing docstrings and comments in infrastructure files.

## Rules

- No third-party optimization libraries (SciPy optimize, OR-Tools, PuLP, …) in `student_core.py`.
- No LLM API calls to decide team assignments; no hard-coded assignments for `students_seed42.csv`.
- Do not hand-edit `data/*.csv`, `data/*.json` or `data/SHA256SUMS`; regenerate with the script.
- Keep the `P08-HC-LOCAL-OPTIMUM` behavior: 1-for-1 Hill Climbing must stay stuck on that fixture, Simulated Annealing must escape it. Re-check both after changing the objective or the algorithms.
- Never commit `.env`, venvs, `__pycache__/`, `.pyc`.

## PR instructions

- Run `pytest tests/` before committing.
- Keep commits focused.
- Commit message = one subject line only: no `Co-Authored-By` (or any other) trailer, no description/body.

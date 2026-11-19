# Project 08 — Smart Team Formation Optimizer

## 1. Course Metadata & Repository Link

- **Course**: 61FIT3AIN — Artificial Intelligence (Hanoi University)
- **Project Track**: P08 — Smart Team Formation Optimizer
- **GitHub Repository**: https://github.com/haxvzje/project-08-team-formation
- **Runtime Mode**: **100% Offline** (pure Python standard-library Local Search optimization core; zero external optimization solvers and zero LLM API calls)

---

## 2. Problem Overview & Mathematical Formulation

Given a cohort of 60 synthetic students (`data/students_seed42.csv`, seed `42`), the Smart Team Formation Optimizer partitions all students into teams of 3 to 4 members by minimizing a normalized multi-criteria scalar objective $J \in [0, 1]$ (lower is better):

$$J = w_1 \cdot \text{SkillImbalance} + w_2 \cdot \text{ScheduleConflict} + w_3 \cdot \text{RoleImbalance} + w_4 \cdot \text{TeamSizePenalty}$$

Each objective term is implemented from first principles in `starter/student_core.py::objective`:

| Weight | Term Name | Mathematical & Implementation Definition | Range |
|---|---|---|---|
| $w_1$ | `skill_imbalance` | Population standard deviation of per-team mean total skill (`programming + mathematics + presentation`), normalized by $3 \times (10 - 1) / 2 = 13.5$. | $[0, 1]$ |
| $w_2$ | `schedule_conflict` | Mean across teams of average pairwise Jaccard distance $1 - \lvert A \cap B \rvert / \lvert A \cup B \rvert$ on 6-bit weekly `availability_vector` (`Mon`–`Sat`, fallback `1.0` if union is empty). | $[0, 1]$ |
| $w_3$ | `role_imbalance` | Mean across teams of $(n - u) / n$ over `{Leader, Coder, Researcher, Presenter}`, where $n$ is team size and $u$ is the count of distinct preferred roles in the team. | $[0, 1)$ |
| $w_4$ | `team_size_penalty` | Mean across teams of $\max(n_{\min} - n,\; n - n_{\max},\; 0) / n_{\min}$ with $n_{\min} = 3$ and $n_{\max} = 4$. | $[0, \infty)$ |

All student records, skills, roles, and weekly availability vectors in `data/` are strictly synthetic educational data.

---

## 3. Implemented AI Core & Interactive Application

All core optimization algorithms and interactive visualization components are fully implemented:

- **`starter/student_core.py`** (Implemented Offline AI Core — Pure Python stdlib: `math`, `random`, `typing`):
  - `objective(teams, students_by_id, config, weights) -> float`: Validates non-empty teams, unique student IDs, and known cohort IDs, then computes the four normalized penalty terms and their weighted sum $J$.
  - `hill_climbing(students, config, weights, team_size, initial_teams=None, max_iterations=1000, seed=None, history=None)`: Steepest-descent Local Search evaluating all valid 1-for-1 inter-team student swaps at each step, accepting only strict improvements (`cost < best_cost - 1e-12`), up to `max_iterations=1000`, with optional `history` convergence logging.
  - `simulated_annealing(students, config, weights, team_size, initial_teams=None, max_iterations=1000, seed=None, history=None, initial_temperature=0.05, cooling_rate=0.995)`: Stochastic Local Search proposing random 1-for-1 inter-team swaps, accepting worsening moves via the Metropolis criterion ($P = \exp(-\Delta J / T)$ when $\Delta J > 0$), applying geometric cooling $T_k = T_0 \cdot \alpha^k$, and returning the best partition encountered across all iterations.
- **`starter/loader.py`**: JSON/CSV cohort deserialization (`load_config`, `load_scenarios`, `load_students`, `load_all`, `find_scenario`, `students_by_id`) and uniform `random_baseline(students, team_size, seed)`.
- **`starter/app.py`**: Single-page interactive Streamlit dashboard supporting:
  - Named scenario presets from `data/scenarios.json` (`P08-SKILL-PRIORITY`, `P08-SCHEDULE-PRIORITY`, `P08-ROLE-PRIORITY`, `P08-WEIGHT-TRADEOFF`, and `P08-HC-LOCAL-OPTIMUM`).
  - Interactive sidebar controls for team size (`3`–`4`, locked to `4` for the `P08-HC-LOCAL-OPTIMUM` fixture) and objective weights ($w_1$–$w_4$).
  - Cohort table inspection, baseline partition and baseline `Objective Score (J)` display, algorithm selection (`hill_climbing` vs. `simulated_annealing`), and optimized team output with numeric comparison against the baseline.

**Offline & Academic Integrity Guarantee**: The codebase uses zero pre-built optimization libraries (no SciPy, OR-Tools, PuLP, or CVXPY), makes zero LLM or external network API calls, and contains zero hard-coded team solutions.

---

## 4. Repository Structure

```text
code/
├── .gitignore                        # Local git ignore rules (venv, caches, .env)
├── AGENTS.md                         # Shared engineering conventions and offline/testing rules
├── CLAUDE.md                         # Agent pointer to AGENTS.md
├── PROJECT_OVERVIEW.md               # Technical project overview and experiment summary
├── README.md                         # Setup, execution, testing, and reproduction guide
├── requirements.txt                  # Pinned dependencies (Python 3.11 required)
├── data/
│   ├── README.md                     # Data dictionary and penalty descriptions
│   ├── config.json                   # Team-size bounds, roles, slots, objective term metadata
│   ├── scenarios.json                # 5 benchmark scenarios (incl. P08-HC-LOCAL-OPTIMUM)
│   ├── students_seed42.csv           # 60 synthetic student profiles (seed 42)
│   └── SHA256SUMS                    # SHA-256 checksums for config, scenarios, and CSV
├── scripts/
│   ├── generate_students.py          # Deterministic synthetic cohort generator + SHA256SUMS writer
│   ├── run_experiments.py            # Runs 450 experiment jobs + convergence traces -> results/*.json
│   ├── plot_results.py               # Generates 4 figures in figures/*.png from results/*.json
│   ├── results/                      # Precomputed JSON outputs (comparison, weight_sweep, sa, convergence)
│   └── figures/                      # Precomputed PNG charts (1_comparison .. 4_convergence)
├── starter/
│   ├── loader.py                     # Data loaders and uniform random baseline
│   ├── student_core.py               # Implemented Local Search core (objective, HC, SA)
│   └── app.py                        # Interactive Streamlit dashboard
└── tests/
    └── test_project_08_sanity.py     # 22 unit/sanity tests (data, objective, HC stuck, SA escape)
```

---

## 5. Environment Setup & Installation (Python 3.11 Required)

**Python 3.11 is strictly required.** `requirements.txt` pins `numpy==1.26.4`, which does not provide a prebuilt wheel for Python 3.13 and fails on import under Python 3.13.

Run the commands below from inside the `code/` directory:

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

*(If the `py` launcher is unavailable, ensure Python 3.11 is on `PATH` and run `python -m venv .venv`. In Command Prompt, activate with `.\.venv\Scripts\activate.bat`.)*

### Linux / macOS (Bash / Zsh)

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Pinned Dependencies (`requirements.txt`)

- `streamlit==1.39.0`
- `numpy==1.26.4`
- `pandas==2.2.3`
- `matplotlib==3.9.2`
- `pytest==8.3.3`

---

## 6. Launching the Application (Single Command)

With the Python 3.11 virtual environment activated, launch the Streamlit dashboard from inside `code/` using a single command:

```bash
streamlit run starter/app.py
```

This starts a local server at `http://localhost:8501` and loads the 60-student cohort (`data/students_seed42.csv`) and all 5 benchmark scenarios completely offline.

---

## 7. Running Unit Tests & Verifying Data Integrity

### Unit Test Suite (22 Tests)

Run all **22** unit and sanity tests from inside `code/`:

```bash
pytest tests/
```

To run the full suite cleanly without writing `__pycache__/` or `.pytest_cache/` directories into the submission tree:

```bash
python -B -m pytest -p no:cacheprovider tests/
```

To run only the `P08-HC-LOCAL-OPTIMUM` local-optimum tests:

```bash
pytest tests/test_project_08_sanity.py -k local_optimum
```

The 22 tests verify: configuration/schema bounds, synthetic student ranges, scenario definitions, algebraic verification of the `P08-HC-LOCAL-OPTIMUM` 1-swap local optimum and 2-swap escape, deterministic dataset regeneration, hand-computed `objective` values, Hill Climbing staying trapped vs. Simulated Annealing escaping on `P08-HC-LOCAL-OPTIMUM`, partition invariants across team sizes 3 and 4, and `history` convergence recording.

### Data Integrity Checksums & Optional Regeneration

Verify all three checksums in `data/SHA256SUMS` (`config.json`, `scenarios.json`, `students_seed42.csv`):

- **Linux / macOS**:

  ```bash
  cd data && shasum -a 256 -c SHA256SUMS
  ```

  *(On Linux distributions without `shasum`, use `sha256sum -c SHA256SUMS`.)*

- **Windows (PowerShell, run from `code/`)**:

  ```powershell
  Get-Content data\SHA256SUMS | ForEach-Object { $h, $f = $_ -split '\s+'; "$f match: $((Get-FileHash "data\$f" -Algorithm SHA256).Hash.ToLower() -eq $h)" }
  ```

To regenerate the byte-identical default cohort (`--seed 42`, `--n 60`):

```bash
python scripts/generate_students.py --seed 42
```

*(Optional flags: `--output <PATH>` and `--write-sha256sums`.)*

---

## 8. Reproducing Report Tables and Figures

**Precomputed experiment results (`scripts/results/*.json`) and publication figures (`scripts/figures/*.png`) are already included in `code/scripts/`.** Evaluators can inspect or re-plot the figures immediately without re-running the full multi-minute sweep.

### Step 1 — Regenerate Report Figures Only (< 5 seconds)

Rebuilds all four 2400×1050 (150 DPI) PNG charts in `scripts/figures/` directly from `scripts/results/*.json`:

```bash
python scripts/plot_results.py
```

Generated figures:
- `scripts/figures/1_comparison.png`: Random Baseline vs. Hill Climbing vs. SA-1k vs. SA-20k across 4 scenarios (10 seeds).
- `scripts/figures/2_weight_sweep.png`: Continuous weight trade-off sweep ($w_1, w_2, w_3 \in [0, 1]$, 5 seeds).
- `scripts/figures/3_sa_parameters.png`: SA iteration budget (`500`–`50,000`) and initial temperature $T_0 \in [10^{-4}, 1]$ sensitivity (5 seeds).
- `scripts/figures/4_convergence.png`: Objective $J$ vs. objective evaluations on the 60-student cohort and `P08-HC-LOCAL-OPTIMUM` fixture.

### Step 2 — Re-Run Full Experiment Suite from Scratch (~5 minutes, pure Python)

To regenerate all raw JSON files (`comparison.json` with 160 runs, `weight_sweep.json` with 165 runs, `sa.json` with 125 runs, and `convergence.json` with 5 traces — 450 sweep runs total plus convergence traces):

```bash
python scripts/run_experiments.py --seeds 5 --workers 8
```

CLI flags: `--seeds` (default `5`; algorithm comparison uses `2 * seeds = 10` seeds) and `--workers` (default `8` parallel worker processes). Report Tables 3 and 4 draw directly from `scripts/results/{comparison,sa,convergence}.json` and deterministic `starter/student_core.py` evaluations.

---

## 9. Submission Packaging & Archive Size Note

Per `AIN_Submission_Guide.pdf`, the submission archive uses the root folder `<PREFIX>/` (`<MÃ LỚP>_G<NHÓM>_P08`):

```text
<PREFIX>/
├── slides/<PREFIX>_midterm_slides.pdf
├── code/
└── report/<PREFIX>_report.docx
```

- **>50 MB Archive Size Policy**: Because `slides/<PREFIX>_midterm_slides.pdf` alone is ~62.2 MB (`65,234,993` bytes), the combined `<PREFIX>.zip` archive exceeds the 50 MB recommended direct-upload limit. Per the Submission Guide, upload `<PREFIX>.zip` to Google Drive with **lecturer view access enabled** and record the link below:
  - **Google Drive Link (if archive > 50 MB)**: `[INSERT SHARED GOOGLE DRIVE LINK WITH LECTURER VIEW ACCESS]`
- **Excluded Artifacts**: All temporary, environment, VCS, and IDE artifacts (`.venv/`, `venv/`, `env/`, `__pycache__/`, `*.pyc`, `*.pyo`, `.pytest_cache/`, `.ipynb_checkpoints/`, `.git/`, `.DS_Store`, `__MACOSX/`, `.idea/`, `.vscode/`, `.env`, `.env.*`) are excluded from `code/`.

---

## 10. References

1. S. Kirkpatrick, C. D. Gelatt, and M. P. Vecchi, "Optimization by simulated annealing," *Science*, vol. 220, no. 4598, pp. 671–680, 1983, doi: `10.1126/science.220.4598.671`.
2. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed. Hoboken, NJ, USA: Pearson, 2020, pp. 120–145.
3. V. Černý, "Thermodynamical approach to the traveling salesman problem: An efficient simulation algorithm," *Journal of Optimization Theory and Applications*, vol. 45, no. 1, pp. 41–51, 1985, doi: `10.1007/BF00940812`.

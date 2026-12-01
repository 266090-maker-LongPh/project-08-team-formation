# Project 08 — Smart Team Formation Optimizer (`61FIT3AIN-TUT01_G06_P08`)

An offline combinatorial Local Search system (Steepest-Descent Hill Climbing and Simulated Annealing) that partitions a 60-student cohort into balanced project teams of 3–4 members.

- **Course & Class**: `61FIT3AIN-TUT01` — Artificial Intelligence (Hanoi University)
- **Group & Project**: Group `G06` · Project `P08` (Smart Team Formation)
- **Group Members**:
  - Phạm Hoàng Long — `2401040076`
  - Trần Duy Thái — `2401040067`
  - Nguyễn Thành Nam — `2401040071`
- **GitHub Repository**: https://github.com/266090-maker-LongPh/project-08-team-formation
- **Google Drive Backup Link**: https://drive.google.com/drive/folders/1YSUb_51dG3djSMLH28gXLcGMoUn1YPpf?usp=drive_link
- **Runtime Mode**: **100% Offline** (pure Python 3.11 standard-library optimization core; no third-party optimization solvers and no LLM API calls)

---

## 1. Quick Start (Python 3.11 Required)

> **Important:** **Python 3.11** is required because `requirements.txt` pins `numpy==1.26.4` (which has no prebuilt wheel for Python 3.13). Run all commands below from inside the `code/` directory.

### 1.1 Install Environment

**Windows (PowerShell):**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 1.2 Run the Application (Single Command)

```bash
streamlit run starter/app.py
```

Opens the offline dashboard at `http://localhost:8501` with all 60 synthetic students (`data/students_seed42.csv`) and 5 benchmark scenarios (`data/scenarios.json`).

---

## 2. Reproduce Report Tables, Figures & Unit Tests

Precomputed JSON results (`scripts/results/*.json`) and charts (`scripts/figures/*.png`) are already included in `scripts/`.

### 2.1 Regenerate All 4 Report Figures (< 5 seconds)

```bash
python scripts/plot_results.py
```

Outputs to `scripts/figures/`:
- `1_comparison.png` — Random Baseline vs. Hill Climbing vs. SA (1k steps) vs. SA (20k steps) across 4 scenarios (10 seeds).
- `2_weight_sweep.png` — Continuous weight trade-off sweep ($w_1, w_2, w_3 \in [0, 1]$, 5 seeds).
- `3_sa_parameters.png` — SA step budget (`500`–`50,000`) and initial temperature $T_0 \in [10^{-4}, 1.0]$ sensitivity.
- `4_convergence.png` — Objective $J$ vs. evaluations on the 60-student cohort and `P08-HC-LOCAL-OPTIMUM` fixture.

### 2.2 Re-Run Full 450-Run Experiment Suite (~5 minutes)

```bash
python scripts/run_experiments.py --seeds 5 --workers 8
```

### 2.3 Run Unit Tests (22/22 Passing) & Data Checksums

```bash
pytest tests/
python -B -m pytest -p no:cacheprovider tests/
pytest tests/test_project_08_sanity.py -k local_optimum
```

Verify `data/SHA256SUMS` and optional deterministic dataset regeneration (`seed = 42`):
```powershell
# Windows PowerShell (from code/):
Get-Content data\SHA256SUMS | ForEach-Object { $h, $f = $_ -split '\s+'; "$f match: $((Get-FileHash "data\$f" -Algorithm SHA256).Hash.ToLower() -eq $h)" }

# Linux / macOS:
cd data && shasum -a 256 -c SHA256SUMS

# Regenerate byte-identical students_seed42.csv:
python scripts/generate_students.py --seed 42
```

---

## 3. Problem Formulation & AI Core

Given 60 synthetic students (`data/students_seed42.csv`, seed `42`), the optimizer partitions students into teams of 3–4 members to minimize a normalized scalar cost $J \in [0, 1]$ (lower is better):

$$J = w_1 \cdot \text{SkillImbalance} + w_2 \cdot \text{ScheduleConflict} + w_3 \cdot \text{RoleImbalance} + w_4 \cdot \text{TeamSizePenalty}$$

| Weight | Term | Definition in `starter/student_core.py::objective` | Range |
|---|---|---|---|
| $w_1$ | `skill_imbalance` | Population standard deviation of team mean total skill (`programming + mathematics + presentation`), divided by $3 \times (10 - 1) / 2 = 13.5$. | $[0, 1]$ |
| $w_2$ | `schedule_conflict` | Mean across teams of pairwise Jaccard distance $1 - \lvert A \cap B \rvert / \lvert A \cup B \rvert$ on 6-bit weekly availability (`Mon`–`Sat`). | $[0, 1]$ |
| $w_3$ | `role_imbalance` | Mean across teams of $(n - u) / n$ over `{Leader, Coder, Researcher, Presenter}`, where $u$ is distinct preferred roles in a team of size $n$. | $[0, 1)$ |
| $w_4$ | `team_size_penalty` | Mean across teams of $\max(n_{\min} - n,\; n - n_{\max},\; 0) / n_{\min}$ with $[n_{\min}, n_{\max}] = [3, 4]$. | $[0, \infty)$ |

### Implemented Modules
- **`starter/student_core.py`** — Pure-stdlib Local Search core (`math`, `random`, `typing`):
  - `objective(teams, students_by_id, config, weights)`
  - `hill_climbing(...)` — Steepest-descent over all 1-for-1 inter-team swaps (`cost < best_cost - 1e-12`).
  - `simulated_annealing(...)` — Random 1-for-1 swaps with Metropolis acceptance $\exp(-\Delta J / T)$, geometric cooling $T_k = T_0 \cdot \alpha^k$, and best-so-far tracking.
- **`starter/loader.py`** — JSON/CSV loaders and `random_baseline(students, team_size, seed)`.
- **`starter/app.py`** — Interactive Streamlit dashboard (scenario presets, team-size and weight sliders, baseline vs. optimized JSON and $J$ comparison).

---

## 4. Directory Structure

### Submission Package (`61FIT3AIN-TUT01_G06_P08`)

```text
61FIT3AIN-TUT01_G06_P08/
├── slides/
│   └── 61FIT3AIN-TUT01_G06_P08_midterm_slides.pdf
├── code/
│   ├── README.md                     # Setup, single run command, and experiment reproduction
│   ├── requirements.txt              # Pinned Python 3.11 dependencies
│   ├── starter/                      # app.py, loader.py, student_core.py
│   ├── scripts/                      # generate_students.py, run_experiments.py, plot_results.py, results/, figures/
│   ├── tests/                        # test_project_08_sanity.py (22 unit tests)
│   └── data/                         # config.json, scenarios.json, students_seed42.csv, SHA256SUMS, README.md
└── report/
    └── 61FIT3AIN-TUT01_G06_P08_report.docx
```

> **Submission Archive Note:** The complete `61FIT3AIN-TUT01_G06_P08.zip` archive (`slides/`, `code/`, `report/`) is ~8.5 MB (well under the 50 MB direct-upload limit) and can be uploaded directly to Google Classroom, with a backup mirror hosted on Google Drive (lecturer view access enabled):
> https://drive.google.com/drive/folders/1YSUb_51dG3djSMLH28gXLcGMoUn1YPpf?usp=drive_link

---

## 5. References

1. S. Kirkpatrick, C. D. Gelatt, and M. P. Vecchi, "Optimization by simulated annealing," *Science*, vol. 220, no. 4598, pp. 671–680, 1983, doi: `10.1126/science.220.4598.671`.
2. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed. Hoboken, NJ, USA: Pearson, 2020, pp. 120–145.
3. V. Černý, "Thermodynamical approach to the traveling salesman problem: An efficient simulation algorithm," *Journal of Optimization Theory and Applications*, vol. 45, no. 1, pp. 41–51, 1985, doi: `10.1007/BF00940812`.

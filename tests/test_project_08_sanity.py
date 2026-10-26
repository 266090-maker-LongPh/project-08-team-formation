"""Sanity tests for Project 08 (Smart Team Formation Optimizer).

These tests check that the provided data loads, that the required demo
scenarios (including the Hill-Climbing local-optimum fixture) exist and are
internally consistent, and that the implemented core (objective, Hill
Climbing, Simulated Annealing) behaves as documented -- including HC getting
stuck on the local-optimum fixture while SA escapes it.
"""

from __future__ import annotations

import importlib.util
import itertools
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
STARTER_DIR = PROJECT_ROOT / "starter"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"


def _load_module(module_name: str, file_path: Path):
    """Load a project module under a project-unique name.

    Several projects in this kit ship a `starter/student_core.py` (and some
    ship a `scripts/generate_students.py`). Plain `sys.path.insert` + `import
    student_core` would collide via `sys.modules["student_core"]` when two
    projects' tests run in the same pytest session (as the kit-wide
    verification command does). Loading by file path under a unique module
    name avoids that collision entirely.
    """
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


loader = _load_module("project08_loader", STARTER_DIR / "loader.py")
student_core = _load_module("project08_student_core", STARTER_DIR / "student_core.py")
generate_students = _load_module("project08_generate_students", SCRIPTS_DIR / "generate_students.py")

REQUIRED_SCENARIO_CLASSES = {
    "skill_priority",
    "schedule_priority",
    "role_priority",
    "weight_tradeoff",
    "hill_climbing_local_optimum",
}


def test_config_loads_and_has_required_keys():
    config = loader.load_config()
    assert 3 <= config["team_size_min"] <= config["team_size_max"] <= 4
    assert len(config["roles"]) >= 2
    assert len(config["availability_slots"]) >= 1
    term_names = {t["name"] for t in config["objective_terms"]}
    assert term_names == {
        "skill_imbalance",
        "schedule_conflict",
        "role_imbalance",
        "team_size_penalty",
    }


def test_students_load_and_are_in_committed_range():
    students = loader.load_students()
    assert 40 <= len(students) <= 80
    ids = [s["student_id"] for s in students]
    assert len(ids) == len(set(ids)), "student_id must be unique"
    config = loader.load_config()
    for s in students:
        assert 1 <= s["programming"] <= 10
        assert 1 <= s["mathematics"] <= 10
        assert 1 <= s["presentation"] <= 10
        assert s["preferred_role"] in config["roles"]
        assert len(s["availability_vector"]) == len(config["availability_slots"])
        assert set(s["availability_vector"]) <= {"0", "1"}
        assert "1" in s["availability_vector"], "every student must be available at least one slot"


def test_scenarios_cover_required_classes():
    scenarios = loader.load_scenarios()
    classes = {s["class"] for s in scenarios}
    assert REQUIRED_SCENARIO_CLASSES.issubset(classes)
    ids = [s["id"] for s in scenarios]
    assert len(ids) == len(set(ids)), "scenario ids must be unique"


def test_local_optimum_fixture_students_exist_and_match_recorded_skill_sums():
    scenarios = loader.load_scenarios()
    scenario = loader.find_scenario(scenarios, "P08-HC-LOCAL-OPTIMUM")
    students = loader.students_by_id(loader.load_students())

    team_a = scenario["start_assignment"]["team_local_a"]
    team_b = scenario["start_assignment"]["team_local_b"]
    all_ids = team_a + team_b
    assert len(all_ids) == len(set(all_ids)), "fixture students must be distinct"

    for student_id in all_ids:
        assert student_id in students, f"{student_id} must exist in students_seed42.csv"
        recorded = scenario["skill_sum_per_student"][student_id]
        actual = (
            students[student_id]["programming"]
            + students[student_id]["mathematics"]
            + students[student_id]["presentation"]
        )
        assert actual == recorded, f"{student_id}: skill sum drifted from the documented fixture"


def test_local_optimum_fixture_is_a_genuine_1swap_local_optimum():
    """Re-derive the local-optimum property from the raw skill sums, independent
    of the scenario file's own claims, to guard against the fixture silently
    breaking if students_seed42.csv is ever regenerated differently.
    """
    scenarios = loader.load_scenarios()
    scenario = loader.find_scenario(scenarios, "P08-HC-LOCAL-OPTIMUM")
    skill_sum = scenario["skill_sum_per_student"]
    team_a = list(scenario["start_assignment"]["team_local_a"])
    team_b = list(scenario["start_assignment"]["team_local_b"])

    def imbalance(a_ids, b_ids):
        return abs(sum(skill_sum[x] for x in a_ids) - sum(skill_sum[x] for x in b_ids))

    current = imbalance(team_a, team_b)
    assert current == scenario["current_imbalance"]
    assert current > 0

    # No single swap should produce a strictly smaller imbalance.
    for a in team_a:
        for b in team_b:
            new_a = [x for x in team_a if x != a] + [b]
            new_b = [x for x in team_b if x != b] + [a]
            assert imbalance(new_a, new_b) >= current

    # Some 2-for-2 swap must produce a strictly smaller imbalance (proving it
    # is a local optimum, not the global optimum for this 8-student pool).
    found_escape = False
    for a1, a2 in itertools.combinations(team_a, 2):
        for b1, b2 in itertools.combinations(team_b, 2):
            new_a = [x for x in team_a if x not in (a1, a2)] + [b1, b2]
            new_b = [x for x in team_b if x not in (b1, b2)] + [a1, a2]
            if imbalance(new_a, new_b) < current:
                found_escape = True
                break
        if found_escape:
            break
    assert found_escape, "expected at least one 2-for-2 swap to escape the local optimum"


def test_generator_is_reproducible_for_default_seed(tmp_path):
    rows_a = generate_students.generate_students(n=60, seed=42)
    rows_b = generate_students.generate_students(n=60, seed=42)
    assert rows_a == rows_b

    committed = loader.load_students()
    assert len(rows_a) == len(committed)
    for generated, committed_row in zip(rows_a, committed):
        assert generated["student_id"] == committed_row["student_id"]
        assert int(generated["programming"]) == committed_row["programming"]
        assert int(generated["mathematics"]) == committed_row["mathematics"]
        assert int(generated["presentation"]) == committed_row["presentation"]
        assert generated["preferred_role"] == committed_row["preferred_role"]
        assert generated["availability_vector"] == committed_row["availability_vector"]


def test_random_baseline_partitions_all_students_without_optimizing():
    students = loader.load_students()
    config = loader.load_config()
    teams = loader.random_baseline(students, config["team_size_min"], seed=42)
    assigned = [sid for team in teams.values() for sid in team]
    assert len(assigned) == len(set(assigned))
    assert set(assigned) <= {s["student_id"] for s in students}


SKILL_ONLY = {"w1": 1.0, "w2": 0.0, "w3": 0.0, "w4": 0.0}
EVEN = {"w1": 0.25, "w2": 0.25, "w3": 0.25, "w4": 0.25}
# Normalizer used by student_core.objective: len(skill_fields) * (10 - 1) / 2.
MAX_SKILL_STD = 13.5


def _fixture():
    scenario = loader.find_scenario(loader.load_scenarios(), "P08-HC-LOCAL-OPTIMUM")
    start = scenario["start_assignment"]
    ids = {sid for members in start.values() for sid in members}
    pool = [s for s in loader.load_students() if s["student_id"] in ids]
    return scenario, start, pool


def _assert_same_partition(result, students, team_size):
    assigned = [sid for members in result.values() for sid in members]
    assert sorted(assigned) == sorted(s["student_id"] for s in students)
    assert all(len(members) == team_size for members in result.values())


@pytest.mark.parametrize(
    "teams",
    [
        {},
        {"t1": []},
        {"t1": ["S001", "S002"], "t2": ["S002", "S003"]},
        {"t1": ["S001", "NOPE"]},
    ],
    ids=["no_teams", "empty_team", "duplicate", "unknown_id"],
)
def test_objective_rejects_invalid_assignments(teams):
    by_id = loader.students_by_id(loader.load_students())
    with pytest.raises(ValueError):
        student_core.objective(teams, by_id, loader.load_config(), SKILL_ONLY)


def test_objective_terms_match_hand_computed_values():
    config = loader.load_config()
    by_id = loader.students_by_id(loader.load_students())

    def only(term):
        return {w: float(w == term) for w in ("w1", "w2", "w3", "w4")}

    # S001 and S005 share the same availability (000010); S001 and S003 share none.
    assert student_core.objective({"t": ["S001", "S005"]}, by_id, config, only("w2")) == 0.0
    assert student_core.objective({"t": ["S001", "S003"]}, by_id, config, only("w2")) == 1.0
    # S003..S006 are all Researchers: (4 - 1 distinct role) / 4.
    assert student_core.objective(
        {"t": ["S003", "S004", "S005", "S006"]}, by_id, config, only("w3")
    ) == pytest.approx(0.75)
    # One team of 5 is one member over the max of 4: 1 / team_size_min.
    assert student_core.objective(
        {"t": ["S001", "S002", "S003", "S004", "S005"]}, by_id, config, only("w4")
    ) == pytest.approx(1 / 3)


def test_objective_on_fixture_tracks_documented_imbalance():
    scenario, start, _ = _fixture()
    config = loader.load_config()
    by_id = loader.students_by_id(loader.load_students())
    escape = scenario["escaping_two_for_two_swap"]
    after = {"team_local_a": escape["team_local_a_after"], "team_local_b": escape["team_local_b_after"]}

    # Two equal teams of 4: std of team means = |sum_a - sum_b| / 8.
    assert student_core.objective(start, by_id, config, SKILL_ONLY) == pytest.approx(
        scenario["current_imbalance"] / 8 / MAX_SKILL_STD
    )
    assert student_core.objective(after, by_id, config, SKILL_ONLY) == pytest.approx(
        escape["imbalance_after"] / 8 / MAX_SKILL_STD
    )


def test_hill_climbing_is_stuck_on_local_optimum_fixture():
    _, start, pool = _fixture()
    result = student_core.hill_climbing(pool, loader.load_config(), SKILL_ONLY, 4, initial_teams=start)
    assert {k: sorted(v) for k, v in result.items()} == {k: sorted(v) for k, v in start.items()}


def test_simulated_annealing_escapes_local_optimum_fixture():
    scenario, start, pool = _fixture()
    config = loader.load_config()
    by_id = loader.students_by_id(loader.load_students())
    result = student_core.simulated_annealing(pool, config, SKILL_ONLY, 4, initial_teams=start, seed=42)
    _assert_same_partition(result, pool, 4)
    assert student_core.objective(result, by_id, config, SKILL_ONLY) == pytest.approx(
        scenario["escaping_two_for_two_swap"]["imbalance_after"] / 8 / MAX_SKILL_STD
    )


@pytest.mark.parametrize("algorithm", ["hill_climbing", "simulated_annealing"])
@pytest.mark.parametrize("team_size", [3, 4])
def test_optimizer_returns_valid_partition_no_worse_than_baseline(algorithm, team_size):
    # 12-student subset keeps the steepest-descent neighborhood fast.
    students = loader.load_students()[:12]
    config = loader.load_config()
    by_id = loader.students_by_id(students)
    baseline = loader.random_baseline(students, team_size, seed=42)

    optimize = getattr(student_core, algorithm)
    result = optimize(students, config, EVEN, team_size, initial_teams=baseline, seed=42)

    _assert_same_partition(result, students, team_size)
    assert student_core.objective(result, by_id, config, EVEN) <= student_core.objective(
        baseline, by_id, config, EVEN
    )
    assert optimize(students, config, EVEN, team_size, initial_teams=baseline, seed=42) == result


@pytest.mark.parametrize("algorithm", ["hill_climbing", "simulated_annealing"])
def test_optimizer_rejects_team_size_outside_bounds(algorithm):
    with pytest.raises(ValueError):
        getattr(student_core, algorithm)(loader.load_students(), loader.load_config(), EVEN, 5)


def test_history_records_convergence():
    students = loader.load_students()[:12]
    config = loader.load_config()
    baseline = loader.random_baseline(students, 4, seed=42)

    hc_history = []
    student_core.hill_climbing(students, config, EVEN, 4, initial_teams=baseline, history=hc_history)
    assert len(hc_history) >= 1
    assert all(b < a for a, b in zip(hc_history, hc_history[1:])), "HC only takes strict improvements"

    sa_history = []
    student_core.simulated_annealing(
        students, config, EVEN, 4, initial_teams=baseline, max_iterations=200, seed=1, history=sa_history
    )
    assert len(sa_history) == 200

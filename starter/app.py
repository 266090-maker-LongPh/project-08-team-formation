
"""Streamlit skeleton for Project 08 (Smart Team Formation Optimizer).

This page loads students and scenarios, shows the random baseline,
and calls the algorithms implemented in student_core.py.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

import loader
import student_core

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

st.set_page_config(page_title="Smart Team Formation Optimizer — starter", layout="wide")
st.title("Smart Team Formation Optimizer — starter")
st.markdown(
    "The **AI core is student work**. This page loads students and shows a "
    "random baseline. Hill Climbing and Simulated Annealing use the "
    "algorithms implemented in `student_core.py`."
)
st.caption(loader.SYNTHETIC_DATA_NOTICE)

config = loader.load_config()
scenarios = loader.load_scenarios()
students = loader.load_students()
by_id = loader.students_by_id(students)


# Apply scenario settings
def apply_scenario():
    selected = loader.find_scenario(
        scenarios, st.session_state["scenario_id"]
    )

    preset = selected.get(
        "example_weights",
        selected.get("recommended_weights_to_reproduce", {})
    )

    for name in ("w1", "w2", "w3", "w4"):
        st.session_state[f"weight_{name}"] = float(
            preset.get(name, 0.25)
        )

    st.session_state["team_size"] = selected.get(
        "team_size", config["team_size_min"]
    )


# Initialize default scenario settings
if "scenario_id" not in st.session_state:
    first = scenarios[0]
    preset = first.get(
        "example_weights",
        first.get("recommended_weights_to_reproduce", {})
    )

    for name in ("w1", "w2", "w3", "w4"):
        st.session_state.setdefault(
            f"weight_{name}", float(preset.get(name, 0.25))
        )

    st.session_state.setdefault(
        "team_size", config["team_size_min"]
    )


with st.sidebar:
    st.header("Controls")

    is_fixture = (
        st.session_state.get("scenario_id")
        == "P08-HC-LOCAL-OPTIMUM"
    )

    team_size = st.slider(
        "Team size",
        min_value=config["team_size_min"],
        max_value=config["team_size_max"],
        value=config["team_size_min"],
        key="team_size",
        disabled=is_fixture,
    )

    st.subheader("Objective weights")
    st.caption("These are not fixed by the data pack -- choose and justify your own.")

    w1 = st.slider("w1 — skill imbalance", 0.0, 1.0, 0.25, 0.05, key="weight_w1")
    w2 = st.slider("w2 — schedule conflict", 0.0, 1.0, 0.25, 0.05, key="weight_w2")
    w3 = st.slider("w3 — role imbalance", 0.0, 1.0, 0.25, 0.05, key="weight_w3")
    w4 = st.slider("w4 — team-size penalty", 0.0, 1.0, 0.25, 0.05, key="weight_w4")

    weights = {"w1": w1, "w2": w2, "w3": w3, "w4": w4}

    st.subheader("Scenario")
    scenario_ids = [s["id"] for s in scenarios]

    scenario_id = st.selectbox(
        "Named scenario (see data/scenarios.json)",
        scenario_ids,
        key="scenario_id",
        on_change=apply_scenario
    )


st.metric("Students loaded", len(students))

with st.expander("Students"):
    st.dataframe(pd.DataFrame(students))


scenario = loader.find_scenario(scenarios, scenario_id)

st.subheader(f"Scenario: {scenario_id}")
st.caption(scenario.get("description", ""))

if "example_weights" in scenario:
    st.caption(f"Example weights for this scenario: {scenario['example_weights']}")

if "recommended_weights_to_reproduce" in scenario:
    st.caption(
        "Recommended weights: "
        f"{scenario['recommended_weights_to_reproduce']}"
    )


# Random baseline or local-optimum fixture
if "start_assignment" in scenario:
    st.subheader("Starting assignment (local-optimum fixture)")

    baseline_teams = {
        name: members.copy()
        for name, members in scenario["start_assignment"].items()
    }

    fixture_ids = {
        sid
        for members in baseline_teams.values()
        for sid in members
    }

    active_students = [
        student for student in students
        if student["student_id"] in fixture_ids
    ]

    st.caption(
        f"Fixed starting assignment: {len(active_students)} students "
        f"in {len(baseline_teams)} teams. Not a random baseline."
    )

else:
    st.subheader("Random baseline")

    active_students = students

    baseline_teams = loader.random_baseline(
        students, team_size, seed=42
    )

    st.caption(
        f"{len(baseline_teams)} teams of size {team_size} "
        "(uniform random, no optimization)."
    )


with st.expander("Baseline teams"):
    st.json(baseline_teams)


# Baseline objective score
baseline_score = student_core.objective(
    baseline_teams, by_id, config, weights
)

st.metric("Objective Score (J)", f"{baseline_score:.6f}")


st.subheader("Optimize teams")
strategy = st.radio(
    "Strategy",
    ["hill_climbing", "simulated_annealing"],
    horizontal=True
)

if st.button("Optimize teams"):
    try:
        if strategy == "hill_climbing":
            result = student_core.hill_climbing(
                active_students,
                config,
                weights,
                team_size,
                initial_teams=baseline_teams,
                seed=42
            )
        else:
            result = student_core.simulated_annealing(
                active_students,
                config,
                weights,
                team_size,
                initial_teams=baseline_teams,
                seed=42
            )

        st.success("Optimized teams:")
        st.json(result)

        score = student_core.objective(
            result, by_id, config, weights
        )

        st.write(
            f"Objective (optimized) = {score:.6f} "
            f"vs. baseline = {baseline_score:.6f}"
        )

    except NotImplementedError:
        st.info(
            "Core not implemented. Fill `objective`, `hill_climbing`, and "
            "`simulated_annealing` in `starter/student_core.py` in your own code."
        )

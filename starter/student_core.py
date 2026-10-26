
"""Graded AI core for Project 08 (Smart Team Formation Optimizer).

Implements:
1. Objective function
2. Hill Climbing
3. Simulated Annealing
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional


def objective(
    teams: Dict[str, List[str]],
    students_by_id: Dict[str, dict],
    config: dict,
    weights: Dict[str, float],
) -> float:
    """Evaluate team formation quality. Lower cost is better."""

    # Validate team assignments
    if not teams or any(not ids for ids in teams.values()):
        raise ValueError("Teams must not be empty")

    assigned = [sid for ids in teams.values() for sid in ids]

    if len(assigned) != len(set(assigned)):
        raise ValueError("Duplicate student assignment")

    if any(sid not in students_by_id for sid in assigned):
        raise ValueError("Unknown student ID")

    skill_fields = config["skill_fields"]
    low, high = config["skill_range"]
    min_size = config["team_size_min"]
    max_size = config["team_size_max"]

    team_skills = []
    schedule_costs = []
    role_costs = []
    size_costs = []

    for member_ids in teams.values():
        members = [students_by_id[sid] for sid in member_ids]
        n = len(members)

        # 1. Skill Imbalance
        combined_skill = sum(
            sum(member[field] for field in skill_fields)
            for member in members
        ) / n

        team_skills.append(combined_skill)

        # 2. Schedule Conflict
        pair_costs = []

        for i in range(n):
            for j in range(i + 1, n):
                a = members[i]["availability_vector"]
                b = members[j]["availability_vector"]

                shared = sum(
                    x == "1" and y == "1"
                    for x, y in zip(a, b)
                )

                available = sum(
                    x == "1" or y == "1"
                    for x, y in zip(a, b)
                )

                conflict = (
                    1 - shared / available
                    if available else 1.0
                )

                pair_costs.append(conflict)

        schedule_costs.append(
            sum(pair_costs) / len(pair_costs)
            if pair_costs else 1.0
        )

        # 3. Role Imbalance
        unique_roles = len({
            member["preferred_role"] for member in members
        })

        role_costs.append((n - unique_roles) / n)

        # 4. Team Size Penalty
        size_gap = max(min_size - n, n - max_size, 0)
        size_costs.append(size_gap / min_size)

    # Normalize Skill Imbalance
    skill_mean = sum(team_skills) / len(team_skills)

    skill_std = math.sqrt(
        sum((value - skill_mean) ** 2 for value in team_skills)
        / len(team_skills)
    )

    max_skill_std = len(skill_fields) * (high - low) / 2

    skill_imbalance = (
        skill_std / max_skill_std
        if max_skill_std > 0 else 0.0
    )

    schedule_conflict = sum(schedule_costs) / len(schedule_costs)
    role_imbalance = sum(role_costs) / len(role_costs)
    team_size_penalty = sum(size_costs) / len(size_costs)

    # Weighted Objective Function
    J = (
        weights["w1"] * skill_imbalance
        + weights["w2"] * schedule_conflict
        + weights["w3"] * role_imbalance
        + weights["w4"] * team_size_penalty
    )

    return float(J)


def hill_climbing(
    students: List[dict],
    config: dict,
    weights: Dict[str, float],
    team_size: int,
    initial_teams: Optional[Dict[str, List[str]]] = None,
    max_iterations: int = 1000,
    seed: Optional[int] = None,
    history: Optional[List[float]] = None,
) -> Dict[str, List[str]]:
    """Steepest-descent Hill Climbing using 1-for-1 swaps.

    If `history` is given, J of the start state and after every applied swap
    is appended to it (for convergence plots).
    """
    import random

    # Validate team size
    if not config["team_size_min"] <= team_size <= config["team_size_max"]:
        raise ValueError("Team size is outside the allowed range")

    by_id = {student["student_id"]: student for student in students}

    # 1. Initialize teams
    if initial_teams is None:
        ids = list(by_id)
        random.Random(seed).shuffle(ids)

        current = {
            f"team_{i // team_size + 1:02d}": ids[i:i + team_size]
            for i in range(0, len(ids), team_size)
        }
    else:
        current = {
            name: members.copy()
            for name, members in initial_teams.items()
        }

    current_cost = objective(current, by_id, config, weights)
    team_ids = list(current)
    if history is not None:
        history.append(current_cost)

    # 2. Search for the best improving neighbor
    for _ in range(max_iterations):
        best_cost = current_cost
        best_swap = None

        # Try all 1-for-1 swaps between different teams
        for a in range(len(team_ids)):
            for b in range(a + 1, len(team_ids)):
                team_a = current[team_ids[a]]
                team_b = current[team_ids[b]]

                for i in range(len(team_a)):
                    for j in range(len(team_b)):

                        # Swap two students
                        team_a[i], team_b[j] = team_b[j], team_a[i]

                        # Evaluate candidate
                        cost = objective(current, by_id, config, weights)

                        # Undo swap
                        team_a[i], team_b[j] = team_b[j], team_a[i]

                        if cost < best_cost - 1e-12:
                            best_cost = cost
                            best_swap = (a, i, b, j)

        # 3. Stop if no better neighbor exists
        if best_swap is None:
            break

        # 4. Apply the best swap
        a, i, b, j = best_swap
        team_a = current[team_ids[a]]
        team_b = current[team_ids[b]]

        team_a[i], team_b[j] = team_b[j], team_a[i]
        current_cost = best_cost
        if history is not None:
            history.append(current_cost)

    return current


def simulated_annealing(
    students: List[dict],
    config: dict,
    weights: Dict[str, float],
    team_size: int,
    initial_teams: Optional[Dict[str, List[str]]] = None,
    max_iterations: int = 1000,
    seed: Optional[int] = None,
    history: Optional[List[float]] = None,
    initial_temperature: float = 0.05,
    cooling_rate: float = 0.995,
) -> Dict[str, List[str]]:
    """Minimize objective using Metropolis acceptance and geometric cooling.

    Temperature follows T_k = initial_temperature * cooling_rate**k. If
    `history` is given, the current J after every iteration is appended to it.
    """
    import random

    if not config["team_size_min"] <= team_size <= config["team_size_max"]:
        raise ValueError("Team size is outside the allowed range")

    rng = random.Random(seed)
    by_id = {student["student_id"]: student for student in students}

    # 1. Initialize teams
    if initial_teams is None:
        ids = list(by_id)
        rng.shuffle(ids)

        current = {
            f"team_{i // team_size + 1:02d}": ids[i:i + team_size]
            for i in range(0, len(ids), team_size)
        }
    else:
        current = {
            name: members.copy()
            for name, members in initial_teams.items()
        }

    current_cost = objective(current, by_id, config, weights)
    best_cost = current_cost
    best = {
        name: members.copy()
        for name, members in current.items()
    }

    team_ids = list(current)

    if len(team_ids) < 2:
        return best

    # 2. Geometric cooling schedule
    temperature = initial_temperature

    for _ in range(max_iterations):

        # 3. Generate a random 1-for-1 swap
        a, b = rng.sample(team_ids, 2)

        team_a = current[a]
        team_b = current[b]

        i = rng.randrange(len(team_a))
        j = rng.randrange(len(team_b))

        team_a[i], team_b[j] = team_b[j], team_a[i]

        new_cost = objective(current, by_id, config, weights)
        delta = new_cost - current_cost

        # 4. Metropolis acceptance criterion
        if delta <= 0 or rng.random() < math.exp(
            -delta / max(temperature, 1e-12)
        ):
            current_cost = new_cost

            # Save the best solution found
            if current_cost < best_cost:
                best_cost = current_cost
                best = {
                    name: members.copy()
                    for name, members in current.items()
                }
        else:
            # Reject candidate and undo swap
            team_a[i], team_b[j] = team_b[j], team_a[i]

        if history is not None:
            history.append(current_cost)

        # 5. Reduce temperature
        temperature *= cooling_rate

    return best

from __future__ import annotations

from datetime import timedelta

from ortools.sat.python import cp_model

from shiftplan.models import Assignment, ScheduleInput, ScheduleSolution


class SolverError(RuntimeError):
    """Raised when no feasible schedule can be found."""


def _int_meta_setting(settings: dict[str, object], key: str, default: int) -> int:
    value = settings.get(key, default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _bool_meta_setting(settings: dict[str, object], key: str, default: bool) -> bool:
    value = settings.get(key, default)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    return bool(value)


def count_possible_solutions(
    schedule_input: ScheduleInput,
    limit: int = 1_000_000,
    timeout_seconds: int = 30,
) -> tuple[int, bool]:
    """Count feasible schedules under all hard constraints.

    Returns (count, truncated). When the result exceeds the limit or the timeout is
    reached, the count is capped at the limit and truncated is True.
    """
    if limit <= 0:
        raise ValueError("limit must be positive")

    model = cp_model.CpModel()
    employees = schedule_input.employees
    slots = schedule_input.assignment_slots()
    occurrence_ids = sorted({slot.occurrence_id for slot in slots})
    slots_by_occurrence: dict[str, list[int]] = {occurrence_id: [] for occurrence_id in occurrence_ids}
    for slot_idx, slot in enumerate(slots):
        slots_by_occurrence[slot.occurrence_id].append(slot_idx)

    assignments: dict[tuple[int, int], cp_model.IntVar] = {}
    for employee_idx, _employee in enumerate(employees):
        for slot_idx, slot in enumerate(slots):
            assignments[(employee_idx, slot_idx)] = model.new_bool_var(
                f"assignment_e{employee_idx}_s{slot_idx}_{slot.slot_id}"
            )

    for slot_idx, _slot in enumerate(slots):
        model.add(
            sum(assignments[(employee_idx, slot_idx)] for employee_idx, _employee in enumerate(employees)) == 1
        )

    for employee_idx, _employee in enumerate(employees):
        for occurrence_id, occurrence_slot_indexes in slots_by_occurrence.items():
            model.add(sum(assignments[(employee_idx, slot_idx)] for slot_idx in occurrence_slot_indexes) <= 1)

    for employee_idx, employee in enumerate(employees):
        total_assigned = sum(assignments[(employee_idx, slot_idx)] for slot_idx, _ in enumerate(slots))
        model.add(total_assigned >= schedule_input.effective_min_shifts(employee))
        model.add(total_assigned <= schedule_input.effective_max_shifts(employee))

        for rule in employee.unavailable:
            blocked_shift_ids = set(rule.shifts or [slot.shift_id for slot in slots])
            for slot_idx, slot in enumerate(slots):
                if slot.day_date == rule.date and slot.shift_id in blocked_shift_ids:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

        if employee.allowed_roles:
            for slot_idx, slot in enumerate(slots):
                if slot.role_id is not None and slot.role_id not in employee.allowed_roles:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

        if employee.forbidden_roles:
            for slot_idx, slot in enumerate(slots):
                if slot.role_id is not None and slot.role_id in employee.forbidden_roles:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

    min_rest = timedelta(hours=schedule_input.defaults.min_rest_hours)
    for employee_idx, _employee in enumerate(employees):
        for first_idx, first_slot in enumerate(slots):
            for second_idx, second_slot in enumerate(slots):
                if second_slot.start_at <= first_slot.start_at:
                    continue
                if second_slot.start_at - first_slot.end_at < min_rest:
                    model.add(assignments[(employee_idx, first_idx)] + assignments[(employee_idx, second_idx)] <= 1)

    class SolutionCounter(cp_model.CpSolverSolutionCallback):
        def __init__(self, max_solutions: int):
            super().__init__()
            self.max_solutions = max_solutions
            self.count = 0
            self.truncated = False

        def on_solution_callback(self):
            self.count += 1
            if self.count >= self.max_solutions:
                self.truncated = True
                self.StopSearch()

    counter = SolutionCounter(limit)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(timeout_seconds)
    solver.parameters.num_search_workers = 8
    status = solver.SearchForAllSolutions(model, counter)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) and counter.truncated:
        return limit, True
    return counter.count, False


def solve_schedule(schedule_input: ScheduleInput) -> ScheduleSolution:
    model = cp_model.CpModel()
    meta = schedule_input.meta if isinstance(schedule_input.meta, dict) else {}
    solver_settings = meta.get("solver_settings", {})
    if not isinstance(solver_settings, dict):
        solver_settings = {}

    preference_weight = _int_meta_setting(solver_settings, "preference_weight", 100)
    fairness_weight = _int_meta_setting(solver_settings, "fairness_weight", 1)
    gender_diversity_weight = _int_meta_setting(solver_settings, "gender_diversity_weight", 100)
    runner_diversity_weight = _int_meta_setting(solver_settings, "runner_diversity_weight", 50)
    solver_timeout_seconds = _int_meta_setting(solver_settings, "solver_timeout_seconds", 10)
    enable_gender_diversity = _bool_meta_setting(solver_settings, "enable_gender_diversity", True)
    enable_runner_role_diversity = _bool_meta_setting(solver_settings, "enable_runner_role_diversity", True)

    employees = schedule_input.employees
    slots = schedule_input.assignment_slots()
    occurrence_ids = sorted({slot.occurrence_id for slot in slots})
    slots_by_occurrence: dict[str, list[int]] = {occurrence_id: [] for occurrence_id in occurrence_ids}
    for slot_idx, slot in enumerate(slots):
        slots_by_occurrence[slot.occurrence_id].append(slot_idx)

    assignments: dict[tuple[int, int], cp_model.IntVar] = {}
    for employee_idx, _employee in enumerate(employees):
        for slot_idx, slot in enumerate(slots):
            assignments[(employee_idx, slot_idx)] = model.new_bool_var(
                f"assignment_e{employee_idx}_s{slot_idx}_{slot.slot_id}"
            )

    for slot_idx, _slot in enumerate(slots):
        model.add(
            sum(assignments[(employee_idx, slot_idx)] for employee_idx, _employee in enumerate(employees)) == 1
        )

    for employee_idx, _employee in enumerate(employees):
        for occurrence_id, occurrence_slot_indexes in slots_by_occurrence.items():
            model.add(sum(assignments[(employee_idx, slot_idx)] for slot_idx in occurrence_slot_indexes) <= 1)

    for employee_idx, employee in enumerate(employees):
        total_assigned = sum(assignments[(employee_idx, slot_idx)] for slot_idx, _ in enumerate(slots))
        model.add(total_assigned >= schedule_input.effective_min_shifts(employee))
        model.add(total_assigned <= schedule_input.effective_max_shifts(employee))

        for rule in employee.unavailable:
            blocked_shift_ids = set(rule.shifts or [slot.shift_id for slot in slots])
            for slot_idx, slot in enumerate(slots):
                if slot.day_date == rule.date and slot.shift_id in blocked_shift_ids:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

        if employee.allowed_roles:
            for slot_idx, slot in enumerate(slots):
                if slot.role_id is not None and slot.role_id not in employee.allowed_roles:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

        if employee.forbidden_roles:
            for slot_idx, slot in enumerate(slots):
                if slot.role_id is not None and slot.role_id in employee.forbidden_roles:
                    model.add(assignments[(employee_idx, slot_idx)] == 0)

    min_rest = timedelta(hours=schedule_input.defaults.min_rest_hours)
    for employee_idx, _employee in enumerate(employees):
        for first_idx, first_slot in enumerate(slots):
            for second_idx, second_slot in enumerate(slots):
                if second_slot.start_at <= first_slot.start_at:
                    continue
                if second_slot.start_at - first_slot.end_at < min_rest:
                    model.add(assignments[(employee_idx, first_idx)] + assignments[(employee_idx, second_idx)] <= 1)

    total_required = schedule_input.total_required_assignments()
    load_floor = total_required // len(employees)
    load_ceil = -(-total_required // len(employees))

    fairness_penalties: list[cp_model.IntVar] = []
    for employee_idx, _employee in enumerate(employees):
        total_assigned = sum(assignments[(employee_idx, slot_idx)] for slot_idx, _ in enumerate(slots))
        deviation = model.new_int_var(0, len(slots), f"fairness_deviation_{employee_idx}")
        model.add(deviation >= total_assigned - load_ceil)
        model.add(deviation >= load_floor - total_assigned)
        fairness_penalties.append(deviation)

    same_gender_penalties: list[cp_model.IntVar] = []
    if enable_gender_diversity:
        for occurrence_id in occurrence_ids:
            occurrence_slots = [slot_idx for slot_idx, slot in enumerate(slots) if slot.occurrence_id == occurrence_id]
            
            # Gender diversity for läufer_1 and läufer_2
            laeufer_1_slots = [slot_idx for slot_idx in occurrence_slots if slots[slot_idx].role_id == "laeufer_1"]
            laeufer_2_slots = [slot_idx for slot_idx in occurrence_slots if slots[slot_idx].role_id == "laeufer_2"]
            if laeufer_1_slots and laeufer_2_slots:
                for employee_idx_1, employee_1 in enumerate(employees):
                    if employee_1.gender is None:
                        continue
                    for employee_idx_2, employee_2 in enumerate(employees):
                        if employee_idx_2 <= employee_idx_1:
                            continue
                        if employee_2.gender is None:
                            continue
                        if employee_1.gender != employee_2.gender:
                            continue
                        for slot_idx_1 in laeufer_1_slots:
                            for slot_idx_2 in laeufer_2_slots:
                                same_gender_pair = model.new_bool_var(
                                    f"same_gender_l1_l2_{occurrence_id}_{employee_idx_1}_{employee_idx_2}_{slot_idx_1}_{slot_idx_2}"
                                )
                                model.add(same_gender_pair <= assignments[(employee_idx_1, slot_idx_1)])
                                model.add(same_gender_pair <= assignments[(employee_idx_2, slot_idx_2)])
                                model.add(same_gender_pair >= assignments[(employee_idx_1, slot_idx_1)] + assignments[(employee_idx_2, slot_idx_2)] - 1)
                                same_gender_penalties.append(same_gender_pair)
            
            # Gender diversity for läufer_3 and läufer_4
            laeufer_3_slots = [slot_idx for slot_idx in occurrence_slots if slots[slot_idx].role_id == "laeufer_3"]
            laeufer_4_slots = [slot_idx for slot_idx in occurrence_slots if slots[slot_idx].role_id == "laeufer_4"]
            if laeufer_3_slots and laeufer_4_slots:
                for employee_idx_1, employee_1 in enumerate(employees):
                    if employee_1.gender is None:
                        continue
                    for employee_idx_2, employee_2 in enumerate(employees):
                        if employee_idx_2 <= employee_idx_1:
                            continue
                        if employee_2.gender is None:
                            continue
                        if employee_1.gender != employee_2.gender:
                            continue
                        for slot_idx_1 in laeufer_3_slots:
                            for slot_idx_2 in laeufer_4_slots:
                                same_gender_pair = model.new_bool_var(
                                    f"same_gender_l3_l4_{occurrence_id}_{employee_idx_1}_{employee_idx_2}_{slot_idx_1}_{slot_idx_2}"
                                )
                                model.add(same_gender_pair <= assignments[(employee_idx_1, slot_idx_1)])
                                model.add(same_gender_pair <= assignments[(employee_idx_2, slot_idx_2)])
                                model.add(same_gender_pair >= assignments[(employee_idx_1, slot_idx_1)] + assignments[(employee_idx_2, slot_idx_2)] - 1)
                                same_gender_penalties.append(same_gender_pair)

    role_diversity_penalties: list[cp_model.IntVar] = []
    if enable_runner_role_diversity:
        runner_roles = {role.id for role in schedule_input.roles if 'laeufer' in role.id.lower()}
        
        for employee_idx, employee in enumerate(employees):
            has_runner_role: dict[str, cp_model.IntVar] = {}
            for role_id in runner_roles:
                has_runner_role[role_id] = model.new_bool_var(f"has_runner_role_{employee_idx}_{role_id}")
                role_slots = [slot_idx for slot_idx, slot in enumerate(slots) if slot.role_id == role_id]
                if role_slots:
                    total_role_assignments = sum(assignments[(employee_idx, slot_idx)] for slot_idx in role_slots)
                    model.add(has_runner_role[role_id] <= total_role_assignments)
                    model.add(has_runner_role[role_id] * len(role_slots) >= total_role_assignments)
            
            num_runner_roles = sum(has_runner_role.values())
            penalty = model.new_int_var(0, len(runner_roles), f"runner_diversity_penalty_{employee_idx}")
            model.add(penalty >= 2 - num_runner_roles)
            role_diversity_penalties.append(penalty)

    preference_terms: list[cp_model.IntVar] = []
    for employee_idx, employee in enumerate(employees):
        for rule in employee.preferred:
            preferred_shift_ids = set(rule.shifts or [slot.shift_id for slot in slots])
            for slot_idx, slot in enumerate(slots):
                if slot.day_date == rule.date and slot.shift_id in preferred_shift_ids:
                    preference_terms.append(assignments[(employee_idx, slot_idx)])

    preference_score = sum(preference_terms) if preference_terms else 0
    fairness_penalty = sum(fairness_penalties)
    gender_penalty = sum(same_gender_penalties) if same_gender_penalties else 0
    role_diversity_penalty = sum(role_diversity_penalties) if role_diversity_penalties else 0
    model.maximize(
        preference_score * preference_weight
        - fairness_penalty * fairness_weight
        - gender_penalty * gender_diversity_weight
        - role_diversity_penalty * runner_diversity_weight
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(solver_timeout_seconds)
    solver.parameters.log_search_progress = False
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SolverError("No feasible schedule found for the provided constraints.")

    solution_assignments: list[Assignment] = []
    for employee_idx, employee in enumerate(employees):
        for slot_idx, slot in enumerate(slots):
            if solver.value(assignments[(employee_idx, slot_idx)]):
                solution_assignments.append(
                    Assignment(
                        employee_id=employee.id,
                        employee_name=employee.name,
                        shift_id=slot.shift_id,
                        shift_label=slot.shift_label,
                        role_id=slot.role_id,
                        role_label=slot.role_label,
                        day=slot.day_date,
                        day_label=slot.day_label,
                        start_at=slot.start_at,
                        end_at=slot.end_at,
                    )
                )

    return ScheduleSolution(
        status=solver.StatusName(status),
        assignments=solution_assignments,
        objective_value=int(solver.objective_value),
        preference_score=int(sum(solver.value(term) for term in preference_terms)) if preference_terms else 0,
        fairness_penalty=int(sum(solver.value(term) for term in fairness_penalties)),
    )

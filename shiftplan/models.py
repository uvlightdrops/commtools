from __future__ import annotations

from datetime import date as Date
from datetime import datetime as DateTime
from datetime import time as Time
from datetime import timedelta as TimeDelta
from typing import Any

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator


class Period(BaseModel):
    start_date: Date
    days: int = Field(ge=1, le=366)

    def dates(self) -> list[Date]:
        return [self.start_date + TimeDelta(days=offset) for offset in range(self.days)]


class DayDefinition(BaseModel):
    id: str | int
    name: str
    date: Date | None = None

    def key(self) -> str:
        return str(self.id)


class RoleDefinition(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)


class ShiftRoleRequirement(BaseModel):
    role_id: str = Field(min_length=1, validation_alias=AliasChoices("role_id", "role"))
    required: int = Field(default=1, ge=1)
    start_time: Time | None = None
    end_time: Time | None = None


class ResolvedRoleRequirement(BaseModel):
    role_id: str
    role_label: str
    required: int
    start_time: Time | None = None
    end_time: Time | None = None


class ShiftDefinition(BaseModel):
    id: str = Field(min_length=1)
    label: str | None = None
    start_time: Time
    end_time: Time
    required: int = Field(default=1, ge=1)
    day: str | int | None = None
    roles: list[ShiftRoleRequirement] = Field(default_factory=list)

    @model_validator(mode="after")
    def populate_label(self) -> "ShiftDefinition":
        if self.label is None:
            self.label = self.id
        return self


class DefaultConstraints(BaseModel):
    min_shifts: int = Field(
        default=0,
        ge=0,
        validation_alias=AliasChoices("min_shifts", "min_shifts_per_employee"),
    )
    max_shifts: int | None = Field(
        default=None,
        ge=0,
        validation_alias=AliasChoices("max_shifts", "max_shifts_per_employee"),
    )
    min_rest_hours: int = Field(
        default=0,
        ge=0,
        le=168,
        validation_alias=AliasChoices("min_rest_hours", "min_rest_hours_between_shifts"),
    )
    max_consecutive_shifts: int | None = Field(default=None, ge=1)
    min_hours_per_employee: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_shift_limits(self) -> "DefaultConstraints":
        if self.max_shifts is not None and self.min_shifts > self.max_shifts:
            raise ValueError("default min_shifts cannot be greater than default max_shifts")
        return self


class DayRule(BaseModel):
    date: Date
    shifts: list[str] | None = None

    @field_validator("shifts")
    @classmethod
    def deduplicate_shifts(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        deduplicated = list(dict.fromkeys(value))
        if not deduplicated:
            raise ValueError("shifts must not be empty when provided")
        return deduplicated


class Employee(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    gender: str | None = None
    allowed_roles: list[str] = Field(default_factory=list)
    forbidden_roles: list[str] = Field(default_factory=list)
    min_shifts: int | None = Field(default=None, ge=0)
    max_shifts: int | None = Field(default=None, ge=0)
    unavailable: list[DayRule] = Field(default_factory=list)
    preferred: list[DayRule] = Field(default_factory=list)

    @field_validator("gender")
    @classmethod
    def normalize_gender(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        aliases = {
            "m": "male",
            "male": "male",
            "man": "male",
            "f": "female",
            "female": "female",
            "woman": "female",
            "w": "female",
            "d": "diverse",
            "diverse": "diverse",
            "nonbinary": "diverse",
            "nb": "diverse",
        }
        return aliases.get(normalized, normalized)

    @field_validator("allowed_roles", "forbidden_roles")
    @classmethod
    def deduplicate_roles(cls, value: list[str]) -> list[str]:
        deduplicated = list(dict.fromkeys(value))
        return [role.strip() for role in deduplicated if role and role.strip()]

    @model_validator(mode="after")
    def validate_shift_limits(self) -> "Employee":
        if self.min_shifts is not None and self.max_shifts is not None and self.min_shifts > self.max_shifts:
            raise ValueError("min_shifts cannot be greater than max_shifts")
        if self.allowed_roles and self.forbidden_roles:
            overlap = set(self.allowed_roles) & set(self.forbidden_roles)
            if overlap:
                raise ValueError("an employee cannot be both allowed and forbidden for the same role")
        return self


class ShiftOccurrence(BaseModel):
    occurrence_id: str
    shift_id: str
    shift_label: str
    required: int
    role_requirements: list[ResolvedRoleRequirement] = Field(default_factory=list)
    day_label: str
    day_date: Date
    start_at: DateTime
    end_at: DateTime


class AssignmentSlot(BaseModel):
    slot_id: str
    occurrence_id: str
    shift_id: str
    shift_label: str
    role_id: str | None = None
    role_label: str | None = None
    day_label: str
    day_date: Date
    start_at: DateTime
    end_at: DateTime


class ScheduleInput(BaseModel):
    meta: dict[str, Any] = Field(default_factory=dict)
    period: Period | None = None
    days: list[DayDefinition] = Field(default_factory=list)
    roles: list[RoleDefinition] = Field(default_factory=list)
    defaults: DefaultConstraints = Field(
        default_factory=DefaultConstraints,
        validation_alias=AliasChoices("defaults", "constraints"),
    )
    shifts: list[ShiftDefinition] = Field(min_length=1)
    employees: list[Employee] = Field(min_length=1)

    def uses_explicit_days(self) -> bool:
        return bool(self.days) or any(shift.day is not None for shift in self.shifts)

    def planning_day_count(self) -> int:
        if self.uses_explicit_days():
            return len(self._ordered_days())
        if self.period is None:
            return 0
        return self.period.days

    def effective_min_shifts(self, employee: Employee) -> int:
        return employee.min_shifts if employee.min_shifts is not None else self.defaults.min_shifts

    def effective_max_shifts(self, employee: Employee) -> int:
        if employee.max_shifts is not None:
            return employee.max_shifts
        if self.defaults.max_shifts is not None:
            return self.defaults.max_shifts
        return max(1, len(self.assignment_slots()))

    def role_lookup(self) -> dict[str, str]:
        return {role.id: role.name for role in self.roles}

    def shift_occurrences(self) -> list[ShiftOccurrence]:
        if self.uses_explicit_days():
            ordered_days = self._ordered_days()
            day_lookup: dict[str, dict[str, object]] = {}
            for entry in ordered_days:
                day_lookup[str(entry["key"])] = entry
                day_lookup[str(entry["label"])] = entry
            occurrences: list[ShiftOccurrence] = []
            for shift in self.shifts:
                if shift.day is None:
                    raise ValueError("every shift must reference a day when using explicit day-based input")
                day_key = str(shift.day)
                day_entry = day_lookup.get(day_key)
                if day_entry is None:
                    raise ValueError(f"shift {shift.id} references unknown day: {shift.day}")
                day_date = day_entry["date"]
                day_label = day_entry["label"]
                start_at = DateTime.combine(day_date, shift.start_time)
                end_at = DateTime.combine(day_date, shift.end_time)
                if end_at <= start_at:
                    end_at += TimeDelta(days=1)
                occurrences.append(
                    ShiftOccurrence(
                        occurrence_id=shift.id,
                        shift_id=shift.id,
                        shift_label=shift.label or shift.id,
                        required=shift.required,
                        role_requirements=self._resolve_role_requirements(shift),
                        day_label=day_label,
                        day_date=day_date,
                        start_at=start_at,
                        end_at=end_at,
                    )
                )
            return occurrences

        if self.period is None:
            raise ValueError("period is required when shifts are defined as repeating shift types")

        occurrences = []
        for day_date in self.period.dates():
            for shift in self.shifts:
                start_at = DateTime.combine(day_date, shift.start_time)
                end_at = DateTime.combine(day_date, shift.end_time)
                if end_at <= start_at:
                    end_at += TimeDelta(days=1)
                occurrences.append(
                    ShiftOccurrence(
                        occurrence_id=f"{day_date.isoformat()}::{shift.id}",
                        shift_id=shift.id,
                        shift_label=shift.label or shift.id,
                        required=shift.required,
                        role_requirements=self._resolve_role_requirements(shift),
                        day_label=day_date.isoformat(),
                        day_date=day_date,
                        start_at=start_at,
                        end_at=end_at,
                    )
                )
        return occurrences

    def assignment_slots(self) -> list[AssignmentSlot]:
        slots: list[AssignmentSlot] = []
        for occurrence in self.shift_occurrences():
            if occurrence.role_requirements:
                for role_requirement in occurrence.role_requirements:
                    slot_start = occurrence.start_at
                    slot_end = occurrence.end_at
                    if role_requirement.start_time is not None:
                        slot_start = DateTime.combine(occurrence.day_date, role_requirement.start_time)
                    if role_requirement.end_time is not None:
                        slot_end = DateTime.combine(occurrence.day_date, role_requirement.end_time)
                    if slot_end <= slot_start:
                        slot_end += TimeDelta(days=1)
                    for slot_number in range(role_requirement.required):
                        slots.append(
                            AssignmentSlot(
                                slot_id=(
                                    f"{occurrence.occurrence_id}::"
                                    f"{role_requirement.role_id}::{slot_number + 1}"
                                ),
                                occurrence_id=occurrence.occurrence_id,
                                shift_id=occurrence.shift_id,
                                shift_label=occurrence.shift_label,
                                role_id=role_requirement.role_id,
                                role_label=role_requirement.role_label,
                                day_label=occurrence.day_label,
                                day_date=occurrence.day_date,
                                start_at=slot_start,
                                end_at=slot_end,
                            )
                        )
            else:
                for slot_number in range(occurrence.required):
                    slots.append(
                        AssignmentSlot(
                            slot_id=f"{occurrence.occurrence_id}::generic::{slot_number + 1}",
                            occurrence_id=occurrence.occurrence_id,
                            shift_id=occurrence.shift_id,
                            shift_label=occurrence.shift_label,
                            day_label=occurrence.day_label,
                            day_date=occurrence.day_date,
                            start_at=occurrence.start_at,
                            end_at=occurrence.end_at,
                        )
                    )
        return slots

    def total_required_assignments(self) -> int:
        return len(self.assignment_slots())

    def _ordered_days(self) -> list[dict[str, object]]:
        if self.days:
            base_date = Date(2000, 1, 1)
            return [
                {
                    "key": str(day.id),
                    "label": day.name,
                    "date": day.date or (base_date + TimeDelta(days=index)),
                }
                for index, day in enumerate(self.days)
            ]

        ordered_keys: list[str] = []
        for shift in self.shifts:
            if shift.day is None:
                continue
            day_key = str(shift.day)
            if day_key not in ordered_keys:
                ordered_keys.append(day_key)

        base_date = Date(2000, 1, 1)
        return [
            {
                "key": day_key,
                "label": day_key,
                "date": base_date + TimeDelta(days=index),
            }
            for index, day_key in enumerate(ordered_keys)
        ]

    def _resolve_role_requirements(self, shift: ShiftDefinition) -> list[ResolvedRoleRequirement]:
        role_lookup = self.role_lookup()
        return [
            ResolvedRoleRequirement(
                role_id=requirement.role_id,
                role_label=role_lookup.get(requirement.role_id, requirement.role_id),
                required=requirement.required,
                start_time=requirement.start_time,
                end_time=requirement.end_time,
            )
            for requirement in shift.roles
        ]

    @model_validator(mode="after")
    def validate_references(self) -> "ScheduleInput":
        shift_ids = {shift.id for shift in self.shifts}
        if len(shift_ids) != len(self.shifts):
            raise ValueError("shift ids must be unique")

        employee_ids = {employee.id for employee in self.employees}
        if len(employee_ids) != len(self.employees):
            raise ValueError("employee ids must be unique")

        explicit_days = self.uses_explicit_days()
        if explicit_days and self.period is not None:
            raise ValueError("period cannot be combined with explicit day-based shifts")
        if not explicit_days and self.period is None:
            raise ValueError("period is required when shifts do not carry explicit day references")

        if self.days:
            day_keys = {str(day.id) for day in self.days} | {day.name for day in self.days}
            for shift in self.shifts:
                if shift.day is not None and str(shift.day) not in day_keys and shift.day not in day_keys:
                    raise ValueError(f"shift {shift.id} references unknown day: {shift.day}")
                for role_requirement in shift.roles:
                    if role_requirement.role_id not in self.role_lookup():
                        raise ValueError(
                            f"shift {shift.id} references unknown role: {role_requirement.role_id}"
                        )
        else:
            for shift in self.shifts:
                for role_requirement in shift.roles:
                    if role_requirement.role_id not in self.role_lookup():
                        raise ValueError(
                            f"shift {shift.id} references unknown role: {role_requirement.role_id}"
                        )

        occurrences = self.shift_occurrences()
        occurrence_ids = {occurrence.occurrence_id for occurrence in occurrences}
        if len(occurrence_ids) != len(occurrences):
            raise ValueError("shift occurrence ids must be unique")

        valid_dates = {occurrence.day_date for occurrence in occurrences}
        total_min_assignments = 0
        total_max_assignments = 0
        for employee in self.employees:
            effective_min_shifts = self.effective_min_shifts(employee)
            effective_max_shifts = self.effective_max_shifts(employee)
            if effective_min_shifts > effective_max_shifts:
                raise ValueError(
                    f"effective min_shifts cannot be greater than max_shifts for employee {employee.id}"
                )
            total_min_assignments += effective_min_shifts
            total_max_assignments += effective_max_shifts
            for rule in [*employee.unavailable, *employee.preferred]:
                if rule.date not in valid_dates:
                    raise ValueError(
                        f"rule date {rule.date.isoformat()} for employee {employee.id} is outside the planning period"
                    )
                if rule.shifts is not None:
                    unknown_shifts = set(rule.shifts) - shift_ids
                    if unknown_shifts:
                        unknown = ", ".join(sorted(unknown_shifts))
                        raise ValueError(
                            f"employee {employee.id} references unknown shifts: {unknown}"
                        )

        total_required_assignments = self.total_required_assignments()
        if total_required_assignments < total_min_assignments:
            raise ValueError("required assignments are lower than the configured minimum employee shifts")
        if total_required_assignments > total_max_assignments:
            raise ValueError("required assignments exceed the configured maximum employee shifts")
        return self


class Assignment(BaseModel):
    employee_id: str
    employee_name: str
    shift_id: str
    shift_label: str
    role_id: str | None = None
    role_label: str | None = None
    day: Date
    day_label: str
    start_at: DateTime
    end_at: DateTime


class ScheduleSolution(BaseModel):
    status: str
    assignments: list[Assignment]
    objective_value: int
    preference_score: int
    fairness_penalty: int

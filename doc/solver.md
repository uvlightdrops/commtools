# Solver-Logik & OR-Tools

Technische Dokumentation der Optimierungs-Engine.

---

## 🤖 Was ist OR-Tools?

**OR-Tools** (Operations Research Tools) ist Googles Open-Source Bibliothek zur Lösung von Optimierungsproblemen:

- **CP-SAT Solver:** Constraint Programming - SAT (Boolean Satisfiability)
- **Perfekt für:** Scheduling, Rostering, Matching-Probleme
- **Sprache:** Python API
- **Performance:** Hochoptimiert, Multi-Threading

---

## 🏗️ Problem-Modellierung

### 1. **Decision Variables** – Was muss entschieden werden?

```python
# Für jeden Mitarbeiter (employee_idx) & Schicht-Slot (slot_idx):
#   assignment[e,s] ∈ {0, 1}  
#   0 = MA e arbeitet NICHT in Slot s
#   1 = MA e arbeitet in Slot s

for employee_idx, slot_idx in all_pairs:
    assignment[e,s] = model.new_bool_var(...)
```

**Gesamt:** 22 Mitarbeiter × 44 Slots = 968 Binary Variables

---

### 2. **Constraints** – Was sind die Regeln?

**Hard Constraints** (müssen erfüllt sein):

```python
# Slot Coverage: Jeden Slot mit genau 1 MA besetzen
for slot_idx in all_slots:
    model.add(sum(assignment[e, slot_idx] for e in all_employees) == 1)

# Min/Max Shifts pro Mitarbeiter
for employee_idx in all_employees:
    total = sum(assignment[e,s] for s in all_slots)
    model.add(total >= min_shifts)
    model.add(total <= max_shifts)

# Rest Time: Min. 6h zwischen Schichten
for (slot_1, slot_2) if end(slot_1) + 6h > start(slot_2):
    model.add(assignment[e, slot_1] + assignment[e, slot_2] <= 1)

# Role Eligibility: Verbotene Rollen blockieren
for (e, r) if r in forbidden_roles[e]:
    for s with role(s) == r:
        model.add(assignment[e,s] == 0)
```

**Soft Constraints** (werden im Objective optimiert):

```python
# Fairness: Deviation von Ideal-Last
fairness_penalty = sum(
    abs(total_shifts[e] - ideal_load) 
    for e in employees
)

# Gender Diversity: Same-Gender pairs in Runner-Teams
gender_penalty = sum(
    1 for (l1, l2) if gender[l1] == gender[l2]
) * 100

# Runner Role Diversity: Mitarbeiter mit 1 Läufer-Rolle
role_diversity_penalty = sum(
    max(0, 2 - num_runner_roles[e]) 
    for e in employees
) * 50
```

---

### 3. **Objective Function** – Was soll maximiert werden?

```python
model.maximize(
    preference_score * 100 
    - fairness_penalty 
    - gender_penalty * 100 
    - role_diversity_penalty * 50
)
```

**Interpretation:**
- `+ 100`: Bevorzugte Schichten sehr beliebt (hoch gewichtet)
- `- 1`: Unfaire Lastverteilung vermeiden (niedrig gewichtet)
- `- 100`: Gender-Balance ist sehr wichtig (hoch gewichtet)
- `- 50`: Rollen-Vielfalt ist moderat wichtig (mittel gewichtet)

---

## 🔧 Solver-Parameter

```python
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 10.0
solver.parameters.log_search_progress = False
status = solver.solve(model)
```

| Parameter | Wert | Zweck |
|-----------|------|-------|
| `max_time_in_seconds` | 10 | Abbruch nach 10 Sekunden (sonst lädt zu lange) |
| `log_search_progress` | False | Keine Debug-Output auf Terminal |
| `num_workers` | Auto | OR-Tools nutzt alle CPU-Kerne |

---

## 🎯 Solver-Status

Nach Lösen hat der Solver einen von 4 Status:

| Status | Bedeutung | Action |
|--------|-----------|--------|
| `OPTIMAL` | **Beste** Lösung gefunden & bewiesen | ✅ Verwenden |
| `FEASIBLE` | **Gute** Lösung gefunden, aber nicht optimal | ✅ Verwenden |
| `INFEASIBLE` | **Keine Lösung** möglich (Constraints zu restrictiv) | ❌ Constraints lockern |
| `MODEL_INVALID` | Modell hat Fehler | ❌ Code prüfen |

**Aktueller Zustand:** Der Solver findet immer `FEASIBLE` Status innerhalb 10s.

---

## 📊 Solution-Objekt

```python
@dataclass
class ScheduleSolution:
    objective_value: float              # Z.B. -200 (negative = Penalties)
    status: str                         # "OPTIMAL", "FEASIBLE", etc.
    assignments: list[Assignment]       # 44 Mitarbeiter-Slot-Zuordnungen
```

**Assignment-Objekt:**
```python
@dataclass
class Assignment:
    employee_id: str                    # Z.B. "1"
    employee_name: str                  # Z.B. "Andreas"
    shift_id: str                       # Z.B. "donnerstag-standard-spaet"
    shift_label: str                    # Z.B. "Donnerstag Standard Spät"
    role_id: str                        # Z.B. "base"
    role_label: str                     # Z.B. "Base / Betreuung"
    day_date: date                      # Z.B. 2026-08-20
    start_at: datetime                  # Z.B. 2026-08-20 15:00
    end_at: datetime                    # Z.B. 2026-08-20 23:00
```

---

## 💡 Performance-Tipps

### Wenn Solver zu lange läuft:
```python
solver.parameters.max_time_in_seconds = 5  # Schneller abbrechen
```

### Wenn keine Lösung gefunden:
```python
# 1. Constraints lockern:
constraints.min_shifts = 1        # Statt 2
constraints.max_shifts = 4        # Statt 3
constraints.min_rest_hours = 4    # Statt 6

# 2. Mehr Flexibilität erlauben:
# - Mehr Mitarbeiter für Hintergrund freigeben
# - Rollen-Verbote überprüfen
```

### Wenn Soft Constraints nicht erfüllt:
```python
# 1. Penalty-Gewichte erhöhen:
gender_penalty * 200      # Statt 100 (wichtiger)
role_diversity_penalty * 100  # Statt 50 (wichtiger)

# 2. Timeout erhöhen:
max_time_in_seconds = 30  # Mehr Zeit zum Optimieren
```

---

## 🔍 Debugging

**Solver-Status anschauen:**
```python
solution = solve_schedule(schedule_input)
print(f"Objective: {solution.objective_value}")
print(f"Status: {solution.status}")
```

**Assignments inspizieren:**
```python
for assignment in solution.assignments:
    print(f"{assignment.employee_name:15} → "
          f"{assignment.day_date}  {assignment.start_at.time()}-"
          f"{assignment.end_at.time()}  ({assignment.role_label})")
```

**Probleme-Check:**
```python
# Alle Slots besetzt?
assert len(solution.assignments) == 44

# Jeder MA hat 2-3 Schichten?
from collections import Counter
ma_counts = Counter(a.employee_id for a in solution.assignments)
assert all(2 <= count <= 3 for count in ma_counts.values())

# Rest-Zeit ok?
for emp_id, assignments in groupby(solution.assignments, key=lambda a: a.employee_id):
    for (a1, a2) in pairwise(assignments):
        if a2.start_at.date() == a1.end_at.date():
            gap = a2.start_at - a1.end_at
            assert gap >= timedelta(hours=6)
```

---

## 📖 Referenzen

- **OR-Tools Docs:** https://developers.google.com/optimization/install
- **CP-SAT Docs:** https://developers.google.com/optimization/cp/cp_solver
- **Constraint Programming:** https://en.wikipedia.org/wiki/Constraint_programming

---

## 🎓 Weiterführende Themen (Future)

- **Column Generation** – Für sehr große Probleme
- **Decomposition** – Teile Problem in Subprobleme
- **Custom Search Strategies** – Eigene Heuristiken
- **Machine Learning** – Warm-Start mit ML-Predictions

# Verwendungsbeispiele

Praktische Szenarien und wie man sie mit dem Tool umsetzt.

---

## 🎪 Festival-Scheduling (Aktuelles Projekt)

**Szenario:** Kunstfest Bamberg 2026, 4 Tage, 22 Mitarbeiter, 44 Schichten

**Anforderungen:**
- Jeder MA 2-3 Schichten
- Min. 6h Ruhe zwischen Shifts
- Nur 5 MA für Hintergrund
- Gender-Balance in Runner-Teams
- Rollen-Vielfalt für Läufer

**Konfiguration:**
```yaml
# events/tc2026/t.yaml
period:
  start_date: 2026-08-20
  days: 4

constraints:
  min_shifts: 2
  max_shifts: 3
  min_rest_hours: 6

employees: !include employees.yaml    # 22 MA, Hintergrund-Restrictions
shifts: !include shifts.yaml          # 22 Schicht-Definitionen
```

**Ergebnis:**
```bash
$ shiftplan solve events/tc2026/t.yaml
✓ Feasible schedule found
  Objective: -200
  All employees assigned fairly
```

**Verwendung:**
```bash
./generate_outputs.sh
# → 7 Excel/CSV-Dateien in ~/dev_data/commtools/
```

---

## 🏪 Einzelhandels-Rostering (Anpassung)

**Szenario:** Supermarkt, 30 Mitarbeiter, täglich 8-24 Uhr, 7 Tage

**Setup:**

```yaml
# events/tc2026/supermarket.yaml
period:
  start_date: 2026-09-01
  days: 7

roles:
  - id: "cashier"
    name: "Kasse"
  - id: "shelf"
    name: "Regale"
  - id: "manager"
    name: "Schichtleiter"

constraints:
  min_shifts: 3
  max_shifts: 5
  min_rest_hours: 12    # Länger als Festival

employees: !include employees_supermarket.yaml
shifts: !include shifts_supermarket.yaml
```

**Schichten-Beispiel:**
```yaml
shifts:
  - id: "morning_shift"
    label: "Morgens 08:00-16:00"
    day: "Montag"
    start_time: "08:00"
    end_time: "16:00"
    roles:
      - role: "cashier"
        required: 2
      - role: "shelf"
        required: 3
      - role: "manager"
        required: 1
  # ... weitere Shifts für andere Tage ...
```

**Run:**
```bash
shiftplan validate events/tc2026/supermarket.yaml
shiftplan solve events/tc2026/supermarket.yaml --export ~/output/
```

---

## 🚑 Hospital-Schichten (24/7 Betrieb)

**Szenario:** Krankenhaus-Station, 20 Nurses, rund-um-die-Uhr Betrieb

**Besonderheit:** Nacht-Shifts brauchen mehr Ruhe!

```yaml
# events/tc2026/hospital.yaml
constraints:
  min_shifts: 2
  max_shifts: 4
  min_rest_hours: 14      # ← Nach Nacht-Shift 14h Pause!
  max_consecutive_shifts: 3

roles:
  - id: "day_shift"
    name: "Tagschicht (08:00-16:00)"
  - id: "evening_shift"
    name: "Abendschicht (16:00-00:00)"
  - id: "night_shift"
    name: "Nachtschicht (00:00-08:00)"
```

**Constraint: Nacht-Mitarbeiter**
```yaml
employees:
  - id: "nurse_1"
    name: "Anna"
    gender: "female"
    # Darf nachts arbeiten

  - id: "nurse_2"
    name: "Bob"
    gender: "male"
    forbidden_roles: ["night_shift"]   # Nur Tag/Abend
```

---

## 🎬 Film-Produktion (Projekt-basiert)

**Szenario:** Dreharbeiten, 10 Crew-Mitglieder, 14 Drehtage, unterschiedliche Rollen

```yaml
# events/tc2026/film.yaml
period:
  start_date: 2026-10-01
  days: 14

roles:
  - id: "camera"
    name: "Kamera"
  - id: "lighting"
    name: "Beleuchtung"
  - id: "sound"
    name: "Ton"
  - id: "production"
    name: "Produktion"

constraints:
  min_shifts: 10      # Alle arbeiten meist täglich
  max_shifts: 14      # Max 14 Tage (jeder Tag)
  min_rest_hours: 8

employees:
  - id: "cam1"
    name: "Cameraman"
    allowed_roles: ["camera"]       # ← Nur diese Rolle!
  
  - id: "grip1"
    name: "Grip"
    allowed_roles: ["lighting"]
  
  - id: "sound1"
    name: "Sound Tech"
    allowed_roles: ["sound"]
  
  - id: "prod1"
    name: "Producer"
    allowed_roles: ["production"]
```

**Verwendung:**
```bash
shiftplan solve events/tc2026/film.yaml
# → Stellt sicher dass Spezialisten richtig verteilt sind
```

---

## 🏨 Hotel-Schicht (3-Schicht-System)

**Szenario:** Hotel, 40 Angestellte, kontinuierliche 8h-Shifts

```yaml
# events/tc2026/hotel.yaml
period:
  start_date: 2026-08-01
  days: 30

shifts:
  - id: "morning"
    label: "Früh 06:00-14:00"
    # Wiederholt sich täglich
  
  - id: "afternoon"
    label: "Tag 14:00-22:00"
  
  - id: "night"
    label: "Nacht 22:00-06:00"

constraints:
  min_shifts: 10
  max_shifts: 12
  min_rest_hours: 8
  max_consecutive_shifts: 5   # Max 5 Tage hintereinander
```

**Auto-Generation für jeden Tag:**
```python
from pathlib import Path
from shiftplan.models import ShiftDefinition, DayDefinition

# Generiere 30 Tage × 3 Shifts = 90 Shift-Definitionen
days = [DayDefinition(id=f"day_{i}", name=f"Tag {i}") 
        for i in range(1, 31)]

for day in days:
    for shift_name, start, end in [
        ("morning", "06:00", "14:00"),
        ("afternoon", "14:00", "22:00"),
        ("night", "22:00", "06:00")
    ]:
        shift = ShiftDefinition(
            id=f"{day.id}_{shift_name}",
            label=f"{day.name} {shift_name}",
            day=day.id,
            start_time=start,
            end_time=end,
            roles=[...],  # Rollen pro Shift
        )
```

---

## 🔄 Iterative Optimierung

**Szenario:** Plan ist nicht optimal, Anpassungen nötig

**Workflow:**
```bash
# 1. Solve
shiftplan solve events/tc2026/t.yaml
# → Objective: -200

# 2. Review Ausgaben
# Öffne die Excel-Roster in ~/dev_data/commtools/employee_roster.xlsx

# 3. Problem finden: "Maria hat zu viele Nacht-Shifts"

# 4. Constraint hinzufügen in config:
# employees:
#   - id: "maria"
#     unavailable:
#       - date: 2026-08-22
#         shifts: ["samstag-standard-nacht"]

# 5. Re-solve
shiftplan solve events/tc2026/t.yaml
# → Objective: -180 (Besser!)

# 6. Neue Ausgaben
./generate_outputs.sh
```

---

## 🤖 Automatisierte Updates

**Szenario:** Täglich die beste Lösung generieren (z.B. für Web-Dashboard)

**Cron-Job:**
```bash
#!/bin/bash
# /usr/local/bin/generate_schedule.sh

cd /home/user/commtools

# 1. Validate
shiftplan validate events/tc2026/t.yaml || exit 1

# 2. Solve
shiftplan solve events/tc2026/t.yaml --all-formats --export ~/output/

# 3. Upload zu Server
scp ~/output/*.xlsx web-server:/var/www/schedules/

# 4. Notify
echo "Schedule updated $(date)" | mail -s "Schichtplan" admin@example.com
```

**In Crontab:**
```cron
# Every day at 08:00 AM
0 8 * * * /usr/local/bin/generate_schedule.sh
```

---

## 📊 Excel-Batch-Processing

**Szenario:** Mehrere Konfigurationen lösen

```python
from pathlib import Path
from shiftplan.parser import load_schedule_input
from shiftplan.solver import solve_schedule
from shiftplan.export import export_all

configs = [
    "events/tc2026/t.yaml",
    "events/tc2026/supermarket.yaml",
    "events/tc2026/hospital.yaml",
]

for config_file in configs:
    print(f"Processing {config_file}...")
    
    schedule_input = load_schedule_input(Path(config_file))
    solution = solve_schedule(schedule_input)
    
    export_dir = Path(f"output/{Path(config_file).stem}")
    export_dir.mkdir(parents=True, exist_ok=True)
    
    export_all(solution, schedule_input, export_dir)
    print(f"✓ Exported to {export_dir}")
```

---

## 🔍 Constraint Debugging

**Szenario:** Keine Lösung gefunden!

**Systematischer Ansatz:**

```bash
# 1. Constraint-Relaxation testen
# In t.yaml:
constraints:
  min_shifts: 1          # Reduzieren
  max_shifts: 4          # Erhöhen
  min_rest_hours: 4      # Reduzieren

shiftplan solve events/tc2026/t.yaml
# → Wenn jetzt lösbar: Eines dieser war Bottleneck!

# 2. Einzelne Constraints testen
# a) Nur Min/Max (kein Rest-Time)
# b) Nur Role-Eligibility
# c) etc.

# 3. Hintergrund-Mitarbeiter prüfen
# Dürfen alle Hintergrund machen?
grep "forbidden_roles" events/tc2026/employees.yaml

# 4. Handcheck: Können 44 Slots auf 22 MA fair verteilt werden?
# 44 ÷ 22 = 2 → OK!
```

---

## 📖 Tipps & Tricks

**Tipp 1:** Immer `validate` vor `solve`!
```bash
shiftplan validate config.yaml
```

**Tipp 2:** Status prüfen
```python
from pathlib import Path
from shiftplan.parser import load_schedule_input
from shiftplan.solver import solve_schedule

solution = solve_schedule(...)
if solution.status == "OPTIMAL":
    print("✓ Best solution found!")
elif solution.status == "FEASIBLE":
    print("✓ Good solution found (not optimal)")
else:
    print("✗ No solution found")
```

**Tipp 3:** Objective interpretieren
```
Objective = -200
→ Fairness Penalty: ~0 (gut verteilt)
→ Gender Penalty: ~100 (1-2 same-gender pairs)
→ Role Diversity Penalty: ~100 (viele Single-Role)
```

**Tipp 4:** Batch-Prozess mit Error-Handling
```python
try:
    solution = solve_schedule(schedule_input)
    export_all(solution, schedule_input, Path("output"))
except SolverError as e:
    print(f"Solver failed: {e}")
    # Constraints lockern, retry...
```

---

## 📖 Weitere Informationen

- **[Constraints](./constraints.md)** – Technik hinter den Optimierungen
- **[Ausgabedateien](./outputs.md)** – Dateiformate verstehen
- **[Konfiguration](./configuration.md)** – YAML anpassen

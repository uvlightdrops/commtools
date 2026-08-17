# Konfiguration

Dieses Dokument erklärt die YAML-Konfiguration und wie man sie anpasst.

---

## 📁 YAML-Struktur

Das Projekt verwendet **modulare YAML-Dateien** mit `!include` Support:

```
events/
├── t.yaml                 # ← Main Konfiguration (Start hier)
├── employees.yaml         # ← Mitarbeiter-Daten (included)
└── shifts.yaml            # ← Schicht-Definitionen (included)
```

---

## 📄 Main Konfiguration: `t.yaml`

**Pfad:** `events/tc2026/t.yaml`

```yaml
meta:
  festival_name: "Kunstfest Bamberg 2026"
  notes: "Festival Schichtplan August 20-23"

# Festival-Zeitraum
period:
  start_date: 2026-08-20
  days: 4

# Tage mit expliziten Daten (optional, überschreibt period)
days:
  - id: "Donnerstag"
    name: "Donnerstag"
    date: 2026-08-20
  - id: "Freitag"
    name: "Freitag"
    date: 2026-08-21
  - id: "Samstag"
    name: "Samstag"
    date: 2026-08-22
  - id: "Sonntag"
    name: "Sonntag"
    date: 2026-08-23

# Rollen-Definitionen
roles:
  - id: "base"
    name: "Base / Betreuung"
  - id: "laeufer_1"
    name: "Läuferteams 1"
  - id: "laeufer_2"
    name: "Läuferteams 2"
  - id: "laeufer_3"
    name: "Läuferteams 3"
  - id: "laeufer_4"
    name: "Läuferteams 4"
  - id: "hintergrund"
    name: "Hintergrundschicht"
  - id: "base_aushilfe"
    name: "Base Aushilfe und für Planetarium"

# Globale Constraints (für alle Mitarbeiter)
constraints:
  min_shifts: 2                # Min. 2 Schichten pro MA
  max_shifts: 3                # Max. 3 Schichten pro MA
  min_rest_hours: 6            # Mindestens 6h Pause zwischen Schichten

# Externe Dateien importieren
employees: !include employees.yaml
shifts: !include shifts.yaml
```

### Wichtige Konfigurationen

| Key | Typ | Beispiel | Bedeutung |
|-----|-----|---------|-----------|
| `meta.festival_name` | String | "Kunstfest" | Nur für Dokumentation |
| `period.start_date` | Date | `2026-08-20` | Festivalbeginn |
| `period.days` | Int | `4` | Anzahl Tage |
| `days[].date` | Date | `2026-08-20` | Explizite Tagesdaten |
| `roles[].id` | String | `"laeufer_1"` | Eindeutige Rollen-ID |
| `constraints.min_shifts` | Int | `2` | Min. Schichten pro MA |
| `constraints.max_shifts` | Int | `3` | Max. Schichten pro MA |
| `constraints.min_rest_hours` | Int | `6` | Ruhezeit in Stunden |

---

## 👥 Mitarbeiter-Datei: `employees.yaml`

**Pfad:** `events/tc2026/employees.yaml`

```yaml
employees:
  - id: "1"
    name: "Andreas"
    gender: "male"
    forbidden_roles: ["hintergrund"]
  
  - id: "2"
    name: "Clemens"
    gender: "male"
  
  - id: "3"
    name: "Delsin"
    gender: "male"
    forbidden_roles: ["hintergrund"]
  
  # ... 19 weitere Mitarbeiter ...
```

### Mitarbeiter-Felder

| Feld | Typ | Erforderlich | Beispiel | Bedeutung |
|------|-----|------------|---------|-----------|
| `id` | String | ✅ | `"1"` | Eindeutige MA-ID |
| `name` | String | ✅ | `"Andreas"` | Mitarbeitername |
| `gender` | String | ⚠️ | `"male"` / `"female"` / `"diverse"` | Geschlecht (für Gender-Diversity Constraint) |
| `forbidden_roles` | List[String] | ❌ | `["hintergrund"]` | Rollen, die MA **nicht** machen darf |
| `allowed_roles` | List[String] | ❌ | `["laeufer_1"]` | Rollen, die MA **nur** machen darf (wenn gesetzt) |

### Beispiele

**Andreas – Darf nicht Hintergrund arbeiten:**
```yaml
- id: "1"
  name: "Andreas"
  gender: "male"
  forbidden_roles: ["hintergrund"]
```

**Clemens – Darf nur Hintergrund arbeiten:**
```yaml
- id: "2"
  name: "Clemens"
  gender: "male"
  allowed_roles: ["hintergrund"]
```

**Maria – Keine Beschränkungen:**
```yaml
- id: "10"
  name: "Maria W."
  gender: "female"
```

---

## ⏰ Schichten-Datei: `shifts.yaml`

**Pfad:** `events/tc2026/shifts.yaml`

```yaml
shifts:
  # Standard Donnerstag-Spät (15:00-23:00)
  - id: "donnerstag-standard-spaet"
    label: "Donnerstag Standard Spät"
    day: "Donnerstag"
    start_time: "15:00"
    end_time: "23:00"
    roles:
      - role: "base"
        required: 1
      - role: "laeufer_1"
        required: 1
      - role: "laeufer_2"
        required: 1

  # Hintergrund-Schicht
  - id: "donnerstag-hintergrund-spaet"
    label: "Donnerstag Hintergrund Spät"
    day: "Donnerstag"
    start_time: "14:00"
    end_time: "22:00"
    roles:
      - role: "hintergrund"
        required: 1

  # Sonder-Läufer (Samstag)
  - id: "samstag-sonder-laeufer"
    label: "Samstag Sonder Läufer"
    day: "Samstag"
    start_time: "17:00"
    end_time: "00:00"
    roles:
      - role: "laeufer_3"
        required: 1
      - role: "laeufer_4"
        required: 1

  # ... weitere Schichten ...
```

### Schicht-Felder

| Feld | Typ | Erforderlich | Beispiel | Bedeutung |
|------|-----|------------|---------|-----------|
| `id` | String | ✅ | `"donnerstag-standard-spaet"` | Eindeutige Schicht-ID |
| `label` | String | ⚠️ | `"Donnerstag Standard Spät"` | Anzeigetext (default: id) |
| `day` | String | ✅ | `"Donnerstag"` | Tag-ID (muss in `days` definiert sein) |
| `start_time` | Time | ✅ | `"15:00"` | Start (HH:MM Format) |
| `end_time` | Time | ✅ | `"23:00"` | Ende (HH:MM Format) |
| `roles` | List | ✅ | `[{role: "base", required: 1}]` | Rollen & Anzahl |

### Rollen in Schichten

Jede Schicht definiert die erforderlichen Rollen:

```yaml
roles:
  - role: "base"
    required: 1          # 1 MA für Base-Rolle
  - role: "laeufer_1"
    required: 1          # 1 MA für Läuferteams 1
  - role: "laeufer_2"
    required: 1          # 1 MA für Läuferteams 2
```

**Wichtig:** `required` ist immer 1 in diesem System (1 MA pro Rolle pro Schicht).

---

## 🔄 Custom Constraints pro Mitarbeiter (Future)

Das System unterstützt auch persönliche Constraints (bisher nicht genutzt):

```yaml
employees:
  - id: "1"
    name: "Andreas"
    gender: "male"
    forbidden_roles: ["hintergrund"]
    unavailable:               # ← Tage, an denen nicht arbeiten
      - date: 2026-08-20
        shifts: ["donnerstag-standard-spaet"]
    preferred:                 # ← Bevorzugte Schichten
      - date: 2026-08-22
        shifts: ["samstag-standard-frueh"]
```

Diese Felder sind **optional** und werden vom Solver berücksichtigt.

---

## 🛠️ YAML !include Feature

Das System unterstützt `!include` Tags zum Aufteilen von Dateien:

**Main-Datei:**
```yaml
meta: { ... }
constraints: { ... }
employees: !include employees.yaml   # ← Include externe Datei
shifts: !include shifts.yaml         # ← Include externe Datei
```

**employees.yaml:**
```yaml
employees:
  - id: "1"
    name: "Andreas"
    # ...
```

**Funktion:**
- Dateien werden relativ zur Main-Datei geladen
- Recursive Includes möglich
- Cleaner Code, Modulare Struktur

---

## ✅ Konfiguration validieren

```bash
# Validierung durchführen
shiftplan validate events/tc2026/t.yaml

# Ausgabe bei Erfolg:
# Valid configuration: events/tc2026/t.yaml
# Employees=22  Days=4  Shift entries=22  Required assignments=44
```

---

## 🐛 Häufige Konfigurationsfehler

### Error 1: "No feasible schedule found"
**Problem:** Constraints sind zu restrictiv  
**Lösung:**
- `min_shifts` senken (z.B. 1 statt 2)
- `max_shifts` erhöhen (z.B. 4 statt 3)
- `min_rest_hours` senken (z.B. 4 statt 6)
- Mehr MA erlauben für Hintergrund

### Error 2: "Unknown role"
**Problem:** Schicht referenziert nicht-definierte Rolle  
**Lösung:** Rolle in `roles` Section hinzufügen

### Error 3: "Unknown day"
**Problem:** Schicht referenziert nicht-definierten Tag  
**Lösung:** Tag in `days` Section hinzufügen

### Error 4: !include funktioniert nicht
**Problem:** Pfad ist falsch  
**Lösung:** Pfad ist relativ zu Main-Datei. Beispiel:
```yaml
# Falsch:
employees: !include /absolute/path.yaml

# Richtig:
employees: !include employees.yaml           # Gleicher Ordner
employees: !include subdir/employees.yaml    # Unterordner
```

---

## 📖 Weitere Informationen

- **[Constraints](./constraints.md)** – Wie Constraints funktionieren
- **[Ausgabedateien](./outputs.md)** – Welche Dateien generiert werden
- **[Solver-Logik](./solver.md)** – Technische Implementation

# Ausgabedateien & Formate

Dieses Dokument beschreibt alle generierten Output-Dateien, ihre Formate und wie man sie verwendet.

---

## 📂 Output-Verzeichnis

**Speicherort:** `~/dev_data/commtools/`

Alle generierten Dateien werden hier gespeichert:

```
~/dev_data/commtools/
├── shiftplan_export.csv           # 📋 CSV Rohdata
├── shiftplan_export.xlsx          # 📊 Excel Rohdata
├── shiftplan_schedule.xlsx        # 📊 Excel Schichtplan (Main)
├── employee_roster.csv            # 📋 CSV Mitarbeiter
├── employee_roster.xlsx           # 📊 Excel Mitarbeiter
├── employee_rosters.xlsx          # 👥 Excel Mitarbeiter-Übersicht
└── shiftplan_hourly_roles_by_day.xlsx  # 🕒 Stunden-/Rollen-Excel
```

---

## 📊 Excel Files

### 1. **shiftplan_schedule.xlsx** – Gesamter Schichtplan

**Zweck:** Visueller Überblick über alle 44 Schicht-Slots mit Farbcodierung

**Struktur:**
- **1 Sheet: "Schedule"**
- **Spalten:**
  - `Day` – Wochentag (Donnerstag, Freitag, Samstag, Sonntag)
  - `Date` – Datum (2026-08-20 bis 2026-08-23)
  - `Shift` – Schicht-ID und Label
  - `Role` – Rollen-Name (z.B. "Läuferteams 1", "Hintergrundschicht")
  - `Time` – Zeitspanne (z.B. "07:00-14:00")
  - `Employee` – Zugeordneter Mitarbeiter

**Farbcodierung:**
```
🟦 Läuferteams 1    → Light Blue      (#E8F4F8)
🟨 Läuferteams 2    → Light Yellow    (#F4F4E8)
🟩 Base/Betreuung   → Light Green     (#E8F4E8)
🟪 Läuferteams 3/4  → Light Purple    (#F0E8F4)
🟧 Hintergrund      → Light Orange    (#F4F0E8)
⬜ Base Aushilfe    → Very Light Gray (#F0F0F0)
⬜ Andere          → Very Light Blue (#E8F0F4)
```

**Verwendung:**
- Schnell sehen, wer wann arbeitet
- Überprüfen ob Tage ausgewogen besetzt sind
- Farben helfen beim Scannen nach bestimmten Rollen
- Druckfreundliches Format

**Beispiel (Donnerstag Nacht):**
```
| Day        | Date       | Shift                      | Role                 | Time      | Employee   |
|------------|------------|----------------------------|----------------------|-----------|------------|
| Donnerstag | 2026-08-20 | Donnerstag Standard Spät   | Base / Betreuung     | 15:00-... | Patrick T. |
| Donnerstag | 2026-08-20 | Donnerstag Standard Spät   | Läuferteams 1        | 15:00-... | Simsa      |
| Donnerstag | 2026-08-20 | Donnerstag Standard Spät   | Läuferteams 2        | 15:00-... | Isabella   |
```

---

### 2. **employee_rosters.xlsx** – Mitarbeiter-Übersicht pro Person

**Zweck:** Persönlicher Schichtplan für jeden Mitarbeiter (Druck/Aushang)

**Struktur:**
- **1 Sheet: "Mitarbeiter"**
- **Layout:** Alle 22 Mitarbeiter untereinander
- **Für jeden MA:**
  - Mitarbeiter-Name (Sektion-Header, blau hinterlegt)
  - 2 Schicht-Zeilen mit Details
  - Leerzeile zur Trennung

**Spalten pro Schicht:**
```
Employee | Day     | Date       | Shift              | Role            | Start | End
---------|---------|-----------  -------------------|-------------------|-------|------
Andreas  |Samstag  | 2026-08-22 | Samstag Standard Früh | Läuferteams 1  |07:00  |14:00
         |Sonntag  | 2026-08-23 | Sonntag Standard Tag  | Base/Betreuung |11:00  |18:00
         |         |            |                       |                |      |      
Clemens  |Samstag  | 2026-08-22 | Samstag Hintergrund S | Hintergrund    |13:00  |20:00
         |Sonntag  | 2026-08-23 | Sonntag Hintergrund F | Hintergrund    |03:00  |10:00
         |         |            |                       |                |      |      
[... 20 weitere ...]
```

**Farbcodierung:** Wie in `shiftplan_schedule.xlsx`

**Verwendung:**
- Aushang für Mitarbeiter (wer arbeitet wann)
- Persönlicher Überblick (nur 2 Schichten pro MA)
- Drucken und verteilen
- Planung von Urlaub/Schichtaustausch

---

## 📋 CSV Files

### 3. **shiftplan_export.csv** – Rohdata Export

**Zweck:** Maschinenlesbares Format für weitere Verarbeitung

**Struktur: Komma-getrennt, mit Header**

```csv
Employee,Day,Date,Shift,Role,Start,End
Andreas,Samstag,2026-08-22,Samstag Standard Früh,Läuferteams 1,2026-08-22T07:00:00,2026-08-22T14:00:00
Andreas,Sonntag,2026-08-23,Sonntag Standard Tag,Base / Betreuung,2026-08-23T11:00:00,2026-08-23T18:00:00
Clemens,Samstag,2026-08-22,Samstag Hintergrund Spät,Hintergrundschicht,2026-08-22T13:00:00,2026-08-22T20:00:00
...
```

**Spalten:**
| Spalte | Format | Beispiel |
|--------|--------|----------|
| `Employee` | String | "Andreas" |
| `Day` | String | "Samstag" |
| `Date` | ISO-Datum | "2026-08-22" |
| `Shift` | String | "Samstag Standard Früh" |
| `Role` | String | "Läuferteams 1" |
| `Start` | ISO-DateTime | "2026-08-22T07:00:00" |
| `End` | ISO-DateTime | "2026-08-22T14:00:00" |

**Verwendung:**
- Import in Datenbanken
- Automatische Weiterverarbeitung
- API-Integration
- Zeiterfassungssysteme

---

### 4. **employee_roster.csv** – Mitarbeiter-Übersicht (CSV)

**Zweck:** CSV-Version der Mitarbeiter-Rosters für Tabellenkalkulation

**Struktur:** Gleiche Spalten wie `shiftplan_export.csv`

```csv
Employee,Day,Date,Shift,Role,Start,End
Andreas,Samstag,2026-08-22,Samstag Standard Früh,Läuferteams 1,...
Andreas,Sonntag,2026-08-23,Sonntag Standard Tag,Base / Betreuung,...
Clemens,Samstag,2026-08-22,Samstag Hintergrund Spät,Hintergrundschicht,...
Clemens,Sonntag,2026-08-23,Sonntag Hintergrund Früh,Hintergrundschicht,...
...
```

**Verwendung:**
- Import in Excel/LibreOffice
- Filterung nach Mitarbeiter
- Sortierung nach Tag/Zeit
- Weitere Bearbeitung und Anpassung

---

## 🛠️ Generierung von Outputs

### Automatische Generierung

```bash
# Alle Formate zusammen
./generate_outputs.sh

# Nur Solver + CLI Export
shiftplan solve events/tc2026/t.yaml --all-formats --export ~/dev_data/commtools
```

### Einzelne Formate (programmatisch)

```python
from pathlib import Path
from shiftplan.parser import load_schedule_input
from shiftplan.solver import solve_schedule
from shiftplan.export import export_all

# Laden & lösen
schedule_input = load_schedule_input(Path("events/tc2026/t.yaml"))
solution = solve_schedule(schedule_input)

# Alle Formate exportieren
export_all(
    solution,
    schedule_input,
    export_dir=Path("~/dev_data/commtools").expanduser()
)
```

---

## 📊 Dateigrößen & Beispiele

| Datei | Größe | Zeilen | Format |
|-------|-------|--------|--------|
| `shiftplan_schedule.xlsx` | ~6.8 KB | 44 | Binary (Excel) |
| `employee_rosters.xlsx` | ~7.8 KB | 44+22 | Binary (Excel) |
| `shiftplan_export.csv` | ~6.5 KB | 45 | Text (CSV) |
| `shiftplan_export.xlsx` | ~6.8 KB | 45 | Binary (Excel) |
| `employee_roster.csv` | ~4.8 KB | 45 | Text (CSV) |
| `employee_roster.xlsx` | ~5.0 KB | 45 | Binary (Excel) |

---

## 🎯 Empfehlungen zur Verwendung

| Situation | Empfohlene Datei | Warum |
|-----------|-----------------|-------|
| Aushang für Mitarbeiter | `employee_rosters.xlsx` | Übersichtlich, farbcodiert, druckbar |
| Import in System | `shiftplan_export.csv` | Strukturiert, maschinenlesbar |
| Weiterbearbeitung Excel | `employee_roster.xlsx` | Direkt in Excel/LibreOffice offenbar |
| Gesamtplan-Review | `shiftplan_schedule.xlsx` | Alle Slots sichtbar, farbcodiert |

---

## 📖 Weitere Informationen

- **[Constraints](./constraints.md)** – Wie wurde der Plan optimiert?
- **[Konfiguration](./configuration.md)** – Welche Eingaben wurden verwendet?
- **[Solver-Logik](./solver.md)** – Technische Details der Optimierung

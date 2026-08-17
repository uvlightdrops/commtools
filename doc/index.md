# Shiftplan CLI - Dokumentation

Willkommen zur Dokumentation des **Shift Scheduler Tools** – ein OR-Tools basiertes Kommandozeilen-Tool zur Generierung optimierter Schichtpläne mit erweiterten Constraints.

## 📑 Dokumentations-Übersicht

### Kernthemen

1. **[Constraints & Optimierungskriterien](./constraints.md)** - Erklärung aller Hard & Soft Constraints
2. **[Ausgabedateien & Formate](./outputs.md)** - Beschreibung aller generierten Dateien
3. **[Konfiguration](./configuration.md)** - YAML-Struktur und Eingabeformat
4. **[Solver-Logik](./solver.md)** - Technische Hintergründe der OR-Tools Integration
5. **[Verwendungsbeispiele](./examples.md)** - Praktische Anwendungsszenarien

---

## 🚀 Quick Start

```bash
# Konfiguration validieren
shiftplan validate events/tc2026/t.yaml

# Schichtplan generieren
shiftplan solve events/tc2026/t.yaml

# Alle Export-Formate generieren
./generate_outputs.sh
```

---

## 📦 Projektstruktur

```
commtools/
├── doc/                          # Diese Dokumentation
│   ├── index.md                 # Übersicht (du bist hier)
│   ├── constraints.md           # Constraint-Erklärungen
│   ├── outputs.md               # Output-Formate
│   ├── configuration.md         # YAML-Konfiguration
│   ├── solver.md                # Solver-Technologie
│   └── examples.md              # Anwendungsbeispiele
│
├── shiftplan/                    # Python Package
│   ├── cli.py                   # CLI Entry Point
│   ├── models.py                # Pydantic Data Models
│   ├── parser.py                # YAML Parser mit !include Support
│   ├── solver.py                # OR-Tools Solver
│   └── export.py                # Export Module (CSV, Excel, Text)
│
├── events/                     # Konfigurationsbeispiele
│   ├── t.yaml                   # Main Konfiguration
│   ├── employees.yaml           # Mitarbeiter-Daten
│   └── shifts.yaml              # Schicht-Definitionen
│
├── generate_outputs.sh          # Automation Script
├── pyproject.toml               # Abhängigkeiten & Package-Config
└── README.md                    # Projekt-Übersicht

~/dev_data/commtools/            # Output Directory
├── shiftplan_export.csv         # CSV Rohdata
├── shiftplan_export.xlsx        # Excel Rohdata
├── shiftplan_schedule.xlsx      # Excel Schichtplan (farbcodiert)
├── employee_roster.csv          # CSV Mitarbeiter
├── employee_roster.xlsx         # Excel Mitarbeiter
├── employee_rosters.xlsx        # Excel Mitarbeiter-Übersicht
└── shiftplan_hourly_roles_by_day.xlsx  # Stunden-/Rollen-Excel
```

---

## 🎯 Nächste Schritte

- Lesen Sie [**Constraints & Optimierungskriterien**](./constraints.md), um die Funktionsweise zu verstehen
- Schauen Sie in [**Ausgabedateien & Formate**](./outputs.md), um zu sehen, welche Dateien generiert werden
- Für YAML-Konfiguration: [**Konfiguration**](./configuration.md)

---

**Version:** 0.1.0 | **Powered by:** OR-Tools + Pydantic + Typer

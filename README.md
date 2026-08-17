# Shiftplan CLI

Python CLI for generating shift schedules with validated YAML input and an OR-Tools solver.

## Install

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

## Commands

Validate a configuration:

```bash
shiftplan validate events/tc2026/t.yaml
```

Generate a schedule and print it in the terminal:

```bash
shiftplan solve events/tc2026/t.yaml
```

Generate a schedule and export it as CSV:

```bash
shiftplan solve events/tc2026/t.yaml --export plan.csv
```

Generate a schedule and export all formats (CSV + Excel):

```bash
shiftplan solve events/tc2026/t.yaml --export plan.csv --all-formats
```

### Generate all outputs (recommended)

Run the `generate_outputs.sh` script to validate the configuration, generate the schedule, and create all roster files (CSV + Excel):

```bash
./generate_outputs.sh events/tc2026/t.yaml ~/dev_data/commtools
```

**Default output directory:** `~/dev_data/commtools`

This generates:
- `shiftplan_export.csv` - Raw shift schedule data
- `shiftplan_export.xlsx` - Excel version of the raw CSV
- `shiftplan_schedule.xlsx` - Full schedule with role-based color coding
- `employee_rosters.xlsx` - Per-employee rosters
- `employee_roster.csv` - Per-employee roster (CSV format)
- `employee_roster.xlsx` - Excel version of the roster CSV

**Excel Color Scheme** (subtle pastels):
- **Base / Betreuung** → Light Blue
- **Läuferteams 1** → Light Purple
- **Läuferteams 2** → Light Orange
- **Läuferteams 3** → Light Green
- **Läuferteams 4** → Light Yellow
- **Hintergrundschicht** → Very Light Gray
- **Base Aushilfe** → Very Light Blue

### Architecture

The export functionality is modular:
- **`shiftplan/export.py`** - Core export functions (CSV, Excel, Text rosters)
- **`generate_outputs.sh`** - Convenient wrapper script for all exports
- **CLI `--all-formats` option** - Direct access to all exports from the command line

## Input format

```yaml
period:
  start_date: 2026-09-01
  days: 3

defaults:
  min_shifts: 3
  max_shifts: 3
  min_rest_hours: 6

shifts:
  - id: early
    label: Early
    start_time: "06:00"
    end_time: "14:00"
    roles:
      - role: base
        required: 1
  - id: early-hintergrund
    label: Early Hintergrund
    start_time: "05:00"
    end_time: "13:00"
    roles:
      - role: hintergrund
        required: 1
  - id: late
    label: Late
    start_time: "14:00"
    end_time: "22:00"
    roles:
      - role: base
        required: 1
  - id: night
    label: Night
    start_time: "22:00"
    end_time: "06:00"
    roles:
      - role: base
        required: 1

roles:
  - id: base
    name: Base / Betreuung

employees: !include employees.yaml
```

`events/tc2026/employees.yaml`:

```yaml
- id: alex
  name: Alex
  unavailable:
    - date: 2026-09-02
      shifts: ["night"]
  preferred:
    - date: 2026-09-03
      shifts: ["late"]
```

You can split large YAML inputs into multiple files with the `!include` tag. It works for lists or nested objects, as long as the included file resolves relative to the current YAML file.

Rules in this MVP:

- required coverage per shift
- optional role-based coverage per shift, e.g. `base` on every shift
- at most one shift per employee per day
- global default min/max total shifts with optional employee overrides
- minimum rest time between consecutive shifts
- unavailable shifts are blocked
- preferred shifts improve the optimization score
- fairness is encouraged by minimizing deviation from the average load

If two roles need materially different time windows, model them as separate shifts. Example:

```yaml
roles:
  - id: base
    name: Base / Betreuung
  - id: hintergrund
    name: Hintergrundschicht

shifts:
  - id: donnerstag-standard-spaet
    label: "Donnerstag Standard Spät"
    day: "Donnerstag"
    start_time: "15:00"
    end_time: "23:00"
    roles:
      - role: base
        required: 1
  - id: donnerstag-hintergrund-spaet
    label: "Donnerstag Hintergrund Spät"
    day: "Donnerstag"
    start_time: "14:00"
    end_time: "22:00"
    roles:
      - role: hintergrund
        required: 1
```

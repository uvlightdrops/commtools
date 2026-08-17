# 📚 Dokumentation – Shift Planner CLI

Willkommen! Diese Dokumentation erklärt alles zum **Shift Scheduler Tool**.

---

## 🗂️ Dokumente (nach Verwendungsfall)

### 🎯 **Ich bin neu hier**
→ Lesen Sie **[index.md](./index.md)** für einen Überblick

### 🤔 **Wie funktioniert der Planer?**
→ Lesen Sie **[constraints.md](./constraints.md)** für Erklärung aller Regeln

### 📊 **Welche Dateien werden generiert?**
→ Lesen Sie **[outputs.md](./outputs.md)** für Formate und Verwendung

### ⚙️ **Wie konfiguriere ich den Plan?**
→ Lesen Sie **[configuration.md](./configuration.md)** für YAML-Struktur

### 🤖 **Wie funktioniert der Solver intern?**
→ Lesen Sie **[solver.md](./solver.md)** für technische Details

### 💡 **Gibt es Beispiele?**
→ Lesen Sie **[examples.md](./examples.md)** für praktische Szenarien

---

## 📑 Schnell-Referenz

| Thema | Datei | Zeit |
|-------|-------|------|
| **Überblick** | [index.md](./index.md) | 5 min |
| **Constraints verstehen** | [constraints.md](./constraints.md) | 15 min |
| **Output-Formate** | [outputs.md](./outputs.md) | 10 min |
| **YAML konfigurieren** | [configuration.md](./configuration.md) | 15 min |
| **Solver-Technik** | [solver.md](./solver.md) | 10 min |
| **Praktische Beispiele** | [examples.md](./examples.md) | 10 min |
| **TOTAL** | | ~60 min |

---

## 🚀 Quickstart

```bash
# 1. Konfiguration validieren
shiftplan validate events/tc2026/t.yaml

# 2. Schichtplan generieren
shiftplan solve events/tc2026/t.yaml

# 3. Alle Dateien exportieren
./generate_outputs.sh
```

**Ausgaben:** `~/dev_data/commtools/`

---

## ❓ FAQ

**F: Wo finde ich die Ausgaben?**  
A: In `~/dev_data/commtools/` – 5 Dateien (Excel, CSV, Text)

**F: Wie ändere ich die Konfiguration?**  
A: Bearbeite `events/tc2026/t.yaml`, `events/tc2026/employees.yaml`, oder `events/tc2026/shifts.yaml` → [Konfiguration](./configuration.md)

**F: Warum funktioniert der Solver nicht?**  
A: Wahrscheinlich zu restrictive Constraints → [Constraints](./constraints.md) & [Solver-Debugging](./solver.md#-debugging)

**F: Kann ich auch andere Feste schedulen?**  
A: Ja! Siehe [Beispiele](./examples.md) für andere Szenarien

**F: Wie kann ich die Rollen-Diversität verbessern?**  
A: Reduziere `role_diversity_penalty * 50` oder erhöhe Slots → [Constraints](./constraints.md#3-runner-role-diversity--läufer-sollten-verschiedene-roles-machen)

---

## 📖 Weitere Ressourcen

- **Projekt-Root:** [README.md](../README.md) – Projekt-Übersicht
- **Code-Architektur:** [shiftplan/](../shiftplan/) – Python Source
- **Beispiel-Configs:** [events/](../events/) – YAML-Dateien

---

## 🎓 Für Entwickler

Wollen Sie den Code verstehen oder erweitern?

1. Start: [solver.md#-was-ist-or-tools](./solver.md#-was-ist-or-tools)
2. Deep Dive: [Solver-Logik](./solver.md)
3. Modelle: `shiftplan/models.py`
4. Parser: `shiftplan/parser.py`
5. Export: `shiftplan/export.py`

---

## 📝 Dokumentations-Versioning

| Version | Datum | Änderungen |
|---------|-------|-----------|
| 1.0 | 2026-08-17 | Initial Docs mit Constraints, Outputs, Konfiguration, Solver |
| — | — | — |

---

**📧 Fragen oder Fehler in der Dokumentation?**  
Bitte öffne ein Issue oder kontaktiere die Entwicklung.

**Version:** 0.1.0 | **Powered by:** OR-Tools + Pydantic + Typer

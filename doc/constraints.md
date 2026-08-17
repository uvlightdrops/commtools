# Constraints & Optimierungskriterien

Dieses Dokument erklärt alle **Hard Constraints** (Bedingungen, die erfüllt sein müssen) und **Soft Constraints** (Optimierungsziele, die bevorzugt werden).

---

## 🔴 Hard Constraints (Muss erfüllt sein)

### 1. **Slot Coverage** – Alle Schichten müssen besetzt sein
- **Beschreibung:** Jeder Schicht-Slot muss genau von 1 Mitarbeiter besetzt werden
- **Warum:** Ohne diese Regel wären Schichten leer, was unmöglich ist
- **Beispiel:** Die Läuferteams 1 für Donnerstag 15:00-23:00 muss mit genau 1 Person besetzt sein

```
Für jeden Slot: Σ(assignment_e,s) == 1
```

---

### 2. **Employee per Occurrence** – Kein Doppelbesetzung pro Schicht
- **Beschreibung:** Ein Mitarbeiter kann pro Schicht-Vorkommen nur in einer Rolle arbeiten
- **Warum:** Niemand kann gleichzeitig zwei Rollen erfüllen
- **Beispiel:** Simsa kann nicht gleichzeitig "Läuferteams 1" UND "Base" am Donnerstag sein

```
Für jeden Mitarbeiter e und Vorkommen o: Σ(assignment_e,s) ≤ 1
wobei s ∈ slots mit occurrence = o
```

---

### 3. **Min/Max Shifts** – Faile Verteilung über alle Mitarbeiter
- **Beschreibung:** Jeder Mitarbeiter muss mind. `min_shifts` und höchstens `max_shifts` Schichten arbeiten
- **Aktuell:** `min_shifts: 2`, `max_shifts: 3`
- **Warum:** Faire Lastverteilung; niemand überlasten, niemand unterlasten
- **Beispiel:** Jeder der 22 Mitarbeiter arbeitet genau 2 Schichten (44 Total ÷ 22 = 2)

```
Für jeden Mitarbeiter e:
  min_shifts ≤ Σ(assignment_e,s) ≤ max_shifts
```

---

### 4. **Minimum Rest Time** – Mindestpausen zwischen Schichten
- **Beschreibung:** Zwischen dem Ende einer Schicht und dem Start der nächsten muss mind. `min_rest_hours` liegen
- **Aktuell:** `min_rest_hours: 6`
- **Warum:** Arbeitssicherheit & Erholung der Mitarbeiter
- **Beispiel:** Wenn Clemens Donnerstag 14:00-22:00 arbeitet, kann die nächste Schicht nicht vor Freitag 04:00 starten

```
Für zwei Schichten s1, s2 mit start(s2) > start(s1):
  Wenn end(s1) + min_rest_hours > start(s2):
    assignment_e,s1 + assignment_e,s2 ≤ 1
```

---

### 5. **Role Eligibility** – Rollen-Beschränkungen pro Mitarbeiter
- **Beschreibung:** Manche Rollen sind für manche Mitarbeiter verboten
- **Aktuell:** 5 Mitarbeiter für Hintergrundschicht erlaubt, 17 ausgeschlossen
- **Warum:** Qualifikation, Verfügbarkeit, oder spezielle Anforderungen
- **Beispiel:** Andreas darf NICHT "Hintergrundschicht" arbeiten (forbidden_roles: ['hintergrund'])

```
Für Mitarbeiter e und Rolle r ∈ forbidden_roles(e):
  assignment_e,s == 0  für alle s mit role(s) = r
```

---

## 🟡 Soft Constraints (Best-Effort Optimierungsziele)

### 1. **Fairness Balance** – Gleichmäßige Verteilung der Arbeitsload
- **Beschreibung:** Der Solver versucht, alle Mitarbeiter möglichst gleich auszulasten
- **Gewichtung:** Penalty von `1x` pro Abweichung von Ideal-Last
- **Warum:** Niemand soll spürbar mehr oder weniger arbeiten
- **Beispiel:** Ideal bei 22 MA = 2 Schichten je MA. Wer 3 hat, bekommt Penalty 1; wer 1 hat, bekommt Penalty 1

```
Für jeden Mitarbeiter e:
  deviation_e = max(0, total_e - ceil(total/n), floor(total/n) - total_e)
Objective -= Σ(deviation_e)
```

---

### 2. **Gender Diversity (Läufer Pairs)** – Geschlechterverteilung in Runner-Teams
- **Beschreibung:** Bei Schichten mit Läuferteams 1 & 2 (oder 3 & 4) sollten die beiden unterschiedliche Geschlechter haben
- **Gewichtung:** Penalty von `100x` pro same-gender-Pair
- **Warum:** Besseres Team-Mix und vielfältige Dynamik
- **Beispiel:** Samstag Sonder-Läufer: Falls Läuferteams 3 & 4 beide weiblich sind, gibt es Penalty von 100
- **Ergebnis:** Samstag ✓ (M+F), Sonntag ❌ (F+F, Soft Constraint nicht 100% erfüllt)

```
Für jede Schicht-Occurrence o mit (l3-slots, l4-slots):
  Für Läuferteams 3 & 4 Assignments mit same gender:
    gender_penalty += 1
Objective -= Σ(gender_penalty) * 100
```

---

### 3. **Runner Role Diversity** – Läufer sollten verschiedene Roles machen
- **Beschreibung:** Läufer-Mitarbeiter sollten möglichst min. 2 verschiedene Läufer-Rollen (von laeufer_1, 2, 3, 4) erfüllen
- **Gewichtung:** Penalty von `50x` pro Mitarbeiter mit nur 1 Läufer-Rolle
- **Warum:** Vielfältigkeit, Flexibilität und Abwechslung für Mitarbeiter
- **Einschränkung:** Nicht 100% erreichbar wegen Slot-Verteilung (laeufer_3/4 haben nur 2 Slots)
- **Ergebnis:** Aktuell 3 MA mit Multi-Role, 13 Single-Role, 6 ohne Runner-Role

```
Für jeden Mitarbeiter e:
  num_runner_roles = Anzahl der unterschiedlichen Läufer-Rollen
  role_diversity_penalty = max(0, 2 - num_runner_roles)
Objective -= Σ(role_diversity_penalty) * 50
```

---

## 📊 Objective Function

Der Solver **maximiert** folgende Scoring-Funktion:

```
Objective = 
    preference_score * 100 
    - fairness_penalty * 1 
    - gender_penalty * 100 
    - role_diversity_penalty * 50
```

**Bedeutung der Gewichtungen:**
- `preference_score * 100`: Bevorzugte Schichten haben hohe Priorität (siehe Konfiguration)
- `fairness_penalty`: Mittlere Priorität – faire Lastverteilung ist wichtig
- `gender_penalty * 100`: Hohe Priorität – Gender-Balance für Runner ist wichtig
- `role_diversity_penalty * 50`: Mittlere-niedrige Priorität – Rollen-Diversität ist Nice-to-have

---

## ⚙️ Solver-Parameter

| Parameter | Wert | Bedeutung |
|-----------|------|-----------|
| **max_time_in_seconds** | 10 | Max. 10 Sekunden Laufzeit für Optimierung |
| **log_search_progress** | False | Keine Debug-Ausgabe vom OR-Tools |
| **Status Ziel** | OPTIMAL oder FEASIBLE | Solver akzeptiert auch FEASIBLE-Lösungen |

---

## 🎯 Typische Konflikt-Szenarien

### Szenario 1: Zu viele Hard Constraints
**Problem:** Es gibt keine Lösung, die alle Hard Constraints erfüllt  
**Symptom:** `SolverError: No feasible schedule found`  
**Lösung:** Lockern Sie `min_shifts`, `max_shifts`, oder `min_rest_hours`

### Szenario 2: Gender Diversity kann nicht erfüllt werden
**Problem:** Zu unausgewogene Geschlechterverteilung  
**Symptom:** Objective ist sehr negativ, Gender-Penalty bleibt hoch  
**Lösung:** Gender-Penalty reduzieren oder akzeptieren (ist ja nur Soft Constraint)

### Szenario 3: Role Diversity unmöglich
**Problem:** Zu wenig Slots für bestimmte Rollen  
**Symptom:** Viele MA haben Single-Role trotz high Penalty  
**Lösung:** Mehr Schichten mit unterrepräsentierten Rollen hinzufügen

---

## 📖 Weitere Informationen

- **[Konfiguration](./configuration.md)** – Wie man Constraints anpasst
- **[Solver-Logik](./solver.md)** – Technische Implementation
- **[Ausgabedateien](./outputs.md)** – Wie man Ergebnisse interpretiert

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime, time
from pathlib import Path

from rich.console import Console
from rich.table import Table

from shiftplan.models import ScheduleInput, ScheduleSolution


def render_schedule(console: Console, schedule_input: ScheduleInput, solution: ScheduleSolution) -> None:
    table = Table(title="Generated Shift Schedule")
    table.add_column("Day")
    table.add_column("Shift")
    table.add_column("Role")
    table.add_column("Time")
    table.add_column("Assigned employees")

    assignment_map: dict[tuple[str, str, str], list[str]] = {}
    for assignment in solution.assignments:
        key = (assignment.day_label, assignment.shift_id, assignment.role_id or "")
        assignment_map.setdefault(key, []).append(assignment.employee_name)

    for slot in schedule_input.assignment_slots():
        assigned = assignment_map.get((slot.day_label, slot.shift_id, slot.role_id or ""), [])
        table.add_row(
            slot.day_label,
            slot.shift_label,
            slot.role_label or "-",
            f"{slot.start_at:%H:%M}-{slot.end_at:%H:%M}",
            ", ".join(assigned),
        )

    console.print(table)
    console.print(
        f"Objective={solution.objective_value}  "
        f"preference_score={solution.preference_score}  "
        f"fairness_penalty={solution.fairness_penalty}"
    )


def export_schedule_csv(path: Path, solution: ScheduleSolution) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["day", "date", "shift_id", "shift_label", "role_id", "role_label", "employee_id", "employee_name", "start", "end"]
        )
        for assignment in sorted(
            solution.assignments,
            key=lambda item: (item.start_at.isoformat(), item.shift_id, item.role_id or "", item.employee_name),
        ):
            writer.writerow(
                [
                    assignment.day_label,
                    assignment.day.isoformat(),
                    assignment.shift_id,
                    assignment.shift_label,
                    assignment.role_id or "",
                    assignment.role_label or "",
                    assignment.employee_id,
                    assignment.employee_name,
                    assignment.start_at.isoformat(),
                    assignment.end_at.isoformat(),
                ]
            )


def export_csv_to_excel(csv_path: Path | str, output_path: Path | str) -> None:
    """Create a simple Excel workbook from a CSV file."""
    try:
        from openpyxl import Workbook
    except ImportError:
        print("⚠ openpyxl not found - skipping CSV-to-Excel export")
        return

    csv_path = Path(csv_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = csv_path.stem or "Sheet1"

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        rows = list(reader)

    if not rows:
        ws["A1"] = "No data"
        wb.save(output_path)
        return

    for row_index, row in enumerate(rows, start=1):
        for col_index, value in enumerate(row, start=1):
            ws.cell(row=row_index, column=col_index, value=value)

    ws.freeze_panes = "A2"
    for column_cells in ws.columns:
        length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in column_cells)
        ws.column_dimensions[column_cells[0].column_letter].width = min(max(length + 2, 12), 40)
    wb.save(output_path)


def export_csv_roster(csv_path: Path, output_path: Path) -> None:
    """Generate CSV roster grouped by employee."""
    by_employee = defaultdict(list)
    
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            by_employee[row["employee_name"]].append(row)
    
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Employee", "Day", "Date", "Shift", "Role", "Start", "End"])
        
        for name in sorted(by_employee):
            rows = sorted(by_employee[name], key=lambda r: r["date"])
            for row in rows:
                writer.writerow([
                    name,
                    row["day"],
                    row["date"],
                    row["shift_label"],
                    row["role_label"],
                    row["start"],
                    row["end"]
                ])


def export_excel_schedule(csv_path: Path, output_path: Path) -> None:
    """Generate Excel schedule with role-based color coding."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    except ImportError:
        print("⚠ openpyxl not found - skipping Excel schedule")
        return
    
    # Read CSV
    all_rows = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            all_rows.append(row)
    
    # Define subtle colors (pastels)
    role_colors = {
        "Base / Betreuung": "E8F4F8",                      # Light blue
        "Läuferteams 1": "F0E8F4",                         # Light purple
        "Läuferteams 2": "F4F0E8",                         # Light orange
        "Läuferteams 3": "E8F4E8",                         # Light green
        "Läuferteams 4": "F4F4E8",                         # Light yellow
        "Hintergrundschicht": "F0F0F0",                    # Very light gray
        "Base Aushilfe und für Planetarium": "E8F0F4"      # Very light blue
    }
    
    header_fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
    header_font = Font(bold=True, size=11, color="000000")
    border = Border(
        left=Side(style="thin", color="999999"),
        right=Side(style="thin", color="999999"),
        top=Side(style="thin", color="999999"),
        bottom=Side(style="thin", color="999999")
    )
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Schichtplan"
    
    # Headers
    headers = ["Day", "Date", "Shift", "Role", "Time", "Employees"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    
    # Data rows
    for row_num, row in enumerate(all_rows, 2):
        try:
            start = row["start"].split("T")[1][:5]
            end = row["end"].split("T")[1][:5]
        except (IndexError, KeyError):
            start = row["start"]
            end = row["end"]
        
        role_label = row["role_label"]
        fill_color = role_colors.get(role_label, "FFFFFF")
        fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        
        data = [
            row["day"],
            row["date"],
            row["shift_label"],
            role_label,
            f"{start}-{end}",
            row.get("employee_name", "")
        ]
        
        for col, value in enumerate(data, 1):
            cell = ws.cell(row=row_num, column=col)
            cell.value = value
            cell.fill = fill
            cell.border = border
            if col in (1, 4):
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # Auto-adjust column widths
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 28
    ws.column_dimensions["D"].width = 28
    ws.column_dimensions["E"].width = 12
    ws.column_dimensions["F"].width = 18
    
    wb.save(output_path)


def export_excel_rosters(csv_path: Path, output_path: Path) -> None:
    """Generate Excel file with all employees in one sheet."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    except ImportError:
        print("⚠ openpyxl not found - skipping Excel rosters")
        return
    
    # Read CSV by employee
    by_employee = defaultdict(list)
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            by_employee[row["employee_name"]].append(row)
    
    # Define subtle colors
    role_colors = {
        "Base / Betreuung": "E8F4F8",                      # Light blue
        "Läuferteams 1": "F0E8F4",                         # Light purple
        "Läuferteams 2": "F4F0E8",                         # Light orange
        "Läuferteams 3": "E8F4E8",                         # Light green
        "Läuferteams 4": "F4F4E8",                         # Light yellow
        "Hintergrundschicht": "F0F0F0",                    # Very light gray
        "Base Aushilfe und für Planetarium": "E8F0F4"      # Very light blue
    }
    
    header_fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
    header_font = Font(bold=True, size=11, color="000000")
    employee_header_font = Font(bold=True, size=10, color="FFFFFF")
    employee_header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    
    border = Border(
        left=Side(style="thin", color="999999"),
        right=Side(style="thin", color="999999"),
        top=Side(style="thin", color="999999"),
        bottom=Side(style="thin", color="999999")
    )
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Mitarbeiter"
    
    # Global headers
    headers = ["Employee", "Day", "Date", "Shift", "Role", "Start", "End"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    
    # Insert all employees undereinander
    current_row = 2
    for emp_name in sorted(by_employee):
        emp_rows = sorted(by_employee[emp_name], key=lambda r: r["date"])
        
        # Employee header row
        emp_header_cell = ws.cell(row=current_row, column=1)
        emp_header_cell.value = emp_name
        emp_header_cell.fill = employee_header_fill
        emp_header_cell.font = employee_header_font
        emp_header_cell.border = border
        emp_header_cell.alignment = Alignment(horizontal="left", vertical="center")
        
        # Merge header across all columns
        ws.merge_cells(f"A{current_row}:G{current_row}")
        current_row += 1
        
        # Employee data rows
        for emp_row in emp_rows:
            try:
                start = emp_row["start"].split("T")[1][:5]
                end = emp_row["end"].split("T")[1][:5]
            except (IndexError, KeyError):
                start = emp_row["start"]
                end = emp_row["end"]
            
            role_label = emp_row["role_label"]
            fill_color = role_colors.get(role_label, "FFFFFF")
            fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
            
            data = [
                "",  # Empty for employee name (already in header)
                emp_row["day"],
                emp_row["date"],
                emp_row["shift_label"],
                role_label,
                start,
                end
            ]
            
            for col, value in enumerate(data, 1):
                cell = ws.cell(row=current_row, column=col)
                cell.value = value
                cell.fill = fill
                cell.border = border
                if col in (2, 5):
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
            
            current_row += 1
        
        # Empty row for separation
        current_row += 1
    
    # Auto-adjust column widths
    ws.column_dimensions["A"].width = 16  # Employee
    ws.column_dimensions["B"].width = 12  # Day
    ws.column_dimensions["C"].width = 12  # Date
    ws.column_dimensions["D"].width = 28  # Shift
    ws.column_dimensions["E"].width = 28  # Role
    ws.column_dimensions["F"].width = 10  # Start
    ws.column_dimensions["G"].width = 10  # End
    
    wb.save(output_path)


def export_hourly_roles_by_day(
    solution: ScheduleSolution,
    schedule_input: ScheduleInput,
    output_path: Path | str,
) -> None:
    """Generate an Excel workbook with one sheet per day and hourly rows / role columns.

    Names are written only on the first row of a shift block so that all hours remain
    clearly stacked underneath each other without repeating the same employee names in
    every hour of the same assignment.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Border, Side, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("⚠ openpyxl not found - skipping hourly role export")
        return

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    roles = [role.name for role in schedule_input.roles]
    if not roles:
        roles = sorted({assignment.role_label for assignment in solution.assignments if assignment.role_label})

    wb = Workbook()
    ordered_days = sorted({assignment.day for assignment in solution.assignments})
    if not ordered_days:
        ws = wb.active
        ws.title = "NoData"
        ws["A1"] = "No assignments"
        wb.save(output_path)
        return

    role_palette = [
        "E8F4F8", "F2E9FF", "EAF7E8", "FFF2CC", "FDE7E7", "E5F0FF", "F7E7D8",
        "E8F1D5", "F3D9F0", "DDEEF7"
    ]
    role_colors = {
        role_name: role_palette[index % len(role_palette)]
        for index, role_name in enumerate(roles)
    }

    for day_index, day in enumerate(ordered_days):
        sheet_name = day.strftime("%a")
        if day_index == 0:
            ws = wb.active
            ws.title = sheet_name
        else:
            ws = wb.create_sheet(title=sheet_name)

        header_fill = PatternFill("solid", fgColor="D9EAF7")
        header_font = Font(bold=True)
        thin = Side(style="thin", color="B7C9D9")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        ws["A1"] = "Uhrzeit"
        ws["A1"].font = header_font
        ws["A1"].fill = header_fill
        ws["A1"].border = border
        for role_index, role_name in enumerate(roles, start=2):
            cell = ws.cell(row=1, column=role_index, value=role_name)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center")

        day_assignments = [
            assignment for assignment in solution.assignments
            if assignment.day == day and assignment.role_label is not None
        ]

        for hour in range(24):
            row_index = hour + 2
            hour_cell = ws.cell(row=row_index, column=1, value=f"{hour:02d}:00")
            hour_cell.border = border
            hour_cell.alignment = Alignment(horizontal="center")

            hour_start = datetime.combine(day, time(hour, 0))
            hour_end = datetime.combine(day, time(hour, 59, 59))

            for role_index, role_name in enumerate(roles, start=2):
                matches = [
                    assignment
                    for assignment in day_assignments
                    if assignment.role_label == role_name
                    and assignment.start_at < hour_end
                    and assignment.end_at > hour_start
                ]
                if not matches:
                    continue

                block_fill = PatternFill("solid", fgColor=role_colors.get(role_name, "FFFFFF"))
                cell = ws.cell(row=row_index, column=role_index)
                cell.fill = block_fill
                cell.border = border
                cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center")

                starting_matches = [
                    assignment for assignment in matches if assignment.start_at.hour == hour
                ]
                if starting_matches:
                    cell.value = ", ".join(sorted({assignment.employee_name for assignment in starting_matches}))
                else:
                    cell.value = None

        ws.column_dimensions["A"].width = 12
        for column_index in range(2, len(roles) + 2):
            ws.column_dimensions[get_column_letter(column_index)].width = 20

        ws.freeze_panes = "A2"

    wb.save(output_path)


def export_all(csv_path: Path | str, output_dir: Path | str) -> None:
    """Generate all CSV/Excel export formats from schedule CSV."""
    csv_path = Path(csv_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_export = output_dir / "shiftplan_export.csv"
    csv_export.write_text(csv_path.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"✓ CSV schedule: {csv_export}")

    csv_roster = output_dir / "employee_roster.csv"
    export_csv_roster(csv_path, csv_roster)

    xlsx_schedule = output_dir / "shiftplan_export.xlsx"
    export_csv_to_excel(csv_export, xlsx_schedule)

    xlsx_roster = output_dir / "employee_roster.xlsx"
    export_csv_to_excel(csv_roster, xlsx_roster)

    xlsx_schedule_legacy = output_dir / "shiftplan_schedule.xlsx"
    export_excel_schedule(csv_path, xlsx_schedule_legacy)

    xlsx_rosters = output_dir / "employee_rosters.xlsx"
    export_excel_rosters(csv_path, xlsx_rosters)


def export_all_for_solution(solution: ScheduleSolution, schedule_input: ScheduleInput, output_dir: Path | str) -> None:
    """Generate the complete export bundle directly from a solved schedule object."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_export = output_dir / "shiftplan_export.csv"
    export_schedule_csv(csv_export, solution)

    csv_roster = output_dir / "employee_roster.csv"
    export_csv_roster(csv_export, csv_roster)

    xlsx_schedule = output_dir / "shiftplan_export.xlsx"
    export_csv_to_excel(csv_export, xlsx_schedule)

    xlsx_roster = output_dir / "employee_roster.xlsx"
    export_csv_to_excel(csv_roster, xlsx_roster)

    xlsx_schedule_legacy = output_dir / "shiftplan_schedule.xlsx"
    export_excel_schedule(csv_export, xlsx_schedule_legacy)

    xlsx_rosters = output_dir / "employee_rosters.xlsx"
    export_excel_rosters(csv_export, xlsx_rosters)

    xlsx_by_day = output_dir / "shiftplan_hourly_roles_by_day.xlsx"
    export_hourly_roles_by_day(solution, schedule_input, xlsx_by_day)

    print(f"✓ Hourly-by-day Excel: {xlsx_by_day}")

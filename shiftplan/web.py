"""
Streamlit Web Interface for Shift Planner CLI
Development version with dashboard + editor

Run: streamlit run shiftplan/web.py
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from pathlib import Path
from datetime import datetime, date, timedelta
from html import escape
import yaml
import json

from shiftplan.parser import load_schedule_input
from shiftplan.solver import count_possible_solutions, solve_schedule, SolverError
try:
    from shiftplan.export import export_all_for_solution as _export_all_for_solution
except ImportError:
    _export_all_for_solution = None


def export_bundle(solution, schedule_input, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if _export_all_for_solution is not None:
        _export_all_for_solution(solution, schedule_input, output_dir)
        return output_dir

    from shiftplan.export import export_all, export_schedule_csv

    csv_path = output_dir / "shiftplan_export.csv"
    export_schedule_csv(csv_path, solution)
    export_all(csv_path, output_dir)
    return output_dir

DOCS_DIR = Path(__file__).resolve().parent.parent / "doc"
I18N_DIR = Path(__file__).resolve().parent / "i18n"


def config_root() -> Path:
    root = Path("events") / "tc2026"
    if root.exists():
        return root
    fallback = Path("events")
    if fallback.exists():
        return fallback
    legacy = Path("examples")
    return legacy if legacy.exists() else root


def default_config_path() -> Path:
    root = config_root()
    default = root / "t.yaml"
    if default.exists():
        return default
    if root.exists():
        yaml_files = sorted(root.glob("*.yaml"))
        if yaml_files:
            return yaml_files[0]
    return root / "t.yaml"


def load_markdown_doc(file_name: str) -> str:
    path = DOCS_DIR / file_name
    if not path.exists():
        return f"## Dokument nicht gefunden\n\nDatei `{file_name}` wurde nicht gefunden."
    return path.read_text(encoding="utf-8")


def load_translations(language: str) -> dict[str, str]:
    path = I18N_DIR / f"{language}.json"
    if not path.exists():
        path = I18N_DIR / "de.json"
    with path.open("r", encoding="utf-8") as handle:
        loaded = json.load(handle)
    return loaded if isinstance(loaded, dict) else {}


def read_yaml_file(path: Path):
    if not path.exists():
        return None
    from shiftplan.parser import _load_yaml_file
    return _load_yaml_file(path)


def validate_yaml_text(raw_text: str, path: Path):
    from shiftplan import parser
    parser._CURRENT_FILE = path
    loaded = yaml.load(raw_text, Loader=parser.IncludeLoader)
    return loaded


def write_yaml_file(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False)


def parse_csv_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def special_role_ids(schedule_input) -> list[str]:
    if not schedule_input:
        return []
    return [
        role.id
        for role in schedule_input.roles
        if role.id not in {"base", "laeufer_1", "laeufer_2"}
    ]


def build_role_matrix(schedule_input) -> pd.DataFrame:
    if not schedule_input or not schedule_input.roles:
        return pd.DataFrame(columns=["employee_id", "employee_name"])

    role_ids = special_role_ids(schedule_input)
    rows = []
    for employee in schedule_input.employees:
        row = {"employee_id": employee.id, "employee_name": employee.name}
        for role_id in role_ids:
            row[f"role_{role_id}"] = role_id in employee.allowed_roles
        rows.append(row)
    return pd.DataFrame(rows)


def format_csv_list(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if str(item).strip())
    return str(value)


def role_color(role_label: str | None) -> str:
    label = (role_label or "").lower()
    if "läuferteams 1" in label or "laeuferteams 1" in label:
        return "#f0e8f4"
    if "läuferteams 2" in label or "laeuferteams 2" in label:
        return "#f4f0e8"
    if "läuferteams 3" in label or "laeuferteams 3" in label:
        return "#e8f4e8"
    if "läuferteams 4" in label or "laeuferteams 4" in label:
        return "#f4f4e8"
    if "hintergrund" in label:
        return "#f0f0f0"
    if "aushilfe" in label:
        return "#e8f0f4"
    return "#e8f4f8"


def short_shift_label(label: str | None) -> str:
    value = (label or "").strip()
    if not value:
        return "SH"
    lower = value.lower()
    if "läuferteams 1" in lower or "laeuferteams 1" in lower:
        return "LT1"
    if "läuferteams 2" in lower or "laeuferteams 2" in lower:
        return "LT2"
    if "läuferteams 3" in lower or "laeuferteams 3" in lower:
        return "LT3"
    if "läuferteams 4" in lower or "laeuferteams 4" in lower:
        return "LT4"
    if "base" in lower and "betreuung" in lower:
        return "BASE"
    if "aushilfe" in lower:
        return "AUS"
    if "hintergrund" in lower:
        return "HGR"
    if "planetarium" in lower:
        return "PL"
    if "sonder" in lower:
        return "SON"
    return value[:3].upper()


def calendar_fullcalendar_html(assignments: list) -> str:
    """Render a compact weekly calendar with equal-width day columns and short shift labels."""
    events = []
    for assignment in assignments:
        short_name = short_shift_label(assignment.role_label or assignment.shift_label)
        employee_name = assignment.employee_name.strip()
        title = f"{short_name} {employee_name}"
        events.append({
            "title": title,
            "start": assignment.start_at.isoformat(),
            "end": assignment.end_at.isoformat(),
            "backgroundColor": role_color(assignment.role_label),
            "borderColor": "#64748b",
            "textColor": "#0f172a",
            "display": "block",
        })

    if not events:
        return "<div style='padding: 1rem; color: #64748b;'>Kein Termin im aktuellen Plan.</div>"

    ordered_dates = sorted({assignment.day for assignment in assignments})
    initial_date = ordered_dates[0].isoformat()
    days_count = max(1, len(ordered_dates))
    events_json = json.dumps(events)

    return f"""
    <link href="https://cdn.jsdelivr.net/npm/fullcalendar@6.1.15/index.global.min.css" rel="stylesheet" />
    <div id="calendar-root" style="min-height: 760px; width: 100%;"></div>
    <script src="https://cdn.jsdelivr.net/npm/fullcalendar@6.1.15/index.global.min.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', function() {{
            const events = {events_json};
            const calendarEl = document.getElementById('calendar-root');
            const calendar = new FullCalendar.Calendar(calendarEl, {{
                initialView: 'timeGridWeek',
                initialDate: '{initial_date}',
                locale: 'de',
                firstDay: 1,
                height: 760,
                allDaySlot: false,
                slotMinTime: '00:00:00',
                slotMaxTime: '24:00:00',
                slotLabelFormat: {{ hour: '2-digit', minute: '2-digit', hour12: false }},
                eventTimeFormat: {{ hour: '2-digit', minute: '2-digit', hour12: false }},
                dayHeaderFormat: {{ weekday: 'short' }},
                titleFormat: {{ month: 'short', day: 'numeric', year: 'numeric' }},
                headerToolbar: false,
                views: {{
                    timeGridWeek: {{
                        duration: {{ days: {days_count} }},
                        dayMinWidth: 150,
                        columnHeaderText: function(arg) {{
                            return arg.date.toLocaleDateString('de-DE', {{ weekday: 'short' }});
                        }}
                    }}
                }},
                events: events,
                eventDisplay: 'block',
                eventDidMount: function(info) {{
                    info.el.title = info.event.title;
                    info.el.style.borderRadius = '10px';
                    info.el.style.border = '1px solid rgba(100,116,139,0.3)';
                    info.el.style.boxShadow = '0 1px 4px rgba(0,0,0,0.08)';
                    info.el.style.fontSize = '0.72rem';
                    info.el.style.fontWeight = '600';
                }}
            }});
            calendar.render();
        }});
    </script>
    """

# ═══════════════════════════════════════════════════════════════════════════
# PAGE CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Shift Planner",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ═══════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════

if "config_file" not in st.session_state:
    st.session_state.config_file = default_config_path()

if "language" not in st.session_state:
    st.session_state.language = "de"

if "solution" not in st.session_state:
    st.session_state.solution = None

if "schedule_input" not in st.session_state:
    try:
        st.session_state.schedule_input = load_schedule_input(st.session_state.config_file)
    except Exception:
        st.session_state.schedule_input = None

translations = load_translations(st.session_state.language)


def t(key: str, **kwargs) -> str:
    text = translations.get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text

# ═══════════════════════════════════════════════════════════════════════════
# SIDEBAR - CONFIG & LOAD
# ═══════════════════════════════════════════════════════════════════════════

with st.sidebar:
    language_options = {"de": "Deutsch", "en": "English"}
    selected_language = st.selectbox(
        t("language.label"),
        options=list(language_options.keys()),
        index=list(language_options.keys()).index(st.session_state.language),
        format_func=lambda code: language_options[code],
    )
    if selected_language != st.session_state.language:
        st.session_state.language = selected_language
        st.rerun()

    st.header(t("sidebar.configuration"))
    
    # Load config
    config_files = list(config_root().glob("*.yaml"))
    config_file = st.selectbox(
        t("sidebar.config_file"),
        config_files,
        format_func=lambda x: x.name
    )
    
    if st.button(t("sidebar.load_configuration"), use_container_width=True):
        try:
            st.session_state.config_file = config_file
            st.session_state.schedule_input = load_schedule_input(config_file)
            st.success(t("sidebar.loaded", name=config_file.name))
        except Exception as e:
            st.error(t("sidebar.load_error", error=e))
    
    st.divider()
    
    # Current config info
    if st.session_state.schedule_input:
        si = st.session_state.schedule_input
        st.info(t(
            "sidebar.info",
            employees=len(si.employees),
            shifts=len(si.shifts),
            days=len(si.days),
            slots=len(si.assignment_slots()),
        ))
    
    st.divider()
    st.header(t("sidebar.solve"))

    if st.button(t("sidebar.count_solutions"), use_container_width=True):
        if not st.session_state.schedule_input:
            st.error(t("sidebar.load_first"))
        else:
            with st.spinner(t("sidebar.counting_solutions")):
                try:
                    count, truncated = count_possible_solutions(
                        st.session_state.schedule_input,
                        limit=1_000_000,
                        timeout_seconds=10,
                    )
                    if truncated:
                        st.success(t("sidebar.solution_count_truncated", count=f"{count:,}"))
                    else:
                        st.success(t("sidebar.solution_count", count=f"{count:,}"))
                except Exception as e:
                    st.error(t("sidebar.solution_count_error", error=e))

    if st.button(t("sidebar.solve_now"), use_container_width=True, type="primary"):
        if not st.session_state.schedule_input:
            st.error(t("sidebar.load_first"))
        else:
            with st.spinner(t("sidebar.solving")):
                try:
                    solution = solve_schedule(st.session_state.schedule_input)
                    st.session_state.solution = solution
                    st.success(t("sidebar.generated"))
                except SolverError as e:
                    st.error(t("sidebar.solver_error", error=e))
    
    if st.button(t("sidebar.export_all"), use_container_width=True):
        if not st.session_state.solution:
            st.error(t("sidebar.generate_first"))
        else:
            try:
                export_dir = Path.home() / "dev_data" / "commtools"
                export_dir.mkdir(parents=True, exist_ok=True)
                export_bundle(
                    st.session_state.solution,
                    st.session_state.schedule_input,
                    export_dir,
                )
                st.success(t("sidebar.exported", path=export_dir))
            except Exception as e:
                st.error(t("sidebar.export_error", error=e))

# ═══════════════════════════════════════════════════════════════════════════
# MAIN TABS
# ═══════════════════════════════════════════════════════════════════════════

tab_dashboard, tab_editor, tab_reports, tab_config, tab_docs = st.tabs(
    [t("tabs.dashboard"), t("tabs.editor"), t("tabs.reports"), t("tabs.config"), t("tabs.docs")]
)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 1: DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

with tab_dashboard:
    st.header(t("dashboard.title"))
    
    if not st.session_state.solution:
        st.info(t("dashboard.no_solution"))
    else:
        solution = st.session_state.solution
        
        # Header info
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric(t("dashboard.metric.employees_assigned"), len(st.session_state.schedule_input.employees))
        with col2:
            st.metric(t("dashboard.metric.total_slots"), len(st.session_state.schedule_input.assignment_slots()))
        with col3:
            st.metric(t("dashboard.metric.objective"), f"{solution.objective_value:.0f}")
        with col4:
            st.metric(t("dashboard.metric.status"), solution.status)
        
        st.divider()

        st.subheader(t("dashboard.calendar"))
        assignment_groups: dict[tuple[date, str, str, str, str], list[str]] = {}
        day_labels: dict[date, str] = {}
        for assignment in solution.assignments:
            key = (
                assignment.day,
                assignment.shift_label,
                assignment.role_label or "—",
                assignment.start_at.strftime("%H:%M"),
                assignment.end_at.strftime("%H:%M"),
            )
            assignment_groups.setdefault(key, []).append(assignment.employee_name)
            day_labels[assignment.day] = assignment.day_label

        ordered_days = sorted(day_labels.keys())
        if ordered_days:
            calendar_columns = st.columns(len(ordered_days))
            for idx, day in enumerate(ordered_days):
                with calendar_columns[idx]:
                    day_items = []
                    for key, employees in assignment_groups.items():
                        item_day, shift_label, role_label, start_time, end_time = key
                        if item_day != day:
                            continue
                        start_minutes = int(start_time.split(":")[0]) * 60 + int(start_time.split(":")[1])
                        end_minutes = int(end_time.split(":")[0]) * 60 + int(end_time.split(":")[1])
                        day_items.append(
                            {
                                "shift_label": shift_label,
                                "role_label": role_label,
                                "start_time": start_time,
                                "end_time": end_time,
                                "start_minutes": start_minutes,
                                "end_minutes": end_minutes,
                                "employees": sorted(employees),
                            }
                        )

                    st.components.v1.html(
                        calendar_fullcalendar_html([
                            assignment
                            for assignment in solution.assignments
                            if assignment.day == day
                        ]),
                        height=820,
                        scrolling=False,
                    )
        else:
            st.info(t("dashboard.calendar_empty"))
        
        st.divider()

# ═══════════════════════════════════════════════════════════════════════════
# TAB 2: EDITOR
# ═══════════════════════════════════════════════════════════════════════════

with tab_editor:
    st.header(t("editor.title"))

    if not st.session_state.schedule_input:
        st.info(t("editor.load_first"))
    else:
        si = st.session_state.schedule_input
        config_dir = config_root()
        main_path = st.session_state.config_file
        employees_path = config_dir / "employees.yaml"
        shifts_path = config_dir / "shifts.yaml"

        main_data = read_yaml_file(main_path) or {}
        employees_data = read_yaml_file(employees_path) or []
        shifts_data = read_yaml_file(shifts_path) or []

        employee_rows = []
        for employee in employees_data if isinstance(employees_data, list) else []:
            if isinstance(employee, dict):
                employee_rows.append({
                    "id": employee.get("id", ""),
                    "name": employee.get("name", ""),
                    "gender": employee.get("gender", ""),
                    "allowed_roles": format_csv_list(employee.get("allowed_roles", [])),
                    "forbidden_roles": format_csv_list(employee.get("forbidden_roles", [])),
                    "min_shifts": employee.get("min_shifts"),
                    "max_shifts": employee.get("max_shifts"),
                })

        shift_rows = []
        for shift in shifts_data if isinstance(shifts_data, list) else []:
            if not isinstance(shift, dict):
                continue
            role_parts = []
            for role_req in shift.get("roles", []) if isinstance(shift.get("roles", []), list) else []:
                if isinstance(role_req, dict):
                    role_id = role_req.get("role", "")
                    required = role_req.get("required", 1)
                    role_parts.append(f"{role_id}:{required}")
            shift_rows.append({
                "id": shift.get("id", ""),
                "label": shift.get("label", ""),
                "day": shift.get("day", ""),
                "start_time": shift.get("start_time", ""),
                "end_time": shift.get("end_time", ""),
                "roles": "; ".join(role_parts),
            })

        editor_tab1, editor_tab2, editor_tab3, editor_tab4, editor_tab5 = st.tabs(
            [
                t("editor.tab.employees"),
                t("editor.tab.shifts"),
                t("editor.tab.constraints"),
                t("editor.tab.main"),
                t("editor.tab.raw"),
            ]
        )

        with editor_tab1:
            st.subheader(t("editor.employee_form"))
            employee_df = pd.DataFrame(employee_rows)
            edited_employees = st.data_editor(
                employee_df,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                column_config={
                    "id": t("editor.employee.id"),
                    "name": t("editor.employee.name"),
                    "gender": t("editor.employee.gender"),
                    "allowed_roles": t("editor.employee.allowed_roles"),
                    "forbidden_roles": t("editor.employee.forbidden_roles"),
                    "min_shifts": st.column_config.NumberColumn(t("editor.employee.min_shifts")),
                    "max_shifts": st.column_config.NumberColumn(t("editor.employee.max_shifts")),
                },
            )

            schedule_input = st.session_state.get("schedule_input")
            with st.expander(t("editor.role_matrix.title"), expanded=False):
                if schedule_input is None:
                    st.info(t("editor.load_first"))
                else:
                    role_matrix_df = build_role_matrix(schedule_input)
                    if role_matrix_df.empty:
                        st.info(t("editor.role_matrix.empty"))
                    else:
                        filtered_roles = [
                            role for role in schedule_input.roles
                            if role.id not in {"base", "laeufer_1", "laeufer_2"}
                        ]
                        if not filtered_roles:
                            st.info(t("editor.role_matrix.empty"))
                        else:
                            column_config = {
                                "employee_id": t("editor.employee.id"),
                                "employee_name": t("editor.employee.name"),
                            }
                            for role in filtered_roles:
                                column_config[f"role_{role.id}"] = role.name or role.id
                            edited_role_matrix = st.data_editor(
                                role_matrix_df,
                                use_container_width=True,
                                hide_index=True,
                                column_config=column_config,
                            )

                            if st.button(t("editor.role_matrix.save"), use_container_width=True):
                                try:
                                    old_employees = read_yaml_file(employees_path) or []
                                    employee_lookup = {str(emp.get("id", "")).strip(): emp for emp in old_employees if isinstance(emp, dict) and emp.get("id")}
                                    for row in edited_role_matrix.to_dict(orient="records"):
                                        emp_id = str(row.get("employee_id", "")).strip()
                                        if not emp_id:
                                            continue
                                        payload = employee_lookup.setdefault(emp_id, {"id": emp_id})
                                        allowed_roles = []
                                        for role in filtered_roles:
                                            if bool(row.get(f"role_{role.id}", False)):
                                                allowed_roles.append(role.id)
                                        payload["allowed_roles"] = allowed_roles
                                        employee_lookup[emp_id] = payload
                                    write_yaml_file(employees_path, list(employee_lookup.values()))
                                    st.session_state.schedule_input = load_schedule_input(main_path)
                                    st.success(t("editor.role_matrix.saved", path=employees_path))
                                except Exception as exc:
                                    st.error(t("editor.role_matrix.error", error=exc))

            if st.button(t("editor.save_employees"), use_container_width=True):
                try:
                    old_employees = read_yaml_file(employees_path) or []
                    existing_by_id = {emp.get("id"): emp for emp in old_employees if isinstance(emp, dict) and emp.get("id")}
                    new_employees = []
                    for row in edited_employees.to_dict(orient="records"):
                        emp_id = str(row.get("id", "")).strip()
                        if not emp_id:
                            continue
                        payload = existing_by_id.get(emp_id, {})
                        payload.update({
                            "id": emp_id,
                            "name": str(row.get("name", "")).strip(),
                            "gender": str(row.get("gender", "")).strip() or None,
                            "allowed_roles": parse_csv_list(row.get("allowed_roles", "")),
                            "forbidden_roles": parse_csv_list(row.get("forbidden_roles", "")),
                            "min_shifts": int(row["min_shifts"]) if row.get("min_shifts") not in (None, "") else None,
                            "max_shifts": int(row["max_shifts"]) if row.get("max_shifts") not in (None, "") else None,
                        })
                        new_employees.append(payload)
                    write_yaml_file(employees_path, new_employees)
                    st.session_state.schedule_input = load_schedule_input(main_path)
                    st.success(t("editor.saved_employees", path=employees_path))
                except Exception as exc:
                    st.error(t("editor.save_employees_error", error=exc))

        with editor_tab2:
            st.subheader(t("editor.shift_form"))
            shift_df = pd.DataFrame(shift_rows)
            edited_shifts = st.data_editor(
                shift_df,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                column_config={
                    "id": t("editor.shift.id"),
                    "label": t("editor.shift.label"),
                    "day": t("editor.shift.day"),
                    "start_time": t("editor.shift.start"),
                    "end_time": t("editor.shift.end"),
                    "roles": t("editor.shift.roles")
                },
            )

            if st.button(t("editor.save_shifts"), use_container_width=True):
                try:
                    old_shifts = read_yaml_file(shifts_path) or []
                    existing_by_id = {shift.get("id"): shift for shift in old_shifts if isinstance(shift, dict) and shift.get("id")}
                    new_shifts = []
                    for row in edited_shifts.to_dict(orient="records"):
                        shift_id = str(row.get("id", "")).strip()
                        if not shift_id:
                            continue
                        payload = existing_by_id.get(shift_id, {})
                        roles = []
                        for part in str(row.get("roles", "")).split(";"):
                            clean = part.strip()
                            if not clean:
                                continue
                            if ":" in clean:
                                role_id, required = [item.strip() for item in clean.split(":", 1)]
                                roles.append({"role": role_id, "required": int(required) if required else 1})
                        payload.update({
                            "id": shift_id,
                            "label": str(row.get("label", "")).strip() or shift_id,
                            "day": str(row.get("day", "")).strip(),
                            "start_time": str(row.get("start_time", "")).strip(),
                            "end_time": str(row.get("end_time", "")).strip(),
                            "roles": roles,
                        })
                        new_shifts.append(payload)
                    write_yaml_file(shifts_path, new_shifts)
                    st.session_state.schedule_input = load_schedule_input(main_path)
                    st.success(t("editor.saved_shifts", path=shifts_path))
                except Exception as exc:
                    st.error(t("editor.save_shifts_error", error=exc))

        constraints_data = main_data.get("constraints", main_data.get("defaults", {}))
        if not isinstance(constraints_data, dict):
            constraints_data = {}
        meta_data = main_data.get("meta", {}) if isinstance(main_data.get("meta", {}), dict) else {}
        solver_settings = meta_data.get("solver_settings", {})
        if not isinstance(solver_settings, dict):
            solver_settings = {}

        with editor_tab3:
            st.subheader(t("editor.constraints.title"))
            st.caption(t("editor.constraints.caption"))

            c1, c2, c3 = st.columns(3)
            with c1:
                min_shifts = st.number_input(
                    t("editor.constraints.min_shifts"),
                    min_value=0,
                    value=int(constraints_data.get("min_shifts", constraints_data.get("min_shifts_per_employee", 0))),
                )
                max_shifts = st.number_input(
                    t("editor.constraints.max_shifts"),
                    min_value=0,
                    value=int(constraints_data.get("max_shifts", constraints_data.get("max_shifts_per_employee", 0)) or 0),
                )
            with c2:
                min_rest = st.number_input(
                    t("editor.constraints.min_rest"),
                    min_value=0,
                    max_value=48,
                    value=int(constraints_data.get("min_rest_hours", constraints_data.get("min_rest_hours_between_shifts", 0))),
                )
                max_consecutive = st.number_input(
                    t("editor.constraints.max_consecutive"),
                    min_value=0,
                    value=int(constraints_data.get("max_consecutive_shifts", 1) or 1),
                )
            with c3:
                min_hours_per_employee = st.number_input(
                    t("editor.constraints.min_hours"),
                    min_value=0,
                    value=int(constraints_data.get("min_hours_per_employee", 0) or 0),
                )
                st.info(t("editor.constraints.employee_note"))

            if st.button(t("editor.save_constraints"), use_container_width=True):
                try:
                    main_data["constraints"] = {
                        "min_shifts_per_employee": int(min_shifts),
                        "max_shifts_per_employee": int(max_shifts),
                        "min_rest_hours_between_shifts": int(min_rest),
                        "max_consecutive_shifts": int(max_consecutive),
                        "min_hours_per_employee": int(min_hours_per_employee),
                    }
                    write_yaml_file(main_path, main_data)
                    st.session_state.schedule_input = load_schedule_input(main_path)
                    st.success(t("editor.saved_constraints", path=main_path))
                except Exception as exc:
                    st.error(t("editor.save_constraints_error", error=exc))

            st.divider()
            st.subheader(t("editor.solver_constraints.title"))
            st.markdown(t("editor.solver_constraints.markdown"))

            s1, s2, s3 = st.columns(3)
            with s1:
                preference_weight = st.number_input(
                    t("editor.solver.preference_weight"),
                    min_value=0,
                    value=int(solver_settings.get("preference_weight", 100) or 100),
                )
                fairness_weight = st.number_input(
                    t("editor.solver.fairness_weight"),
                    min_value=0,
                    value=int(solver_settings.get("fairness_weight", 1) or 1),
                )
            with s2:
                gender_diversity_weight = st.number_input(
                    t("editor.solver.gender_weight"),
                    min_value=0,
                    value=int(solver_settings.get("gender_diversity_weight", 100) or 100),
                )
                runner_diversity_weight = st.number_input(
                    t("editor.solver.runner_weight"),
                    min_value=0,
                    value=int(solver_settings.get("runner_diversity_weight", 50) or 50),
                )
            with s3:
                solver_timeout_seconds = st.number_input(
                    t("editor.solver.timeout"),
                    min_value=1,
                    value=int(solver_settings.get("solver_timeout_seconds", 10) or 10),
                )
                enable_gender_diversity = st.checkbox(
                    t("editor.solver.enable_gender"),
                    value=bool(solver_settings.get("enable_gender_diversity", True)),
                )
                enable_runner_role_diversity = st.checkbox(
                    t("editor.solver.enable_runner"),
                    value=bool(solver_settings.get("enable_runner_role_diversity", True)),
                )

            if st.button(t("editor.save_solver_settings"), use_container_width=True):
                try:
                    meta_payload = dict(meta_data)
                    meta_payload["solver_settings"] = {
                        "preference_weight": int(preference_weight),
                        "fairness_weight": int(fairness_weight),
                        "gender_diversity_weight": int(gender_diversity_weight),
                        "runner_diversity_weight": int(runner_diversity_weight),
                        "solver_timeout_seconds": int(solver_timeout_seconds),
                        "enable_gender_diversity": bool(enable_gender_diversity),
                        "enable_runner_role_diversity": bool(enable_runner_role_diversity),
                    }
                    main_data["meta"] = meta_payload
                    write_yaml_file(main_path, main_data)
                    st.session_state.schedule_input = load_schedule_input(main_path)
                    st.success(t("editor.saved_solver_settings", path=main_path))
                except Exception as exc:
                    st.error(t("editor.save_solver_settings_error", error=exc))

        with editor_tab4:
            st.subheader(t("editor.main.title"))
            meta = main_data.get("meta", {}) if isinstance(main_data.get("meta", {}), dict) else {}
            days = main_data.get("days", []) if isinstance(main_data.get("days", []), list) else []
            roles_cfg = main_data.get("roles", []) if isinstance(main_data.get("roles", []), list) else []

            with st.form("main_config_form"):
                st.caption(t("editor.main.meta"))
                c1, c2 = st.columns(2)
                with c1:
                    project_name = st.text_input(t("editor.main.project"), value=str(meta.get("project", meta.get("festival_name", ""))))
                with c2:
                    total_days = st.number_input(t("editor.main.total_days"), min_value=1, value=int(meta.get("total_days", len(days) or 1)))

                st.caption(t("editor.main.days"))
                day_df = pd.DataFrame([
                    {"id": d.get("id", ""), "name": d.get("name", ""), "date": d.get("date", "")}
                    for d in days if isinstance(d, dict)
                ])
                edited_days = st.data_editor(day_df, use_container_width=True, hide_index=True, num_rows="dynamic")

                st.caption(t("editor.main.roles"))
                role_df = pd.DataFrame([
                    {"id": r.get("id", ""), "name": r.get("name", "")} for r in roles_cfg if isinstance(r, dict)
                ])
                edited_roles = st.data_editor(role_df, use_container_width=True, hide_index=True, num_rows="dynamic")

                if st.form_submit_button(t("editor.save_main"), use_container_width=True):
                    try:
                        meta_payload = dict(meta)
                        meta_payload["project"] = project_name
                        meta_payload["total_days"] = int(total_days)
                        main_data["meta"] = meta_payload
                        main_data["days"] = []
                        for row in edited_days.to_dict(orient="records"):
                            if not str(row.get("name", "")).strip() and not str(row.get("date", "")).strip():
                                continue
                            main_data["days"].append({
                                "id": row.get("id"),
                                "name": str(row.get("name", "")).strip(),
                                "date": str(row.get("date", "")).strip(),
                            })
                        main_data["roles"] = []
                        for row in edited_roles.to_dict(orient="records"):
                            role_id = str(row.get("id", "")).strip()
                            role_name = str(row.get("name", "")).strip()
                            if not role_id and not role_name:
                                continue
                            main_data["roles"].append({"id": role_id, "name": role_name})
                        main_data["constraints"] = constraints_data
                        write_yaml_file(main_path, main_data)
                        st.session_state.schedule_input = load_schedule_input(main_path)
                        st.success(t("editor.saved_main", path=main_path))
                    except Exception as exc:
                        st.error(t("editor.save_main_error", error=exc))

        with editor_tab5:
            st.subheader(t("editor.raw.title"))
            raw_text = main_path.read_text(encoding="utf-8") if main_path.exists() else ""
            raw_yaml = st.text_area(t("editor.raw.current"), value=raw_text, height=520)
            if st.button(t("editor.save_raw"), use_container_width=True):
                try:
                    validate_yaml_text(raw_yaml, main_path)
                    main_path.write_text(raw_yaml, encoding="utf-8")
                    st.session_state.schedule_input = load_schedule_input(main_path)
                    st.success(t("editor.saved_raw", path=main_path))
                except Exception as exc:
                    st.error(t("editor.save_raw_error", error=exc))

# ═══════════════════════════════════════════════════════════════════════════
# TAB 3: REPORTS
# ═══════════════════════════════════════════════════════════════════════════

with tab_reports:
    st.header(t("reports.title"))

    if not st.session_state.solution:
        st.info(t("reports.no_solution"))
    else:
        solution = st.session_state.solution

        col1, col2, col3 = st.columns(3)
        with col1:
            from collections import Counter
            shift_counts = Counter(a.employee_id for a in solution.assignments)
            avg_shifts = sum(shift_counts.values()) / len(shift_counts) if shift_counts else 0
            st.metric(t("reports.metric.avg_shifts"), f"{avg_shifts:.1f}")
        with col2:
            all_roles = set(a.role_id for a in solution.assignments if a.role_id)
            st.metric(t("reports.metric.roles"), len(all_roles))
        with col3:
            st.metric(t("reports.metric.days"), len(set(a.day for a in solution.assignments)))

        st.divider()

        report_tabs = st.tabs([
            t("reports.full_table"),
            t("reports.employee_roster"),
        ])

        with report_tabs[0]:
            schedule_df = pd.DataFrame([
                {
                    t("dashboard.column.day"): a.day_label,
                    t("dashboard.column.date"): a.day.isoformat(),
                    t("dashboard.column.employee"): a.employee_name,
                    t("dashboard.column.shift"): a.shift_label,
                    t("dashboard.column.role"): a.role_label,
                    t("dashboard.column.start"): a.start_at.strftime("%H:%M"),
                    t("dashboard.column.end"): a.end_at.strftime("%H:%M"),
                }
                for a in sorted(solution.assignments, key=lambda x: (x.day, x.start_at, x.employee_name))
            ])
            st.dataframe(schedule_df, use_container_width=True, height=720, hide_index=True)

        with report_tabs[1]:
            roster_df = pd.DataFrame([
                {
                    t("dashboard.column.employee"): a.employee_name,
                    t("dashboard.column.day"): a.day_label,
                    t("dashboard.column.date"): a.day.isoformat(),
                    t("dashboard.column.shift"): a.shift_label,
                    t("dashboard.column.role"): a.role_label,
                    t("dashboard.column.start"): a.start_at.strftime("%H:%M"),
                    t("dashboard.column.end"): a.end_at.strftime("%H:%M"),
                }
                for a in sorted(solution.assignments, key=lambda x: (x.employee_name, x.day, x.start_at))
            ])
            st.dataframe(roster_df, use_container_width=True, height=520, hide_index=True)


# ═══════════════════════════════════════════════════════════════════════════
# TAB 4: CONFIG VIEW
# ═══════════════════════════════════════════════════════════════════════════

with tab_config:
    st.header(t("config.title"))
    
    if not st.session_state.schedule_input:
        st.info(t("config.load_first"))
    else:
        si = st.session_state.schedule_input
        meta = getattr(si, "meta", {}) or {}
        
        # Show raw YAML
        st.subheader(t("config.current"))
        
        config_display = {
            "Meta": {t("config.meta_label"): meta.get("festival_name", "—")},
            t("editor.main.days"): len(si.days),
            t("editor.tab.employees"): len(si.employees),
            t("editor.tab.shifts"): len(si.shifts),
            t("editor.main.roles"): [r.name for r in si.roles],
            t("config.constraints"): {
                "min_shifts": si.defaults.min_shifts,
                "max_shifts": si.defaults.max_shifts,
                "min_rest_hours": si.defaults.min_rest_hours,
                "max_consecutive_shifts": si.defaults.max_consecutive_shifts,
                "min_hours_per_employee": si.defaults.min_hours_per_employee,
            },
            t("config.solver_settings"): (meta.get("solver_settings", {}) if isinstance(meta.get("solver_settings", {}), dict) else {}),
        }
        
        st.json(config_display)
        
        # Download config
        st.divider()
        st.subheader(t("config.export"))
        
        if st.button(t("config.download_json")):
            st.download_button(
                label=t("config.download_json"),
                data=json.dumps(config_display, indent=2),
                file_name="config.json",
                mime="application/json"
            )

with tab_docs:
    st.header(t("docs.title"))

    doc_files = [
        "web-deployment.md",
        "configuration.md",
        "outputs.md",
        "constraints.md",
        "solver.md",
    ]
    selected_doc = st.selectbox(t("docs.select"), doc_files)

    st.caption(t("docs.showing", name=selected_doc))
    st.markdown(load_markdown_doc(selected_doc), unsafe_allow_html=False)

# ═══════════════════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════════════════

st.divider()
st.caption(t("footer", timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

"""
Flask Web API for Shift Planner CLI
Production version with HTTP Basic Auth

Run: python -m flask --app shiftplan.api run --host 0.0.0.0
Or with Apache2 + mod_wsgi
"""

from flask import Flask, render_template, request, jsonify, send_file
from functools import wraps
from pathlib import Path
from werkzeug.security import check_password_hash, generate_password_hash
import pandas as pd
import json
from io import StringIO
import csv

from shiftplan.parser import load_schedule_input
from shiftplan.solver import solve_schedule, SolverError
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


def config_root() -> Path:
    root = Path("events") / "tc2026"
    if root.exists():
        return root
    fallback = Path("events")
    if fallback.exists():
        return fallback
    legacy = Path("examples")
    return legacy if legacy.exists() else root

# ═══════════════════════════════════════════════════════════════════════════
# APP CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["JSON_SORT_KEYS"] = False

# Admin credentials (change in production!)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("admin123")

# ═══════════════════════════════════════════════════════════════════════════
# HTTP BASIC AUTH DECORATOR
# ═══════════════════════════════════════════════════════════════════════════

def require_auth(f):
    """Decorator for HTTP Basic Authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth = request.authorization
        
        if not auth or not auth.username or not auth.password:
            return {
                "error": "Authentication required",
                "message": "Please provide admin credentials"
            }, 401, {"WWW-Authenticate": 'Basic realm="Shift Planner Admin"'}
        
        if auth.username != ADMIN_USERNAME:
            return {"error": "Invalid username"}, 401
        
        if not check_password_hash(ADMIN_PASSWORD_HASH, auth.password):
            return {"error": "Invalid password"}, 401
        
        return f(*args, **kwargs)
    
    return decorated_function

# ═══════════════════════════════════════════════════════════════════════════
# PUBLIC ENDPOINTS (Dashboard, Read-Only)
# ═══════════════════════════════════════════════════════════════════════════

@app.route("/", methods=["GET"])
def dashboard():
    """Dashboard HTML page"""
    return render_template("dashboard.html")

@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "service": "Shift Planner API",
        "version": "0.1.0"
    })

@app.route("/api/configs", methods=["GET"])
def list_configs():
    """List available configuration files"""
    config_dir = config_root()
    configs = [f.name for f in config_dir.glob("*.yaml")]
    
    return jsonify({
        "configs": sorted(configs),
        "count": len(configs)
    })

@app.route("/api/config/<config_name>", methods=["GET"])
def get_config(config_name):
    """Get configuration details"""
    try:
        config_path = config_root() / config_name
        if not config_path.exists():
            return {"error": "Config not found"}, 404
        
        schedule_input = load_schedule_input(config_path)
        
        return jsonify({
            "name": config_name,
            "employees": len(schedule_input.employees),
            "shifts": len(schedule_input.shifts),
            "days": len(schedule_input.days),
            "roles": [{"id": r.id, "name": r.name} for r in schedule_input.roles],
            "constraints": {
                "min_shifts": schedule_input.defaults.min_shifts,
                "max_shifts": schedule_input.defaults.max_shifts,
                "min_rest_hours": schedule_input.defaults.min_rest_hours,
            },
            "total_slots": len(schedule_input.assignment_slots())
        })
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/schedule/<config_name>", methods=["GET"])
def get_schedule(config_name):
    """Get generated schedule (if exists)"""
    try:
        csv_path = Path.home() / "dev_data" / "commtools" / "shiftplan_export.csv"
        
        if not csv_path.exists():
            return {"error": "No schedule generated yet"}, 404
        
        df = pd.read_csv(csv_path)
        
        return jsonify({
            "config": config_name,
            "assignments": len(df),
            "schedule": df.to_dict(orient="records")[:100]  # First 100
        })
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/schedule/<config_name>/download/<format>", methods=["GET"])
def download_schedule(config_name, format):
    """Download generated schedule in various formats"""
    try:
        output_dir = Path.home() / "dev_data" / "commtools"
        
        file_map = {
            "csv": "shiftplan_export.csv",
            "xlsx": "shiftplan_export.xlsx",
            "schedule_xlsx": "shiftplan_schedule.xlsx",
            "rosters_xlsx": "employee_rosters.xlsx",
            "roster_csv": "employee_roster.csv",
            "roster_xlsx": "employee_roster.xlsx",
        }
        
        if format not in file_map:
            return {"error": "Invalid format"}, 400
        
        file_path = output_dir / file_map[format]
        
        if not file_path.exists():
            return {"error": f"File not found: {format}"}, 404
        
        return send_file(
            file_path,
            as_attachment=True,
            download_name=file_path.name
        )
    except Exception as e:
        return {"error": str(e)}, 400

# ═══════════════════════════════════════════════════════════════════════════
# ADMIN ENDPOINTS (Edit, Generate, Admin-Only)
# ═══════════════════════════════════════════════════════════════════════════

@app.route("/api/admin/solve", methods=["POST"])
@require_auth
def admin_solve():
    """Solve schedule (Admin only)"""
    try:
        data = request.get_json()
        config_name = data.get("config")
        
        if not config_name:
            return {"error": "config parameter required"}, 400
        
        config_path = config_root() / config_name
        if not config_path.exists():
            return {"error": "Config not found"}, 404
        
        # Load and solve
        schedule_input = load_schedule_input(config_path)
        solution = solve_schedule(schedule_input)
        
        # Export
        export_dir = Path.home() / "dev_data" / "commtools"
        export_dir.mkdir(parents=True, exist_ok=True)
        export_bundle(solution, schedule_input, export_dir)
        
        return jsonify({
            "status": "success",
            "objective_value": solution.objective_value,
            "solver_status": solution.status,
            "assignments": len(solution.assignments),
            "export_dir": str(export_dir)
        })
    except SolverError as e:
        return {"error": f"Solver error: {e}"}, 400
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/admin/employees/<config_name>", methods=["GET"])
@require_auth
def admin_get_employees(config_name):
    """Get employees list (Admin only)"""
    try:
        config_path = config_root() / config_name
        schedule_input = load_schedule_input(config_path)
        
        employees = []
        for emp in schedule_input.employees:
            employees.append({
                "id": emp.id,
                "name": emp.name,
                "gender": emp.gender,
                "forbidden_roles": emp.forbidden_roles or [],
                "allowed_roles": emp.allowed_roles or [],
            })
        
        return jsonify({"employees": employees})
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/admin/employees/<config_name>", methods=["PUT"])
@require_auth
def admin_update_employees(config_name):
    """Update employees (Admin only)"""
    try:
        data = request.get_json()
        employees = data.get("employees", [])
        
        # Save to YAML
        config_path = config_root() / config_name
        employees_path = config_path.parent / "employees.yaml"
        
        employees_yaml = {"employees": employees}
        
        import yaml
        with open(employees_path, "w") as f:
            yaml.dump(employees_yaml, f, default_flow_style=False)
        
        return jsonify({
            "status": "success",
            "message": f"Updated {len(employees)} employees",
            "file": str(employees_path)
        })
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/admin/constraints/<config_name>", methods=["GET"])
@require_auth
def admin_get_constraints(config_name):
    """Get constraints (Admin only)"""
    try:
        config_path = config_root() / config_name
        schedule_input = load_schedule_input(config_path)
        
        return jsonify({
            "min_shifts": schedule_input.defaults.min_shifts,
            "max_shifts": schedule_input.defaults.max_shifts,
            "min_rest_hours": schedule_input.defaults.min_rest_hours,
        })
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/admin/constraints/<config_name>", methods=["PUT"])
@require_auth
def admin_update_constraints(config_name):
    """Update constraints (Admin only)"""
    try:
        data = request.get_json()
        config_path = config_root() / config_name
        
        import yaml
        
        # Read current config
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        
        # Update constraints
        if "constraints" not in config:
            config["constraints"] = {}
        
        config["constraints"].update({
            "min_shifts": data.get("min_shifts"),
            "max_shifts": data.get("max_shifts"),
            "min_rest_hours": data.get("min_rest_hours"),
        })
        
        # Write back
        with open(config_path, "w") as f:
            yaml.dump(config, f, default_flow_style=False)
        
        return jsonify({
            "status": "success",
            "message": "Constraints updated",
            "constraints": config["constraints"]
        })
    except Exception as e:
        return {"error": str(e)}, 400

@app.route("/api/admin/stats", methods=["GET"])
@require_auth
def admin_stats():
    """Get statistics (Admin only)"""
    try:
        csv_path = Path.home() / "dev_data" / "commtools" / "shiftplan_export.csv"
        
        if not csv_path.exists():
            return {"error": "No schedule generated yet"}, 404
        
        df = pd.read_csv(csv_path)
        
        # Calculate stats
        employees = df["Employee"].unique()
        shifts_per_emp = df.groupby("Employee").size()
        roles = df["Role"].unique()
        days = df["Day"].unique()
        
        return jsonify({
            "total_employees": len(employees),
            "total_assignments": len(df),
            "total_roles": len(roles),
            "total_days": len(days),
            "avg_shifts_per_employee": float(shifts_per_emp.mean()),
            "min_shifts": int(shifts_per_emp.min()),
            "max_shifts": int(shifts_per_emp.max()),
            "roles": list(roles),
        })
    except Exception as e:
        return {"error": str(e)}, 400

# ═══════════════════════════════════════════════════════════════════════════
# ERROR HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

@app.errorhandler(404)
def not_found(error):
    return {"error": "Endpoint not found"}, 404

@app.errorhandler(500)
def server_error(error):
    return {"error": "Server error", "message": str(error)}, 500

# ═══════════════════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

from __future__ import annotations

from pathlib import Path

import typer
from pydantic import ValidationError
from rich.console import Console

from shiftplan.export import export_schedule_csv, export_all, render_schedule
from shiftplan.parser import load_schedule_input
from shiftplan.solver import SolverError, solve_schedule

app = typer.Typer(help="Generate validated shift schedules from YAML input.")
console = Console()


@app.command()
def validate(config: Path) -> None:
    """Validate a scheduling input file."""
    try:
        schedule_input = load_schedule_input(config)
    except FileNotFoundError:
        console.print(f"[red]File not found:[/red] {config}")
        raise typer.Exit(code=1)
    except ValidationError as error:
        console.print(f"[red]Validation failed:[/red]\n{error}")
        raise typer.Exit(code=1)

    total_required = schedule_input.total_required_assignments()
    console.print(f"[green]Valid configuration[/green]: {config}")
    console.print(
        f"Employees={len(schedule_input.employees)}  "
        f"Days={schedule_input.planning_day_count()}  "
        f"Shift entries={len(schedule_input.shift_occurrences())}  "
        f"Required assignments={total_required}"
    )


@app.command()
def solve(
    config: Path,
    export: Path | None = None,
    export_all_formats: bool = typer.Option(False, "--all-formats", help="Export to all formats (CSV, Excel, Text)")
) -> None:
    """Solve a scheduling input file and optionally export it."""
    try:
        schedule_input = load_schedule_input(config)
        solution = solve_schedule(schedule_input)
    except FileNotFoundError:
        console.print(f"[red]File not found:[/red] {config}")
        raise typer.Exit(code=1)
    except ValidationError as error:
        console.print(f"[red]Validation failed:[/red]\n{error}")
        raise typer.Exit(code=1)
    except SolverError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=2)

    render_schedule(console, schedule_input, solution)

    if export is not None:
        export_schedule_csv(export, solution)
        console.print(f"[green]Exported CSV[/green]: {export}")
    
    if export_all_formats:
        if export is None:
            console.print("[red]Error: --export is required when using --all-formats[/red]")
            raise typer.Exit(code=1)
        
        output_dir = export.parent
        console.print()  # Blank line
        export_all(export, output_dir)
        console.print()  # Blank line
        console.print(f"[green]All formats exported to:[/green] {output_dir}")


def run() -> None:
    app()

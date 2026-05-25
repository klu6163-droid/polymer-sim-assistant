"""LAMMPS log file parser: basic status and issue detection."""

from __future__ import annotations

import re
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

# Detection patterns
PATTERNS = {
    "normal_termination": re.compile(r"Normal termination", re.IGNORECASE),
    "lost_atoms": re.compile(r"Lost atoms", re.IGNORECASE),
    "bond_atoms_missing": re.compile(r"Bond/angle/dihedral atoms missing", re.IGNORECASE),
    "out_of_range": re.compile(r"Out of range", re.IGNORECASE),
    "numerical_instability": re.compile(r"Numerical instability", re.IGNORECASE),
    "segmentation_fault": re.compile(r"Segmentation fault|SIGSEGV", re.IGNORECASE),
}

# Thermodynamic data extraction
RE_STEP = re.compile(r"^Loop time of\s+([\d.]+)", re.MULTILINE)
RE_PRESSURE = re.compile(r"Press\s+([-\d.eE+]+)", re.MULTILINE)
RE_TEMP = re.compile(r"Temp\s+([-\d.eE+]+)", re.MULTILINE)
RE_PE = re.compile(r"PotEng\s+([-\d.eE+]+)", re.MULTILINE)
RE_KE = re.compile(r"KinEng\s+([-\d.eE+]+)", re.MULTILINE)


def parse_log(filepath: str, verbose: bool = True) -> dict:
    """Parse a LAMMPS log file and detect issues.

    Returns a dict with status info and extracted thermodynamic data.
    """
    path = Path(filepath)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {path}")
        return {}

    content = path.read_text(encoding="utf-8", errors="replace")

    result: dict = {
        "file": path.name,
        "normal_termination": False,
        "issues": [],
        "thermo_data": [],
    }

    for key, pattern in PATTERNS.items():
        if pattern.search(content):
            if key == "normal_termination":
                result["normal_termination"] = True
            else:
                result["issues"].append(key)

    # Find thermo output blocks after a "Step Temp ..." header.
    thermo_header_re = re.compile(r"^\s*Step\s+Temp\s+", re.MULTILINE)
    for m in thermo_header_re.finditer(content):
        start = m.end()
        data_lines = []
        for line in content[start:].splitlines():
            parts = line.split()
            if len(parts) >= 4:
                try:
                    float(parts[0])
                    data_lines.append({
                        "step": int(parts[0]),
                        "temp": float(parts[1]),
                        "press": float(parts[2]),
                        "pe": float(parts[3]) if len(parts) > 3 else None,
                    })
                    continue
                except (ValueError, IndexError):
                    pass
            if data_lines:
                break
        result["thermo_data"] = data_lines
        break

    if result["thermo_data"]:
        temps = [d["temp"] for d in result["thermo_data"]]
        presses = [d["press"] for d in result["thermo_data"]]
        if temps:
            avg_temp = sum(temps) / len(temps)
            if avg_temp > 10000:
                result["issues"].append("temperature_anomaly")
        if presses:
            avg_press = sum(presses) / len(presses)
            if abs(avg_press) > 1e6:
                result["issues"].append("pressure_anomaly")

    if verbose:
        _print_summary(result)

    return result


def _print_summary(result: dict) -> None:
    """Print a summary of parsed LAMMPS log."""
    table = Table(title=f"LAMMPS Log: {result['file']}")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Normal termination", "Yes" if result["normal_termination"] else "No")
    table.add_row("Issues", ", ".join(result["issues"]) if result["issues"] else "None")
    table.add_row("Thermo data points", str(len(result["thermo_data"])))

    if result["thermo_data"]:
        temps = [d["temp"] for d in result["thermo_data"]]
        presses = [d["press"] for d in result["thermo_data"]]
        if temps:
            table.add_row("Avg temperature", f"{sum(temps) / len(temps):.2f} K")
        if presses:
            table.add_row("Avg pressure", f"{sum(presses) / len(presses):.4f} atm")

    console.print(table)

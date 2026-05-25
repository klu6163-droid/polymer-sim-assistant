"""Gaussian input file checker."""

from __future__ import annotations

import re
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

# Known route keywords (case-insensitive)
ROUTE_KW = re.compile(
    r"^#(p|n|t|l)?\s+",
    re.IGNORECASE,
)

# Charge/multiplicity line: e.g. "0 1" or "0 1"
CHARGE_MULTI = re.compile(r"^\s*(-?\d+)\s+(\d+)\s*$")

# Common errors / warnings
KNOWN_ISSUES: list[tuple[str, str]] = [
    ("SCF conver", "SCF convergence issue — consider increasing maxcycles or changing scf algorithm"),
    ("Berny optimization", "Berny optimization issue — check initial geometry"),
    ("l9999", "Optimization failed (l9999) — possible shallow PES or bad initial guess"),
    ("l502", "Basis set or method error (l502) — check route section and basis availability"),
    ("l103", "Internal coordinate failure (l103) — try Opt=Cartesian"),
    ("l301", "Basis set error (l301) — basis may not be available for element"),
    ("l602", "Integral evaluation issue (l602) — check geometry and basis"),
]


def check_input_file(filepath: str) -> list[str]:
    """Check a Gaussian .gjf / .com file for common issues.

    Returns a list of warning/error strings.
    """
    path = Path(filepath)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {path}")
        return []

    content = path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    issues: list[str] = []

    # --- Check extension ---
    if path.suffix.lower() not in (".gjf", ".com"):
        issues.append(f"Unusual extension '{path.suffix}' — expected .gjf or .com")

    # --- Find route section (first non-empty, non-comment line starting with #) ---
    route_start = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("!") or stripped.startswith("%"):
            continue
        if stripped.startswith("#"):
            route_start = i
            break

    if route_start is None:
        issues.append("No route section found (line starting with #)")
    else:
        # Collect route block (may span multiple lines)
        route_lines = [lines[route_start].strip()]
        for j in range(route_start + 1, len(lines)):
            stripped = lines[j].strip()
            if not stripped or not (stripped.startswith("#") or re.match(r"^[A-Z]", stripped, re.IGNORECASE)):
                break
            route_lines.append(stripped)
        route_text = " ".join(route_lines)

        # Check for key options
        if "opt" in route_text.lower() and "freq" not in route_text.lower():
            issues.append("Route has Opt but no Freq — usually you want Opt+Freq for thermochemistry")

        if "scf" not in route_text.lower() and "stable" not in route_text.lower():
            pass  # no issue

        # Check for pop=read or iop — common omissions
        if "pop" not in route_text.lower():
            issues.append("No Pop keyword — if you need Mulliken/NBO/charges, add Pop=...")

    # --- Find charge/multiplicity line ---
    found_charge = False
    for _, line in enumerate(lines):
        m = CHARGE_MULTI.match(line.strip())
        if m:
            found_charge = True
            _charge, mult = int(m.group(1)), int(m.group(2))
            if mult < 1:
                issues.append(f"Multiplicity {mult} is invalid (must be >= 1)")
            break

    if not found_charge:
        issues.append("Could not find charge/multiplicity line (e.g. '0 1')")

    # --- Check for empty coordinates ---
    # Look for blank or comment-only lines after charge/multiplicity
    if found_charge:
        coord_start = None
        for i, line in enumerate(lines):
            m = CHARGE_MULTI.match(line.strip())
            if m:
                coord_start = i + 1
                break
        if coord_start is not None:
            # Skip link0 and route comments
            coord_lines = [ln.strip() for ln in lines[coord_start:] if ln.strip() and not ln.strip().startswith("!")]
            if not coord_lines:
                issues.append("No coordinates found after charge/multiplicity line")
            elif all(ln.startswith("Variables:") for ln in coord_lines[:2]):
                issues.append("Only variables section found — no atomic coordinates")

    # --- Check %mem and %nproc ---
    has_mem = any(ln.strip().startswith("%mem") for ln in lines)
    has_nproc = any(ln.strip().startswith("%nproc") for ln in lines)
    if not has_mem:
        issues.append("No %mem specification — Gaussian will use default (may be too small)")
    if not has_nproc:
        issues.append("No %nproc specification — Gaussian will use 1 core")

    # --- Print results ---
    if not issues:
        console.print(f"[green]OK[/green] — {path.name} passed basic checks")
    else:
        table = Table(title=f"Issues in {path.name}")
        table.add_column("#", style="dim")
        table.add_column("Issue", style="yellow")
        for idx, issue in enumerate(issues, 1):
            table.add_row(str(idx), issue)
        console.print(table)

    return issues


def check_output_for_errors(filepath: str) -> list[str]:
    """Quick scan of a Gaussian .log for error keywords."""
    path = Path(filepath)
    if not path.exists():
        return [f"File not found: {path}"]

    content = path.read_text(encoding="utf-8", errors="replace")
    found: list[str] = []
    for keyword, msg in KNOWN_ISSUES:
        if keyword.lower() in content.lower():
            found.append(msg)
    return found

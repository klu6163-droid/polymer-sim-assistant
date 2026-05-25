"""Gaussian .log / .out file parser."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.table import Table

# Atomic number to element symbol mapping (common elements)
ATOMIC_NUMBERS: dict[int, str] = {
    1: "H", 2: "He", 3: "Li", 4: "Be", 5: "B", 6: "C", 7: "N", 8: "O",
    9: "F", 10: "Ne", 11: "Na", 12: "Mg", 13: "Al", 14: "Si", 15: "P",
    16: "S", 17: "Cl", 18: "Ar", 19: "K", 20: "Ca", 25: "Mn", 26: "Fe",
    27: "Co", 28: "Ni", 29: "Cu", 30: "Zn", 35: "Br", 53: "I",
}

console = Console()

# ---------- regex patterns ----------

# SCF Done:  E(RB3LYP) =  -74.96509854     A.U. after    12 cycles
RE_SCF = re.compile(
    r"SCF Done:\s+E\([^)]+\)\s*=\s*([-\d.]+)\s+A\.U\.\s+after\s+(\d+)\s+cycles",
    re.IGNORECASE,
)

# Zero-point correction=                           0.123456
RE_ZPE = re.compile(r"Zero-point correction=\s*([-\d.]+)")

# Thermal correction to Gibbs Free Energy=         0.098765
RE_THERMAL_G = re.compile(r"Thermal correction to Gibbs Free Energy=\s*([-\d.]+)")

# Sum of electronic and zero-point Energies=       -74.867642
RE_E_ZPE = re.compile(r"Sum of electronic and zero-point Energies=\s*([-\d.]+)")

# Sum of electronic and thermal Free Energies=     -74.889234
RE_E_GIBBS = re.compile(r"Sum of electronic and thermal Free Energies=\s*([-\d.]+)")

# Optimized coordinates block (Standard orientation or Input orientation)
RE_STD_ORIENT = re.compile(r"Standard orientation|Input orientation|Z-Matrix orientation")

# Frequency line: e.g. "Frequencies --   123.4567" or "Freq -- 123.4567"
RE_FREQ = re.compile(r"(?:Frequencies|Freq) --\s+([-\d.\s]+)")

# IR intensity: e.g. "IR Inten --    12.3456"
RE_IR = re.compile(r"(?:IR Inten|IR Inten--) --\s+([-\d.\s]+)")

# IRC point: Step number and energy
RE_IRC_POINT = re.compile(r"IRC step\s+(\d+).*?E=\s*([-\d.]+)", re.IGNORECASE)

# Normal termination
RE_NORMAL = re.compile(r"Normal termination of Gaussian", re.IGNORECASE)


@dataclass
class GaussianLogData:
    """Parsed data from a Gaussian log file."""
    filepath: str
    scf_energies: list[float] = field(default_factory=list)
    zpe: float | None = None
    thermal_gibbs: float | None = None
    e_zpe: float | None = None
    e_gibbs: float | None = None
    frequencies: list[float] = field(default_factory=list)
    ir_intensities: list[float] = field(default_factory=list)
    irc_points: list[tuple[int, float]] = field(default_factory=list)
    last_geometry: list[tuple[str, float, float, float]] = field(default_factory=list)
    normal_termination: bool = False


def parse_log(filepath: str, verbose: bool = True) -> GaussianLogData:
    """Parse a Gaussian .log / .out file and return structured data."""
    path = Path(filepath)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {path}")
        return GaussianLogData(filepath=str(path))

    content = path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()

    data = GaussianLogData(filepath=str(path))
    data.normal_termination = bool(RE_NORMAL.search(content))

    # --- SCF energies ---
    for m in RE_SCF.finditer(content):
        data.scf_energies.append(float(m.group(1)))

    # --- Thermochemistry ---
    m = RE_ZPE.search(content)
    if m:
        data.zpe = float(m.group(1))

    m = RE_THERMAL_G.search(content)
    if m:
        data.thermal_gibbs = float(m.group(1))

    m = RE_E_ZPE.search(content)
    if m:
        data.e_zpe = float(m.group(1))

    m = RE_E_GIBBS.search(content)
    if m:
        data.e_gibbs = float(m.group(1))

    # --- Frequencies ---
    for m in RE_FREQ.finditer(content):
        vals = m.group(1).split()
        data.frequencies.extend(float(v) for v in vals)

    for m in RE_IR.finditer(content):
        vals = m.group(1).split()
        data.ir_intensities.extend(float(v) for v in vals)

    # --- IRC points ---
    for m in RE_IRC_POINT.finditer(content):
        data.irc_points.append((int(m.group(1)), float(m.group(2))))

    # --- Last geometry (last Standard/Input orientation block) ---
    last_orient_start = None
    for i, line in enumerate(lines):
        if RE_STD_ORIENT.search(line):
            last_orient_start = i

    if last_orient_start is not None:
        # Find "-----" separator after header (there are two separators in standard orientation)
        # The coordinate data comes after the SECOND separator
        sep_count = 0
        data_start = None
        for j in range(last_orient_start + 1, len(lines)):
            stripped = lines[j].strip()
            if stripped.startswith("---") or (stripped and all(c == "-" or c == " " for c in stripped) and "---" in stripped):
                sep_count += 1
                if sep_count == 2:
                    data_start = j + 1
                    break
        if data_start is not None:
            for j in range(data_start, len(lines)):
                stripped = lines[j].strip()
                if stripped.startswith("---") or (stripped and all(c == "-" or c == " " for c in stripped) and "---" in stripped):
                    break
                parts = stripped.split()
                if len(parts) >= 6:
                    try:
                        # parts[1] is atomic number, convert to symbol
                        atomic_num = int(parts[1])
                        atom_label = ATOMIC_NUMBERS.get(atomic_num, str(atomic_num))
                        x, y, z = float(parts[3]), float(parts[4]), float(parts[5])
                        data.last_geometry.append((atom_label, x, y, z))
                    except (ValueError, IndexError):
                        continue

    # --- Print summary ---
    if verbose:
        _print_summary(data)

    return data


def _print_summary(data: GaussianLogData) -> None:
    """Print a rich summary of parsed data."""
    table = Table(title=f"Gaussian Log: {Path(data.filepath).name}")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Normal termination", "Yes" if data.normal_termination else "No")
    table.add_row("SCF energy (final)", f"{data.scf_energies[-1]:.8f} Hartree" if data.scf_energies else "N/A")
    table.add_row("SCF cycles", str(len(data.scf_energies)))
    if data.zpe is not None:
        table.add_row("Zero-point correction", f"{data.zpe:.6f} Hartree")
    if data.e_gibbs is not None:
        table.add_row("Gibbs free energy", f"{data.e_gibbs:.6f} Hartree")
    if data.frequencies:
        n_imag = sum(1 for f in data.frequencies if f < 0)
        table.add_row("Frequencies", f"{len(data.frequencies)} modes, {n_imag} imaginary")
    if data.irc_points:
        table.add_row("IRC points", str(len(data.irc_points)))
    table.add_row("Atoms in last geometry", str(len(data.last_geometry)))

    console.print(table)

"""File I/O utilities."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

console = Console()


def ensure_dir(path: str | Path) -> Path:
    """Create directory if it doesn't exist and return it as a Path."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_xyz(filepath: str | Path) -> tuple[int, str, list[tuple[str, float, float, float]]]:
    """Read an xyz file. Returns (n_atoms, title, [(element, x, y, z)])."""
    lines = Path(filepath).read_text().splitlines()
    n_atoms = int(lines[0].strip())
    title = lines[1].strip() if len(lines) > 1 else ""
    atoms: list[tuple[str, float, float, float]] = []
    for i in range(2, min(2 + n_atoms, len(lines))):
        parts = lines[i].split()
        if len(parts) >= 4:
            atoms.append((parts[0], float(parts[1]), float(parts[2]), float(parts[3])))
    return n_atoms, title, atoms

"""LAMMPS input file generator (template-based)."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "lammps"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), trim_blocks=True, lstrip_blocks=True)


def make_tensile(out: str = "tensile.in") -> str:
    """Generate a tensile test input file."""
    tpl = _env.get_template("tensile_test.in.j2")
    content = tpl.render()
    out_path = Path(out) if out else Path("outputs") / "tensile.in"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_tg_scan(out: str = "tg_scan.in") -> str:
    """Generate a Tg scanning input file."""
    tpl = _env.get_template("tg_scan.in.j2")
    content = tpl.render()
    out_path = Path(out) if out else Path("outputs") / "tg_scan.in"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_minimization(out: str = "minimization.in") -> str:
    """Generate a minimization input file."""
    tpl = _env.get_template("minimization.in.j2")
    content = tpl.render()
    out_path = Path(out) if out else Path("outputs") / "minimization.in"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_npt_equil(out: str = "npt_equil.in") -> str:
    """Generate an NPT equilibration input file."""
    tpl = _env.get_template("npt_equil.in.j2")
    content = tpl.render()
    out_path = Path(out) if out else Path("outputs") / "npt_equil.in"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)

"""Gaussian input file generator."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "gaussian"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), trim_blocks=True, lstrip_blocks=True)


def _read_xyz(filepath: str) -> tuple[list[tuple[str, float, float, float]], str]:
    """Read an .xyz file. Returns (atoms, title)."""
    lines = Path(filepath).read_text().splitlines()
    n_atoms = int(lines[0].strip())
    title = lines[1].strip() if len(lines) > 1 else ""
    atoms: list[tuple[str, float, float, float]] = []
    for i in range(2, min(2 + n_atoms, len(lines))):
        parts = lines[i].split()
        if len(parts) >= 4:
            atoms.append((parts[0], float(parts[1]), float(parts[2]), float(parts[3])))
    return atoms, title


def _format_coord_block(atoms: list[tuple[str, float, float, float]]) -> str:
    """Format atoms into Gaussian coordinate block."""
    return "\n".join(f"  {sym}  {x: .6f}  {y: .6f}  {z: .6f}" for sym, x, y, z in atoms)


def _format_coord_block_charge(atoms: list[tuple[str, float, float, float]], charge: int) -> str:
    """Format atoms with ghost atoms for counterpoise (frags marked with BQ)."""
    return "\n".join(f"  {sym}  {x: .6f}  {y: .6f}  {z: .6f}" for sym, x, y, z in atoms)


def make_opt_freq(
    xyz: str,
    charge: int = 0,
    multiplicity: int = 1,
    method: str = "wb97xd",
    basis: str = "def2svp",
    mem: str = "16GB",
    nproc: int = 16,
    out: str | None = None,
) -> str:
    """Generate opt+freq input file. Returns the output path."""
    atoms, title = _read_xyz(xyz)
    coord_block = _format_coord_block(atoms)

    tpl = _env.get_template("opt_freq.com.j2")
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        charge=charge, multiplicity=multiplicity,
        title=title or "opt+freq", coord_block=coord_block,
    )

    out_path = Path(out) if out else Path("outputs") / (Path(xyz).stem + "_opt_freq.gjf")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_sp(
    xyz: str,
    charge: int = 0,
    multiplicity: int = 1,
    method: str = "wb97xd",
    basis: str = "def2tzvp",
    mem: str = "16GB",
    nproc: int = 16,
    out: str | None = None,
) -> str:
    """Generate single-point input file."""
    atoms, title = _read_xyz(xyz)
    coord_block = _format_coord_block(atoms)

    tpl = _env.get_template("sp.com.j2")
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        charge=charge, multiplicity=multiplicity,
        title=title or "SP", coord_block=coord_block,
    )

    out_path = Path(out) if out else Path("outputs") / (Path(xyz).stem + "_sp.gjf")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_interaction(
    complex_xyz: str,
    fragment_a_xyz: str,
    fragment_b_xyz: str,
    charge_complex: int = 0,
    charge_a: int = 0,
    charge_b: int = 0,
    multiplicity: int = 1,
    method: str = "wb97xd",
    basis: str = "def2svp",
    mem: str = "16GB",
    nproc: int = 16,
    out_prefix: str = "interaction",
) -> list[str]:
    """Generate interaction-energy input files (complex + fragment A + fragment B)."""
    generated: list[str] = []

    # --- Complex ---
    atoms_c, title_c = _read_xyz(complex_xyz)
    tpl = _env.get_template("interaction_sp.com.j2")
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        charge=charge_complex, multiplicity=multiplicity,
        title=title_c or "complex", coord_block=_format_coord_block(atoms_c),
        frag_a_charge=charge_a, frag_b_charge=charge_b,
    )
    p = Path("outputs") / f"{out_prefix}_complex.gjf"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    generated.append(str(p))

    # --- Fragment A ---
    atoms_a, title_a = _read_xyz(fragment_a_xyz)
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        charge=charge_a, multiplicity=multiplicity,
        title=title_a or "fragment A", coord_block=_format_coord_block(atoms_a),
        frag_a_charge=charge_a, frag_b_charge=charge_b,
    )
    p = Path("outputs") / f"{out_prefix}_fragA.gjf"
    p.write_text(content, encoding="utf-8")
    generated.append(str(p))

    # --- Fragment B ---
    atoms_b, title_b = _read_xyz(fragment_b_xyz)
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        charge=charge_b, multiplicity=multiplicity,
        title=title_b or "fragment B", coord_block=_format_coord_block(atoms_b),
        frag_a_charge=charge_a, frag_b_charge=charge_b,
    )
    p = Path("outputs") / f"{out_prefix}_fragB.gjf"
    p.write_text(content, encoding="utf-8")
    generated.append(str(p))

    for f in generated:
        console.print(f"[green]Generated:[/green] {f}")
    return generated


def make_irc_standalone(
    ts_log: str,
    method: str = "wb97xd",
    basis: str = "def2svp",
    mem: str = "16GB",
    nproc: int = 16,
    out: str = "irc_standalone.gjf",
) -> str:
    """Generate standalone IRC input from a TS optimization log (no .chk dependency)."""
    from psa.gaussian.output_parser import parse_log

    data = parse_log(ts_log, verbose=False)
    if not data.last_geometry:
        console.print("[red]Error:[/red] Could not extract geometry from log file")
        return ""

    coord_block = _format_coord_block(data.last_geometry)
    tpl = _env.get_template("irc_standalone.com.j2")
    content = tpl.render(
        mem=mem, nproc=nproc, method=method, basis=basis,
        title="IRC standalone", coord_block=coord_block,
    )

    out_path = Path(out) if out else Path("outputs") / "irc_standalone.gjf"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)

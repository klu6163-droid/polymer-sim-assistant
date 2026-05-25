"""Generate Gaussian restart files from log files."""

from __future__ import annotations

import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

from psa.gaussian.output_parser import parse_log

console = Console()

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "gaussian"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), trim_blocks=True, lstrip_blocks=True)


def make_restart(log_path: str, out: str = "restart.gjf") -> str:
    """Generate a restart input file from a Gaussian log.

    The restart file uses the same route section and reads from the .chk.
    """
    path = Path(log_path)

    # Extract route section from original log
    route = _extract_route_from_log(str(path))
    if not route:
        console.print("[red]Error:[/red] Could not extract route section from log")
        return ""
    route = _normalize_route(route)

    tpl = _env.get_template("restart.com.j2")
    content = tpl.render(
        mem="16GB", nproc=16,
        route=route,
        route_extra="",
        charge=0, multiplicity=1,
    )

    # Prepend Link0 and chk reference
    chk_name = path.stem + ".chk"
    header = f"%chk={chk_name}\n"

    # Write output
    out_path = Path(out) if out else Path("outputs") / "restart.gjf"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(header + content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def make_standalone_from_log(log_path: str, out: str = "standalone.gjf") -> str:
    """Generate a standalone restart (no .chk dependency) from a log.

    Embeds the last geometry and uses the same route section.
    """
    path = Path(log_path)
    data = parse_log(str(path), verbose=False)

    if not data.last_geometry:
        console.print("[red]Error:[/red] Could not extract geometry from log")
        return ""

    route = _extract_route_from_log(str(path))
    if not route:
        console.print("[red]Error:[/red] Could not extract route section from log")
        return ""

    # Remove Opt keyword if present; standalone restart should continue from current geometry.
    route_clean = _normalize_route(route)
    route_clean = re.sub(r"\bopt(?:=\([^)]*\)|=[^\s]+)?\b", "", route_clean, flags=re.IGNORECASE)
    route_clean = " ".join(route_clean.split())  # normalize whitespace

    coord_block = "\n".join(
        f"  {sym}  {x: .6f}  {y: .6f}  {z: .6f}"
        for sym, x, y, z in data.last_geometry
    )

    content = (
        f"%mem=16GB\n"
        f"%nproc=16\n"
        f"# {route_clean}\n"
        f"\n"
        f"Standalone restart\n"
        f"\n"
        f"0 1\n"
        f"{coord_block}\n"
    )

    out_path = Path(out) if out else Path("outputs") / "standalone.gjf"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)


def _normalize_route(route: str) -> str:
    """Normalize a Gaussian route section for insertion after a single '#'."""
    return " ".join(route.lstrip("#").split())


def _merge_route_lines(raw_lines: list[str]) -> str:
    """Merge multi-line Gaussian route, re-joining keywords split across lines.

    Gaussian may wrap long route sections so that a keyword is split mid-token.
    E.g. ``nosymm po`` + ``p=(hirshfeld,full)`` should become
    ``nosymm pop=(hirshfeld,full)``.

    Strategy: concatenate all raw lines with a space, then re-join any tokens
    that were split across line boundaries.  A split is detected when:
    * The previous token ends with ``=`` or ``(``, OR
    * The previous token ends with a lowercase letter AND the next token starts
      with ``=`` or ``(``  (incomplete keyword fragment + continuation), OR
    * The previous token is a short (<5 chars) all-lowercase fragment AND the
      next token starts with a lowercase letter followed by ``=`` or ``(``
      (e.g. ``po`` + ``p=(hirshfeld,full)`` → ``pop=(hirshfeld,full)``).

    Otherwise a normal space is inserted.
    """
    if not raw_lines:
        return ""

    all_tokens: list[str] = " ".join(raw_lines).split()

    if not all_tokens:
        return ""

    merged = [all_tokens[0]]
    for tok in all_tokens[1:]:
        prev = merged[-1]
        # Direct continuation: prev ends with = or ( → always merge
        # Previous token ends with lowercase letter AND next starts with = or (
        # → likely an incomplete keyword fragment being continued
        # Short lowercase fragment + next starts with letter=( → split keyword
        # e.g. "po" + "p=(hirshfeld,full)" → "pop=(hirshfeld,full)"
        if (
            prev.endswith("=")
            or prev.endswith("(")
            or (prev[-1:].islower() and tok[:1] in ("=", "("))
            or (
                len(prev) < 5
                and prev.islower()
                and len(tok) > 2
                and tok[0].islower()
                and tok[1] in ("=", "(")
            )
        ):
            merged[-1] = prev + tok
        else:
            merged.append(tok)
    return " ".join(merged)


def _extract_route_from_log(log_path: str) -> str:
    """Extract the route section text from a Gaussian log file.

    In a Gaussian log, the route section appears near the top, starting with '#'.
    """
    content = Path(log_path).read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()

    # Look for route section near the beginning (typically within first 30 lines)
    for i, line in enumerate(lines[:30]):
        stripped = line.strip()
        if stripped.startswith("#"):
            # Collect multi-line route
            route_parts = [stripped.lstrip("#").strip()]
            for j in range(i + 1, min(i + 10, len(lines))):
                next_line = lines[j].strip()
                if not next_line or next_line.startswith("---") or next_line.startswith("%"):
                    break
                route_parts.append(next_line)
            return _merge_route_lines(route_parts)

    # Fallback: look for "---" followed by "#"
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("---") and i + 1 < len(lines):
            route_line = lines[i + 1].strip()
            if route_line.startswith("#"):
                route_parts = [route_line.lstrip("#").strip()]
                for j in range(i + 2, min(i + 10, len(lines))):
                    next_line = lines[j].strip()
                    if not next_line or next_line.startswith("---"):
                        break
                    route_parts.append(next_line)
                return _merge_route_lines(route_parts)
    return ""

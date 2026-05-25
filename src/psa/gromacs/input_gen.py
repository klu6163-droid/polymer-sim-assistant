"""GROMACS .mdp file generator."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "gromacs"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), trim_blocks=True, lstrip_blocks=True)


def make_mdp(stage: str = "em", out: str | None = None) -> str:
    """Generate a .mdp file for the given stage (em, nvt, npt, md)."""
    template_map = {
        "em": "em.mdp.j2",
        "nvt": "nvt.mdp.j2",
        "npt": "npt.mdp.j2",
        "md": "md.mdp.j2",
    }
    template_name = template_map.get(stage.lower())
    if not template_name:
        console.print(f"[red]Error:[/red] Unknown stage '{stage}'. Choose from: {list(template_map.keys())}")
        return ""

    tpl = _env.get_template(template_name)
    content = tpl.render()

    out_path = Path(out) if out else Path("outputs") / f"{stage}.mdp"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)

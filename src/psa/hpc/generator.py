"""HPC job submission script generator."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

console = Console()

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "hpc"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), trim_blocks=True, lstrip_blocks=True)


def make_submit_script(
    software: str = "gaussian",
    scheduler: str = "slurm",
    job_name: str = "job",
    input_file: str = "",
    nproc: int = 16,
    mem: str = "32GB",
    time: str = "48:00:00",
    out: str = "submit.slurm",
    module_name: str = "",
    scratch_path: str = "",
) -> str:
    """Generate an HPC submission script."""
    # Determine template name
    template_map = {
        ("gaussian", "slurm"): "gaussian_slurm.sh.j2",
        ("gaussian", "pbs"): "gaussian_pbs.sh.j2",
        ("gaussian", "generic"): "gaussian_generic.sh.j2",
        ("lammps", "slurm"): "lammps_slurm.sh.j2",
        ("gromacs", "slurm"): "gromacs_slurm.sh.j2",
    }

    template_name = template_map.get((software, scheduler))
    if not template_name:
        console.print(f"[red]Error:[/red] No template for software={software}, scheduler={scheduler}")
        console.print(f"Available: {list(template_map.keys())}")
        return ""

    tpl = _env.get_template(template_name)
    render_kwargs = {
        "job_name": job_name,
        "input_file": input_file,
        "nproc": nproc,
        "mem": mem,
        "time": time,
    }
    if module_name:
        render_kwargs["module_name"] = module_name
    if scratch_path:
        render_kwargs["scratch_path"] = scratch_path
    content = tpl.render(**render_kwargs)

    out_path = Path(out) if out else Path(f"submit.{scheduler}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    return str(out_path)

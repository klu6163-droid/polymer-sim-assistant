"""GROMACS workflow generator — em -> nvt -> npt -> md."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

from psa.gromacs.input_gen import make_mdp

console = Console()

# Default stages for a typical polymer MD workflow
DEFAULT_STAGES = ["em", "nvt", "npt", "md"]


def make_workflow(out_dir: str = ".", stages: list[str] | None = None) -> list[str]:
    """Generate all .mdp files for a complete GROMACS workflow."""
    stages = stages or DEFAULT_STAGES
    generated: list[str] = []

    for stage in stages:
        out_path = str(Path(out_dir) / f"{stage}.mdp") if out_dir != "." else None
        result = make_mdp(stage, out_path)
        if result:
            generated.append(result)

    # Also generate a workflow shell script
    script_lines = ["#!/bin/bash", "# GROMACS workflow script", ""]
    for stage in stages:
        script_lines.append(f'echo "=== {stage.upper()} ==="')
        script_lines.append(f"gmx grompp -f {stage}.mdp -c conf.gro -p topol.top -o {stage}.tpr")
        script_lines.append(f"gmx mdrun -v -deffnm {stage}")
        script_lines.append("")

    script_path = Path(out_dir) / "run_workflow.sh" if out_dir != "." else Path("run_workflow.sh")
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text("\n".join(script_lines), encoding="utf-8")
    generated.append(str(script_path))
    console.print(f"[green]Generated:[/green] {script_path}")

    console.print(f"[bold]Workflow generated with {len(generated)} files:[/bold]")
    for f in generated:
        console.print(f"  {f}")

    return generated

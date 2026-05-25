"""HPC job advisor — suggests next steps based on job status."""

from __future__ import annotations

from rich.console import Console

console = Console()

STATUS_ADVICE: dict[str, list[str]] = {
    "completed": [
        "Job finished successfully.",
        "Check output files for results.",
    ],
    "failed": [
        "Job failed — check stderr / error output.",
        "Common causes: segfault, missing files, wrong path.",
        "Verify input file paths are correct.",
    ],
    "cancelled": [
        "Job was cancelled (by user or scheduler).",
        "Re-submit if needed.",
    ],
    "timeout": [
        "Job exceeded walltime limit.",
        "Increase --time in your submission script.",
        "Or optimize calculation to run faster (fewer steps, simpler method).",
    ],
    "oom": [
        "Out of memory — job was killed.",
        "Increase --mem in your submission script.",
        "Or reduce system size / basis set.",
    ],
    "lost_atoms": [
        "LAMMPS lost atoms — simulation became unstable.",
        "Reduce timestep (timestep 0.5 or 0.1 fs).",
        "Check force field parameters and initial geometry.",
        "Add energy minimization before dynamics.",
    ],
    "normal_termination": [
        "Gaussian completed normally.",
        "Parse output with: polymer-sim gaussian parse <file>",
    ],
    "running": [
        "Job is still running.",
        "Wait and check again later.",
    ],
}


def advise_on_status(status: str, filename: str = "") -> list[str]:
    """Return advice based on job status."""
    advice = STATUS_ADVICE.get(status, ["Unknown status — manual investigation needed."])
    label = f" [{filename}]" if filename else ""
    console.print(f"[bold]Status: {status}{label}[/bold]")
    for line in advice:
        console.print(f"  -> {line}")
    return advice

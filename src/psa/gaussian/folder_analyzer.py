"""Analyze all Gaussian log files in a result folder."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.table import Table

from psa.gaussian.output_parser import parse_log

console = Console()


def analyze_folder(directory: str, verbose: bool = True) -> dict[str, dict]:
    """Scan a folder for .log files and print a summary table."""
    folder = Path(directory)
    if not folder.is_dir():
        if verbose:
            console.print(f"[red]Error:[/red] Not a directory: {folder}")
        return {}

    log_files = sorted(folder.glob("*.log")) + sorted(folder.glob("*.out"))
    if not log_files:
        if verbose:
            console.print(f"[yellow]No .log or .out files found in {folder}[/yellow]")
        return {}

    results: dict[str, dict] = {}
    table = Table(title=f"Gaussian Results: {folder.name}")
    table.add_column("File", style="cyan")
    table.add_column("SCF Energy", justify="right")
    table.add_column("Gibbs Free E", justify="right")
    table.add_column("Imag Freq", justify="right")
    table.add_column("Normal Term", justify="center")
    table.add_column("Steps", justify="right")

    for lf in log_files:
        data = parse_log(lf, verbose=False)
        n_imag = sum(1 for f in data.frequencies if f < 0)
        results[lf.name] = {
            "scf_energy": data.scf_energies[-1] if data.scf_energies else None,
            "gibbs_energy": data.e_gibbs,
            "n_imaginary": n_imag,
            "normal_termination": data.normal_termination,
            "n_scf_cycles": len(data.scf_energies),
        }
        table.add_row(
            lf.name,
            f"{data.scf_energies[-1]:.6f}" if data.scf_energies else "N/A",
            f"{data.e_gibbs:.6f}" if data.e_gibbs is not None else "N/A",
            str(n_imag),
            "Yes" if data.normal_termination else "No",
            str(len(data.scf_energies)),
        )

    if verbose:
        console.print(table)
    return results

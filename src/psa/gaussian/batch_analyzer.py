"""Batch-analyze multiple result folders and produce a summary table."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from rich.console import Console

from psa.gaussian.output_parser import parse_log

console = Console()


def batch_analyze(root_dir: str, save_csv: bool = True) -> pd.DataFrame:
    """Scan root_dir for sub-folders containing Gaussian logs.

    Each sub-folder is treated as one job. Produces a summary DataFrame
    and optionally saves to CSV.
    """
    root = Path(root_dir)
    if not root.is_dir():
        console.print(f"[red]Error:[/red] Not a directory: {root}")
        return pd.DataFrame()

    rows: list[dict] = []
    for sub in sorted(root.iterdir()):
        if not sub.is_dir():
            continue
        log_files = list(sub.glob("*.log")) + list(sub.glob("*.out"))
        if not log_files:
            continue

        # Analyze the most recent / largest log
        log_file = max(log_files, key=lambda p: p.stat().st_size)
        data = parse_log(log_file, verbose=False)
        n_imag = sum(1 for f in data.frequencies if f < 0)

        rows.append({
            "folder": sub.name,
            "log_file": log_file.name,
            "scf_energy": data.scf_energies[-1] if data.scf_energies else None,
            "zpe": data.zpe,
            "gibbs_energy": data.e_gibbs,
            "n_imaginary": n_imag,
            "normal_termination": data.normal_termination,
            "n_scf_cycles": len(data.scf_energies),
            "n_atoms": len(data.last_geometry),
        })

    if not rows:
        console.print(f"[yellow]No result folders with logs found in {root}[/yellow]")
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    console.print(df.to_string(index=False))

    if save_csv:
        out_path = root / "batch_analysis.csv"
        df.to_csv(out_path, index=False)
        console.print(f"[green]Saved:[/green] {out_path}")

    return df

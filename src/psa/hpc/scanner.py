"""HPC output directory scanner."""

from __future__ import annotations

import re
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

# Common job status patterns
SLURM_PATTERNS = {
    "completed": re.compile(r"completed|COMPLETED", re.IGNORECASE),
    "failed": re.compile(r"FAILED|failed", re.IGNORECASE),
    "cancelled": re.compile(r"CANCELLED|cancelled", re.IGNORECASE),
    "running": re.compile(r"RUNNING|running", re.IGNORECASE),
    "pending": re.compile(r"PENDING|pending|QUEUED", re.IGNORECASE),
    "timeout": re.compile(r"TIMEOUT|timed out", re.IGNORECASE),
    "oom": re.compile(r"out of memory|oom|memory allocation", re.IGNORECASE),
    "lost_atoms": re.compile(r"lost atoms|bond atoms missing", re.IGNORECASE),
    "normal_termination": re.compile(r"Normal termination of Gaussian", re.IGNORECASE),
}


def scan_output(directory: str, verbose: bool = True) -> list[dict]:
    """Scan an HPC results directory and report job statuses."""
    folder = Path(directory)
    if not folder.is_dir():
        if verbose:
            console.print(f"[red]Error:[/red] Not a directory: {folder}")
        return []

    results: list[dict] = []

    # Check for output files
    for ext in ["*.log", "*.out", "*.o*", "*.e*", "slurm-*.out", "*.csv"]:
        for f in folder.glob(ext):
            status = _detect_status(f)
            results.append({
                "file": f.name,
                "status": status,
                "size_kb": f.stat().st_size / 1024,
            })

    # Check subdirectories
    for sub in sorted(folder.iterdir()):
        if sub.is_dir():
            for ext in ["*.log", "*.out"]:
                for f in sub.glob(ext):
                    status = _detect_status(f)
                    results.append({
                        "file": f"{sub.name}/{f.name}",
                        "status": status,
                        "size_kb": f.stat().st_size / 1024,
                    })

    if not results:
        if verbose:
            console.print(f"[yellow]No output files found in {folder}[/yellow]")
        return []

    # Print table
    table = Table(title=f"HPC Output Scan: {folder.name}")
    table.add_column("File", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Size (KB)", justify="right")

    for r in results:
        status_style = {
            "completed": "green",
            "failed": "red",
            "cancelled": "yellow",
            "running": "blue",
            "timeout": "red",
            "oom": "red",
            "lost_atoms": "red",
            "normal_termination": "green",
        }.get(r["status"], "dim")

        table.add_row(r["file"], f"[{status_style}]{r['status']}[/{status_style}]", f"{r['size_kb']:.1f}")

    if verbose:
        console.print(table)
    return results


def _detect_status(filepath: Path) -> str:
    """Detect job status from file content (last 100 lines)."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return "unknown"

    # Check last 100 lines for status indicators
    lines = content.splitlines()
    tail = "\n".join(lines[-100:])

    for status, pattern in SLURM_PATTERNS.items():
        if pattern.search(tail):
            return status

    return "unknown"

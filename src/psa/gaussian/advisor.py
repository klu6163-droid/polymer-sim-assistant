"""Gaussian error advisor — suggests next steps based on error type."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

console = Console()

ERROR_ADVICE: list[tuple[str, str, list[str]]] = [
    (
        "l9999",
        "Optimization failed (l9999)",
        [
            "Try Opt=Cartesian instead of internal coordinates",
            "Check initial geometry — may be on a very flat PES region",
            "Reduce step size: Opt=(StepSize=5)",
            "Try a different functional or basis set",
        ],
    ),
    (
        "l502",
        "Basis set / method error (l502)",
        [
            "Verify basis set is available for all elements",
            "Check for typos in route section",
            "Try a simpler basis set first (e.g. 6-31G* instead of def2TZVP)",
        ],
    ),
    (
        "l103",
        "Internal coordinate failure (l103)",
        [
            "Switch to Cartesian coordinates: Opt=Cartesian",
            "Check for linear fragments or near-degenerate coordinates",
            "Try Opt=Z-matrix if appropriate",
        ],
    ),
    (
        "l301",
        "Basis set evaluation error (l301)",
        [
            "Some elements may not have the requested basis",
            "Check the basis set documentation for element coverage",
            "Fall back to 6-31G* or similar",
        ],
    ),
    (
        "scf",
        "SCF convergence failure",
        [
            "Increase SCF iterations: SCF=(MaxCycle=512)",
            "Try different SCF algorithm: SCF=QC or SCF=DM",
            "Check initial guess — try guess=mix or IOp(5/13=1)",
            "Verify geometry is reasonable (not too strained)",
            "Increase integration grid: Int=UltraFine",
        ],
    ),
    (
        "l602",
        "Integral evaluation error (l602)",
        [
            "Geometry may have atoms too close together",
            "Check for overlapping atoms in initial structure",
            "Try smaller basis set or check coordinates",
        ],
    ),
    (
        "link 9999",
        "Optimization failed (link 9999)",
        [
            "Try Opt=Cartesian",
            "Reduce step size: Opt=(StepSize=5)",
            "Use more relaxed convergence: Opt=(Loose)",
        ],
    ),
    (
        "galloc",
        "Memory allocation failure",
        [
            "Increase %mem specification",
            "Reduce basis set size",
            "Use fewer processors if shared memory is limited",
        ],
    ),
    (
        "charge",
        "Charge / multiplicity issue",
        [
            "Verify total charge matches sum of atomic charges",
            "Check multiplicity is consistent with electron count",
            "For radicals: multiplicity = number of unpaired electrons + 1",
        ],
    ),
]


def advise_on_log(log_path: str) -> list[str]:
    """Analyze a Gaussian log file and return advice for any errors found."""
    path = Path(log_path)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {path}")
        return []

    content = path.read_text(encoding="utf-8", errors="replace").lower()
    advice_list: list[str] = []

    for keyword, title, suggestions in ERROR_ADVICE:
        if keyword in content:
            advice_list.append(f"[bold]{title}[/bold]")
            for s in suggestions:
                advice_list.append(f"  -> {s}")

    if not advice_list:
        console.print(f"[green]No known issues detected in {path.name}[/green]")
    else:
        console.print(f"[yellow]Advice for {path.name}:[/yellow]")
        for line in advice_list:
            console.print(line)

    return advice_list

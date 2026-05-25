"""polymer-sim CLI entry point."""

from __future__ import annotations

import typer

from psa import __version__

app = typer.Typer(
    name="polymer-sim",
    help="Computational chemistry & MD workflow assistant for polymer materials.",
    no_args_is_help=True,
)

# ---------------------------------------------------------------------------
# Gaussian sub-command group
# ---------------------------------------------------------------------------
gaussian_app = typer.Typer(help="Gaussian input/output operations.", no_args_is_help=True)
app.add_typer(gaussian_app, name="gaussian")

# gaussian make sub-group
gaussian_make_app = typer.Typer(help="Generate Gaussian input files.", no_args_is_help=True)
gaussian_app.add_typer(gaussian_make_app, name="make")


@gaussian_app.command("check")
def gaussian_check(
    file: str = typer.Argument(..., help="Path to .gjf or .com input file"),
) -> None:
    """Check a Gaussian input file for common issues."""
    from pathlib import Path
    if not Path(file).is_file():
        typer.echo(f"Error: File not found: {file}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.checker import check_input_file
    check_input_file(file)


@gaussian_app.command("parse")
def gaussian_parse(
    file: str = typer.Argument(..., help="Path to Gaussian .log / .out file"),
) -> None:
    """Parse a Gaussian output file and print key results."""
    from pathlib import Path
    if not Path(file).is_file():
        typer.echo(f"Error: File not found: {file}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.output_parser import parse_log
    parse_log(file)


@gaussian_app.command("analyze-folder")
def gaussian_analyze_folder(
    directory: str = typer.Argument(..., help="Path to result folder"),
) -> None:
    """Analyze all Gaussian log files in a folder."""
    from pathlib import Path
    if not Path(directory).is_dir():
        typer.echo(f"Error: Directory not found: {directory}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.folder_analyzer import analyze_folder
    analyze_folder(directory)


@gaussian_app.command("batch-analyze")
def gaussian_batch_analyze(
    directory: str = typer.Argument(..., help="Root directory with sub-folders"),
) -> None:
    """Batch-analyze multiple result folders and produce a summary table."""
    from pathlib import Path
    if not Path(directory).is_dir():
        typer.echo(f"Error: Directory not found: {directory}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.batch_analyzer import batch_analyze
    batch_analyze(directory)


@gaussian_app.command("make-restart")
def gaussian_make_restart(
    file: str = typer.Argument(..., help="Path to Gaussian .log file"),
    out: str = typer.Option("restart.gjf", "--out", "-o", help="Output file name"),
) -> None:
    """Generate a restart input file from a Gaussian log."""
    from pathlib import Path
    if not Path(file).is_file():
        typer.echo(f"Error: File not found: {file}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.restart import make_restart
    try:
        result = make_restart(file, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


@gaussian_app.command("make-standalone-from-log")
def gaussian_make_standalone_from_log(
    file: str = typer.Argument(..., help="Path to Gaussian .log file"),
    out: str = typer.Option("standalone.gjf", "--out", "-o", help="Output file name"),
) -> None:
    """Generate a standalone restart (no .chk dependency) from a log."""
    from pathlib import Path
    if not Path(file).is_file():
        typer.echo(f"Error: File not found: {file}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.restart import make_standalone_from_log
    try:
        result = make_standalone_from_log(file, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


# -- gaussian make sub-commands --

@gaussian_make_app.command("opt-freq")
def gaussian_make_opt_freq(
    xyz: str = typer.Option(..., "--xyz", help="Path to .xyz file"),
    charge: int = typer.Option(0, "--charge", "-c"),
    multiplicity: int = typer.Option(1, "--multiplicity", "-m"),
    method: str = typer.Option("wb97xd", "--method"),
    basis: str = typer.Option("def2svp", "--basis"),
    mem: str = typer.Option("16GB", "--mem"),
    nproc: int = typer.Option(16, "--nproc"),
    out: str = typer.Option(None, "--out", "-o"),
) -> None:
    """Generate opt+freq input from an xyz file."""
    from pathlib import Path
    if not Path(xyz).is_file():
        typer.echo(f"Error: File not found: {xyz}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.input_gen import make_opt_freq
    try:
        result = make_opt_freq(xyz, charge, multiplicity, method, basis, mem, nproc, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


@gaussian_make_app.command("sp")
def gaussian_make_sp(
    xyz: str = typer.Option(..., "--xyz", help="Path to .xyz file"),
    charge: int = typer.Option(0, "--charge", "-c"),
    multiplicity: int = typer.Option(1, "--multiplicity", "-m"),
    method: str = typer.Option("wb97xd", "--method"),
    basis: str = typer.Option("def2tzvp", "--basis"),
    mem: str = typer.Option("16GB", "--mem"),
    nproc: int = typer.Option(16, "--nproc"),
    out: str = typer.Option(None, "--out", "-o"),
) -> None:
    """Generate single-point input from an xyz file."""
    from pathlib import Path
    if not Path(xyz).is_file():
        typer.echo(f"Error: File not found: {xyz}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.input_gen import make_sp
    try:
        result = make_sp(xyz, charge, multiplicity, method, basis, mem, nproc, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


@gaussian_make_app.command("interaction")
def gaussian_make_interaction(
    complex_xyz: str = typer.Option(..., "--complex", help="Complex .xyz file"),
    fragment_a_xyz: str = typer.Option(..., "--fragment-a", help="Fragment A .xyz"),
    fragment_b_xyz: str = typer.Option(..., "--fragment-b", help="Fragment B .xyz"),
    charge_complex: int = typer.Option(0, "--charge-complex"),
    charge_a: int = typer.Option(0, "--charge-a"),
    charge_b: int = typer.Option(0, "--charge-b"),
    multiplicity: int = typer.Option(1, "--multiplicity", "-m"),
    method: str = typer.Option("wb97xd", "--method"),
    basis: str = typer.Option("def2svp", "--basis"),
    mem: str = typer.Option("16GB", "--mem"),
    nproc: int = typer.Option(16, "--nproc"),
    out_prefix: str = typer.Option("interaction", "--out-prefix"),
) -> None:
    """Generate interaction-energy input files (complex + fragment A + B)."""
    from pathlib import Path
    for label, path in [("complex", complex_xyz), ("fragment-a", fragment_a_xyz), ("fragment-b", fragment_b_xyz)]:
        if not Path(path).is_file():
            typer.echo(f"Error: {label} file not found: {path}", err=True)
            raise typer.Exit(1)
    from psa.gaussian.input_gen import make_interaction
    try:
        result = make_interaction(
            complex_xyz=complex_xyz,
            fragment_a_xyz=fragment_a_xyz,
            fragment_b_xyz=fragment_b_xyz,
            charge_complex=charge_complex,
            charge_a=charge_a,
            charge_b=charge_b,
            multiplicity=multiplicity,
            method=method,
            basis=basis,
            mem=mem,
            nproc=nproc,
            out_prefix=out_prefix,
        )
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


@gaussian_make_app.command("irc-standalone")
def gaussian_make_irc_standalone(
    ts_log: str = typer.Option(..., "--ts-log", help="TS optimization .log file"),
    method: str = typer.Option("wb97xd", "--method"),
    basis: str = typer.Option("def2svp", "--basis"),
    mem: str = typer.Option("16GB", "--mem"),
    nproc: int = typer.Option(16, "--nproc"),
    out: str = typer.Option("irc_standalone.gjf", "--out", "-o"),
) -> None:
    """Generate standalone IRC input from a TS log (no .chk dependency)."""
    from pathlib import Path
    if not Path(ts_log).is_file():
        typer.echo(f"Error: File not found: {ts_log}", err=True)
        raise typer.Exit(1)
    from psa.gaussian.input_gen import make_irc_standalone
    try:
        result = make_irc_standalone(ts_log, method, basis, mem, nproc, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


# ---------------------------------------------------------------------------
# HPC sub-command group
# ---------------------------------------------------------------------------
hpc_app = typer.Typer(help="HPC job submission & output scanning.", no_args_is_help=True)
app.add_typer(hpc_app, name="hpc")


@hpc_app.command("make-submit")
def hpc_make_submit(
    software: str = typer.Option("gaussian", "--software", "-s"),
    scheduler: str = typer.Option("slurm", "--scheduler"),
    job_name: str = typer.Option("job", "--job-name"),
    input_file: str = typer.Option(..., "--input", "-i"),
    nproc: int = typer.Option(16, "--nproc"),
    mem: str = typer.Option("32GB", "--mem"),
    time: str = typer.Option("48:00:00", "--time"),
    out: str = typer.Option("submit.slurm", "--out", "-o"),
    module_name: str = typer.Option("", "--module", "-m", help="Module to load (default: auto)"),
    scratch_path: str = typer.Option("", "--scratch", help="Scratch path (default: auto)"),
) -> None:
    """Generate an HPC submission script."""
    from psa.hpc.generator import make_submit_script
    try:
        result = make_submit_script(software, scheduler, job_name, input_file, nproc, mem, time, out, module_name, scratch_path)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None
    if not result:
        raise typer.Exit(1)


@hpc_app.command("scan-output")
def hpc_scan_output(
    directory: str = typer.Argument(..., help="HPC results directory"),
) -> None:
    """Scan HPC output directory and report job statuses."""
    from pathlib import Path
    if not Path(directory).is_dir():
        typer.echo(f"Error: Directory not found: {directory}", err=True)
        raise typer.Exit(1)
    from psa.hpc.scanner import scan_output
    scan_output(directory)


# ---------------------------------------------------------------------------
# LAMMPS sub-command group
# ---------------------------------------------------------------------------
lammps_app = typer.Typer(help="LAMMPS input generation and parsing.", no_args_is_help=True)
app.add_typer(lammps_app, name="lammps")

lammps_make_app = typer.Typer(help="Generate LAMMPS input files.", no_args_is_help=True)
lammps_app.add_typer(lammps_make_app, name="make")


@lammps_make_app.command("tensile")
def lammps_make_tensile(
    out: str = typer.Option("tensile.in", "--out", "-o"),
) -> None:
    """Generate a tensile test input."""
    from psa.lammps.input_gen import make_tensile
    try:
        make_tensile(out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None


@lammps_make_app.command("tg")
def lammps_make_tg(
    out: str = typer.Option("tg_scan.in", "--out", "-o"),
) -> None:
    """Generate a Tg scanning input."""
    from psa.lammps.input_gen import make_tg_scan
    try:
        make_tg_scan(out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None


@lammps_app.command("parse")
def lammps_parse(
    file: str = typer.Argument(..., help="Path to log.lammps"),
) -> None:
    """Parse LAMMPS log file and report status."""
    from pathlib import Path
    if not Path(file).is_file():
        typer.echo(f"Error: File not found: {file}", err=True)
        raise typer.Exit(1)
    from psa.lammps.output_parser import parse_log
    parse_log(file)


# ---------------------------------------------------------------------------
# GROMACS sub-command group
# ---------------------------------------------------------------------------
gromacs_app = typer.Typer(help="GROMACS input generation.", no_args_is_help=True)
app.add_typer(gromacs_app, name="gromacs")


@gromacs_app.command("make-mdp")
def gromacs_make_mdp(
    stage: str = typer.Argument("em", help="Stage: em, nvt, npt, md"),
    out: str = typer.Option(None, "--out", "-o"),
) -> None:
    """Generate a GROMACS .mdp file for the given stage."""
    valid_stages = {"em", "nvt", "npt", "md"}
    if stage not in valid_stages:
        typer.echo(f"Error: Invalid stage '{stage}'. Must be one of: {', '.join(sorted(valid_stages))}", err=True)
        raise typer.Exit(1)
    from psa.gromacs.input_gen import make_mdp
    try:
        make_mdp(stage, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None


@gromacs_app.command("make-workflow")
def gromacs_make_workflow(
    out_dir: str = typer.Option(".", "--out-dir"),
) -> None:
    """Generate a full GROMACS workflow (em -> nvt -> npt -> md)."""
    from psa.gromacs.workflow import make_workflow
    try:
        make_workflow(out_dir)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None


@gromacs_app.command("analyze-template")
def gromacs_analyze_template(
    system: str = typer.Option("polymer", "--system", "-s"),
    out: str = typer.Option("analysis.sh", "--out", "-o"),
) -> None:
    """Generate an analysis shell script template for a given system type."""
    from psa.gromacs.analysis_template import generate_analysis_template
    try:
        generate_analysis_template(system, out)
    except (OSError, PermissionError) as exc:
        typer.echo(f"Error: Could not write output: {exc}", err=True)
        raise typer.Exit(1) from None


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
@app.command("app")
def launch_app(
    port: int = typer.Option(8501, "--port", "-p"),
) -> None:
    """Launch the local Streamlit GUI."""
    import subprocess
    import sys
    from pathlib import Path
    app_path = Path(__file__).resolve().parent / "app" / "streamlit_app.py"
    if not app_path.exists():
        typer.echo(f"Error: Streamlit app not found at {app_path}", err=True)
        raise typer.Exit(1)
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path), "--server.port", str(port)], check=False)


# ---------------------------------------------------------------------------
# Version
# ---------------------------------------------------------------------------
@app.command("version")
def show_version() -> None:
    """Show version information."""
    typer.echo(f"polymer-sim v{__version__}")

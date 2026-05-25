"""File type detector for computational chemistry files.

Detects file types based on extension and content analysis.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class FileType(Enum):
    """Detected file types."""
    GAUSSIAN_INPUT = "gaussian_input"
    GAUSSIAN_OUTPUT = "gaussian_output"
    LAMMPS_INPUT = "lammps_input"
    LAMMPS_LOG = "lammps_log"
    GROMACS_MDP = "gromacs_mdp"
    HPC_SCRIPT = "hpc_script"
    UNKNOWN = "unknown"


class FileStatus(Enum):
    """File status for output files."""
    COMPLETED = "completed"
    FAILED = "failed"
    RUNNING = "running"
    UNKNOWN = "unknown"


@dataclass
class FileDetectionResult:
    """Result of file type detection."""
    filepath: Path
    file_type: FileType
    status: FileStatus = FileStatus.UNKNOWN
    summary: dict | None = None
    issues: list[str] | None = None
    recommended_actions: list[str] | None = None

    def __post_init__(self):
        if self.issues is None:
            self.issues = []
        if self.recommended_actions is None:
            self.recommended_actions = []
        if self.summary is None:
            self.summary = {}


# Content patterns for detection
PATTERNS = {
    "gaussian_route": re.compile(r"^#\s*[pnlt]?\s+", re.MULTILINE | re.IGNORECASE),
    "gaussian_charge_mult": re.compile(r"^\s*(-?\d+)\s+(\d+)\s*$", re.MULTILINE),
    "gaussian_scf_done": re.compile(r"SCF Done:\s+E\([^)]+\)\s*=", re.IGNORECASE),
    "gaussian_header": re.compile(r"Entering Gaussian System|Gaussian\s+\d+", re.IGNORECASE),
    "gaussian_normal_term": re.compile(r"Normal termination of Gaussian", re.IGNORECASE),
    "gaussian_error": re.compile(r"Error termination|l9999|l502|l103|l301|l602", re.IGNORECASE),
    "lammps_header": re.compile(r"LAMMPS\s*\(", re.IGNORECASE),
    "lammps_input_commands": re.compile(r"^\s*(units|atom_style|boundary|read_data|pair_style)\s+", re.MULTILINE),
    "lammps_normal_term": re.compile(r"Normal termination", re.IGNORECASE),
    "lammps_lost_atoms": re.compile(r"Lost atoms", re.IGNORECASE),
    "lammps_bond_missing": re.compile(r"Bond/angle/dihedral atoms missing", re.IGNORECASE),
    "gromacs_mdp_directive": re.compile(r"^(dt|nsteps|nstxout|tcoupl|pcoupl)\s*=", re.MULTILINE),
    "slurm_directive": re.compile(r"^#SBATCH", re.MULTILINE),
    "pbs_directive": re.compile(r"^#PBS", re.MULTILINE),
    "hpc_common": re.compile(r"(mpirun|srun|qsub|module load|gaussian|lammps|gromacs)", re.IGNORECASE),
}


def detect_file_type(filepath: Path) -> FileDetectionResult:
    """Detect the type and status of a computational chemistry file.

    Args:
        filepath: Path to the file to analyze.

    Returns:
        FileDetectionResult with detected type, status, and metadata.
    """
    result = FileDetectionResult(filepath=filepath, file_type=FileType.UNKNOWN)

    if not filepath.is_file():
        result.issues.append(f"File not found: {filepath}")
        return result

    # Try to read file content
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        result.issues.append(f"Cannot read file: {e}")
        return result

    # Get extension
    ext = filepath.suffix.lower()

    # Detection logic
    if ext in (".gjf", ".com"):
        result.file_type = FileType.GAUSSIAN_INPUT
        _analyze_gaussian_input(content, result)
    elif ext in (".log", ".out"):
        # Could be Gaussian output or LAMMPS log
        if _is_gaussian_output(content):
            result.file_type = FileType.GAUSSIAN_OUTPUT
            _analyze_gaussian_output(content, result)
        elif _is_lammps_log(content):
            result.file_type = FileType.LAMMPS_LOG
            _analyze_lammps_log(content, result)
        else:
            result.file_type = FileType.UNKNOWN
    elif ext == ".in":
        if _is_lammps_input(content):
            result.file_type = FileType.LAMMPS_INPUT
            _analyze_lammps_input(content, result)
        else:
            result.file_type = FileType.UNKNOWN
    elif ext == ".mdp":
        result.file_type = FileType.GROMACS_MDP
        _analyze_gromacs_mdp(content, result)
    elif ext in (".sh", ".slurm", ".pbs"):
        if _is_hpc_script(content):
            result.file_type = FileType.HPC_SCRIPT
            _analyze_hpc_script(content, result)
        else:
            result.file_type = FileType.UNKNOWN
    else:
        # Try content-based detection for unknown extensions
        result.file_type = _detect_by_content(content, result)

    return result


def detect_folder(folder_path: Path, recursive: bool = True) -> list[FileDetectionResult]:
    """Detect all computational chemistry files in a folder.

    Args:
        folder_path: Path to the folder to scan.
        recursive: If True, scan subdirectories recursively.

    Returns:
        List of FileDetectionResult for each detected file.
    """
    results: list[FileDetectionResult] = []

    if not folder_path.is_dir():
        results.append(FileDetectionResult(
            filepath=folder_path,
            file_type=FileType.UNKNOWN,
            issues=[f"Not a directory: {folder_path}"]
        ))
        return results

    # Define patterns to search for
    patterns = [
        "*.gjf", "*.com",           # Gaussian input
        "*.log", "*.out",           # Gaussian/LAMMPS output
        "*.in",                     # LAMMPS input
        "*.mdp",                    # GROMACS MDP
        "*.sh", "*.slurm", "*.pbs", # HPC scripts
    ]

    # Collect files
    files_to_scan: list[Path] = []
    for pattern in patterns:
        if recursive:
            files_to_scan.extend(folder_path.rglob(pattern))
        else:
            files_to_scan.extend(folder_path.glob(pattern))

    # Detect each file
    for filepath in sorted(set(files_to_scan)):
        result = detect_file_type(filepath)
        results.append(result)

    return results


def _is_gaussian_output(content: str) -> bool:
    """Check if content looks like Gaussian output."""
    return bool(PATTERNS["gaussian_scf_done"].search(content) or
                PATTERNS["gaussian_normal_term"].search(content) or
                PATTERNS["gaussian_error"].search(content) or
                PATTERNS["gaussian_header"].search(content))


def _is_gaussian_input(content: str) -> bool:
    """Check if content looks like Gaussian input."""
    return bool(PATTERNS["gaussian_route"].search(content) and
                PATTERNS["gaussian_charge_mult"].search(content))


def _is_lammps_log(content: str) -> bool:
    """Check if content looks like LAMMPS log."""
    return bool(PATTERNS["lammps_header"].search(content) or
                PATTERNS["lammps_normal_term"].search(content))


def _is_lammps_input(content: str) -> bool:
    """Check if content looks like LAMMPS input."""
    return bool(PATTERNS["lammps_input_commands"].search(content))


def _is_hpc_script(content: str) -> bool:
    """Check if content looks like HPC submission script."""
    return bool(PATTERNS["slurm_directive"].search(content) or
                PATTERNS["pbs_directive"].search(content) or
                PATTERNS["hpc_common"].search(content))


def _detect_by_content(content: str, result: FileDetectionResult) -> FileType:
    """Try to detect file type by content analysis."""
    if _is_gaussian_output(content):
        result.file_type = FileType.GAUSSIAN_OUTPUT
        _analyze_gaussian_output(content, result)
    elif _is_gaussian_input(content):
        result.file_type = FileType.GAUSSIAN_INPUT
        _analyze_gaussian_input(content, result)
    elif _is_lammps_log(content):
        result.file_type = FileType.LAMMPS_LOG
        _analyze_lammps_log(content, result)
    elif PATTERNS["gromacs_mdp_directive"].search(content):
        result.file_type = FileType.GROMACS_MDP
        _analyze_gromacs_mdp(content, result)
    elif _is_hpc_script(content):
        result.file_type = FileType.HPC_SCRIPT
        _analyze_hpc_script(content, result)

    return result.file_type


def _analyze_gaussian_input(content: str, result: FileDetectionResult) -> None:
    """Analyze Gaussian input file."""
    # Extract route section
    route_match = PATTERNS["gaussian_route"].search(content)
    if route_match:
        result.summary["route"] = route_match.group(0).strip()

    # Check for charge/multiplicity
    charge_mult = re.search(r"^\s*(-?\d+)\s+(\d+)\s*$", content, re.MULTILINE)
    if charge_mult:
        result.summary["charge"] = int(charge_mult.group(1))
        result.summary["multiplicity"] = int(charge_mult.group(2))

    # Check for common issues
    if "%mem" not in content.lower():
        result.issues.append("No %mem specification")
    if "%nproc" not in content.lower():
        result.issues.append("No %nproc specification")

    result.recommended_actions.append("Check input file with Gaussian checker")


def _analyze_gaussian_output(content: str, result: FileDetectionResult) -> None:
    """Analyze Gaussian output file."""
    # Check termination status
    if PATTERNS["gaussian_normal_term"].search(content):
        result.status = FileStatus.COMPLETED
    elif PATTERNS["gaussian_error"].search(content):
        result.status = FileStatus.FAILED

    # Extract SCF energy
    scf_match = re.search(r"SCF Done:\s+E\([^)]+\)\s*=\s*([-\d.]+)", content)
    if scf_match:
        result.summary["scf_energy"] = float(scf_match.group(1))

    # Extract ZPE
    zpe_match = re.search(r"Zero-point correction=\s*([-\d.]+)", content)
    if zpe_match:
        result.summary["zpe"] = float(zpe_match.group(1))

    # Extract Gibbs free energy
    gibbs_match = re.search(r"Sum of electronic and thermal Free Energies=\s*([-\d.]+)", content)
    if gibbs_match:
        result.summary["gibbs_energy"] = float(gibbs_match.group(1))

    # Check for errors
    for pattern_name in ["gaussian_error"]:
        if PATTERNS[pattern_name].search(content):
            result.issues.append("Error detected in output")

    # Add recommended actions
    if result.status == FileStatus.COMPLETED:
        result.recommended_actions.append("Parse full output for detailed results")
        result.recommended_actions.append("Generate restart file if needed")
    elif result.status == FileStatus.FAILED:
        result.recommended_actions.append("Check error details and fix input")


def _analyze_lammps_log(content: str, result: FileDetectionResult) -> None:
    """Analyze LAMMPS log file."""
    # Check termination status
    if PATTERNS["lammps_normal_term"].search(content):
        result.status = FileStatus.COMPLETED
    else:
        result.status = FileStatus.UNKNOWN

    # Check for issues
    if PATTERNS["lammps_lost_atoms"].search(content):
        result.issues.append("Lost atoms detected")
        result.status = FileStatus.FAILED

    if PATTERNS["lammps_bond_missing"].search(content):
        result.issues.append("Bond/angle/dihedral atoms missing")
        result.status = FileStatus.FAILED

    # Add recommended actions
    if result.status == FileStatus.COMPLETED:
        result.recommended_actions.append("Parse log for thermodynamic data")
    else:
        result.recommended_actions.append("Check for simulation issues")


def _analyze_lammps_input(content: str, result: FileDetectionResult) -> None:
    """Analyze LAMMPS input file."""
    # Extract simulation type from comments or keywords
    if "tensile" in content.lower():
        result.summary["simulation_type"] = "tensile test"
    elif "minimize" in content.lower():
        result.summary["simulation_type"] = "minimization"
    elif "npt" in content.lower():
        result.summary["simulation_type"] = "NPT equilibration"

    result.recommended_actions.append("Verify input parameters")


def _analyze_gromacs_mdp(content: str, result: FileDetectionResult) -> None:
    """Analyze GROMACS MDP file."""
    # Determine stage from parameters
    if "em" in content.lower() or "minimizer" in content.lower():
        result.summary["stage"] = "energy minimization"
    elif "nvt" in content.lower():
        result.summary["stage"] = "NVT equilibration"
    elif "npt" in content.lower():
        result.summary["stage"] = "NPT equilibration"
    elif "md" in content.lower():
        result.summary["stage"] = "production MD"

    # Extract key parameters
    # Look for dt or emstep (energy minimization step size)
    dt_match = re.search(r"^\s*(?:dt|emstep)\s*=\s*([^\s;]+)", content, re.MULTILINE)
    if dt_match:
        result.summary["dt"] = dt_match.group(1)

    nsteps_match = re.search(r"^\s*nsteps\s*=\s*(\d+)", content, re.MULTILINE)
    if nsteps_match:
        result.summary["nsteps"] = int(nsteps_match.group(1))

    result.recommended_actions.append("Verify MDP parameters for your system")


def _analyze_hpc_script(content: str, result: FileDetectionResult) -> None:
    """Analyze HPC submission script."""
    # Detect scheduler
    if PATTERNS["slurm_directive"].search(content):
        result.summary["scheduler"] = "SLURM"
    elif PATTERNS["pbs_directive"].search(content):
        result.summary["scheduler"] = "PBS"

    # Detect software
    if "gaussian" in content.lower() or "g16" in content.lower():
        result.summary["software"] = "Gaussian"
    elif "lammps" in content.lower() or "lmp" in content.lower():
        result.summary["software"] = "LAMMPS"
    elif "gromacs" in content.lower() or "gmx" in content.lower():
        result.summary["software"] = "GROMACS"

    # Extract resource requests
    nproc_match = re.search(r"#SBATCH.*--ntasks=(\d+)", content)
    if nproc_match:
        result.summary["nproc"] = int(nproc_match.group(1))

    mem_match = re.search(r"#SBATCH.*--mem=(\w+)", content)
    if mem_match:
        result.summary["memory"] = mem_match.group(1)

    result.recommended_actions.append("Verify resource requirements")


def get_file_type_label(file_type: FileType) -> str:
    """Get human-readable label for file type."""
    labels = {
        FileType.GAUSSIAN_INPUT: "Gaussian Input",
        FileType.GAUSSIAN_OUTPUT: "Gaussian Output",
        FileType.LAMMPS_INPUT: "LAMMPS Input",
        FileType.LAMMPS_LOG: "LAMMPS Log",
        FileType.GROMACS_MDP: "GROMACS MDP",
        FileType.HPC_SCRIPT: "HPC Script",
        FileType.UNKNOWN: "Unknown",
    }
    return labels.get(file_type, "Unknown")


def get_status_label(status: FileStatus) -> str:
    """Get human-readable label for status."""
    labels = {
        FileStatus.COMPLETED: "Completed",
        FileStatus.FAILED: "Failed",
        FileStatus.RUNNING: "Running",
        FileStatus.UNKNOWN: "Unknown",
    }
    return labels.get(status, "Unknown")


def get_status_color(status: FileStatus) -> str:
    """Get color for status display."""
    colors = {
        FileStatus.COMPLETED: "green",
        FileStatus.FAILED: "red",
        FileStatus.RUNNING: "blue",
        FileStatus.UNKNOWN: "gray",
    }
    return colors.get(status, "gray")

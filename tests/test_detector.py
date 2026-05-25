"""Tests for file type detector module."""

from __future__ import annotations

import pytest

from psa.app.detector import (
    FileDetectionResult,
    FileStatus,
    FileType,
    detect_file_type,
    detect_folder,
    get_file_type_label,
    get_status_color,
    get_status_label,
)


class TestFileTypeDetection:
    """Test file type detection based on extension and content."""

    def test_gaussian_input_gjf(self, tmp_dir):
        """Test detection of Gaussian .gjf input files."""
        content = """\
%nproc=16
%mem=16GB
# HF/6-31G(d) Opt Freq

Test water optimization

0 1
O    0.000000    0.000000    0.117370
H    0.000000    0.757160   -0.469480
H    0.000000   -0.757160   -0.469480
"""
        gjf_path = tmp_dir / "test.gjf"
        gjf_path.write_text(content)

        result = detect_file_type(gjf_path)

        assert result.file_type == FileType.GAUSSIAN_INPUT
        assert result.filepath == gjf_path
        assert "route" in result.summary
        assert "charge" in result.summary
        assert result.summary["charge"] == 0
        assert result.summary["multiplicity"] == 1

    def test_gaussian_input_com(self, tmp_dir):
        """Test detection of Gaussian .com input files."""
        content = """\
#B3LYP/6-31G* Opt

Test

0 1
C    0.000000    0.000000    0.000000
"""
        com_path = tmp_dir / "test.com"
        com_path.write_text(content)

        result = detect_file_type(com_path)

        assert result.file_type == FileType.GAUSSIAN_INPUT

    def test_gaussian_output_completed(self, tmp_dir):
        """Test detection of completed Gaussian output."""
        content = """\
Entering Gaussian System, Link 0=g16
%chk=test.chk
# HF/6-31G(d) Opt Freq

Test job
---------------------------------------------------------------------

SCF Done:  E(RHF) =   -74.96509854     A.U. after    12 cycles

Zero-point correction=                           0.021389
Sum of electronic and thermal Free Energies=   -74.950602

Normal termination of Gaussian 16
"""
        log_path = tmp_dir / "test.log"
        log_path.write_text(content)

        result = detect_file_type(log_path)

        assert result.file_type == FileType.GAUSSIAN_OUTPUT
        assert result.status == FileStatus.COMPLETED
        assert result.summary["scf_energy"] == pytest.approx(-74.96509854, abs=1e-6)
        assert result.summary["gibbs_energy"] == pytest.approx(-74.950602, abs=1e-6)

    def test_gaussian_output_failed(self, tmp_dir):
        """Test detection of failed Gaussian output."""
        content = """\
Entering Gaussian System
# HF/6-31G(d)

Test job
---------------------------------------------------------------------

l9999: Optimization failed

Error termination via Lnk1e7
"""
        log_path = tmp_dir / "test.log"
        log_path.write_text(content)

        result = detect_file_type(log_path)

        assert result.file_type == FileType.GAUSSIAN_OUTPUT
        assert result.status == FileStatus.FAILED
        assert len(result.issues) > 0

    def test_lammps_log_completed(self, tmp_dir):
        """Test detection of completed LAMMPS log."""
        content = """\
LAMMPS (15 Jun 2023)
 ...
Step Temp Press PotEng KinEng TotEng Density
       0          300            1        -1000         500        -500       1.0
     100          299          1.01        -1001         499        -502       1.0
 Loop time of 12.345 on 1 procs

 Normal termination
"""
        log_path = tmp_dir / "log.lammps"
        log_path.write_text(content)

        result = detect_file_type(log_path)

        assert result.file_type == FileType.LAMMPS_LOG
        assert result.status == FileStatus.COMPLETED

    def test_lammps_log_lost_atoms(self, tmp_dir):
        """Test detection of LAMMPS log with lost atoms."""
        content = """\
LAMMPS (15 Jun 2023)
 ...
Lost atoms
"""
        log_path = tmp_dir / "log.lammps"
        log_path.write_text(content)

        result = detect_file_type(log_path)

        assert result.file_type == FileType.LAMMPS_LOG
        assert result.status == FileStatus.FAILED
        assert any("Lost atoms" in issue for issue in result.issues)

    def test_lammps_input(self, tmp_dir):
        """Test detection of LAMMPS input files."""
        content = """\
# LAMMPS input file for tensile test
units           real
atom_style      atomic
boundary        p p p

read_data       data.polymer

pair_style      lj/cut 10.0
pair_coeff      1 1 0.5 3.0

minimize        1.0e-4 1.0e-6 1000 10000

timestep        1.0
fix             1 all npt temp 300.0 300.0 100.0 iso 1.0 1.0 1000.0
run             10000
"""
        in_path = tmp_dir / "tensile.in"
        in_path.write_text(content)

        result = detect_file_type(in_path)

        assert result.file_type == FileType.LAMMPS_INPUT
        assert result.summary.get("simulation_type") == "tensile test"

    def test_gromacs_mdp(self, tmp_dir):
        """Test detection of GROMACS MDP files."""
        content = """\
; Energy minimization parameters
integrator  = steep
emtol       = 1000.0
emstep      = 0.01
nsteps      = 50000

; Neighbor searching
cutoff-scheme = Verlet
ns_type      = grid
nstlist      = 10
rcoulomb     = 1.0
rvdw         = 1.0
"""
        mdp_path = tmp_dir / "em.mdp"
        mdp_path.write_text(content)

        result = detect_file_type(mdp_path)

        assert result.file_type == FileType.GROMACS_MDP
        assert result.summary.get("dt") == "0.01"
        assert result.summary.get("nsteps") == 50000

    def test_hpc_script_slurm(self, tmp_dir):
        """Test detection of SLURM submission scripts."""
        content = """\
#!/bin/bash
#SBATCH --job-name=test_job
#SBATCH --ntasks=16
#SBATCH --mem=32G
#SBATCH --time=48:00:00

module load gaussian/16

g16 < job.gjf > job.log
"""
        slurm_path = tmp_dir / "submit.slurm"
        slurm_path.write_text(content)

        result = detect_file_type(slurm_path)

        assert result.file_type == FileType.HPC_SCRIPT
        assert result.summary.get("scheduler") == "SLURM"
        assert result.summary.get("software") == "Gaussian"
        assert result.summary.get("nproc") == 16
        assert result.summary.get("memory") == "32G"

    def test_hpc_script_pbs(self, tmp_dir):
        """Test detection of PBS submission scripts."""
        content = """\
#!/bin/bash
#PBS -N test_job
#PBS -l nodes=1:ppn=16
#PBS -l mem=32gb
#PBS -l walltime=48:00:00

module load gaussian

g16 < job.gjf > job.log
"""
        pbs_path = tmp_dir / "submit.pbs"
        pbs_path.write_text(content)

        result = detect_file_type(pbs_path)

        assert result.file_type == FileType.HPC_SCRIPT
        assert result.summary.get("scheduler") == "PBS"
        assert result.summary.get("software") == "Gaussian"

    def test_unknown_extension_with_gaussian_content(self, tmp_dir):
        """Test detection of files with unknown extension but Gaussian content."""
        content = """\
SCF Done:  E(RHF) =   -74.96509854     A.U. after    12 cycles
Normal termination of Gaussian 16
"""
        txt_path = tmp_dir / "output.txt"
        txt_path.write_text(content)

        result = detect_file_type(txt_path)

        assert result.file_type == FileType.GAUSSIAN_OUTPUT
        assert result.status == FileStatus.COMPLETED

    def test_unknown_extension_with_gaussian_input_content(self, tmp_dir):
        """Test content-based detection of Gaussian input with an unknown extension."""
        content = """\
# HF/6-31G(d) Opt

Water

0 1
O 0 0 0
H 0 0 1
H 0 1 0
"""
        txt_path = tmp_dir / "input.txt"
        txt_path.write_text(content)

        result = detect_file_type(txt_path)

        assert result.file_type == FileType.GAUSSIAN_INPUT
        assert result.summary["charge"] == 0
        assert result.summary["multiplicity"] == 1

    def test_unknown_file(self, tmp_dir):
        """Test detection of completely unknown files."""
        content = """\
This is just a random text file with no computational chemistry content.
"""
        txt_path = tmp_dir / "random.txt"
        txt_path.write_text(content)

        result = detect_file_type(txt_path)

        assert result.file_type == FileType.UNKNOWN


class TestFolderDetection:
    """Test folder scanning and detection."""

    def test_detect_folder_simple(self, tmp_dir):
        """Test detection of files in a simple folder."""
        # Create test files
        gjf_path = tmp_dir / "input.gjf"
        gjf_path.write_text("# HF/6-31G\n\n0 1\nO 0 0 0\n")

        log_path = tmp_dir / "output.log"
        log_path.write_text("Normal termination of Gaussian 16\n")

        results = detect_folder(tmp_dir, recursive=False)

        assert len(results) == 2
        types = [r.file_type for r in results]
        assert FileType.GAUSSIAN_INPUT in types
        assert FileType.GAUSSIAN_OUTPUT in types

    def test_detect_folder_recursive(self, tmp_dir):
        """Test recursive folder scanning."""
        # Create subdirectory
        sub_dir = tmp_dir / "subdir"
        sub_dir.mkdir()

        # Create files in root and subdirectory
        (tmp_dir / "input.gjf").write_text("# HF/6-31G\n\n0 1\nO 0 0 0\n")
        (sub_dir / "output.log").write_text("Normal termination of Gaussian 16\n")

        results = detect_folder(tmp_dir, recursive=True)

        assert len(results) == 2
        paths = [r.filepath for r in results]
        assert any("input.gjf" in str(p) for p in paths)
        assert any("output.log" in str(p) for p in paths)

    def test_detect_folder_nonexistent(self, tmp_dir):
        """Test detection with non-existent folder."""
        fake_path = tmp_dir / "nonexistent"
        results = detect_folder(fake_path)

        assert len(results) == 1
        assert results[0].file_type == FileType.UNKNOWN
        assert len(results[0].issues) > 0

    def test_detect_folder_empty(self, tmp_dir):
        """Test detection of empty folder."""
        results = detect_folder(tmp_dir, recursive=False)

        assert len(results) == 0


class TestFileDetectionResult:
    """Test FileDetectionResult dataclass."""

    def test_default_values(self, tmp_dir):
        """Test default values in FileDetectionResult."""
        path = tmp_dir / "test.txt"
        path.write_text("test")

        result = FileDetectionResult(filepath=path, file_type=FileType.UNKNOWN)

        assert result.status == FileStatus.UNKNOWN
        assert result.summary == {}
        assert result.issues == []
        assert result.recommended_actions == []


class TestHelperFunctions:
    """Test helper functions for labels and colors."""

    def test_get_file_type_label(self):
        """Test file type label generation."""
        assert get_file_type_label(FileType.GAUSSIAN_INPUT) == "Gaussian Input"
        assert get_file_type_label(FileType.GAUSSIAN_OUTPUT) == "Gaussian Output"
        assert get_file_type_label(FileType.LAMMPS_INPUT) == "LAMMPS Input"
        assert get_file_type_label(FileType.LAMMPS_LOG) == "LAMMPS Log"
        assert get_file_type_label(FileType.GROMACS_MDP) == "GROMACS MDP"
        assert get_file_type_label(FileType.HPC_SCRIPT) == "HPC Script"
        assert get_file_type_label(FileType.UNKNOWN) == "Unknown"

    def test_get_status_label(self):
        """Test status label generation."""
        assert get_status_label(FileStatus.COMPLETED) == "Completed"
        assert get_status_label(FileStatus.FAILED) == "Failed"
        assert get_status_label(FileStatus.RUNNING) == "Running"
        assert get_status_label(FileStatus.UNKNOWN) == "Unknown"

    def test_get_status_color(self):
        """Test status color generation."""
        assert get_status_color(FileStatus.COMPLETED) == "green"
        assert get_status_color(FileStatus.FAILED) == "red"
        assert get_status_color(FileStatus.RUNNING) == "blue"
        assert get_status_color(FileStatus.UNKNOWN) == "gray"


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_nonexistent_file(self, tmp_dir):
        """Test detection of non-existent file."""
        fake_path = tmp_dir / "nonexistent.gjf"
        result = detect_file_type(fake_path)

        assert result.file_type == FileType.UNKNOWN
        assert len(result.issues) > 0

    def test_empty_file(self, tmp_dir):
        """Test detection of empty file."""
        empty_path = tmp_dir / "empty.log"
        empty_path.write_text("")

        result = detect_file_type(empty_path)

        assert result.file_type == FileType.UNKNOWN

    def test_binary_file(self, tmp_dir):
        """Test detection of binary file."""
        binary_path = tmp_dir / "binary.log"
        binary_path.write_bytes(b"\x00\x01\x02\x03\x04\x05")

        result = detect_file_type(binary_path)

        # Should handle gracefully
        assert result.file_type in (FileType.GAUSSIAN_OUTPUT, FileType.UNKNOWN)

    def test_gaussian_input_missing_mem(self, tmp_dir):
        """Test detection of Gaussian input without %mem."""
        content = """\
%nproc=16
# HF/6-31G

Test

0 1
O 0 0 0
"""
        gjf_path = tmp_dir / "test.gjf"
        gjf_path.write_text(content)

        result = detect_file_type(gjf_path)

        assert result.file_type == FileType.GAUSSIAN_INPUT
        assert any("mem" in issue.lower() for issue in result.issues)

    def test_gaussian_input_missing_nproc(self, tmp_dir):
        """Test detection of Gaussian input without %nproc."""
        content = """\
%mem=16GB
# HF/6-31G

Test

0 1
O 0 0 0
"""
        gjf_path = tmp_dir / "test.gjf"
        gjf_path.write_text(content)

        result = detect_file_type(gjf_path)

        assert result.file_type == FileType.GAUSSIAN_INPUT
        assert any("nproc" in issue.lower() for issue in result.issues)

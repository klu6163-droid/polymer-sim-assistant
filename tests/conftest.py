"""Shared test fixtures."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_dir():
    """Provide a temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def sample_xyz(tmp_dir):
    """Create a sample .xyz file."""
    content = """\
5
Water molecule
O    0.000000    0.000000    0.117370
H    0.000000    0.757160   -0.469480
H    0.000000   -0.757160   -0.469480
C    1.500000    0.000000    0.000000
H    2.000000    0.500000    0.000000
"""
    xyz_path = tmp_dir / "test.xyz"
    xyz_path.write_text(content)
    return str(xyz_path)


@pytest.fixture
def sample_gjf(tmp_dir):
    """Create a sample Gaussian input file."""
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
    return str(gjf_path)


@pytest.fixture
def sample_log(tmp_dir):
    """Create a sample Gaussian log file."""
    content = """\
 Entering Gaussian System, Link 0=g16
 %chk=test.chk
 %mem=16GB
 %nproc=16
 # HF/6-31G(d) Opt Freq

 Test job
 ---------------------------------------------------------------------
 Stationary point found.

                          Standard orientation
 ---------------------------------------------------------------------
 Center     Atomic      Atomic             Coordinates (Angstroms)
 Number     Number       Type             X           Y           Z
 ---------------------------------------------------------------------
      1          8           0        0.000000    0.000000    0.117370
      2          1           0        0.000000    0.757160   -0.469480
      3          1           0        0.000000   -0.757160   -0.469480
 ---------------------------------------------------------------------

 SCF Done:  E(RHF) =   -74.96509854     A.U. after    12 cycles

                          Harmonic frequencies (cm**-1), IR intensities (KM/Mole):

      1         2         3         4         5         6         7         8         9
 Freq --  1599.43  3825.28  3926.54
 IR Int --   68.391  4.852    54.987

 Zero-point correction=                           0.021389
 Thermal correction to Energy=                    0.024245
 Thermal correction to Gibbs Free Energy=         0.014496
 Sum of electronic and zero-point Energies=     -74.943709
 Sum of electronic and thermal Free Energies=   -74.950602

 Normal termination of Gaussian 16
"""
    log_path = tmp_dir / "test.log"
    log_path.write_text(content)
    return str(log_path)


@pytest.fixture
def sample_lammps_log(tmp_dir):
    """Create a sample LAMMPS log file."""
    content = """\
 LAMMPS (15 Jun 2023)
 ...
 Step Temp Press PotEng KinEng TotEng Density
        0          300            1        -1000         500        -500       1.0
      100          299          1.01        -1001         499        -502       1.0
      200          301          0.99        -999         501        -498       1.0
 Loop time of 12.345 on 1 procs

 Total wall time: 0:00:12
 Normal termination
"""
    log_path = tmp_dir / "log.lammps"
    log_path.write_text(content)
    return str(log_path)


@pytest.fixture
def sample_hpc_output(tmp_dir):
    """Create sample HPC output files."""
    # Completed job
    job_dir = tmp_dir / "job1"
    job_dir.mkdir()
    (job_dir / "output.log").write_text("Normal termination of Gaussian 16\n")

    # Failed job
    job_dir2 = tmp_dir / "job2"
    job_dir2.mkdir()
    (job_dir2 / "output.log").write_text("Error: segfault occurred\n")

    return str(tmp_dir)

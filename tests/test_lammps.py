"""Tests for LAMMPS modules."""

from __future__ import annotations

from pathlib import Path

from psa.lammps.input_gen import make_minimization, make_npt_equil, make_tensile, make_tg_scan
from psa.lammps.output_parser import parse_log


class TestInputGen:
    def test_make_tensile(self, tmp_dir):
        out = str(tmp_dir / "tensile.in")
        result = make_tensile(out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "tensile" in content.lower() or "deform" in content.lower()

    def test_make_tg_scan(self, tmp_dir):
        out = str(tmp_dir / "tg.in")
        result = make_tg_scan(out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "npt" in content.lower() or "temp" in content.lower()

    def test_make_minimization(self, tmp_dir):
        out = str(tmp_dir / "min.in")
        result = make_minimization(out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "minimize" in content.lower()

    def test_make_npt_equil(self, tmp_dir):
        out = str(tmp_dir / "npt.in")
        result = make_npt_equil(out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "npt" in content.lower()


class TestOutputParser:
    def test_parse_log_basic(self, sample_lammps_log):
        result = parse_log(sample_lammps_log, verbose=False)
        assert result["normal_termination"] is True
        assert len(result["thermo_data"]) > 0

    def test_parse_log_lost_atoms(self, tmp_dir):
        log = tmp_dir / "log.lammps"
        log.write_text("Lost atoms\nStep Temp\n100 300\nLoop time of 1.0 on 1 procs\n")
        result = parse_log(str(log), verbose=False)
        assert "lost_atoms" in result["issues"]

    def test_parse_log_bond_missing(self, tmp_dir):
        log = tmp_dir / "log.lammps"
        log.write_text("Bond/angle/dihedral atoms missing at step 100\nLoop time of 1.0 on 1 procs\n")
        result = parse_log(str(log), verbose=False)
        assert "bond_atoms_missing" in result["issues"]

    def test_parse_log_no_termination(self, tmp_dir):
        log = tmp_dir / "log.lammps"
        log.write_text("Step Temp\n100 300\n")
        result = parse_log(str(log), verbose=False)
        assert result["normal_termination"] is False

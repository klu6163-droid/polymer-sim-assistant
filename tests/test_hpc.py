"""Tests for HPC modules."""

from __future__ import annotations

from pathlib import Path

from psa.hpc.advisor import advise_on_status
from psa.hpc.generator import make_submit_script
from psa.hpc.scanner import scan_output


class TestGenerator:
    def test_make_slurm_gaussian(self, tmp_dir):
        out = str(tmp_dir / "submit.slurm")
        result = make_submit_script(
            software="gaussian", scheduler="slurm",
            job_name="test_job", input_file="test.gjf",
            nproc=16, mem="32GB", time="48:00:00", out=out,
        )
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "#SBATCH" in content
        assert "test_job" in content
        assert "g16" in content
        assert "GAUSS_SCRDIR" in content
        assert "GAUSS ScrDir" not in content

    def test_make_pbs_gaussian(self, tmp_dir):
        out = str(tmp_dir / "submit.pbs")
        result = make_submit_script(
            software="gaussian", scheduler="pbs",
            job_name="test_job", input_file="test.gjf",
            out=out,
        )
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "#PBS" in content

    def test_make_slurm_lammps(self, tmp_dir):
        out = str(tmp_dir / "submit.slurm")
        result = make_submit_script(
            software="lammps", scheduler="slurm",
            job_name="lammps_job", input_file="in.tensile",
            out=out,
        )
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "lmp_mpi" in content

    def test_make_unknown(self, tmp_dir):
        result = make_submit_script(
            software="unknown", scheduler="slurm",
            out=str(tmp_dir / "x.slurm"),
        )
        assert result == ""

    def test_make_slurm_custom_module(self, tmp_dir):
        out = str(tmp_dir / "submit.slurm")
        result = make_submit_script(
            software="gaussian", scheduler="slurm",
            job_name="test_job", input_file="test.gjf",
            out=out, module_name="gaussian/16.A",
        )
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "module load gaussian/16.A" in content

    def test_make_slurm_custom_scratch(self, tmp_dir):
        out = str(tmp_dir / "submit.slurm")
        result = make_submit_script(
            software="gaussian", scheduler="slurm",
            job_name="test_job", input_file="test.gjf",
            out=out, scratch_path="/tmp/gauss_scratch",
        )
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "/tmp/gauss_scratch" in content


class TestScanner:
    def test_scan_output(self, sample_hpc_output):
        results = scan_output(sample_hpc_output)
        assert len(results) > 0

    def test_scan_empty(self, tmp_dir):
        results = scan_output(str(tmp_dir))
        assert len(results) == 0


class TestAdvisor:
    def test_advise_completed(self):
        advice = advise_on_status("completed")
        assert len(advice) > 0

    def test_advise_failed(self):
        advice = advise_on_status("failed")
        assert len(advice) > 0

    def test_advise_timeout(self):
        advice = advise_on_status("timeout")
        assert any("time" in a.lower() for a in advice)

    def test_advise_oom(self):
        advice = advise_on_status("oom")
        assert any("mem" in a.lower() for a in advice)

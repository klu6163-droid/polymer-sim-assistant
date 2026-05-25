"""Tests for CLI entry point."""

from __future__ import annotations

from typer.testing import CliRunner

from psa.cli import app

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "polymer-sim" in result.output


def test_gaussian_check(sample_gjf):
    result = runner.invoke(app, ["gaussian", "check", sample_gjf])
    assert result.exit_code == 0


def test_gaussian_parse(sample_log):
    result = runner.invoke(app, ["gaussian", "parse", sample_log])
    assert result.exit_code == 0


def test_lammps_parse(sample_lammps_log):
    result = runner.invoke(app, ["lammps", "parse", sample_lammps_log])
    assert result.exit_code == 0


def test_gromacs_make_mdp(tmp_path):
    out = str(tmp_path / "em.mdp")
    result = runner.invoke(app, ["gromacs", "make-mdp", "em", "--out", out])
    assert result.exit_code == 0


def test_lammps_make_tensile(tmp_path):
    out = str(tmp_path / "tensile.in")
    result = runner.invoke(app, ["lammps", "make", "tensile", "--out", out])
    assert result.exit_code == 0


def test_hpc_make_submit(tmp_path):
    out = str(tmp_path / "submit.slurm")
    result = runner.invoke(app, [
        "hpc", "make-submit",
        "--software", "gaussian",
        "--scheduler", "slurm",
        "--job-name", "test",
        "--input", "test.gjf",
        "--out", out,
    ])
    assert result.exit_code == 0


def test_gaussian_make_interaction_cli_preserves_options(sample_xyz, tmp_path):
    out_prefix = str(tmp_path / "cli_interaction")
    result = runner.invoke(app, [
        "gaussian", "make", "interaction",
        "--complex", sample_xyz,
        "--fragment-a", sample_xyz,
        "--fragment-b", sample_xyz,
        "--method", "B3LYP",
        "--basis", "6-31G(d)",
        "--mem", "8GB",
        "--nproc", "4",
        "--out-prefix", out_prefix,
    ])

    assert result.exit_code == 0
    complex_file = tmp_path / "cli_interaction_complex.gjf"
    assert complex_file.exists()
    content = complex_file.read_text()
    assert "%mem=8GB" in content
    assert "%nproc=4" in content
    assert "# B3LYP/6-31G(d) SCF" in content
    assert "0 1" in content


class TestCLIErrorHandling:
    def test_check_missing_file(self):
        result = runner.invoke(app, ["gaussian", "check", "nonexistent.gjf"])
        assert result.exit_code == 1

    def test_parse_missing_file(self):
        result = runner.invoke(app, ["gaussian", "parse", "nonexistent.log"])
        assert result.exit_code == 1

    def test_analyze_folder_missing_dir(self):
        result = runner.invoke(app, ["gaussian", "analyze-folder", "/nonexistent/path"])
        assert result.exit_code == 1

    def test_batch_analyze_missing_dir(self):
        result = runner.invoke(app, ["gaussian", "batch-analyze", "/nonexistent/path"])
        assert result.exit_code == 1

    def test_restart_missing_file(self):
        result = runner.invoke(app, ["gaussian", "make-restart", "nonexistent.log"])
        assert result.exit_code == 1

    def test_standalone_missing_file(self):
        result = runner.invoke(app, ["gaussian", "make-standalone-from-log", "nonexistent.log"])
        assert result.exit_code == 1

    def test_irc_standalone_missing_file(self):
        result = runner.invoke(app, ["gaussian", "make", "irc-standalone", "--ts-log", "nonexistent.log"])
        assert result.exit_code == 1

    def test_opt_freq_missing_xyz(self):
        result = runner.invoke(app, ["gaussian", "make", "opt-freq", "--xyz", "nonexistent.xyz"])
        assert result.exit_code == 1

    def test_sp_missing_xyz(self):
        result = runner.invoke(app, ["gaussian", "make", "sp", "--xyz", "nonexistent.xyz"])
        assert result.exit_code == 1

    def test_interaction_missing_complex(self):
        result = runner.invoke(app, [
            "gaussian", "make", "interaction",
            "--complex", "nonexistent.xyz",
            "--fragment-a", "nonexistent.xyz",
            "--fragment-b", "nonexistent.xyz",
        ])
        assert result.exit_code == 1

    def test_hpc_scan_missing_dir(self):
        result = runner.invoke(app, ["hpc", "scan-output", "/nonexistent/path"])
        assert result.exit_code == 1

    def test_lammps_parse_missing_file(self):
        result = runner.invoke(app, ["lammps", "parse", "nonexistent.log"])
        assert result.exit_code == 1

    def test_gromacs_invalid_stage(self):
        result = runner.invoke(app, ["gromacs", "make-mdp", "invalid_stage"])
        assert result.exit_code == 1
        assert "Invalid stage" in result.output

    def test_make_restart_permission_error(self, sample_log, monkeypatch):
        def fake_write(*a, **kw):
            raise PermissionError("Access denied")
        import psa.gaussian.restart as mod
        monkeypatch.setattr(mod.Path, "write_text", fake_write)
        result = runner.invoke(app, ["gaussian", "make-restart", sample_log, "--out", "/tmp/x.gjf"])
        assert result.exit_code == 1
        assert "Error" in result.output

    def test_make_standalone_permission_error(self, sample_log, monkeypatch):
        def fake_write(*a, **kw):
            raise PermissionError("Access denied")
        import psa.gaussian.restart as mod
        monkeypatch.setattr(mod.Path, "write_text", fake_write)
        result = runner.invoke(app, ["gaussian", "make-standalone-from-log", sample_log, "--out", "/tmp/x.gjf"])
        assert result.exit_code == 1
        assert "Error" in result.output

    def test_lammps_tensile_permission_error(self, tmp_path, monkeypatch):
        def fake_write(*a, **kw):
            raise OSError("Read-only filesystem")
        import psa.lammps.input_gen as mod
        monkeypatch.setattr(mod.Path, "write_text", fake_write)
        result = runner.invoke(app, ["lammps", "make", "tensile", "--out", str(tmp_path / "x.in")])
        assert result.exit_code == 1
        assert "Error" in result.output

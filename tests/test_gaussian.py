"""Tests for Gaussian modules."""

from __future__ import annotations

from pathlib import Path

import pytest

from psa.gaussian.checker import check_input_file
from psa.gaussian.output_parser import GaussianLogData, parse_log


class TestChecker:
    def test_check_valid_gjf(self, sample_gjf):
        issues = check_input_file(sample_gjf)
        # Should have minimal issues for a well-formed file
        assert isinstance(issues, list)

    def test_check_nonexistent(self, tmp_dir):
        issues = check_input_file(str(tmp_dir / "nonexistent.gjf"))
        assert issues == []

    def test_check_wrong_extension(self, tmp_dir):
        f = tmp_dir / "test.xyz"
        f.write_text("# HF/6-31G\n\n0 1\nO 0 0 0\n")
        issues = check_input_file(str(f))
        assert any("extension" in i.lower() for i in issues)

    def test_check_no_route(self, tmp_dir):
        f = tmp_dir / "test.gjf"
        f.write_text("0 1\nO 0 0 0\n")
        issues = check_input_file(str(f))
        assert any("route" in i.lower() for i in issues)

    def test_check_no_charge_mult(self, tmp_dir):
        f = tmp_dir / "test.gjf"
        f.write_text("# HF/6-31G\n\nO 0 0 0\n")
        issues = check_input_file(str(f))
        assert any("charge" in i.lower() or "multiplicity" in i.lower() for i in issues)


class TestOutputParser:
    def test_parse_log_basic(self, sample_log):
        data = parse_log(sample_log, verbose=False)
        assert isinstance(data, GaussianLogData)
        assert data.normal_termination is True
        assert len(data.scf_energies) > 0
        assert data.scf_energies[-1] == pytest.approx(-74.96509854, abs=1e-6)

    def test_parse_log_zpe(self, sample_log):
        data = parse_log(sample_log, verbose=False)
        assert data.zpe is not None
        assert data.zpe == pytest.approx(0.021389, abs=1e-4)

    def test_parse_log_gibbs(self, sample_log):
        data = parse_log(sample_log, verbose=False)
        assert data.e_gibbs is not None
        assert data.e_gibbs == pytest.approx(-74.950602, abs=1e-4)

    def test_parse_log_frequencies(self, sample_log):
        data = parse_log(sample_log, verbose=False)
        assert len(data.frequencies) > 0
        assert all(isinstance(f, float) for f in data.frequencies)

    def test_parse_log_geometry(self, sample_log):
        data = parse_log(sample_log, verbose=False)
        assert len(data.last_geometry) > 0
        assert data.last_geometry[0][0] == "O"

    def test_parse_log_nonexistent(self, tmp_dir):
        data = parse_log(str(tmp_dir / "nonexistent.log"), verbose=False)
        assert data.scf_energies == []

    def test_parse_log_no_termination(self, tmp_dir):
        log = tmp_dir / "notermin.log"
        log.write_text("SCF Done: E(RHF) = -1.0\n")
        data = parse_log(str(log), verbose=False)
        assert data.normal_termination is False


class TestInputGen:
    def test_make_opt_freq(self, sample_xyz, tmp_dir):
        from psa.gaussian.input_gen import make_opt_freq
        out = str(tmp_dir / "out.gjf")
        result = make_opt_freq(sample_xyz, out=out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "Opt" in content
        assert "Freq" in content
        assert "0 1" in content

    def test_make_sp(self, sample_xyz, tmp_dir):
        from psa.gaussian.input_gen import make_sp
        out = str(tmp_dir / "out.gjf")
        result = make_sp(sample_xyz, out=out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "SCF" in content

    def test_make_interaction(self, sample_xyz, tmp_dir):
        from psa.gaussian.input_gen import make_interaction
        result = make_interaction(
            sample_xyz, sample_xyz, sample_xyz,
            out_prefix=str(tmp_dir / "test"),
        )
        assert len(result) == 3
        for f in result:
            assert Path(f).exists()

    def test_make_irc_standalone(self, sample_log, tmp_dir):
        from psa.gaussian.input_gen import make_irc_standalone
        out = str(tmp_dir / "irc.gjf")
        result = make_irc_standalone(sample_log, out=out)
        assert result, "Should return a file path"
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "IRC" in content


class TestRestart:
    def test_make_restart_route_is_not_duplicated(self, sample_log, tmp_dir):
        from psa.gaussian.restart import make_restart
        out = str(tmp_dir / "restart.gjf")
        result = make_restart(sample_log, out=out)
        assert result, "Should return a file path"
        content = Path(result).read_text()
        assert "# # " not in content
        assert "# HF/6-31G(d) Opt Freq" in content

    def test_make_standalone_from_log(self, sample_log, tmp_dir):
        from psa.gaussian.restart import make_standalone_from_log
        out = str(tmp_dir / "standalone.gjf")
        result = make_standalone_from_log(sample_log, out=out)
        assert result, "Should return a file path"
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "O" in content  # Should contain atom symbols
        assert "# # " not in content
        assert " Opt " not in content

    def test_route_continuation_merged(self, tmp_dir):
        """Route keyword split across lines should be re-joined."""
        from psa.gaussian.restart import _extract_route_from_log
        # Simulate a Gaussian log with a split route keyword
        log_content = """\
 Entry 1
 ---------------------------------------------------------------------
 #p bp86/3-21g scrf=(pcm,solvent=dmso) scf=(xqc,maxcycle=128) nosymm po
 p=(hirshfeld,full)
 ---------------------------------------------------------------------
 1/38=1,172=1/1;
"""
        log_path = tmp_dir / "split_route.log"
        log_path.write_text(log_content)
        route = _extract_route_from_log(str(log_path))
        assert "pop=(hirshfeld,full)" in route, f"Expected pop=(hirshfeld,full) in route: {route}"
        assert "po p=" not in route, f"Found 'po p=' in route: {route}"


class TestFolderAnalyzer:
    def test_analyze_folder(self, tmp_dir):
        # Create a log file in the folder
        log_content = """\
 SCF Done:  E(RHF) =   -74.96509854     A.U. after    12 cycles
 Normal termination of Gaussian 16
"""
        (tmp_dir / "test.log").write_text(log_content)

        from psa.gaussian.folder_analyzer import analyze_folder
        results = analyze_folder(str(tmp_dir))
        assert len(results) > 0
        assert "test.log" in results

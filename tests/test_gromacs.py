"""Tests for GROMACS modules."""

from __future__ import annotations

from pathlib import Path

from psa.gromacs.analysis_template import generate_analysis_template
from psa.gromacs.input_gen import make_mdp
from psa.gromacs.workflow import make_workflow


class TestInputGen:
    def test_make_em(self, tmp_dir):
        out = str(tmp_dir / "em.mdp")
        result = make_mdp("em", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "steep" in content.lower()

    def test_make_nvt(self, tmp_dir):
        out = str(tmp_dir / "nvt.mdp")
        result = make_mdp("nvt", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "v-rescale" in content.lower()

    def test_make_npt(self, tmp_dir):
        out = str(tmp_dir / "npt.mdp")
        result = make_mdp("npt", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "parrinello" in content.lower()

    def test_make_md(self, tmp_dir):
        out = str(tmp_dir / "md.mdp")
        result = make_mdp("md", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "50000000" in content

    def test_make_unknown_stage(self, tmp_dir):
        result = make_mdp("unknown", str(tmp_dir / "x.mdp"))
        assert result == ""


class TestWorkflow:
    def test_make_workflow(self, tmp_dir):
        results = make_workflow(str(tmp_dir))
        assert len(results) > 0
        # Should have em.mdp, nvt.mdp, npt.mdp, md.mdp, and run_workflow.sh
        mdp_files = [f for f in results if f.endswith(".mdp")]
        assert len(mdp_files) == 4
        assert any("run_workflow.sh" in f for f in results)

    def test_make_workflow_custom_stages(self, tmp_dir):
        results = make_workflow(str(tmp_dir), stages=["em", "nvt"])
        mdp_files = [f for f in results if f.endswith(".mdp")]
        assert len(mdp_files) == 2


class TestAnalysisTemplate:
    def test_polymer(self, tmp_dir):
        out = str(tmp_dir / "analysis.sh")
        result = generate_analysis_template("polymer", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "gyrate" in content.lower()

    def test_polymer_ion(self, tmp_dir):
        out = str(tmp_dir / "analysis.sh")
        result = generate_analysis_template("polymer-ion", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "hbond" in content.lower()

    def test_tpu(self, tmp_dir):
        out = str(tmp_dir / "analysis.sh")
        result = generate_analysis_template("tpu", out)
        assert Path(result).exists()
        content = Path(result).read_text()
        assert "hard" in content.lower()

    def test_unknown_system(self, tmp_dir):
        result = generate_analysis_template("unknown", str(tmp_dir / "x.sh"))
        assert result == ""

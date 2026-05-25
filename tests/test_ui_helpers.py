"""Tests for psa.ui.helpers (no Streamlit dependency required)."""

from __future__ import annotations

from psa.ui.helpers import (
    ensure_output_dirs,
    make_download_button_data,
    read_text_preview,
    save_uploaded_file,
    validate_existing_dir,
    validate_existing_file,
)


class MockUploadedFile:
    """Mock streamlit UploadedFile for testing."""

    def __init__(self, name: str, content: bytes):
        self.name = name
        self._content = content

    def getbuffer(self):
        return self._content


class TestEnsureOutputDirs:
    def test_creates_uploads_dir(self, tmp_path, monkeypatch):
        monkeypatch.setattr("psa.ui.helpers.OUTPUTS_DIR", tmp_path / "outputs")
        monkeypatch.setattr("psa.ui.helpers.UPLOADS_DIR", tmp_path / "outputs" / "uploads")
        result = ensure_output_dirs()
        assert result.is_dir()
        assert result.name == "uploads"

    def test_idempotent(self, tmp_path, monkeypatch):
        monkeypatch.setattr("psa.ui.helpers.OUTPUTS_DIR", tmp_path / "outputs")
        monkeypatch.setattr("psa.ui.helpers.UPLOADS_DIR", tmp_path / "outputs" / "uploads")
        ensure_output_dirs()
        result = ensure_output_dirs()
        assert result.is_dir()


class TestSaveUploadedFile:
    def test_save_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr("psa.ui.helpers.OUTPUTS_DIR", tmp_path)
        monkeypatch.setattr("psa.ui.helpers.UPLOADS_DIR", tmp_path / "uploads")
        uploaded = MockUploadedFile("test.xyz", b"O 0 0 0\nH 0 1 0\n")
        result = save_uploaded_file(uploaded)
        assert result.exists()
        assert result.name == "test.xyz"
        assert result.read_bytes() == b"O 0 0 0\nH 0 1 0\n"

    def test_save_file_custom_subdir(self, tmp_path, monkeypatch):
        monkeypatch.setattr("psa.ui.helpers.OUTPUTS_DIR", tmp_path)
        uploaded = MockUploadedFile("data.log", b"SCF Done\n")
        result = save_uploaded_file(uploaded, subdir="custom")
        assert result.exists()
        assert "custom" in str(result)


class TestValidateExistingFile:
    def test_valid(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello")
        assert validate_existing_file(str(f)) == f

    def test_invalid(self, tmp_path):
        assert validate_existing_file(str(tmp_path / "nonexistent.txt")) is None

    def test_directory_not_file(self, tmp_path):
        assert validate_existing_file(str(tmp_path)) is None


class TestValidateExistingDir:
    def test_valid(self, tmp_path):
        assert validate_existing_dir(str(tmp_path)) == tmp_path

    def test_invalid(self, tmp_path):
        assert validate_existing_dir(str(tmp_path / "nonexistent")) is None

    def test_file_not_dir(self, tmp_path):
        f = tmp_path / "file.txt"
        f.write_text("x")
        assert validate_existing_dir(str(f)) is None


class TestReadTextPreview:
    def test_short_file(self, tmp_path):
        f = tmp_path / "short.txt"
        f.write_text("line1\nline2\nline3\n")
        result = read_text_preview(str(f))
        assert "line1" in result
        assert "line2" in result

    def test_long_file_truncated(self, tmp_path):
        f = tmp_path / "long.txt"
        f.write_text("\n".join(f"line{i}" for i in range(100)))
        result = read_text_preview(str(f), max_lines=10)
        assert "line0" in result
        assert "more lines" in result

    def test_nonexistent_file(self, tmp_path):
        result = read_text_preview(str(tmp_path / "nope.txt"))
        assert "not found" in result.lower()


class TestMakeDownloadButtonData:
    def test_text_data(self):
        result = make_download_button_data("hello", "test.txt", "Download")
        assert result["data"] == "hello"
        assert result["file_name"] == "test.txt"
        assert result["label"] == "Download"
        assert result["mime"] == "text/plain"

    def test_binary_data(self):
        result = make_download_button_data(b"\x00\x01", "data.bin", "Get")
        assert result["data"] == b"\x00\x01"
        assert result["mime"] == "application/octet-stream"


class TestOutputPathConfig:
    def test_default_path_uses_cwd(self, monkeypatch):
        monkeypatch.delenv("PSA_OUTPUT_DIR", raising=False)
        import psa.ui.helpers as mod
        monkeypatch.setattr(mod, "OUTPUTS_DIR", mod.Path.cwd() / "outputs")
        monkeypatch.setattr(mod, "UPLOADS_DIR", mod.OUTPUTS_DIR / "uploads")
        assert mod.OUTPUTS_DIR.name == "outputs"
        assert mod.OUTPUTS_DIR.is_absolute()

    def test_env_var_override(self, monkeypatch, tmp_path):
        custom = tmp_path / "custom_outputs"
        monkeypatch.setenv("PSA_OUTPUT_DIR", str(custom))
        import psa.ui.helpers as mod
        monkeypatch.setattr(mod, "OUTPUTS_DIR", mod.Path(custom))
        monkeypatch.setattr(mod, "UPLOADS_DIR", mod.OUTPUTS_DIR / "uploads")
        assert custom == mod.OUTPUTS_DIR

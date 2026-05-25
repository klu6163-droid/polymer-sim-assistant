"""UI helper functions for Streamlit app."""

from __future__ import annotations

import os
from pathlib import Path

from streamlit.runtime.uploaded_file_manager import UploadedFile

# Output directory: PSA_OUTPUT_DIR env var > CWD/outputs
OUTPUTS_DIR = Path(os.environ.get("PSA_OUTPUT_DIR", Path.cwd() / "outputs"))
UPLOADS_DIR = OUTPUTS_DIR / "uploads"


def ensure_output_dirs() -> Path:
    """Ensure outputs/uploads directory exists and return its path."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOADS_DIR


def save_uploaded_file(uploaded: UploadedFile, subdir: str = "uploads") -> Path:
    """Save an UploadedFile to the outputs directory and return its path."""
    target_dir = OUTPUTS_DIR / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / uploaded.name
    file_path.write_bytes(uploaded.getbuffer())
    return file_path


def validate_existing_file(path: str) -> Path | None:
    """Validate that a file path exists. Returns Path or None."""
    p = Path(path)
    if p.is_file():
        return p
    return None


def validate_existing_dir(path: str) -> Path | None:
    """Validate that a directory path exists. Returns Path or None."""
    p = Path(path)
    if p.is_dir():
        return p
    return None


def read_text_preview(path: str | Path, max_lines: int = 50) -> str:
    """Read a text file and return a preview (first max_lines lines)."""
    p = Path(path)
    if not p.is_file():
        return f"[File not found: {p}]"
    try:
        content = p.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"[Error reading file: {e}]"
    lines = content.splitlines()
    if len(lines) > max_lines:
        preview = "\n".join(lines[:max_lines])
        preview += f"\n\n... ({len(lines) - max_lines} more lines)"
        return preview
    return content


def make_download_button_data(data: str | bytes, filename: str, label: str) -> dict:
    """Prepare data for st.download_button. Returns a dict with kwargs."""
    if isinstance(data, str):
        return {"data": data, "file_name": filename, "label": label, "mime": "text/plain"}
    return {"data": data, "file_name": filename, "label": label, "mime": "application/octet-stream"}

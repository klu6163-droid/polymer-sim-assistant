"""Streamlit rendering components."""

from __future__ import annotations

from pathlib import Path

import streamlit as st


def render_status_card(title: str, success: bool, details: str = "") -> None:
    """Render a status card with success/error indicator."""
    if success:
        st.success(f"**{title}**")
    else:
        st.error(f"**{title}**")
    if details:
        st.caption(details)


def render_dict_result(data: dict) -> None:
    """Render a dictionary as key-value display."""
    for key, value in data.items():
        if isinstance(value, float):
            st.text(f"{key}: {value:.8f}")
        elif isinstance(value, bool):
            st.text(f"{key}: {'Yes' if value else 'No'}")
        elif isinstance(value, list) and len(value) > 10:
            st.text(f"{key}: [{len(value)} items]")
        else:
            st.text(f"{key}: {value}")


def render_file_preview(path: str | Path, max_lines: int = 50) -> None:
    """Render a file preview with syntax highlighting."""
    p = Path(path)
    if not p.is_file():
        st.error(f"File not found: {p}")
        return

    content = p.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    if len(lines) > max_lines:
        display = "\n".join(lines[:max_lines])
        st.code(display, language=None)
        st.caption(f"Showing first {max_lines} of {len(lines)} lines")
    else:
        st.code(content, language=None)


def render_report_download(content: str, filename: str, label: str = "Download") -> None:
    """Render a download button for text content."""
    st.download_button(
        label=label,
        data=content,
        file_name=filename,
        mime="text/plain",
    )

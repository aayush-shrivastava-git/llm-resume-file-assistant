"""
Core file-system tools for reading, listing, writing, and searching resume files.

Supported input formats: PDF, DOCX, and TXT.
All paths are restricted to the configured workspace directory by default.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
import os

from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
WORKSPACE_ROOT = Path(os.getenv("FS_WORKSPACE", Path(__file__).resolve().parent)).resolve()


def _resolve_path(filepath: str) -> Path:
    """Resolve a user-supplied path and prevent access outside the workspace."""
    candidate = Path(filepath).expanduser()
    if not candidate.is_absolute():
        candidate = WORKSPACE_ROOT / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(WORKSPACE_ROOT)
    except ValueError as exc:
        raise ValueError(f"Path must be inside the workspace: {WORKSPACE_ROOT}") from exc
    return resolved


def _extract_text(path: Path) -> str:
    """Extract text from a supported document."""
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Include table content, which is common in resumes.
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(paragraphs)
    raise ValueError(f"Unsupported file type '{suffix}'. Supported: PDF, DOCX, TXT.")


def read_file(filepath: str) -> dict[str, Any]:
    """Read a resume and return extracted content plus file metadata."""
    try:
        path = _resolve_path(filepath)
        if not path.exists():
            return {"success": False, "error": f"File not found: {filepath}"}
        if not path.is_file():
            return {"success": False, "error": f"Not a file: {filepath}"}
        content = _extract_text(path)
        stat = path.stat()
        return {
            "success": True,
            "filepath": str(path.relative_to(WORKSPACE_ROOT)),
            "content": content,
            "metadata": {
                "name": path.name,
                "extension": path.suffix.lower(),
                "size_bytes": stat.st_size,
                "modified_date": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                "character_count": len(content),
            },
        }
    except Exception as exc:
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}


def list_files(directory: str, extension: str | None = None) -> list[dict[str, Any]]:
    """List files directly inside a directory, optionally filtering by extension."""
    try:
        path = _resolve_path(directory)
        if not path.exists() or not path.is_dir():
            return [{"success": False, "error": f"Directory not found: {directory}"}]
        wanted = extension.lower() if extension else None
        if wanted and not wanted.startswith("."):
            wanted = "." + wanted
        results = []
        for item in sorted(path.iterdir()):
            if item.is_file() and (wanted is None or item.suffix.lower() == wanted):
                stat = item.stat()
                results.append({
                    "name": item.name,
                    "filepath": str(item.relative_to(WORKSPACE_ROOT)),
                    "extension": item.suffix.lower(),
                    "size_bytes": stat.st_size,
                    "modified_date": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                })
        return results
    except Exception as exc:
        return [{"success": False, "error": f"{type(exc).__name__}: {exc}"}]


def write_file(filepath: str, content: str) -> dict[str, Any]:
    """Write UTF-8 text to a file, creating parent directories when required."""
    try:
        path = _resolve_path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {
            "success": True,
            "filepath": str(path.relative_to(WORKSPACE_ROOT)),
            "bytes_written": path.stat().st_size,
            "message": "File written successfully.",
        }
    except Exception as exc:
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}


def search_in_file(filepath: str, keyword: str) -> dict[str, Any]:
    """Find case-insensitive keyword occurrences and return surrounding context."""
    if not keyword:
        return {"success": False, "error": "Keyword cannot be empty.", "matches": []}
    try:
        path = _resolve_path(filepath)
        if not path.exists() or not path.is_file():
            return {"success": False, "error": f"File not found: {filepath}", "matches": []}
        content = _extract_text(path)
        lower_content, lower_keyword = content.lower(), keyword.lower()
        matches = []
        start = 0
        while True:
            index = lower_content.find(lower_keyword, start)
            if index == -1:
                break
            left, right = max(0, index - 80), min(len(content), index + len(keyword) + 80)
            matches.append({
                "position": index,
                "matched_text": content[index:index + len(keyword)],
                "context": content[left:right].replace("\n", " "),
            })
            start = index + max(1, len(keyword))
        return {
            "success": True,
            "filepath": str(path.relative_to(WORKSPACE_ROOT)),
            "keyword": keyword,
            "match_count": len(matches),
            "matches": matches,
        }
    except Exception as exc:
        return {"success": False, "error": f"{type(exc).__name__}: {exc}", "matches": []}

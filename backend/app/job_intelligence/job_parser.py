"""Reads pasted or uploaded job-description text and cleans it.

Responsibility: turn messy input (HTML, odd whitespace) into clean text and a
best-guess job title. Rejects text that is too short or too long.
"""
import html
import re

from app.job_intelligence.plan_models import ParsedJob

MIN_CHARS = 40
MAX_CHARS = 15_000
MAX_UPLOAD_BYTES = 200_000
ALLOWED_UPLOAD_SUFFIXES = (".txt", ".md")
DEFAULT_TITLE = "Software Developer"

_BLOCK_END = re.compile(r"</(p|li|div|h[1-6]|ul|ol|tr)>|<br\s*/?>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")
_TITLE_LINE = re.compile(
    r"^(?:job\s*title|position|role)\s*[:\-]\s*(.+)$", re.IGNORECASE | re.MULTILINE
)


class JobTextError(ValueError):
    """Raised when the job description cannot be used."""


def clean_text(raw: str) -> str:
    text = _BLOCK_END.sub("\n", raw)
    text = html.unescape(_TAG.sub(" ", text))
    text = text.replace("\r", "\n")
    lines = [re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def guess_title(text: str) -> str:
    match = _TITLE_LINE.search(text)
    if match:
        return match.group(1).strip()[:80]
    for line in text.split("\n"):
        line = line.strip()
        if line:
            if len(line) <= 80 and not line.endswith("."):
                return line
            break
    return DEFAULT_TITLE


def parse_job_text(raw: str) -> ParsedJob:
    text = clean_text(raw or "")
    if len(text) < MIN_CHARS:
        raise JobTextError(
            f"Job description is too short (minimum {MIN_CHARS} characters)."
        )
    return ParsedJob(title=guess_title(text), text=text[:MAX_CHARS])


def decode_upload(data: bytes, filename: str) -> str:
    """Decode an uploaded text file. PDF/DOCX support can be added later."""
    if not filename.lower().endswith(ALLOWED_UPLOAD_SUFFIXES):
        raise JobTextError("Only .txt and .md files are supported for now.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise JobTextError("File is too large.")
    return data.decode("utf-8", errors="replace")

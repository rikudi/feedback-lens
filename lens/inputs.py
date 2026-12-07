"""Turn pasted text or an uploaded file into a list of feedback responses."""

import csv
import io
import re

MAX_RESPONSES = 400
MAX_CHARS = 60_000
MIN_RESPONSES = 3

# Header words that usually mark the free-text column in a feedback export.
TEXT_COLUMN_HINTS = (
    "feedback", "comment", "response", "answer", "open",
    "palaute", "vastaus", "kommentti", "risut", "ruusut",
)


class InputError(ValueError):
    """The input cannot be analysed; the message is shown to the user."""


def split_text(text: str) -> list[str]:
    """One response per paragraph if there are blank lines, else one per line."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    if re.search(r"\n\s*\n", text):
        parts = re.split(r"\n\s*\n", text)
    else:
        parts = text.split("\n")
    return [" ".join(p.split()) for p in parts if p.strip()]


def pick_text_column(header: list[str], rows: list[list[str]]) -> int:
    """The free-text column: longest answers on average, preferring named ones.

    A name alone is not enough: "response_id" also contains "response".
    """
    def avg_len(i: int) -> float:
        values = [len(r[i]) for r in rows if i < len(r)]
        return sum(values) / len(values) if values else 0

    lowered = [h.strip().lower() for h in header]
    named = [i for i, name in enumerate(lowered) if any(hint in name for hint in TEXT_COLUMN_HINTS)]
    return max(named or range(len(header)), key=avg_len)


def read_csv(content: str) -> list[str]:
    try:
        dialect = csv.Sniffer().sniff(content[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(content), dialect))
    if len(rows) < 2:
        raise InputError("The CSV file needs a header row and at least one answer.")
    header, body = rows[0], rows[1:]
    column = pick_text_column(header, body)
    return [" ".join(r[column].split()) for r in body if column < len(r) and r[column].strip()]


def decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise InputError("Could not read the file. Save it as UTF-8 and try again.")


def parse_responses(text: str = "", filename: str = "", file_bytes: bytes = b"") -> list[str]:
    if file_bytes:
        content = decode(file_bytes)
        responses = read_csv(content) if filename.lower().endswith(".csv") else split_text(content)
    else:
        responses = split_text(text)

    if len(responses) < MIN_RESPONSES:
        raise InputError(f"Add at least {MIN_RESPONSES} feedback responses.")
    if len(responses) > MAX_RESPONSES:
        raise InputError(f"This demo handles at most {MAX_RESPONSES} responses at a time.")
    if sum(len(r) for r in responses) > MAX_CHARS:
        raise InputError(f"The feedback is longer than {MAX_CHARS:,} characters. Split it into smaller batches.")
    return responses

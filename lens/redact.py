"""Remove personal data from feedback before it leaves this machine.

The goal is not perfect anonymisation (that needs a proper named-entity
model), but to strip the obvious identifiers students tend to write into
free-text answers: e-mail addresses, phone numbers, student numbers, links,
@-handles and the names of course staff that the teacher lists.
"""

import re
from dataclasses import dataclass

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
LINK = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{2,}")
# Finnish phone numbers: +358 / 00358 / 0 followed by 6-11 digits,
# optionally separated by spaces or dashes.
PHONE = re.compile(r"(?<![\w+])(?:\+358|00358|0)(?:[\s-]?\d){6,11}(?!\w)")
# Student numbers and other long digit runs.
LONG_NUMBER = re.compile(r"(?<!\w)\d{6,}(?!\w)")

# Order matters: e-mails before links and handles, phones before long numbers.
PATTERNS = [
    ("email", EMAIL, "[EMAIL]"),
    ("link", LINK, "[LINK]"),
    ("handle", HANDLE, "[HANDLE]"),
    ("phone", PHONE, "[PHONE]"),
    ("number", LONG_NUMBER, "[NUMBER]"),
]

_GRADATION = re.compile(r"(kk|pp|tt)([aeiouyäö])$", re.IGNORECASE)


@dataclass
class Redaction:
    texts: list[str]
    counts: dict[str, int]

    @property
    def total(self) -> int:
        return sum(self.counts.values())


def name_variants(token: str) -> set[str]:
    """Stems that catch the common Finnish inflections of a name.

    "Mäkinen" -> also "Mäkis" (Mäkisen, Mäkiselle, ...)
    "Matti"   -> also "Mati"  (Matin, Matille, ...)
    Every stem is matched as a word prefix, so "Laura" also covers "Lauran".
    """
    variants = {token}
    if token.lower().endswith("nen") and len(token) > 4:
        variants.add(token[:-3] + "s")
    if _GRADATION.search(token):
        variants.add(_GRADATION.sub(lambda m: m.group(1)[0] + m.group(2), token))
    return variants


def name_pattern(names: list[str]) -> re.Pattern | None:
    stems: set[str] = set()
    for full_name in names:
        for token in full_name.split():
            if len(token) >= 3:
                stems |= name_variants(token)
    if not stems:
        return None
    alternatives = "|".join(re.escape(s) for s in sorted(stems, key=len, reverse=True))
    return re.compile(rf"\b(?:{alternatives})\w*", re.IGNORECASE)


def parse_names(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def redact_all(responses: list[str], names: list[str] | None = None) -> Redaction:
    counts = {key: 0 for key, _, _ in PATTERNS}
    counts["name"] = 0
    names_re = name_pattern(names or [])
    cleaned = []
    for text in responses:
        for key, pattern, placeholder in PATTERNS:
            text, n = pattern.subn(placeholder, text)
            counts[key] += n
        if names_re:
            text, n = names_re.subn("[NAME]", text)
            counts["name"] += n
        cleaned.append(text)
    return Redaction(texts=cleaned, counts=counts)

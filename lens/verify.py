"""Check the model's claims against the feedback it was given.

Language models can invent quotes or point at responses that do not exist.
Every quote is matched against the actual (redacted) responses, response ids
are range-checked, and the sentiment numbers are counted here in code rather
than trusted from the model.
"""

import re
import unicodedata

_QUOTE_CHARS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "…": "..."})


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_QUOTE_CHARS).lower()
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote: str, corpus: list[str]) -> bool:
    """True if every fragment of the quote appears in one response.

    Models sometimes shorten a quote with "..."; each part must still be an
    exact substring of the same response.
    """
    fragments = [f.strip(" .,;:!?\"'-") for f in normalise(quote).split("...")]
    fragments = [f for f in fragments if len(f) >= 3]
    if not fragments:
        return False
    return any(all(f in response for f in fragments) for response in corpus)


def _valid_ids(ids: list[int], n: int) -> tuple[list[int], int]:
    valid = sorted({i for i in ids if 1 <= i <= n})
    return valid, len(ids) - len([i for i in ids if 1 <= i <= n])


def overview(analysis: dict, themes: list[dict]) -> dict:
    """Headline and key points for the first view, at most three per list.

    Analyses saved before the model wrote these get them from the structured
    parts: what to keep, the largest critical themes and the first actions.
    """
    points = analysis.get("key_points") or {}
    summary = analysis.get("summary", "")
    critical = [t["title"] for t in themes if t.get("sentiment") in ("negative", "mixed")]
    return {
        "headline": analysis.get("headline") or re.split(r"(?<=[.!?])\s", summary, maxsplit=1)[0],
        "key_points": {
            "working": (points.get("working") or analysis.get("keep_doing", []))[:3],
            "problems": (points.get("problems") or critical)[:3],
            "act_first": (points.get("act_first") or [a["action"] for a in analysis.get("actions", [])])[:3],
        },
    }


def verify(analysis: dict, responses: list[str]) -> dict:
    n = len(responses)
    corpus = [normalise(r) for r in responses]
    invalid_ids = 0
    quotes_total = quotes_ok = 0
    cited: set[int] = set()

    themes = []
    for theme in analysis.get("themes", []):
        ids, bad = _valid_ids(theme.get("response_ids", []), n)
        invalid_ids += bad
        cited.update(ids)
        quotes = []
        for quote in theme.get("quotes", []):
            ok = quote_found(quote, corpus)
            quotes_total += 1
            quotes_ok += ok
            quotes.append({"text": quote, "verified": ok})
        themes.append({**theme, "response_ids": ids, "quotes": quotes, "share": len(ids) / n if n else 0})
    themes.sort(key=lambda t: len(t["response_ids"]), reverse=True)

    signals = []
    for signal in analysis.get("minority_signals", []):
        ids, bad = _valid_ids(signal.get("response_ids", []), n)
        invalid_ids += bad
        signals.append({**signal, "response_ids": ids})

    sentiment = {"positive": 0, "mixed": 0, "neutral": 0, "negative": 0}
    seen: set[int] = set()
    for item in analysis.get("response_sentiments", []):
        rid, label = item.get("id"), item.get("sentiment")
        if isinstance(rid, int) and 1 <= rid <= n and rid not in seen and label in sentiment:
            seen.add(rid)
            sentiment[label] += 1

    return {
        **analysis,
        **overview(analysis, themes),
        "themes": themes,
        "minority_signals": signals,
        "sentiment": sentiment,
        "checks": {
            "responses": n,
            "classified": len(seen),
            "quotes_total": quotes_total,
            "quotes_verified": quotes_ok,
            "invalid_ids": invalid_ids,
            "coverage": len(cited) / n if n else 0,
        },
    }

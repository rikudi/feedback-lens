"""Render a verified analysis as Markdown, e.g. for a course report."""


def to_markdown(result: dict, meta: dict) -> str:
    checks = result["checks"]
    s = result["sentiment"]
    lines = [
        f"# Feedback summary: {meta.get('course') or 'course'}",
        "",
        f"{checks['responses']} responses, analysed {meta['date']} with {meta['model']}.",
        "",
        "## Summary",
        "",
        result["summary"],
        "",
        f"Sentiment: {s['positive']} positive, {s['mixed']} mixed, "
        f"{s['neutral']} neutral, {s['negative']} negative.",
        "",
        "## Next steps",
        "",
    ]
    for i, action in enumerate(result["actions"], 1):
        lines.append(f"{i}. **{action['action']}** ({action['effort']} effort). {action['why']}")
    lines += ["", "## Themes", ""]
    for theme in result["themes"]:
        lines.append(f"### {theme['title']} ({len(theme['response_ids'])} responses, {theme['sentiment']})")
        lines += ["", theme["explanation"], ""]
        for quote in theme["quotes"]:
            mark = "" if quote["verified"] else " *(not found in the feedback)*"
            lines.append(f"> {quote['text']}{mark}")
            lines.append("")
    if result["keep_doing"]:
        lines += ["## Keep doing", ""] + [f"- {item}" for item in result["keep_doing"]] + [""]
    if result["minority_signals"]:
        lines += ["## Raised by few, still important", ""]
        lines += [f"- {sig['issue']}" for sig in result["minority_signals"]] + [""]
    if result["caveats"]:
        lines += ["## Caveats", ""] + [f"- {c}" for c in result["caveats"]] + [""]
    lines += [
        "---",
        f"Quotes verified against the feedback: {checks['quotes_verified']}/{checks['quotes_total']}. "
        f"Personal data removed before analysis: {meta['redactions']} items.",
    ]
    return "\n".join(lines) + "\n"

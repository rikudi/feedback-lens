"""Render a verified analysis as Markdown, e.g. for a course report."""


def _plain(text: str, **values) -> str:
    return text.format(**values) if values else text


def to_markdown(result: dict, meta: dict, t=_plain) -> str:
    """`t` translates the fixed texts; the default keeps them in English."""
    checks = result["checks"]
    s = result["sentiment"]
    lines = [
        f"# {t('Feedback summary')}: {meta.get('course') or t('course')}",
        "",
        t("{n} responses, analysed {date} with {model}.", n=checks["responses"], date=meta["date"], model=meta["model"]),
        "",
        f"## {t('Summary')}",
        "",
        f"**{result['headline']}**",
        "",
        *[f"- {t(title)}: {'; '.join(result['key_points'][key])}"
          for key, title in (("working", "Working well"), ("problems", "Main problems"), ("act_first", "Do first"))
          if result["key_points"][key]],
        "",
        result["summary"],
        "",
        t("Sentiment: {positive} positive, {mixed} mixed, {neutral} neutral, {negative} negative.", **s),
        "",
        f"## {t('Next steps')}",
        "",
    ]
    for i, action in enumerate(result["actions"], 1):
        lines.append(f"{i}. **{action['action']}** ({t(action['effort'] + ' effort')}). {action['why']}")
    lines += ["", f"## {t('Themes')}", ""]
    for theme in result["themes"]:
        count = t("{n} responses", n=len(theme["response_ids"]))
        lines.append(f"### {theme['title']} ({count}, {t(theme['sentiment'])})")
        lines += ["", theme["explanation"], ""]
        for quote in theme["quotes"]:
            mark = "" if quote["verified"] else f" *({t('not found in the feedback')})*"
            lines.append(f"> {quote['text']}{mark}")
            lines.append("")
    if result["keep_doing"]:
        lines += [f"## {t('Keep doing')}", ""] + [f"- {item}" for item in result["keep_doing"]] + [""]
    if result["minority_signals"]:
        lines += [f"## {t('Raised by few, still important')}", ""]
        lines += [f"- {sig['issue']}" for sig in result["minority_signals"]] + [""]
    if result["caveats"]:
        lines += [f"## {t('Caveats')}", ""] + [f"- {c}" for c in result["caveats"]] + [""]
    lines += [
        "---",
        t("Quotes verified against the feedback: {ok}/{total}. Personal data removed before analysis: {n} items.",
          ok=checks["quotes_verified"], total=checks["quotes_total"], n=meta["redactions"]),
    ]
    return "\n".join(lines) + "\n"

"""Feedback Lens: a Flask app that turns open-ended course feedback into
themes, next steps and early warning signals for the teacher.

Pipeline: parse input -> remove personal data -> Claude (structured JSON)
-> verify quotes and ids -> render report.
"""

import hashlib
import json
import os
from datetime import date
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask, render_template, request
from markupsafe import Markup

load_dotenv()

from lens.analyze import MODEL, AnalysisError, analyze_feedback, has_credentials  # noqa: E402
from lens.inputs import InputError, parse_responses, split_text  # noqa: E402
from lens.redact import parse_names, redact_all  # noqa: E402
from lens.report import to_markdown  # noqa: E402
from lens.verify import verify  # noqa: E402

BASE = Path(__file__).parent
SAMPLE_FILE = BASE / "data" / "sample_feedback.txt"
DEMO_FILE = BASE / "data" / "demo_result.json"
SAMPLE_COURSE = "Web Development Fundamentals, autumn 2026 (synthetic sample)"
SAMPLE_NAMES = "Laura Mäkinen, Jussi"
LANGUAGES = {"English": "English", "Finnish": "Suomi"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB uploads


def live_mode() -> bool:
    return has_credentials() and os.getenv("FEEDBACK_LENS_DEMO") != "1"


def cache_key(responses: list[str], course: str, language: str) -> str:
    payload = json.dumps({"responses": responses, "course": course, "language": language}, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def load_demo() -> dict | None:
    if DEMO_FILE.exists():
        return json.loads(DEMO_FILE.read_text(encoding="utf-8"))
    return None


def run_pipeline(responses: list[str], names: list[str], course: str, language: str):
    redaction = redact_all(responses, names)
    key = cache_key(redaction.texts, course, language)

    if live_mode():
        analysis, model = analyze_feedback(redaction.texts, course, language)
        source, created = "live", date.today().isoformat()
    else:
        cached = load_demo()
        if not cached or cached["input_sha256"] != key:
            raise AnalysisError(
                "Demo mode can only show the bundled sample analysis (in English). "
                "Add ANTHROPIC_API_KEY to .env to analyse your own feedback."
            )
        analysis, model, source, created = cached["analysis"], cached["model"], "cached", cached["created"]

    result = verify(analysis, redaction.texts)
    meta = {
        "course": course,
        "language": language,
        "model": model,
        "source": source,
        "date": created,
        "redactions": redaction.total,
    }
    return result, meta, redaction


def sample_text() -> str:
    return SAMPLE_FILE.read_text(encoding="utf-8")


ICON_DIR = BASE / "static" / "icons"
_icons: dict[str, Markup] = {}


def icon(name: str) -> Markup:
    """Inline a bundled Lucide icon so it inherits the text colour."""
    if name not in _icons:
        svg = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
        svg = svg[svg.index("<svg"):].replace("<svg", '<svg aria-hidden="true"', 1)
        _icons[name] = Markup(svg)
    return _icons[name]


@app.context_processor
def inject_mode():
    return {"live": live_mode(), "model_name": MODEL, "icon": icon}


def empty_form() -> dict:
    return {"text": "", "course": "", "names": "", "language": "English"}


@app.get("/")
def index():
    form = empty_form()
    if request.args.get("sample"):
        form.update(text=sample_text(), course=SAMPLE_COURSE, names=SAMPLE_NAMES)
    return render_template("index.html", form=form, languages=LANGUAGES)


@app.context_processor
def inject_latest():
    """Figures of the saved sample analysis for the workspace's "Latest analysis" panel."""
    cached = load_demo()
    if not cached:
        return {"latest": None}
    redaction = redact_all(split_text(sample_text()), parse_names(SAMPLE_NAMES))
    checks = verify(cached["analysis"], redaction.texts)["checks"]
    return {"latest": {"themes": len(cached["analysis"]["themes"]), **checks}}


@app.post("/analyze")
def analyze():
    form = {
        "text": request.form.get("text", ""),
        "course": request.form.get("course", "").strip(),
        "names": request.form.get("names", ""),
        "language": request.form.get("language", "English"),
    }
    if form["language"] not in LANGUAGES:
        form["language"] = "English"
    upload = request.files.get("file")
    try:
        responses = parse_responses(
            text=form["text"],
            filename=upload.filename if upload else "",
            file_bytes=upload.read() if upload and upload.filename else b"",
        )
        result, meta, redaction = run_pipeline(
            responses, parse_names(form["names"]), form["course"], form["language"]
        )
    except (InputError, AnalysisError) as error:
        return render_template("index.html", form=form, languages=LANGUAGES, error=str(error)), 400

    return render_result(result, meta, redaction)


@app.get("/demo")
def demo():
    """The bundled sample with its saved analysis, no API key needed."""
    cached = load_demo()
    if not cached:
        error = "No saved demo analysis yet. Create one with: flask --app app make-demo"
        return render_template("index.html", form=empty_form(), languages=LANGUAGES, error=error), 404
    redaction = redact_all(split_text(sample_text()), parse_names(SAMPLE_NAMES))
    result = verify(cached["analysis"], redaction.texts)
    meta = {
        "course": cached["course"],
        "language": cached["language"],
        "model": cached["model"],
        "source": "cached",
        "date": cached["created"],
        "redactions": redaction.total,
    }
    return render_result(result, meta, redaction)


SENTIMENT_ORDER = ["positive", "mixed", "neutral", "negative"]


def donut_segments(sentiment: dict) -> list[dict]:
    """Sentiment counts as donut segments: share and start offset in percent."""
    total = sum(sentiment.values()) or 1
    segments, start = [], 0.0
    for key in SENTIMENT_ORDER:
        share = sentiment[key] / total * 100
        if share:
            segments.append({"key": key, "count": sentiment[key], "share": share, "start": start})
        start += share
    return segments


def render_result(result: dict, meta: dict, redaction):
    return render_template(
        "result.html", result=result, meta=meta, redaction=redaction,
        markdown=to_markdown(result, meta),
        donut=donut_segments(result["sentiment"]),
        max_theme=max((len(t["response_ids"]) for t in result["themes"]), default=1),
    )


@app.cli.command("make-demo")
@click.option("--language", default="English", type=click.Choice(list(LANGUAGES)))
def make_demo(language: str):
    """Analyse the bundled sample with the API and save it as the demo."""
    if not has_credentials():
        raise click.ClickException("Set ANTHROPIC_API_KEY in .env first.")
    responses = split_text(sample_text())
    redaction = redact_all(responses, parse_names(SAMPLE_NAMES))
    analysis, model = analyze_feedback(redaction.texts, SAMPLE_COURSE, language)
    DEMO_FILE.write_text(json.dumps({
        "input_sha256": cache_key(redaction.texts, SAMPLE_COURSE, language),
        "course": SAMPLE_COURSE,
        "language": language,
        "model": model,
        "created": date.today().isoformat(),
        "analysis": analysis,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = verify(analysis, redaction.texts)["checks"]
    click.echo(f"Saved {DEMO_FILE.name}: {len(analysis['themes'])} themes, "
               f"quotes verified {checks['quotes_verified']}/{checks['quotes_total']}.")


if __name__ == "__main__":
    app.run(debug=True)

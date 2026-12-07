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
from flask import Flask, make_response, redirect, render_template, request, send_from_directory
from markupsafe import Markup

load_dotenv()

from lens.i18n import LANGS, translate  # noqa: E402
from lens.analyze import MODEL, AnalysisError, analyze_feedback, has_credentials  # noqa: E402
from lens.inputs import InputError, parse_responses, split_text  # noqa: E402
from lens.redact import parse_names, redact_all  # noqa: E402
from lens.report import to_markdown  # noqa: E402
from lens.verify import verify  # noqa: E402

BASE = Path(__file__).parent
SAMPLE_FILE = BASE / "data" / "sample_feedback.txt"
# One saved sample analysis per interface language.
DEMO_FILES = {"en": BASE / "data" / "demo_result.json", "fi": BASE / "data" / "demo_result_fi.json"}
SAMPLE_COURSES = {
    "en": "Web Development Fundamentals, autumn 2026 (synthetic sample)",
    "fi": "Web-kehityksen perusteet, syksy 2026 (synteettinen esimerkki)",
}
SAMPLE_NAMES = "Laura Mäkinen, Jussi"
COURSES_FILE = BASE / "data" / "courses.json"
LANGUAGES = {"English": "English", "Finnish": "Suomi"}
REPORT_LANGUAGE = {"en": "English", "fi": "Finnish"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB uploads


def live_mode() -> bool:
    return has_credentials() and os.getenv("FEEDBACK_LENS_DEMO") != "1"


def cache_key(responses: list[str], course: str, language: str) -> str:
    payload = json.dumps({"responses": responses, "course": course, "language": language}, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def ui_lang() -> str:
    """Interface language: ?lang=, then the cookie, then the browser's preference."""
    lang = request.args.get("lang") or request.cookies.get("lang")
    if lang in LANGS:
        return lang
    return request.accept_languages.best_match(LANGS) or "en"


def t(text: str, **values) -> str:
    return translate(ui_lang(), text, **values)


def load_demo(lang: str = "en") -> dict | None:
    """The saved sample analysis in the given language, or the English one."""
    for path in (DEMO_FILES[lang], DEMO_FILES["en"]):
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def run_pipeline(responses: list[str], names: list[str], course: str, language: str):
    redaction = redact_all(responses, names)
    key = cache_key(redaction.texts, course, language)

    if live_mode():
        analysis, model = analyze_feedback(redaction.texts, course, language)
        source, created = "live", date.today().isoformat()
    else:
        cached = next((d for d in map(load_demo, LANGS) if d and d["input_sha256"] == key), None)
        if not cached:
            raise AnalysisError(
                "Demo mode can only show the bundled sample analysis. "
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
    lang = ui_lang()
    back = request.full_path.rstrip("?") if request.method == "GET" else "/"
    return {"live": live_mode(), "model_name": MODEL, "icon": icon, "t": t, "lang": lang, "langs": LANGS, "back": back}


def empty_form() -> dict:
    return {"text": "", "course": "", "names": "", "language": REPORT_LANGUAGE[ui_lang()]}


@app.get("/lang/<code>")
def set_lang(code: str):
    """Remember the interface language and return to the page the user was on."""
    target = request.args.get("next", "/")
    if not target.startswith("/") or target.startswith("//"):
        target = "/"
    response = make_response(redirect(target))
    if code in LANGS:
        response.set_cookie("lang", code, max_age=365 * 24 * 3600, samesite="Lax")
    return response


# Catalogue statuses, in the order the list is sorted and the filters are shown.
STATUSES = ["ready", "open", "analysed", "few"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def short_date(iso: str, lang: str) -> str:
    year, month, day = (int(part) for part in iso.split("-"))
    return f"{day}.{month}." if lang == "fi" else f"{day} {MONTHS[month - 1]}"


def load_catalogue(lang: str) -> dict:
    """The mock course catalogue, with texts in the interface language.

    The sample course is the only one with real feedback in the demo. Its
    figures come from the sample itself, and it is "analysed" when a saved
    analysis exists.
    """
    data = json.loads(COURSES_FILE.read_text(encoding="utf-8"))
    saved = load_demo(lang)
    courses = []
    for raw in data["courses"]:
        course = {**raw, "name": raw["name"][lang], "sample": raw.get("sample", False)}
        if course["sample"]:
            course["responses"] = len(split_text(sample_text()))
            if saved:
                course.update(status="analysed", date=saved["created"])
        course["term"] = translate(lang, course["term"])
        course["rate"] = round(course["responses"] / course["students"] * 100)
        course["day"] = short_date(course["date"], lang)
        courses.append(course)
    current = courses[0]["term"]  # the file lists the current term first
    courses.sort(key=lambda c: (not c["sample"], c["term"] != current, STATUSES.index(c["status"])))
    counts = {status: sum(c["status"] == status for c in courses) for status in STATUSES}
    return {"teacher": data["teacher"], "courses": courses, "counts": counts}


def render_index(form: dict, code: str = "", error: str = "", status: int = 200):
    """The workspace: the course catalogue and the Feedback Lens panel for one course."""
    lang = ui_lang()
    catalogue = load_catalogue(lang)
    courses = catalogue["courses"]
    selected = next((c for c in courses if c["code"] == code), None)
    if selected is None and not error:
        selected = next(c for c in courses if c["sample"])
    if selected and not error:
        if selected["sample"]:
            form.update(text=sample_text(), course=SAMPLE_COURSES[lang], names=SAMPLE_NAMES)
        else:
            form.update(course=f"{selected['name']}, {selected['term'].lower()}", names=selected.get("names", ""))
    chosen = request.args.get("filter", "all")
    if chosen not in STATUSES:
        chosen = "all"
    return render_template(
        "index.html", form=form, languages=LANGUAGES, error=error,
        catalogue=catalogue, selected=selected, chosen=chosen, statuses=STATUSES,
        visible=[c for c in courses if chosen in ("all", c["status"])],
    ), status


@app.get("/about")
def about():
    """Plain-language page on why the demo exists and what it is made of."""
    return render_template("about.html")


@app.get("/samples/<name>")
def sample_file(name: str):
    """Fictional survey exports for trying the upload."""
    return send_from_directory(BASE / "data" / "samples", name, as_attachment=True)


@app.get("/")
def index():
    return render_index(empty_form(), code=request.args.get("course", ""))


@app.context_processor
def inject_latest():
    """Figures of the saved sample analysis for the workspace's "Latest analysis" panel."""
    cached = load_demo(ui_lang())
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
        return render_index(form, code=request.form.get("course_code", ""), error=t(str(error)), status=400)

    return render_result(result, meta, redaction)


@app.get("/demo")
def demo():
    """The bundled sample with its saved analysis, no API key needed."""
    cached = load_demo(ui_lang())
    if not cached:
        error = t("No saved demo analysis yet. Create one with: flask --app app make-demo")
        return render_index(empty_form(), error=error, status=404)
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
        markdown=to_markdown(result, meta, t),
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
    lang = next(code for code, name in REPORT_LANGUAGE.items() if name == language)
    course, demo_file = SAMPLE_COURSES[lang], DEMO_FILES[lang]
    analysis, model = analyze_feedback(redaction.texts, course, language)
    demo_file.write_text(json.dumps({
        "input_sha256": cache_key(redaction.texts, course, language),
        "course": course,
        "language": language,
        "model": model,
        "created": date.today().isoformat(),
        "analysis": analysis,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = verify(analysis, redaction.texts)["checks"]
    click.echo(f"Saved {demo_file.name}: {len(analysis['themes'])} themes, "
               f"quotes verified {checks['quotes_verified']}/{checks['quotes_total']}.")


if __name__ == "__main__":
    app.run(debug=True)

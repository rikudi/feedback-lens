"""Feedback Lens: a Flask app that turns open-ended course feedback into
themes, next steps and early warning signals for the teacher.

Pipeline: parse input -> remove personal data -> Claude (structured JSON)
-> verify quotes and ids -> render report.
"""

import hashlib
import json
import os
import queue
import threading
import time
from collections import OrderedDict, deque
from datetime import date
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask, Response, make_response, redirect, render_template, request, send_from_directory, stream_with_context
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
CACHE_DIR = BASE / "data" / "cache"  # saved analyses of the bundled test files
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


# --- Cost control: saved analyses, a memory cache and limits on new API calls ---

_memory: OrderedDict[str, dict] = OrderedDict()  # analyses made since the server started
_calls: deque[tuple[float, str]] = deque()       # (time, client address) of new API calls
_lock = threading.Lock()
LIMIT_PER_HOUR = int(os.getenv("FEEDBACK_LENS_LIMIT_PER_HOUR", "5"))  # per client address
LIMIT_PER_DAY = int(os.getenv("FEEDBACK_LENS_LIMIT_PER_DAY", "50"))   # all clients together


def lookup(key: str) -> dict | None:
    """An earlier analysis of exactly this input: saved in the repository or made since start-up."""
    if key in _memory:
        return _memory[key]
    files = [*DEMO_FILES.values(), *sorted(CACHE_DIR.glob("*.json"))]
    for path in files:
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved["input_sha256"] == key:
                return saved
    return None


def client_address() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    return forwarded.split(",")[0].strip() or request.remote_addr or "unknown"


def check_limits(address: str) -> None:
    """Refuse a new API call when the hourly or daily limit is used up.

    The counters live in this process. On a host that runs several copies of
    the app they are per copy, so the spend limit set for the API key is the
    hard cap; these limits keep one visitor from using it all.
    """
    now = time.time()
    with _lock:
        while _calls and now - _calls[0][0] > 86400:
            _calls.popleft()
        if LIMIT_PER_DAY and len(_calls) >= LIMIT_PER_DAY:
            raise AnalysisError("The demo has used up today's new analyses. The saved sample analyses still work.")
        recent = sum(1 for when, who in _calls if who == address and now - when < 3600)
        if LIMIT_PER_HOUR and recent >= LIMIT_PER_HOUR:
            raise AnalysisError(f"You have reached the limit of {LIMIT_PER_HOUR} new analyses per hour. Try again later.")
        _calls.append((now, address))


def prepare(responses: list[str], names: list[str], course: str, language: str):
    """Remove personal data and look for an earlier analysis of the same input."""
    redaction = redact_all(responses, names)
    key = cache_key(redaction.texts, course, language)
    return redaction, key, lookup(key)


def authorise_call(address: str) -> None:
    if not live_mode():
        raise AnalysisError(
            "Demo mode can only show the bundled sample analysis. "
            "Add ANTHROPIC_API_KEY to .env to analyse your own feedback."
        )
    check_limits(address)


def call_model(redaction, key: str, course: str, language: str) -> dict:
    analysis, model = analyze_feedback(redaction.texts, course, language)
    record = {"analysis": analysis, "model": model, "created": date.today().isoformat(), "source": "live"}
    with _lock:
        _memory[key] = {**record, "source": "cached"}
        while len(_memory) > 50:
            _memory.popitem(last=False)
    return record


def finish(record: dict, redaction, course: str, language: str):
    result = verify(record["analysis"], redaction.texts)
    meta = {
        "course": course,
        "language": language,
        "model": record["model"],
        "source": record.get("source", "cached"),
        "date": record["created"],
        "redactions": redaction.total,
    }
    return result, meta


def run_pipeline(responses: list[str], names: list[str], course: str, language: str, address: str = "local"):
    redaction, key, record = prepare(responses, names, course, language)
    if record is None:
        authorise_call(address)
        record = call_model(redaction, key, course, language)
    result, meta = finish(record, redaction, course, language)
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


def read_form() -> tuple[dict, str, bytes]:
    form = {
        "text": request.form.get("text", ""),
        "course": request.form.get("course", "").strip(),
        "names": request.form.get("names", ""),
        "language": request.form.get("language", "English"),
    }
    if form["language"] not in LANGUAGES:
        form["language"] = "English"
    upload = request.files.get("file")
    named = bool(upload and upload.filename)
    return form, (upload.filename if named else ""), (upload.read() if named else b"")


@app.post("/analyze")
def analyze():
    form, filename, file_bytes = read_form()
    if "application/x-ndjson" in request.headers.get("Accept", ""):
        return Response(stream_with_context(analyze_events(form, filename, file_bytes)),
                        mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})
    try:
        responses = parse_responses(text=form["text"], filename=filename, file_bytes=file_bytes)
        result, meta, redaction = run_pipeline(
            responses, parse_names(form["names"]), form["course"], form["language"], client_address()
        )
    except (InputError, AnalysisError) as error:
        return render_index(form, code=request.form.get("course_code", ""), error=t(str(error)), status=400)

    return render_result(result, meta, redaction)


def analyze_events(form: dict, filename: str, file_bytes: bytes):
    """The same pipeline as a stream of JSON lines, one per finished stage.

    The page shows these as they arrive, so the progress view reports what the
    server has really done. The last line carries the finished result page.
    """
    def event(**data) -> str:
        return json.dumps(data, ensure_ascii=False) + "\n"

    try:
        responses = parse_responses(text=form["text"], filename=filename, file_bytes=file_bytes)
        redaction, key, record = prepare(responses, parse_names(form["names"]), form["course"], form["language"])
        yield event(stage="protected", responses=len(responses), removed=redaction.total)

        if record is not None:
            yield event(stage="saved")
        else:
            authorise_call(client_address())
            yield event(stage="analysing")
            # The API call runs in a thread so the stream can send a line every
            # few seconds; that keeps the connection open while the model works.
            done: queue.Queue = queue.Queue()

            def work():
                try:
                    done.put(call_model(redaction, key, form["course"], form["language"]))
                except Exception as error:  # passed on to the request below
                    done.put(error)

            threading.Thread(target=work, daemon=True).start()
            started = time.time()
            while True:
                try:
                    record = done.get(timeout=4)
                    break
                except queue.Empty:
                    yield event(stage="analysing", seconds=round(time.time() - started))
            if isinstance(record, Exception):
                raise record

        yield event(stage="verifying")
        result, meta = finish(record, redaction, form["course"], form["language"])
        yield event(stage="done", html=render_result(result, meta, redaction))
    except (InputError, AnalysisError) as error:
        yield event(stage="error", message=t(str(error)))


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


def save_analysis(responses: list[str], names: str, course: str, language: str, path: Path) -> None:
    """Analyse with the API and save the answer, keyed by the exact input."""
    if not has_credentials():
        raise click.ClickException("Set ANTHROPIC_API_KEY in .env first.")
    redaction = redact_all(responses, parse_names(names))
    analysis, model = analyze_feedback(redaction.texts, course, language)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({
        "input_sha256": cache_key(redaction.texts, course, language),
        "course": course,
        "language": language,
        "model": model,
        "created": date.today().isoformat(),
        "analysis": analysis,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = verify(analysis, redaction.texts)["checks"]
    click.echo(f"Saved {path.name}: {len(analysis['themes'])} themes, "
               f"quotes verified {checks['quotes_verified']}/{checks['quotes_total']}.")


@app.cli.command("make-demo")
@click.option("--language", default="English", type=click.Choice(list(LANGUAGES)))
def make_demo(language: str):
    """Analyse the bundled sample with the API and save it as the demo."""
    lang = next(code for code, name in REPORT_LANGUAGE.items() if name == language)
    save_analysis(split_text(sample_text()), SAMPLE_NAMES, SAMPLE_COURSES[lang], language, DEMO_FILES[lang])


@app.cli.command("save-analysis")
@click.argument("file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--course", default="")
@click.option("--names", default="")
@click.option("--language", default="English", type=click.Choice(list(LANGUAGES)))
def save_analysis_command(file: Path, course: str, names: str, language: str):
    """Analyse a feedback file once and keep the answer in data/cache/.

    The app then serves that file's analysis from the saved copy, with the
    same course name, names and language, without a new API call.
    """
    responses = parse_responses(filename=file.name, file_bytes=file.read_bytes())
    save_analysis(responses, names, course, language, CACHE_DIR / f"{file.stem}-{language.lower()}.json")


if __name__ == "__main__":
    app.run(debug=True)

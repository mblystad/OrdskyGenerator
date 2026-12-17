from collections import Counter
from datetime import datetime
from pathlib import Path
import re
from urllib.parse import urlsplit
from uuid import uuid4

from bs4 import BeautifulSoup
from flask import Flask, render_template, request, send_from_directory
import pandas as pd
import requests
from wordcloud import WordCloud


BASE_STOPWORDS = set("""
alle alt andre at av bare begge ble bli blir blitt både da de deg dem den denne
der dere deres det dette din disse du eller en enn er et etter for fra før ha
hadde han hans har henne her hun hva hvem hvor hvordan i ikke ingen inn jeg kan
kom kunne man mange med meg men mer mest min mot mye må ned noen noko nok noe
nå når og også om opp oss over på seg selv si siden sin skal skulle slik som
sammen så til under ut uten var ved vi vil ville være vært å
about above after again against all also am an and any are as at be because been
before being below between both but by can could did do does doing down during
each few for from further had has have having he her here hers him his how i if
in into is it its just may me more most my no nor not now of off on once only or
other our out over own same she should so some still such than that the their
them then there these they this those through to too under until up very was we
were what when where which while who why will with would you your
""".split())
DEMO_TEXT = (
    "Elever utforsker naturen. Naturen gir læring og nysgjerrighet. "
    "Elever deler spørsmål. Læring og spørsmål styrker nysgjerrighet."
)
COLOR_SCHEMES = {"viridis", "coolwarm", "plasma", "cividis", "inferno", "gray"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = Path(app.root_path) / "uploads"
app.config["WORDCLOUD_FOLDER"] = Path(app.root_path) / "static" / "wordclouds"


def fetch_webpage_text(url):
    """Fetch visible text from a regular HTTP(S) page."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("Oppgi en fullstendig nettadresse med http eller https.")
    response = requests.get(url, timeout=12)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)


def clean_and_tokenize(text, extra_stopwords=None):
    """Filter common and explicitly excluded words."""
    words = re.findall(r"\b\w+\b", text.lower())
    custom_stops = {word.lower().strip() for word in (extra_stopwords or ())}
    stop_words = BASE_STOPWORDS | custom_stops
    filtered = [word for word in words if word not in stop_words and len(word) > 2]
    return filtered, sorted(custom_stops.intersection(words))


def generate_wordcloud(words, output_path, colormap="viridis"):
    """Generate the image directly from the same frequencies the workbook uses."""
    cloud = WordCloud(
        width=1000, height=500, background_color="white", colormap=colormap, random_state=42
    ).generate_from_frequencies(Counter(words))
    cloud.to_file(str(output_path))


def export_to_excel(words, excluded, source, output_path):
    """Save frequency and metadata tables with independent row counts."""
    counts = Counter(words)
    entries = sorted(counts.items(), key=lambda entry: (-entry[1], entry[0]))
    df_words = pd.DataFrame(entries, columns=["Ord", "Frekvens"])
    # Independent Series allow one metadata field to have more rows than another.
    df_meta = pd.DataFrame(
        {
            "Ekskluderte ord": pd.Series(excluded, dtype="string"),
            "Dato og tid": pd.Series([datetime.now().strftime("%Y-%m-%d %H:%M:%S")]),
            "URL": pd.Series([source]),
        }
    )
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df_words.to_excel(writer, index=False, sheet_name="Ordfrekvens")
        df_meta.to_excel(writer, index=False, sheet_name="Metadata")


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")

    url = request.form.get("url", "").strip()
    use_demo = request.form.get("source") == "demo"
    custom_excludes = request.form.get("exclude_words", "").split(",")
    scheme = request.form.get("color_scheme", "viridis")
    if scheme not in COLOR_SCHEMES:
        return render_template("index.html", error="Velg et fargetema fra listen.", url=url), 400

    try:
        text = DEMO_TEXT if use_demo else fetch_webpage_text(url)
        tokens, removed_custom = clean_and_tokenize(text, custom_excludes)
        if not tokens:
            raise ValueError("Fant ingen ord etter filtrering. Fjern noen ekskluderinger eller prøv en annen side.")
    except requests.RequestException:
        return render_template(
            "index.html", error="Kunne ikke hente nettsiden. Kontroller adressen og prøv igjen.", url=url
        ), 502
    except ValueError as exc:
        return render_template("index.html", error=str(exc), url=url), 400

    run_id = uuid4().hex
    image_name = f"wordcloud_{run_id}.png"
    excel_name = f"ordfrekvens_{run_id}.xlsx"
    image_dir = Path(app.config["WORDCLOUD_FOLDER"])
    excel_dir = Path(app.config["UPLOAD_FOLDER"])
    image_dir.mkdir(parents=True, exist_ok=True)
    excel_dir.mkdir(parents=True, exist_ok=True)
    generate_wordcloud(tokens, image_dir / image_name, colormap=scheme)
    export_to_excel(tokens, removed_custom, "" if use_demo else url, excel_dir / excel_name)
    return render_template("result.html", image_filename=image_name, excel_filename=excel_name)


@app.route("/wordcloud/<filename>")
def download_image(filename):
    return send_from_directory(app.config["WORDCLOUD_FOLDER"], filename)


@app.route("/download/<filename>")
def download_excel(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1")

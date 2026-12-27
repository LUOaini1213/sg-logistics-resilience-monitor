"""brief/: the text says what the data say, and it stays on two pages."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("brief_build", ROOT / "brief" / "build.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def test_the_page_is_built_from_the_data():
    text = (ROOT / "brief" / "template.html").read_text(encoding="utf-8")
    f = b.figures()
    assert set(re.findall(r"\{\{(\w+)\}\}", text)) <= set(f)
    for k, v in f.items():
        text = text.replace("{{" + k + "}}", v)
    assert text == (ROOT / "brief" / "brief.html").read_text(encoding="utf-8")


def test_the_figures():
    f = b.figures()
    assert (f["lead_bab"], f["after_news"], f["late_teu"]) == ("152", "15", "16")
    assert f["teu"] == "30.7" and f["air"] == "1.47" and f["six_false"] == "6"
    assert (f["caught"], f["pairs"], f["late_events"], f["one_crisis"], f["in_alarm"]) == ("8", "8", "5", "5", "four")


def test_the_lead_is_never_given_without_what_the_agencies_said():
    text = (ROOT / "brief" / "brief.html").read_text(encoding="utf-8")
    assert "since late 2023" in text and "not faster than the news" in text


def test_two_pages():
    pdf = (ROOT / "brief" / "brief.pdf").read_bytes()
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2

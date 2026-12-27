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
    assert (f["lead_bab"], f["lead_calls"], f["late_teu"]) == ("152", "63", "16")
    assert f["teu"] == "30.7" and f["air"] == "1.47" and 12 <= int(f["false_year"]) <= 14


def test_two_pages():
    pdf = (ROOT / "brief" / "brief.pdf").read_bytes()
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2

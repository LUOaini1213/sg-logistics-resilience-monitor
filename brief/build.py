"""The two-page policy brief: every figure is taken from data/ and outputs/ when it is built.

python brief/build.py      writes brief/brief.html, brief/chart.png (needs matplotlib) and, if playwright is installed, brief/brief.pdf
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
SIX = ["cp_bab", "cp_suez", "cp_cape", "sg_calls_container", "sg_teu_per_call", "gscpi"]  # the figures proposed for the trial
INK, SOFT, BLUE, ORANGE = "#1c2526", "#5c6764", "#1757ac", "#c2410c"


def monthly(name: str) -> pd.Series:
    d = pd.read_csv(ROOT / "data" / "raw" / name)
    if "series" in d:
        d = d.drop(columns="series")
        d.iloc[:, 0] = pd.to_datetime(d.iloc[:, 0], format="%Y %b").dt.strftime("%Y-%m")
    return pd.Series(d.iloc[:, 1].to_numpy(float), index=pd.PeriodIndex(d.iloc[:, 0], freq="M"))


def first_eight_months(s: pd.Series, year: int) -> float:
    part = s[(s.index.year == year) & (s.index.month <= 8)]
    assert len(part) == 8, f"{year}: {len(part)} months"
    return float(part.sum())


def day(d: str) -> str:
    t = pd.Timestamp(d)
    return f"{t.day} {t:%B %Y}"


def figures() -> dict[str, str]:
    teu, air = monthly("mpa_container_throughput.csv"), monthly("singstat_M650031_air_cargo.csv")
    lead = pd.read_csv(ROOT / "outputs" / "sg_lead.csv").set_index("indicator")
    s = json.loads((ROOT / "outputs" / "summary.json").read_text(encoding="utf-8"))
    grow = {n: first_eight_months(x, 2026) / first_eight_months(x, 2025) - 1 for n, x in (("teu", teu), ("air", air))}
    h, said = s["holdout"], lead.reference.iloc[0]
    found = pd.read_csv(ROOT / "outputs" / "detections.csv")
    news = found[(found.event == "red_sea_2023") & (found.indicator == "cp_bab")].iloc[0]
    events = pd.read_csv(ROOT / "data" / "events.csv")
    late = found[found.event.isin(events[events.split == "holdout"].event_id)]
    alarms = pd.read_csv(ROOT / "outputs" / "alarms.csv")
    false = alarms[(alarms.period == "holdout") & ~alarms.true_alarm & alarms.indicator.isin(SIX)]
    return {
        "teu": f"{first_eight_months(teu, 2026) / 1000:.1f}", "teu_up": f"{100 * grow['teu']:.0f}",
        "air": f"{first_eight_months(air, 2026) / 1e6:.2f}", "air_up": f"{100 * grow['air']:.0f}",
        "lead_bab": str(lead.lead_days["cp_bab"]), "known_bab": day(lead.known["cp_bab"]), "said": day(said), "after_news": str(int(news.lag_known_days)),
        "late_teu": str(-lead.lead_days["sg_teu_per_call"]), "six_false": f"{len(false) / (h['indicator_years'] / s['n_indicators']):.0f}",
        "caught": str(h["detected"]), "pairs": str(h["pairs"]), "late_events": str(late.event.nunique()),
        "one_crisis": str(int(late.event.isin(["red_sea_2023", "sg_congestion_2024"]).sum())),
        "in_alarm": {3: "three", 4: "four", 5: "five"}[len(re.findall(r"\w+", s["posture_active"]))], "indicators": str(s["n_indicators"]),
    }


def draw() -> None:
    import matplotlib  # only for the picture: the tests do without it
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    p = pd.read_csv(ROOT / "data" / "raw" / "portwatch_chokepoints_daily.csv", parse_dates=["date"])
    q = pd.read_csv(ROOT / "data" / "raw" / "portwatch_ports_daily.csv", parse_dates=["date"])
    bab = p[p.portname.str.startswith("Bab")].set_index("date").n_total.rolling(7).mean()
    calls = q[q.portname.str.contains("Singapore")].groupby("date").portcalls_container.sum().rolling(7).mean()
    lead = pd.read_csv(ROOT / "outputs" / "sg_lead.csv", parse_dates=["known", "reference"]).set_index("indicator")
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "text.color": INK})
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 2.75), sharex=True, gridspec_kw={"hspace": 0.5})
    said = lead.reference.iloc[0]
    for ax, s, key, title in ((axes[0], bab, "cp_bab", "Ships a day through Bab el-Mandeb, the gate to the Red Sea"), (axes[1], calls, "sg_calls_container", "Container ships a day calling at Singapore")):
        s = s["2023-10-01":"2024-07-31"]
        ax.plot(s.index, s, color=BLUE, lw=1.8)
        ax.axvline(lead.known[key], color=ORANGE, lw=1.6)
        ax.axvline(said, color=INK, lw=1.2, ls=(0, (3, 2)))
        ax.set_title(title, loc="left", fontsize=10.5)
        ax.set_ylim(0, s.max() * 1.3)
        ax.annotate(f"alarm, {lead.known[key].day} {lead.known[key]:%B}", (lead.known[key], s.max() * 1.27), xytext=(-5, 0), textcoords="offset points", va="top", ha="right", color=ORANGE, fontsize=9.5)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0, colors=SOFT)
        ax.grid(axis="y", color="#dde2e0", lw=0.6)
    axes[0].annotate("MPA reports\nwaiting ships", (said, axes[0].get_ylim()[1]), xytext=(5, -2), textcoords="offset points", va="top", fontsize=9.5)
    axes[1].xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.savefig(HERE / "chart.png", dpi=200, bbox_inches="tight", metadata={"Software": None})


def main() -> None:
    f = figures()
    text = (HERE / "template.html").read_text(encoding="utf-8")
    for k, v in f.items():
        text = text.replace("{{" + k + "}}", str(v))
    assert "{{" not in text and "None" not in text, "a figure is missing"
    (HERE / "brief.html").write_text(text, encoding="utf-8", newline="\n")
    draw()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto((HERE / "brief.html").as_uri())
        page.pdf(path=str(HERE / "brief.pdf"), format="A4", print_background=True)
        b.close()


if __name__ == "__main__":
    main()

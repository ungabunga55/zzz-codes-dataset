#!/usr/bin/env python3
"""Build docs/index.html (the GitHub Pages site) from data/codes.json. Standard library only.

Run after scripts/build.py. Every number and chart on the page is computed here from the snapshot, so the
page never needs a manual edit.
"""
import html
import json
import statistics
from collections import Counter, OrderedDict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://zenlesscodes.com"
PAGE = "https://ungabunga55.github.io/zzz-codes-dataset/"
REPO = "https://github.com/ungabunga55/zzz-codes-dataset"
BUCKETS = [("1–3 days", 1, 3), ("4–14 days", 4, 14), ("15–45 days", 15, 45), ("46–90 days", 46, 90),
           ("Over 90 days", 91, 10**6)]


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def nice_max(v: float) -> int:
    """A round axis maximum just above v, divisible into four whole steps."""
    for step in (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 250, 300, 400, 500, 750,
                 1000, 1500, 2000, 2500, 5000):
        if v <= step * 4:
            return step * 4
    return int(v)


def columns(items: list[tuple[str, str, int]], unit: str, label: str) -> str:
    """A column chart as inline SVG. items: (short x label, long name, value)."""
    w, h, left, right, top, bottom = 720, 250, 44, 8, 22, 44
    pw, ph = w - left - right, h - top - bottom
    peak = nice_max(max(v for _, _, v in items))
    band = pw / len(items)
    bw = min(24, band * 0.6)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">']
    for i in range(5):
        y = top + ph - ph * i / 4
        out.append(f'<line class="grid" x1="{left}" x2="{w - right}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text class="axis" x="{left - 8}" y="{y + 4:.1f}" text-anchor="end">{peak * i // 4:,}</text>')
    for i, (short, name, v) in enumerate(items):
        cx = left + band * (i + 0.5)
        bh = ph * v / peak
        y = top + ph - bh
        r = min(4, bh)
        x0, x1 = cx - bw / 2, cx + bw / 2
        path = (f"M{x0:.1f},{top + ph} V{y + r:.1f} Q{x0:.1f},{y:.1f} {x0 + r:.1f},{y:.1f} H{x1 - r:.1f} "
                f"Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} V{top + ph} Z")
        tip = f"{name}: {v:,} {unit}"
        year, quarter = short.split()
        out.append(
            f'<g class="mark" tabindex="0" data-tip="{esc(tip)}"><title>{esc(tip)}</title>'
            f'<rect class="hit" x="{cx - band / 2:.1f}" y="{top}" width="{band:.1f}" height="{ph}"/>'
            f'<path class="bar" d="{path}"/>'
            f'<text class="value" x="{cx:.1f}" y="{y - 6:.1f}" text-anchor="middle">{v:,}</text></g>'
            f'<text class="axis" x="{cx:.1f}" y="{top + ph + 16}" text-anchor="middle">{quarter}</text>')
        if quarter == "Q1" or i == 0:
            out.append(f'<text class="axis year" x="{cx:.1f}" y="{top + ph + 32}" text-anchor="middle">{year}</text>')
    out.append(f'<line class="base" x1="{left}" x2="{w - right}" y1="{top + ph}" y2="{top + ph}"/></svg>')
    return "".join(out)


def bars(items: list[tuple[str, int]], total: int, label: str) -> str:
    """A horizontal bar chart as inline SVG. items: (name, count)."""
    w, row, left, right = 720, 36, 104, 110
    h = row * len(items) + 8
    pw = w - left - right
    peak = max(v for _, v in items) or 1
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">']
    for i, (name, v) in enumerate(items):
        y = 4 + row * i + (row - 20) / 2
        bw = max(pw * v / peak, 1)
        r = min(4, bw)
        x1 = left + bw
        path = (f"M{left},{y:.1f} H{x1 - r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} V{y + 20 - r:.1f} "
                f"Q{x1:.1f},{y + 20:.1f} {x1 - r:.1f},{y + 20:.1f} H{left} Z")
        share = round(100 * v / total) if total else 0
        tip = f"{name}: {v} codes ({share}%)"
        out.append(
            f'<g class="mark" tabindex="0" data-tip="{esc(tip)}"><title>{esc(tip)}</title>'
            f'<rect class="hit" x="0" y="{4 + row * i}" width="{w}" height="{row}"/>'
            f'<text class="cat" x="{left - 10}" y="{y + 14:.1f}" text-anchor="end">{esc(name)}</text>'
            f'<path class="bar" d="{path}"/>'
            f'<text class="value" x="{x1 + 8:.1f}" y="{y + 14:.1f}">{v} <tspan class="share">({share}%)</tspan></text></g>')
    out.append(f'<line class="base" x1="{left}" x2="{left}" y1="2" y2="{h - 2}"/></svg>')
    return "".join(out)


def table(head: list[str], rows: list[list]) -> str:
    th = "".join(f"<th>{esc(x)}</th>" for x in head)
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def main() -> int:
    snap = json.loads((ROOT / "data" / "codes.json").read_text(encoding="utf-8"))
    codes = snap["codes"]
    day = date.fromisoformat(snap["snapshot_date"])
    shown = f"{day:%B} {day.day}, {day.year}"

    active = [c for c in codes if c["status"] == "active"]
    poly = sum(c.get("polychromes") or 0 for c in codes)
    lives = [c["days_active"] for c in codes if c.get("days_active") is not None]
    median = statistics.median(lives) if lives else 0
    median_txt = f"{median:g}"
    big = [c for c in codes if (c.get("polychromes") or 0) >= 300]
    big_share = round(100 * sum(c["polychromes"] for c in big) / poly) if poly else 0
    dated = [c for c in codes if c.get("discovered_date")]
    first = min(c["discovered_date"] for c in dated)
    first_day = date.fromisoformat(first)

    quarters: "OrderedDict[str, list[int]]" = OrderedDict()
    for c in sorted(dated, key=lambda c: c["discovered_date"]):
        d = c["discovered_date"]
        q = quarters.setdefault(f"{d[:4]} Q{(int(d[5:7]) - 1) // 3 + 1}", [0, 0])
        q[0] += 1
        q[1] += c.get("polychromes") or 0
    q_items = [(k, f"{k.split()[1]} {k.split()[0]}", v) for k, v in quarters.items()]
    busiest = max(quarters.items(), key=lambda kv: kv[1][0])
    richest = max(quarters.items(), key=lambda kv: kv[1][1])

    buckets = [(name, sum(1 for x in lives if lo <= x <= hi)) for name, lo, hi in BUCKETS]
    short = buckets[0][1]
    short_share = round(100 * short / len(lives)) if lives else 0
    short_big = sum(1 for c in codes if c.get("days_active") is not None and c["days_active"] <= 3
                    and (c.get("polychromes") or 0) >= 300)
    years = Counter(c["discovered_date"][:4] for c in dated)

    def fmt_q(k: str) -> str:
        return f"{k.split()[1]} {k.split()[0]}"

    desc = (f"{len(codes)} Zenless Zone Zero redemption codes since launch, charted: how many appear each quarter, "
            f"how many Polychromes they give and how long a code lives. Open data, CC BY 4.0.")
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "Zenless Zone Zero Redemption Codes",
          "description": desc, "url": PAGE, "license": "https://creativecommons.org/licenses/by/4.0/",
          "dateModified": snap["snapshot_date"], "isBasedOn": f"{SITE}/api/codes",
          "creator": {"@type": "Organization", "name": "ZenlessCodes", "url": SITE},
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                            "contentUrl": f"{REPO}/raw/main/data/codes.csv"},
                           {"@type": "DataDownload", "encodingFormat": "application/json",
                            "contentUrl": f"{REPO}/raw/main/data/codes.json"}]}

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zenless Zone Zero Codes in Numbers: {len(codes)} Codes Charted</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{PAGE}">
<meta property="og:title" content="Zenless Zone Zero codes in numbers">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{PAGE}">
<meta property="og:type" content="website">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>
:root {{
  color-scheme: light dark;
  --surface: #ffffff; --panel: #f6f6f4; --text: #191919; --muted: #666666; --line: #e3e3e0;
  --series: #257de0; --link: #1a62b8;
}}
@media (prefers-color-scheme: dark) {{
  :root {{ --surface: #191919; --panel: #222222; --text: #efefef; --muted: #9c9c9c; --line: #333333;
          --series: #338ced; --link: #6fb0f5; }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--surface); color: var(--text);
       font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 860px; margin: 0 auto; padding: 40px 20px 64px; }}
h1 {{ font-size: 2rem; line-height: 1.2; margin: 0 0 12px; }}
h2 {{ font-size: 1.25rem; margin: 48px 0 6px; }}
p {{ margin: 0 0 14px; }}
a {{ color: var(--link); }}
.lead {{ font-size: 1.1rem; }}
.muted, figcaption, footer {{ color: var(--muted); font-size: .9rem; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 28px 0 8px; }}
.tile {{ background: var(--panel); border-radius: 10px; padding: 16px 18px; }}
.tile b {{ display: block; font-size: 1.9rem; line-height: 1.15; font-variant-numeric: tabular-nums; }}
.tile span {{ color: var(--muted); font-size: .9rem; }}
figure {{ margin: 14px 0 0; position: relative; overflow-x: auto; }}
figure svg {{ min-width: 540px; }}
svg {{ display: block; width: 100%; height: auto; overflow: visible; }}
.bar {{ fill: var(--series); }}
.hit {{ fill: transparent; }}
.grid {{ stroke: var(--line); stroke-width: 1; }}
.base {{ stroke: var(--muted); stroke-width: 1; }}
.axis {{ fill: var(--muted); font-size: 11px; }}
.year {{ font-weight: 600; }}
.cat {{ fill: var(--text); font-size: 13px; }}
.value {{ fill: var(--text); font-size: 12px; font-variant-numeric: tabular-nums; }}
.share {{ fill: var(--muted); }}
.mark {{ outline: none; }}
.mark:hover .bar, .mark:focus-visible .bar {{ opacity: .78; }}
.mark:focus-visible .hit {{ stroke: var(--text); stroke-width: 1; stroke-dasharray: 3 3; }}
#tip {{ position: fixed; z-index: 5; pointer-events: none; background: var(--text); color: var(--surface);
       font-size: .85rem; padding: 5px 9px; border-radius: 6px; white-space: nowrap; display: none; }}
details {{ margin-top: 10px; }}
summary {{ cursor: pointer; color: var(--muted); font-size: .9rem; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 8px; font-size: .9rem; font-variant-numeric: tabular-nums; }}
th, td {{ text-align: right; padding: 6px 10px; border-bottom: 1px solid var(--line); }}
th:first-child, td:first-child {{ text-align: left; }}
th {{ color: var(--muted); font-weight: 600; }}
.get {{ background: var(--panel); border-radius: 10px; padding: 18px 20px; margin-top: 14px; }}
.get ul {{ margin: 0; padding-left: 20px; }}
code {{ font: .9em ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
footer {{ margin-top: 56px; border-top: 1px solid var(--line); padding-top: 18px; }}
</style>
</head>
<body>
<main>
<h1>Zenless Zone Zero codes in numbers</h1>
<p class="lead">Every redemption code for Zenless Zone Zero since the game launched in {first_day:%B %Y}:
how often codes appear, what they give and how long they last. The data comes from
<a href="{SITE}">zenlesscodes.com</a>, which checks seven sources every 15 minutes and test-redeems each new code.</p>
<p class="muted">Snapshot of {shown}, rebuilt every week. For the codes that work right now, see the
<a href="{SITE}">live list on zenlesscodes.com</a>.</p>

<div class="tiles">
  <div class="tile"><b>{len(codes)}</b><span>codes since launch</span></div>
  <div class="tile"><b>{len(active)}</b><span>active on {day:%b} {day.day}</span></div>
  <div class="tile"><b>{poly:,}</b><span>Polychromes given away</span></div>
  <div class="tile"><b>{median_txt} days</b><span>median code lifetime</span></div>
</div>
<p class="muted">{poly:,} Polychromes is about {poly // 160} pulls at 160 each.</p>

<h2>New codes per quarter</h2>
<p>The busiest quarter so far was {fmt_q(busiest[0])} with {busiest[1][0]} codes.
By year: {", ".join(f"{n} in {y}" for y, n in sorted(years.items()))}.</p>
<figure>{columns([(k, n, v[0]) for (k, n, v) in q_items], "codes", "New codes per quarter")}
<figcaption>Codes by the quarter they first appeared. {len(codes) - len(dated)} codes have no known date and are left out.</figcaption></figure>

<h2>Polychromes per quarter</h2>
<p>{fmt_q(richest[0])} gave the most: {richest[1][1]:,} Polychromes. The {len(big)} codes worth 300 or more
account for {big_share}% of every Polychrome ever given by a code.</p>
<figure>{columns([(k, n, v[1]) for (k, n, v) in q_items], "Polychromes", "Polychromes from codes per quarter")}
<figcaption>Sum of the Polychromes in codes that first appeared in each quarter.</figcaption></figure>

<h2>How long a code lives</h2>
<p>Half of all codes are gone within {median_txt} days. {short} of {len(lives)} ({short_share}%) lasted three days
or less, and {short_big} of those were worth 300 Polychromes or more: the short-lived codes are the valuable
ones, typically from version livestreams.</p>
<figure>{bars(buckets, len(lives), "Code lifetime in days")}
<figcaption>Days between first sighting and expiry, for the {len(lives)} codes where both dates are known.</figcaption></figure>

<details><summary>Show the numbers as a table</summary><div class="scroll">
{table(["Quarter", "New codes", "Polychromes"], [[fmt_q(k), v[0], f"{v[1]:,}"] for k, v in quarters.items()])}
{table(["Lifetime", "Codes", "Share"], [[n, v, f"{round(100 * v / len(lives)) if lives else 0}%"] for n, v in buckets])}
</div></details>

<h2>Get the data</h2>
<div class="get"><ul>
<li>Files: <a href="{REPO}/blob/main/data/codes.csv">codes.csv</a> and
<a href="{REPO}/blob/main/data/codes.json">codes.json</a> in the <a href="{REPO}">GitHub repository</a>.</li>
<li>Live API: <code>{SITE}/api/codes</code> (JSON, no key, open CORS). <a href="{SITE}/about/#api">API documentation</a>.</li>
<li>Clients: <code>npm install zzz-codes</code> or <code>pip install zzz-codes</code>
(<a href="https://github.com/ungabunga55/zzz-codes">source</a>).</li>
<li>Full code history with rewards and dates: <a href="{SITE}/history/">zenlesscodes.com/history</a>.</li>
</ul></div>
<p class="muted" style="margin-top:14px">License: <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
Use it freely and credit <a href="{SITE}">zenlesscodes.com</a> with a link.</p>

<footer>Unofficial fan project, not affiliated with HoYoverse. Zenless Zone Zero is a trademark of its owner.
Data by <a href="{SITE}">ZenlessCodes</a>.</footer>
</main>
<div id="tip" role="status"></div>
<script>
(function () {{
  var tip = document.getElementById('tip');
  function show(el, x, y) {{
    tip.textContent = el.getAttribute('data-tip'); tip.style.display = 'block';
    var w = tip.offsetWidth;
    tip.style.left = Math.max(6, Math.min(x - w / 2, innerWidth - w - 6)) + 'px';
    tip.style.top = Math.max(6, y - 38) + 'px';
  }}
  function hide() {{ tip.style.display = 'none'; }}
  document.querySelectorAll('.mark').forEach(function (m) {{
    var t = m.querySelector('title'); if (t) t.remove();
    m.setAttribute('aria-label', m.getAttribute('data-tip'));
    m.addEventListener('mousemove', function (e) {{ show(m, e.clientX, e.clientY); }});
    m.addEventListener('mouseleave', hide);
    m.addEventListener('focus', function () {{
      var r = m.querySelector('.bar').getBoundingClientRect(); show(m, r.left + r.width / 2, r.top);
    }});
    m.addEventListener('blur', hide);
  }});
}})();
</script>
</body>
</html>
"""
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"docs/index.html: {len(codes)} codes, {len(quarters)} quarters, {len(page):,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

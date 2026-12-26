#!/usr/bin/env python3
"""
Generate bespoke dual-theme (light + dark) editorial SVG panels for
Md. Fahim Imam's GitHub profile README (Fahim-Codespace).

Usage:
    python scripts/build.py                    # uses cached data/stats.json (or live gh CLI)
    python scripts/build.py --refresh          # fetches fresh stats via `gh api graphql`
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "stats.json"
OUT_LIGHT = ROOT / "assets" / "light"
OUT_DARK = ROOT / "assets" / "dark"

USERNAME = "Fahim-Codespace"
DISPLAY_NAME = "Md. Fahim Imam"
HANDLE = "@FAHIM-CODESPACE"

# ---------------------------------------------------------------------------
# Themes — original azure/cyan editorial palette for Fahim-Codespace
# ---------------------------------------------------------------------------
THEMES = {
    "light": {
        "bg": "#F6F5F0",
        "card": "#FFFFFF",
        "ink": "#0F172A",
        "ink_soft": "#334155",
        "muted": "#64748B",
        "rule": "#DBD9D0",
        "grid": "#EAE8E0",
        "bar_zero": "#D6D3C8",
        "bar_fill": "#0F172A",
        "accent": "#0284C7",
        "accent_soft": "#E0F2FE",
        "accent_mid": "#38BDF8",
        "lang_shades": ["#0284C7", "#0F172A", "#475569", "#64748B", "#94A3B8", "#CBD5E1"],
    },
    "dark": {
        "bg": "#0A0E14",
        "card": "#10161F",
        "ink": "#F1F5F9",
        "ink_soft": "#CBD5E1",
        "muted": "#7C8AA0",
        "rule": "#1F2937",
        "grid": "#141B26",
        "bar_zero": "#1E293B",
        "bar_fill": "#E2E8F0",
        "accent": "#38BDF8",
        "accent_soft": "#0C2233",
        "accent_mid": "#0EA5E9",
        "lang_shades": ["#38BDF8", "#F1F5F9", "#94A3B8", "#64748B", "#475569", "#334155"],
    },
}

SERIF = "'Iowan Old Style', 'Palatino Linotype', 'Book Antiqua', Georgia, serif"
SANS = "'Inter', 'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', 'Cascadia Code', ui-monospace, SFMono-Regular, Menlo, monospace"

SHARED_CSS = """
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes growY {
  from { transform: scaleY(0); }
  to { transform: scaleY(1); }
}
@keyframes drawX {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
}
@keyframes pulseDot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}
@keyframes ping {
  0% { transform: scale(1); opacity: 0.65; }
  80%, 100% { transform: scale(2.8); opacity: 0; }
}
@keyframes spinSlow {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
@keyframes spinRev {
  from { transform: rotate(360deg); }
  to { transform: rotate(0deg); }
}
@keyframes nudge {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(2.5px, -2.5px); }
}
@keyframes growDown {
  from { transform: scaleY(0); }
  to { transform: scaleY(1); }
}
@keyframes drawPath {
  from { stroke-dashoffset: 1200; }
  to { stroke-dashoffset: 0; }
}
@keyframes shimmer {
  0% { transform: translateX(-120%); opacity: 0; }
  20% { opacity: 0.55; }
  80% { opacity: 0.55; }
  100% { transform: translateX(120%); opacity: 0; }
}
@keyframes glowPulse {
  0%, 100% { opacity: 0.28; }
  50% { opacity: 0.95; }
}
@keyframes barBreathe {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.72; }
}
@keyframes sweepBar {
  0% { transform: translateX(-100%); opacity: 0; }
  15% { opacity: 0.32; }
  85% { opacity: 0.32; }
  100% { transform: translateX(460%); opacity: 0; }
}
.serif { font-family: """ + SERIF + """; }
.sans  { font-family: """ + SANS + """; }
.mono  { font-family: """ + MONO + """; }
.fade  { animation: fadeIn 0.7s ease-out both; }
.rise  { animation: fadeUp 0.65s ease-out both; }
.grow  { transform-box: fill-box; transform-origin: bottom; animation: growY 0.75s cubic-bezier(0.22, 1, 0.36, 1) both; }
.grow-d { transform-box: fill-box; transform-origin: top; animation: growDown 0.65s cubic-bezier(0.22, 1, 0.36, 1) both; }
.draw  { transform-box: fill-box; transform-origin: left; animation: drawX 0.85s cubic-bezier(0.22, 1, 0.36, 1) both; }
.draw-p { stroke-dasharray: 1200; animation: drawPath 1.6s cubic-bezier(0.22, 1, 0.36, 1) both; }
.pulse { animation: pulseDot 2.4s ease-in-out infinite; }
.ping  { transform-box: fill-box; transform-origin: center; animation: ping 2.6s cubic-bezier(0, 0, 0.2, 1) infinite; }
.orbit { transform-origin: 845px 200px; animation: spinSlow 36s linear infinite; }
.orbit-rev { transform-origin: 845px 200px; animation: spinRev 22s linear infinite; }
.nudge { display: inline-block; animation: nudge 2.6s ease-in-out infinite; }
.shimmer { animation: shimmer 4.2s ease-in-out infinite; }
.glow-dot { animation: glowPulse 3.2s ease-in-out infinite; }
.bar-live { animation: growY 0.75s cubic-bezier(0.22, 1, 0.36, 1) both, barBreathe 3.4s ease-in-out 1.4s infinite; }
.sweep { animation: sweepBar 5.5s ease-in-out infinite; }
/* Interactive :hover styles (active when viewing SVG directly; GitHub img tags block pointer events) */
.tk-item { transition: transform 0.22s ease, opacity 0.22s ease; cursor: default; }
.tk-item:hover { transform: translateX(4px); }
.tk-item:hover .tk-dot { opacity: 1; fill: ACCENT_COLOR; }
.kpi-card { transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1); }
.kpi-card:hover { transform: translateY(-3px); }
.kpi-card:hover .kpi-box { stroke: ACCENT_COLOR; }
.bar-hit { transition: opacity 0.2s ease; }
.bar-hit:hover { opacity: 0.72; }
.lang-seg { transition: opacity 0.2s ease, transform 0.2s ease; }
.lang-seg:hover { opacity: 0.78; }
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def svg_wrap(w: int, h: int, body: str, t: dict, bg_card: bool = False) -> str:
    bg = t["card"] if bg_card else t["bg"]
    css = SHARED_CSS.replace("ACCENT_COLOR", t["accent"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">\n'
        f"  <style>{css}</style>\n"
        f'  <rect width="{w}" height="{h}" fill="{bg}"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )


def fetch_live_stats() -> dict:
    query = (
        'query { user(login: "' + USERNAME + '") { '
        "name login createdAt "
        "repositories(first: 100, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) { "
        "totalCount nodes { name primaryLanguage { name color } "
        "languages(first: 6, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } "
        "contributionsCollection { "
        "totalCommitContributions totalPullRequestContributions totalIssueContributions totalRepositoryContributions "
        "contributionCalendar { totalContributions weeks { contributionDays { contributionCount date color } } } "
        "} } }"
    )
    proc = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}"],
        capture_output=True,
        text=True,
        check=True,
    )
    raw = json.loads(proc.stdout)["data"]["user"]
    cc = raw["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [sum(day["contributionCount"] for day in w["contributionDays"]) for w in cal["weeks"]]
    days = [day for w in cal["weeks"] for day in w["contributionDays"]]

    cur = best = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    active_days = sum(1 for d in days if d["contributionCount"] > 0)

    # Monthly daily buckets for seismograph
    months: dict[str, list[int]] = defaultdict(list)
    for d in days:
        ym = d["date"][:7]
        months[ym].append(d["contributionCount"])
    # Keep the last 12 months
    sorted_ym = sorted(months.keys())[-12:]
    monthly_series = []
    for ym in sorted_ym:
        label = datetime.strptime(ym, "%Y-%m").strftime("%b").upper()
        monthly_series.append({"ym": ym, "label": label, "counts": months[ym]})

    # Languages aggregated by bytes
    lang_totals: dict[str, int] = defaultdict(int)
    for repo in raw["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            lang_totals[edge["node"]["name"]] += edge["size"]
    total_bytes = sum(lang_totals.values()) or 1
    top_langs = sorted(lang_totals.items(), key=lambda kv: -kv[1])
    langs_out = []
    other_bytes = 0
    for idx, (name, size) in enumerate(top_langs):
        if idx < 5:
            langs_out.append({"name": name, "pct": round(size * 100.0 / total_bytes, 1)})
        else:
            other_bytes += size
    if other_bytes > 0:
        langs_out.append({"name": "Other", "pct": round(other_bytes * 100.0 / total_bytes, 1)})

    stats = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "total_contributions": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "public_repos": raw["repositories"]["totalCount"],
        "active_days": active_days,
        "longest_streak": best,
        "weekly": weeks,
        "peak_week": max(weeks) if weeks else 0,
        "peak_week_idx": weeks.index(max(weeks)) if weeks else 0,
        "week_dates": [w["contributionDays"][0]["date"] for w in cal["weeks"]],
        "monthly_series": monthly_series,
        "languages": langs_out,
    }
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def load_stats(refresh: bool = False) -> dict:
    if refresh or not DATA_FILE.exists():
        return fetch_live_stats()
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# SVG Builders
# ---------------------------------------------------------------------------

def make_header(t: dict, stats: dict) -> str:
    w, h = 1000, 390
    # Subtle architectural grid background
    lines = []
    for x in range(40, 1000, 115):
        lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="{t["grid"]}" stroke-width="1"/>')
    for y in range(60, h, 90):
        lines.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="{t["grid"]}" stroke-width="1"/>')

    # Decorative geometric orbit / signal mark on the right
    cx, cy = 845, 200
    decor = f"""
    <g class="fade" style="animation-delay:0.25s">
      <circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{t['rule']}" stroke-width="1"/>
      <g class="orbit-rev">
        <circle cx="{cx}" cy="{cy}" r="64" fill="none" stroke="{t['rule']}" stroke-width="1" stroke-dasharray="3 5"/>
        <circle cx="{cx - 64}" cy="{cy}" r="3" fill="{t['accent']}"/>
      </g>
      <circle cx="{cx}" cy="{cy}" r="32" fill="{t['accent_soft']}" stroke="{t['accent']}" stroke-width="1.2"/>
      <circle cx="{cx}" cy="{cy}" r="6" fill="none" stroke="{t['accent']}" stroke-width="1.2" class="ping"/>
      <circle cx="{cx}" cy="{cy}" r="4.5" fill="{t['accent']}" class="pulse"/>
      <line x1="{cx - 118}" y1="{cy}" x2="{cx + 118}" y2="{cy}" stroke="{t['rule']}" stroke-width="1"/>
      <line x1="{cx}" y1="{cy - 118}" x2="{cx}" y2="{cy + 118}" stroke="{t['rule']}" stroke-width="1"/>
      <g class="orbit">
        <circle cx="{cx + 68}" cy="{cy - 68}" r="4.5" fill="{t['ink']}"/>
        <circle cx="{cx - 50}" cy="{cy + 82}" r="3.5" fill="{t['accent']}"/>
      </g>
      <text x="{cx + 76}" y="{cy - 74}" class="mono fade" font-size="9.5" letter-spacing="1.5" fill="{t['muted']}" style="animation-delay:0.55s">AI · WEB</text>
      <text x="{cx - 118}" y="{cy + 98}" class="mono fade" font-size="9.5" letter-spacing="1.5" fill="{t['muted']}" style="animation-delay:0.65s">DHAKA · BD</text>
    </g>
    """

    body = f"""
    {"".join(lines)}
    <!-- Top masthead bar -->
    <rect x="40" y="32" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.02s"/>
    <circle cx="48" cy="54" r="5" fill="none" stroke="{t['accent']}" stroke-width="1" class="ping"/>
    <circle cx="48" cy="54" r="4" fill="{t['accent']}" class="pulse"/>
    <text x="60" y="58" class="mono fade" font-size="11" letter-spacing="2" fill="{t['muted']}" style="animation-delay:0.08s">{HANDLE}  ·  PROFILE EDITION</text>
    <text x="960" y="58" text-anchor="end" class="mono fade" font-size="11" letter-spacing="2" fill="{t['muted']}" style="animation-delay:0.12s">UPDATED {esc(stats['updated'])}</text>
    <rect x="40" y="74" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.1s"/>

    {decor}

    <!-- Display typography -->
    <text x="40" y="138" class="mono rise" font-size="11" letter-spacing="2.4" fill="{t['accent']}" style="animation-delay:0.05s">00  —  HELLO, WORLD</text>
    <text x="36" y="218" class="serif rise" font-size="76" font-weight="400" letter-spacing="-1.5" fill="{t['ink']}" style="animation-delay:0.14s">Md. Fahim</text>
    <text x="36" y="288" class="serif rise" font-size="76" font-style="italic" font-weight="400" letter-spacing="-1.5" fill="{t['accent']}" style="animation-delay:0.24s">Imam<tspan font-style="normal" fill="{t['ink']}">.</tspan></text>

    <!-- Subtitle -->
    <text x="40" y="332" class="sans rise" font-size="16" fill="{t['ink_soft']}" style="animation-delay:0.34s">Frontend &amp; full-stack builder  ·  AI automation &amp; ML enthusiast</text>

    <!-- Bottom rule -->
    <rect x="40" y="362" width="920" height="1.5" fill="{t['ink']}" class="draw" style="animation-delay:0.3s"/>
    """
    return svg_wrap(w, h, body, t)


def make_about(t: dict) -> str:
    w, h = 1000, 260
    pillars = [
        ("WEB & FULL-STACK", "Responsive interfaces in React,", "Next.js, TypeScript & Flutter."),
        ("AI & AUTOMATION", "Exploring ML pipelines, bots,", "and automated workflows."),
        ("ALWAYS LEARNING", "Competitive coding in C++,", "hackathons, and shipping fast."),
    ]
    pillar_svg = []
    for i, (label, line1, line2) in enumerate(pillars):
        x = 40 + i * 314
        delay = 0.18 + i * 0.12
        pillar_svg.append(
            f'<rect x="{x}" y="156" width="28" height="2" fill="{t["accent"]}" class="draw" style="animation-delay:{delay:.2f}s"/>'
            f'<text x="{x}" y="178" class="mono rise" font-size="10" letter-spacing="2" fill="{t["muted"]}" style="animation-delay:{delay + 0.05:.2f}s">{esc(label)}</text>'
            f'<text x="{x}" y="202" class="sans rise" font-size="13.5" fill="{t["ink_soft"]}" style="animation-delay:{delay + 0.10:.2f}s">{esc(line1)}</text>'
            f'<text x="{x}" y="220" class="sans rise" font-size="13.5" fill="{t["ink_soft"]}" style="animation-delay:{delay + 0.15:.2f}s">{esc(line2)}</text>'
        )

    body = f"""
    <text x="40" y="42" class="mono fade" font-size="11" letter-spacing="2.2" fill="{t['muted']}">01  —  ABOUT</text>
    <text x="960" y="42" text-anchor="end" class="mono fade pulse" font-size="11" letter-spacing="2" fill="{t['accent']}">OPEN TO COLLABORATION</text>
    <rect x="40" y="56" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.05s"/>

    <text x="40" y="100" class="serif rise" font-size="30" fill="{t['ink']}" style="animation-delay:0.08s">Turning curiosity about <tspan font-style="italic" fill="{t['accent']}">AI &amp; web systems</tspan></text>
    <text x="40" y="136" class="serif rise" font-size="30" fill="{t['ink']}" style="animation-delay:0.16s">into clean, shipped products.</text>

    {"".join(pillar_svg)}

    <rect x="40" y="246" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.45s"/>
    """
    return svg_wrap(w, h, body, t)


def make_work_card(
    t: dict,
    index: str,
    title: str,
    subtitle: str,
    tags: list[str],
    meta_right: str,
    show_section_header: bool = False,
) -> str:
    top_pad = 64 if show_section_header else 14
    card_h = 148
    h = top_pad + card_h + 14
    w = 1000

    header = ""
    if show_section_header:
        header = (
            f'<text x="40" y="34" class="mono" font-size="11" letter-spacing="2.2" fill="{t["muted"]}">02  —  SELECTED WORK</text>'
            f'<text x="960" y="34" text-anchor="end" class="mono" font-size="11" letter-spacing="2" fill="{t["muted"]}">CLICK TO OPEN REPO ↗</text>'
            f'<rect x="40" y="48" width="920" height="1" fill="{t["rule"]}"/>'
        )

    # Render pill tags
    tag_elems = []
    tx = 112
    ty = top_pad + 104
    for tag in tags:
        tw = max(46, len(tag) * 7.2 + 20)
        tag_elems.append(
            f'<rect x="{tx}" y="{ty}" width="{tw:.1f}" height="24" rx="2" fill="{t["bg"]}" stroke="{t["rule"]}" stroke-width="1"/>'
            f'<text x="{tx + tw/2:.1f}" y="{ty + 15.5}" text-anchor="middle" class="mono" font-size="10" letter-spacing="0.8" fill="{t["ink_soft"]}">{esc(tag)}</text>'
        )
        tx += tw + 8

    body = f"""
    {header}
    <rect x="40" y="{top_pad}" width="920" height="{card_h}" rx="3" fill="{t['card']}" stroke="{t['rule']}" stroke-width="1" class="fade"/>
    <rect x="40" y="{top_pad}" width="4" height="{card_h}" fill="{t['accent']}" class="grow-d" style="animation-delay:0.12s"/>
    <rect x="44" y="{top_pad}" width="220" height="1.5" fill="{t['accent']}" opacity="0.5" class="shimmer"/>

    <text x="66" y="{top_pad + 54}" class="mono rise" font-size="13" font-weight="600" letter-spacing="1.5" fill="{t['accent']}" style="animation-delay:0.08s">{esc(index)}</text>
    <text x="112" y="{top_pad + 58}" class="serif rise" font-size="36" fill="{t['ink']}" style="animation-delay:0.12s">{esc(title)}</text>
    <text x="932" y="{top_pad + 48}" text-anchor="end" class="mono fade" font-size="10.5" letter-spacing="1.4" fill="{t['muted']}" style="animation-delay:0.22s">{esc(meta_right)}</text>
    <text x="932" y="{top_pad + 120}" text-anchor="end" class="mono nudge" font-size="16" fill="{t['accent']}">↗</text>

    <text x="112" y="{top_pad + 88}" class="sans rise" font-size="14" fill="{t['ink_soft']}" style="animation-delay:0.18s">{esc(subtitle)}</text>
    <g class="fade" style="animation-delay:0.28s">{"".join(tag_elems)}</g>
    """
    return svg_wrap(w, h, body, t)


def make_toolkit(t: dict) -> str:
    w, h = 1000, 290
    cols = [
        ("LANGUAGES", ["C / C++", "Java", "Python", "TypeScript", "JavaScript", "Dart"]),
        ("WEB & MOBILE", ["React & Next.js", "Tailwind CSS", "Bootstrap", "Flutter", "Firebase", "Netlify / Vercel"]),
        ("AI & DATA", ["TensorFlow", "NumPy", "Pandas", "Jupyter", "Automation", "Selenium"]),
        ("DESIGN & TOOLS", ["Git & GitHub", "Figma", "Photoshop", "Premiere Pro", "After Effects", "Blender"]),
    ]

    col_svgs = []
    for i, (heading, items) in enumerate(cols):
        x = 40 + i * 234
        cd = 0.08 + i * 0.10
        col_svgs.append(
            f'<rect x="{x}" y="82" width="214" height="1" fill="{t["ink"]}" class="draw" style="animation-delay:{cd:.2f}s"/>'
            f'<text x="{x}" y="102" class="mono fade" font-size="10.5" letter-spacing="2" fill="{t["accent"]}" style="animation-delay:{cd + 0.05:.2f}s">{esc(heading)}</text>'
        )
        for j, item in enumerate(items):
            iy = 132 + j * 24
            idly = cd + 0.08 + j * 0.045
            dot_delay = (i * 0.45 + j * 0.35)
            col_svgs.append(
                f'<g class="tk-item">'
                f'<rect x="{x}" y="{iy - 5}" width="4" height="4" fill="{t["accent"]}" class="tk-dot glow-dot" style="animation-delay:{dot_delay:.2f}s"/>'
                f'<text x="{x + 12}" y="{iy}" class="sans rise" font-size="13.5" fill="{t["ink"]}" style="animation-delay:{idly:.2f}s">{esc(item)}</text>'
                f'</g>'
            )

    body = f"""
    <text x="40" y="42" class="mono fade" font-size="11" letter-spacing="2.2" fill="{t['muted']}">03  —  TOOLKIT</text>
    <text x="960" y="42" text-anchor="end" class="mono fade" font-size="11" letter-spacing="2" fill="{t['muted']}">DAILY STACK &amp; CRAFT</text>
    <rect x="40" y="56" width="920" height="1" fill="{t['rule']}" class="draw"/>

    {"".join(col_svgs)}

    <rect x="40" y="276" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.55s"/>
    """
    return svg_wrap(w, h, body, t)


def make_pulse(t: dict, stats: dict) -> str:
    w, h = 1000, 520
    kpis = [
        (str(stats["total_contributions"]), "CONTRIBUTIONS", "LAST 12 MONTHS"),
        (str(stats["commits"]), "COMMITS", "PUBLIC & PRIVATE"),
        (str(stats["public_repos"]), "PUBLIC REPOS", f"{stats['prs']} PRs · {stats['issues']} ISSUES"),
        (f"{stats['longest_streak']}d", "LONGEST STREAK", f"{stats['active_days']} ACTIVE DAYS"),
    ]
    kpi_svgs = []
    for i, (val, label, sub) in enumerate(kpis):
        x = 40 + i * 234
        kd = 0.06 + i * 0.09
        kpi_svgs.append(
            f'<g class="rise kpi-card" style="animation-delay:{kd:.2f}s">'
            f'<rect x="{x}" y="78" width="218" height="92" rx="3" fill="{t["card"]}" stroke="{t["rule"]}" stroke-width="1" class="kpi-box"/>'
            f'<rect x="{x}" y="78" width="44" height="1.5" fill="{t["accent"]}" class="shimmer" style="animation-delay:{i * 0.9:.1f}s"/>'
            f'<text x="{x + 18}" y="128" class="serif" font-size="44" fill="{t["accent"] if i == 0 else t["ink"]}">{esc(val)}</text>'
            f'<text x="{x + 18}" y="148" class="mono" font-size="9.5" letter-spacing="1.6" fill="{t["ink_soft"]}">{esc(label)}</text>'
            f'<text x="{x + 18}" y="162" class="mono" font-size="8.5" letter-spacing="1.2" fill="{t["muted"]}">{esc(sub)}</text>'
            f'</g>'
        )

    # Weekly bar chart (extra breathing room above peak bar so PEAK label never overlaps heading)
    weekly = stats["weekly"]
    n = len(weekly) or 1
    peak = max(weekly) if weekly else 1
    peak_idx = stats.get("peak_week_idx", 0)
    chart_x, chart_w = 40, 920
    chart_bottom, chart_h = 362, 118
    step = chart_w / n
    bar_w = max(4.0, step - 3.0)

    bars = []
    for i, c in enumerate(weekly):
        bx = chart_x + i * step
        bh = 2.5 if c == 0 else max(5.0, (c / peak) * chart_h)
        by = chart_bottom - bh
        if c == 0:
            fill = t["bar_zero"]
            cls = "grow"
        elif i == peak_idx:
            fill = t["accent"]
            cls = "bar-live bar-hit"
        else:
            fill = t["bar_fill"]
            cls = "grow bar-hit"
        delay = 0.015 * i
        bars.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{fill}" class="{cls}" style="animation-delay:{delay:.3f}s"/>'
        )

    # Peak label (positioned cleanly above the bar & below the section label)
    px = chart_x + peak_idx * step + bar_w / 2
    py = chart_bottom - chart_h - 14
    px_clamped = max(80, min(920, px))
    peak_lbl = (
        f'<circle cx="{px:.1f}" cy="{chart_bottom - chart_h:.1f}" r="4.5" fill="none" stroke="{t["accent"]}" stroke-width="1" class="ping"/>'
        f'<circle cx="{px:.1f}" cy="{chart_bottom - chart_h:.1f}" r="3" fill="{t["accent"]}" class="pulse"/>'
        f'<text x="{px_clamped:.1f}" y="{py:.1f}" text-anchor="middle" class="mono fade" '
        f'font-size="9.5" letter-spacing="1.2" fill="{t["accent"]}" style="animation-delay:1.1s">PEAK {peak}</text>'
    )

    # Month ticks
    month_ticks = []
    seen_months = set()
    week_dates = stats.get("week_dates", [])
    for i, dt in enumerate(week_dates):
        ym = dt[:7]
        if ym not in seen_months:
            seen_months.add(ym)
            lbl = datetime.strptime(ym, "%Y-%m").strftime("%b").upper()
            tx = chart_x + i * step
            if tx < 935:
                month_ticks.append(
                    f'<text x="{tx:.1f}" y="{chart_bottom + 18}" class="mono" font-size="9.5" letter-spacing="1" fill="{t["muted"]}">{lbl}</text>'
                )

    # Languages bar
    langs = stats["languages"]
    lang_y = 432
    lang_bars = []
    lx = 40.0
    total_pct = sum(item["pct"] for item in langs) or 100.0
    legend = []
    leg_x = 40.0
    shades = t["lang_shades"]
    for i, item in enumerate(langs):
        seg_w = (item["pct"] / total_pct) * 910.0
        col = shades[i % len(shades)]
        if seg_w > 1:
            lang_bars.append(
                f'<rect x="{lx:.1f}" y="{lang_y}" width="{seg_w:.1f}" height="14" fill="{col}" class="draw lang-seg" style="animation-delay:{0.4 + 0.08*i:.2f}s"/>'
            )
        lx += seg_w + 2.0
        lbl = f"{item['name']} {item['pct']:.1f}%"
        legend.append(
            f'<rect x="{leg_x:.1f}" y="{lang_y + 30}" width="9" height="9" fill="{col}" class="glow-dot" style="animation-delay:{i * 0.4:.2f}s"/>'
            f'<text x="{leg_x + 14:.1f}" y="{lang_y + 38.5}" class="mono" font-size="11" fill="{t["ink"]}">{esc(lbl)}</text>'
        )
        leg_x += max(108, len(lbl) * 7.2 + 30)

    body = f"""
    <text x="40" y="42" class="mono fade" font-size="11" letter-spacing="2.2" fill="{t['muted']}">04  —  PULSE</text>
    <text x="960" y="42" text-anchor="end" class="mono fade" font-size="11" letter-spacing="2" fill="{t['muted']}">GITHUB ACTIVITY SNAPSHOT</text>
    <rect x="40" y="56" width="920" height="1" fill="{t['rule']}" class="draw"/>

    {"".join(kpi_svgs)}

    <text x="40" y="204" class="mono fade" font-size="10" letter-spacing="2" fill="{t['muted']}">WEEKLY CONTRIBUTIONS  ·  52 WEEKS</text>
    {"".join(bars)}
    <rect x="40" y="{chart_bottom}" width="920" height="1.5" fill="{t['ink']}" class="draw"/>
    {peak_lbl}
    {"".join(month_ticks)}

    <text x="40" y="418" class="mono fade" font-size="10" letter-spacing="2" fill="{t['muted']}">LANGUAGES  ·  BY BYTES ACROSS PUBLIC REPOS</text>
    <clipPath id="lang-clip"><rect x="40" y="{lang_y}" width="920" height="14"/></clipPath>
    {"".join(lang_bars)}
    <g clip-path="url(#lang-clip)"><rect x="40" y="{lang_y}" width="160" height="14" fill="#FFFFFF" class="sweep"/></g>
    {"".join(legend)}

    <text x="960" y="502" text-anchor="end" class="mono fade" font-size="9.5" letter-spacing="1.8" fill="{t['muted']}">{HANDLE}  ·  UPDATED {esc(stats['updated'])}</text>
    <rect x="40" y="514" width="920" height="1" fill="{t['rule']}" class="draw" style="animation-delay:0.6s"/>
    """
    return svg_wrap(w, h, body, t)


def make_seismo(t: dict, stats: dict) -> str:
    w, h = 1000, 390
    series = stats["monthly_series"]
    n_months = len(series) or 1
    global_max = max((max(m["counts"]) for m in series if m["counts"]), default=1) or 1

    plot_x = 106
    plot_w = 848
    start_y = 98
    row_gap = 21.5
    max_amp = 42.0

    paths = []
    for r, m in enumerate(series):
        baseline = start_y + r * row_gap
        counts = m["counts"]
        # Resample to 31 points so every month aligns cleanly
        target_n = 31
        vals = []
        for i in range(target_n):
            idx = int(i * (len(counts) - 1) / max(1, target_n - 1)) if counts else 0
            raw = counts[idx] if counts else 0
            vals.append(raw)
        # Light smoothing pass
        smooth = []
        for i in range(target_n):
            lo = max(0, i - 1)
            hi = min(target_n - 1, i + 1)
            smooth.append(sum(vals[lo : hi + 1]) / (hi - lo + 1))

        pts = []
        for i, v in enumerate(smooth):
            px = plot_x + (i / (target_n - 1)) * plot_w
            amp = (math.sqrt(v / global_max) * max_amp) if v > 0 else 0.0
            py = baseline - amp
            pts.append((px, py))

        line_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        fill_d = line_d + f" L {plot_x + plot_w:.1f},{baseline:.1f} L {plot_x:.1f},{baseline:.1f} Z"
        has_peak = max(counts) == global_max and global_max > 0
        stroke = t["accent"] if has_peak else t["ink_soft"]
        sw = "1.6" if has_peak else "1.1"
        month_sum = sum(counts)
        lbl_col = t["accent"] if has_peak else t["muted"]

        sd = 0.08 + r * 0.09
        paths.append(
            f'<text x="40" y="{baseline + 3:.1f}" class="mono fade" font-size="9.5" letter-spacing="1.4" fill="{lbl_col}" style="animation-delay:{sd:.2f}s">{m["label"]}</text>'
            f'<path d="{fill_d}" fill="{t["bg"]}" opacity="0.92"/>'
            f'<path d="{line_d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" class="draw-p" style="animation-delay:{sd:.2f}s"/>'
            f'<text x="962" y="{baseline + 3:.1f}" text-anchor="end" class="mono fade{" pulse" if has_peak else ""}" font-size="8.5" fill="{lbl_col}" style="animation-delay:{sd + 0.35:.2f}s">{month_sum if month_sum else "·"}</text>'
        )

    body = f"""
    <text x="40" y="42" class="mono" font-size="11" letter-spacing="2.2" fill="{t['muted']}">05  —  SEISMOGRAPH</text>
    <text x="960" y="42" text-anchor="end" class="mono" font-size="11" letter-spacing="2" fill="{t['muted']}">DAILY RHYTHM BY MONTH</text>
    <rect x="40" y="56" width="920" height="1" fill="{t['rule']}"/>

    {"".join(paths)}

    <rect x="40" y="370" width="920" height="1" fill="{t['rule']}"/>
    """
    return svg_wrap(w, h, body, t)


def make_contact(t: dict) -> str:
    w, h = 1000, 128
    body = f"""
    <text x="40" y="42" class="mono fade" font-size="11" letter-spacing="2.2" fill="{t['muted']}">06  —  CONNECT</text>
    <text x="960" y="42" text-anchor="end" class="mono fade pulse" font-size="11" letter-spacing="2" fill="{t['accent']}">SAY HELLO</text>
    <rect x="40" y="56" width="920" height="1" fill="{t['rule']}" class="draw"/>
    <text x="40" y="102" class="serif rise" font-size="30" fill="{t['ink']}" style="animation-delay:0.12s">Let&apos;s build something <tspan font-style="italic" fill="{t['accent']}">worth shipping.</tspan></text>
    """
    return svg_wrap(w, h, body, t)


def make_link_button(t: dict, label: str, sub: str) -> str:
    w, h = 490, 92
    body = f"""
    <rect x="18" y="8" width="454" height="74" rx="3" fill="{t['card']}" stroke="{t['rule']}" stroke-width="1" class="fade"/>
    <rect x="18" y="8" width="4" height="74" fill="{t['accent']}" class="grow-d" style="animation-delay:0.1s"/>
    <text x="42" y="42" class="serif rise" font-size="25" fill="{t['ink']}" style="animation-delay:0.12s">{esc(label)}</text>
    <text x="42" y="64" class="mono fade" font-size="10.5" letter-spacing="0.8" fill="{t['muted']}" style="animation-delay:0.2s">{esc(sub)}</text>
    <text x="448" y="52" text-anchor="end" class="mono nudge" font-size="18" fill="{t['accent']}">↗</text>
    """
    return svg_wrap(w, h, body, t)


def make_colophon(t: dict, stats: dict) -> str:
    w, h = 1000, 96
    body = f"""
    <rect x="40" y="20" width="920" height="1" fill="{t['rule']}" class="draw"/>
    <text x="40" y="58" class="serif rise" font-size="20" font-style="italic" fill="{t['ink']}" style="animation-delay:0.1s">Thanks for reading.</text>
    <text x="960" y="56" text-anchor="end" class="mono fade" font-size="10" letter-spacing="1.8" fill="{t['muted']}" style="animation-delay:0.2s">{HANDLE}  ·  {esc(stats['updated'])}  ·  SCRIPTS/BUILD.PY</text>
    """
    return svg_wrap(w, h, body, t)


def build_all(refresh: bool = False) -> None:
    stats = load_stats(refresh=refresh)
    for theme_name, out_dir in [("light", OUT_LIGHT), ("dark", OUT_DARK)]:
        t = THEMES[theme_name]
        out_dir.mkdir(parents=True, exist_ok=True)
        files = {
            "header.svg": make_header(t, stats),
            "about.svg": make_about(t),
            "work-aitechventure.svg": make_work_card(
                t,
                "01",
                "AiTechVenture",
                "AI & technology discovery hub with an automated weekly Saturday newsletter.",
                ["TypeScript", "Next.js", "AI", "Vercel"],
                "LIVE · AITECHVENTURE.VERCEL.APP",
                show_section_header=True,
            ),
            "work-eventify.svg": make_work_card(
                t,
                "02",
                "Eventify",
                "Full-stack MERN university event platform with auth, admin views & certificates.",
                ["JavaScript", "MERN", "Hackathon", "Vercel"],
                "LIVE · EVENTIFY-65X7.VERCEL.APP",
            ),
            "work-finflow.svg": make_work_card(
                t,
                "03",
                "Finflow",
                "Cross-platform daily expense tracker built with Flutter and clean mobile UX.",
                ["Flutter", "Dart", "Mobile"],
                "GITHUB REPO",
            ),
            "toolkit.svg": make_toolkit(t),
            "pulse.svg": make_pulse(t, stats),
            "seismo.svg": make_seismo(t, stats),
            "contact.svg": make_contact(t),
            "link-linkedin.svg": make_link_button(t, "LinkedIn", "linkedin.com/in/md-fahim-imam"),
            "link-facebook.svg": make_link_button(t, "Facebook", "facebook.com/fahim.siam.733"),
            "colophon.svg": make_colophon(t, stats),
        }
        for name, content in files.items():
            (out_dir / name).write_text(content, encoding="utf-8")
    print(f"Generated {len(files)} SVGs per theme (light + dark) using stats updated {stats['updated']}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GitHub profile SVGs")
    parser.add_argument("--refresh", action="store_true", help="Refresh stats from GitHub GraphQL API via gh CLI")
    args = parser.parse_args()
    build_all(refresh=args.refresh)


if __name__ == "__main__":
    main()

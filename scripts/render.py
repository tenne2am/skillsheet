#!/usr/bin/env python3
"""Render skillsheet.yaml to Markdown, HTML, PDF, Word, and Excel.

Usage:
  python3 scripts/render.py                # render md + html + summary + pdf + docx + xlsx
  python3 scripts/render.py --html-only    # render md + html + summary only
  python3 scripts/render.py --no-docx      # skip Word
  python3 scripts/render.py --no-xlsx      # skip Excel

Requires: python3, pyyaml. PDF requires google-chrome-stable (headless).
Word/Excel require python-docx and openpyxl (see requirements.txt).
"""

from __future__ import annotations

import argparse
import html
import math
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

try:
    import yaml
except ImportError:
    print("Missing dependency: pyyaml. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skillsheet.yaml"
DIST = ROOT / "dist"


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def join(items: list[object] | None, sep: str = ", ") -> str:
    if not items:
        return ""
    return sep.join(str(x) for x in items if x)


def format_period(item: dict) -> str:
    """Start/end term, falling back to a legacy free-form period."""
    start = item.get("start")
    end = item.get("end")
    duration = item.get("duration")
    if start and end:
        start_s, end_s = str(start), str(end)
        base = start_s if start_s == end_s else f"{start_s}〜{end_s}"
        if duration:
            base += f"（{duration}）"
        return base
    return str(item.get("period") or "")


YM_RE = re.compile(r"(\d{4})\s*年\s*(\d{1,2})?\s*月?")


def parse_ym(value: object) -> tuple[int, int] | None:
    """Parse '2025年5月' style strings into (year, month)."""
    if not value:
        return None
    m = YM_RE.search(str(value))
    if not m:
        return None
    year = int(m.group(1))
    month = int(m.group(2) or 1)
    if not 1 <= month <= 12:
        month = 1
    return (year, month)


def format_months(months: int) -> str:
    months = max(1, int(months))
    years, rem = divmod(months, 12)
    if years and rem:
        return f"{years}年{rem}ヶ月"
    if years:
        return f"{years}年"
    return f"{rem}ヶ月"


def span_of(jobs: list[dict] | None, *, professional_only: bool = False) -> dict | None:
    """Career span (inclusive months) across jobs with start/end dates."""
    starts: list[tuple[int, int]] = []
    ends: list[tuple[int, int]] = []
    for job in jobs or []:
        if professional_only and job.get("professional") is False:
            continue
        start = parse_ym(job.get("start"))
        if not start:
            continue
        end = parse_ym(job.get("end"))
        if end is None:
            today = date.today()
            end = (today.year, today.month)
        starts.append(start)
        ends.append(end)
    if not starts or not ends:
        return None
    first, last = min(starts), max(ends)
    months = (last[0] - first[0]) * 12 + (last[1] - first[1]) + 1
    months = max(1, months)
    today = date.today()
    end_label = (
        "現在"
        if (last[0], last[1]) >= (today.year, today.month)
        else f"{last[0]}年{last[1]}月"
    )
    start_label = f"{first[0]}年{first[1]}月"
    return {
        "months": months,
        "duration": format_months(months),
        "start": start_label,
        "end": end_label,
        "range": f"{start_label}〜{end_label}",
    }


def unique_techs(jobs: list[dict] | None) -> list[str]:
    seen: list[str] = []
    for job in jobs or []:
        for tech in job.get("stack") or []:
            name = str(tech).strip()
            if name and name not in seen:
                seen.append(name)
    return seen


def pick_result(job: dict) -> str:
    """Pick the most notable result: first with a measurable number, else the first."""
    results = [str(r) for r in job.get("results") or [] if r]
    if not results:
        return ""
    for item in results:
        if re.search(r"\d", item):
            return item
    return results[0]


def render_profile(profile: dict, *, show_name: bool = True) -> str:
    name = esc(profile.get("name") or "Your Name")
    title = esc(profile.get("title") or "")
    parts: list[str] = []
    for key in ("location", "email"):
        val = profile.get(key)
        if val:
            parts.append(esc(val))
    for key in ("github", "portfolio"):
        val = profile.get(key)
        if val:
            url = val if str(val).startswith("http") else f"https://{val}"
            parts.append(f'<a href="{esc(url)}">{esc(val)}</a>')
    for link in profile.get("links") or []:
        label = esc(link.get("label") or link.get("url") or "link")
        url = esc(link.get("url") or "#")
        parts.append(f'<a href="{url}">{label}</a>')
    contact = " · ".join(parts)
    blocks: list[str] = []
    if show_name:
        blocks.append(f"<h1>{name}</h1>")
    if title:
        blocks.append(f'<p class="title">{title}</p>')
    if contact:
        blocks.append(f'<p class="contact">{contact}</p>')
    inner = "\n  ".join(blocks)
    return f"""
<header class=\"page-header\">
  {inner}
</header>
"""


def render_skills(skills: list[dict]) -> str:
    rows = []
    for group in skills or []:
        cat = esc(group.get("category", ""))
        items = join(group.get("items"))
        rows.append(
            f"<tr><th>{cat}</th><td>{esc(items)}</td></tr>"
        )
    if not rows:
        return ""
    return """
<section>
  <h2>スキル</h2>
  <table class=\"skills\">
    <tbody>
      {rows}
    </tbody>
  </table>
</section>
""".format(rows="\n      ".join(rows))


def render_strengths(strengths: list[str], team_experience: list[str] | None = None) -> str:
    if not strengths and not team_experience:
        return ""
    parts = []
    if strengths:
        lis = "\n      ".join(f"<li>{esc(s)}</li>" for s in strengths)
        parts.append(f'<ul class="bullets">\n      {lis}\n  </ul>')
    if team_experience:
        lis = "\n      ".join(f"<li>{esc(s)}</li>" for s in team_experience)
        parts.append(
            '<h3 class="subhead">チームでの経験</h3>\n  <ul class="bullets">\n      '
            + lis
            + "\n  </ul>"
        )
    body = "\n  ".join(parts)
    return f"""
<section>
  <h2>強み</h2>
  {body}
</section>
"""


DETAIL_FIELDS = [
    ("team", "チーム規模・構成"),
    ("background", "背景"),
    ("issues", "課題"),
    ("architecture", "アーキテクチャ"),
    ("improvements", "取り組み・改善"),
    ("appeal", "アピール"),
    ("results", "成果・価値"),
]


def render_detail(label: str, items: list) -> str:
    if not items:
        return ""
    lis = "\n        ".join(f"<li>{esc(x)}</li>" for x in items)
    return f"""
      <div class="detail">
        <div class="detail-label">{esc(label)}</div>
        <ul class="bullets">
        {lis}
        </ul>
      </div>"""


def render_experience(experience: list[dict]) -> str:
    blocks = []
    for item in experience or []:
        project = esc(item.get("project"))
        period = esc(format_period(item))
        roles = esc(join(item.get("roles"), " / "))
        phases = esc(join(item.get("phases"), "・"))
        stack = esc(join(item.get("stack")))
        meta = f'<span class="meta-label">役割:</span> {roles}'
        if phases:
            meta += f' <span class="meta-sep">｜</span> <span class="meta-label">工程:</span> {phases}'
        overview_lines = [
            line.strip()
            for line in str(item.get("overview") or "").splitlines()
            if line.strip()
        ]
        overview = esc("".join(overview_lines))
        details = "".join(
            render_detail(label, item.get(key) or []) for key, label in DETAIL_FIELDS
        )
        blocks.append(
            f"""
    <article class=\"job\">
      <div class=\"job-head\">
        <h3>{project}</h3>
        <span class=\"period\">{period}</span>
      </div>
      <p class=\"meta\">{meta}</p>
      <p class=\"stack\"><span class=\"meta-label\">Stack:</span> {stack}</p>
      {f'<p class="overview">{overview}</p>' if overview else ''}
      {details}
    </article>"""
        )
    return """
<section>
  <h2>職務経歴</h2>
{blocks}
</section>
""".format(blocks="\n".join(blocks))


def render_education(education: list[dict]) -> str:
    if not education:
        return ""
    rows = []
    for e in education:
        degree = esc(e.get("degree"))
        graduated = esc(e.get("graduated"))
        rows.append(f"<div class=\"edu-item\"><div class=\"edu-degree\">{degree}</div><div class=\"edu-meta\">{graduated}</div></div>")
        for note in e.get("notes") or []:
            rows.append(f"<p class=\"edu-note\">{esc(note)}</p>")
    return """
<section>
  <h2>学歴</h2>
  {rows}
</section>
""".format(rows="\n  ".join(rows))


def render_other(other: dict) -> str:
    if not other:
        return ""
    parts = []
    ai = other.get("ai_usage") or []
    if ai:
        parts.append(f"<p><strong>生成AI:</strong> {esc(join(ai, '、'))}</p>")
    langs = other.get("languages") or []
    if langs:
        parts.append(f"<p><strong>外国語:</strong> {esc(join(langs, '、'))}</p>")
    else:
        parts.append("<p><strong>外国語:</strong> なし</p>")
    if not parts:
        return ""
    return """
<section>
  <h2>その他</h2>
  {body}
</section>
""".format(body="\n  ".join(parts))


SUMMARY_CSS = """
    :root {
      --ink: #1f2937;
      --muted: #6b7280;
      --line: #d1d5db;
      --accent: #0f766e;
      --accent-soft: #ccfbf1;
      --bg: #ffffff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: #f3f4f6;
      color: var(--ink);
      font: 14px/1.65 -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Noto Sans JP", "Segoe UI", sans-serif;
    }
    .page {
      max-width: 980px;
      margin: 24px auto;
      background: var(--bg);
      padding: 40px 44px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
    }
    h1 { margin: 0; font-size: 28px; letter-spacing: .02em; }
    h2 {
      margin: 30px 0 10px;
      font-size: 15px;
      color: var(--accent);
      border-bottom: 1px solid var(--line);
      padding-bottom: 4px;
      letter-spacing: .04em;
    }
    p { margin: 0 0 8px; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .hero { display: flex; flex-wrap: wrap; gap: 20px; justify-content: space-between; align-items: flex-start; }
    .hero-main { flex: 1 1 320px; }
    .title { margin-top: 4px; font-size: 15px; font-weight: 600; }
    .contact { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
    .chip-link {
      display: inline-block;
      padding: 3px 10px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: #f9fafb;
      font-size: 12px;
      color: var(--accent);
    }
    .stats { display: grid; grid-template-columns: repeat(4, minmax(132px, 1fr)); gap: 10px; flex: 1 1 540px; }
    .stat { border: 1px solid var(--line); border-left: 3px solid var(--accent); background: #f9fafb; padding: 10px 12px; }
    .stat-value { font-size: 18px; font-weight: 700; letter-spacing: .01em; white-space: nowrap; }
    .stat-label { font-size: 11px; color: var(--muted); letter-spacing: .06em; }
    .stat-sub { font-size: 11px; color: var(--muted); }
    .summary { margin-top: 4px; white-space: pre-line; }
    .table-wrap { overflow-x: auto; }
    table.timeline { width: 100%; border-collapse: collapse; font-size: 13px; }
    table.timeline th, table.timeline td { padding: 8px 10px; vertical-align: top; border-bottom: 1px solid #eef0f2; text-align: left; }
    table.timeline thead th { font-size: 11px; color: var(--muted); letter-spacing: .06em; background: #f9fafb; border-bottom: 1px solid var(--line); white-space: nowrap; }
    table.timeline .period { white-space: nowrap; }
    table.timeline .period .dur { display: block; font-size: 11px; color: var(--muted); }
    table.timeline .proj { font-weight: 600; }
    table.timeline .overview { margin-top: 3px; font-size: 12px; color: var(--muted); }
    table.timeline .role { font-size: 12px; white-space: nowrap; min-width: 118px; }
    table.timeline .stack { font-size: 12px; color: #374151; }
    table.timeline .result { font-size: 12px; }
    .bullets { margin: 6px 0 0; padding-left: 18px; }
    .bullets li { margin: 3px 0; }
    .like-list { list-style: none; margin: 6px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
    .like-list li { border: 1px solid var(--line); background: var(--accent-soft); border-radius: 999px; padding: 4px 12px; font-size: 13px; }
    .outputs { list-style: none; margin: 6px 0 0; padding: 0; }
    .outputs li { padding: 7px 0; border-bottom: 1px solid #eef0f2; }
    .outputs li:last-child { border-bottom: none; }
    .outputs .desc { display: block; font-size: 12px; color: var(--muted); }
    .skill-group { margin-top: 10px; }
    .skill-cat { font-size: 12px; font-weight: 700; color: #374151; letter-spacing: .04em; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
    .chip {
      display: inline-block;
      padding: 3px 10px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: #f9fafb;
      font-size: 12px;
      color: #374151;
    }
    .chip.emph { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
    .chip-count { display: inline-block; margin-left: 5px; padding: 0 5px; border-radius: 8px; background: rgba(0,0,0,.08); font-size: 10px; }
    .chip.emph .chip-count { background: rgba(255,255,255,.28); }
    .footnote { margin-top: 26px; font-size: 11px; color: var(--muted); }
    @media print {
      body { background: #fff; font-size: 12px; line-height: 1.5; }
      .page { margin: 0; max-width: none; padding: 0; box-shadow: none; }
      a { color: inherit; }
      h2 { margin: 16px 0 6px; break-after: avoid; }
      .stat-value { font-size: 16px; }
      table.timeline th, table.timeline td { padding: 5px 6px; font-size: 11px; }
      .chip-link, .chip, .like-list li { font-size: 11px; }
    }
    @page { margin: 12mm 11mm; size: A4; }
"""


def render_summary_html(data: dict, *, show_name: bool = True) -> str:
    """One-page summary: career years, URLs, appeal points, likes, outputs, tech, job history."""
    profile = data.get("profile") or {}
    jobs = data.get("experience") or []
    emphasis = set(data.get("emphasis") or [])

    professional = span_of(jobs, professional_only=True)
    total = span_of(jobs)
    if professional and total and professional["months"] == total["months"]:
        total = None  # avoid a duplicate card when nothing is excluded

    techs = unique_techs(jobs)
    stats: list[tuple[str, str, str]] = []
    if professional:
        stats.append(("エンジニア歴", professional["duration"], professional["range"]))
    if total:
        stats.append(("総経験期間", total["duration"], total["range"]))
    stats.append(("プロジェクト", f"{len(jobs)}件", "職務経歴"))
    stats.append(("経験技術", f"{len(techs)}種類", "使用経験のある技術"))

    # --- hero: name / title / URLs ---
    name = esc(profile.get("name") or "Your Name")
    title = esc(profile.get("title") or "")
    heading = name if show_name else (title or "Skillsheet")
    url_chips: list[str] = []
    for key in ("github", "portfolio"):
        val = profile.get(key)
        if val:
            val = str(val)
            url = val if val.startswith("http") else f"https://{val}"
            url_chips.append(f'<a class="chip-link" href="{esc(url)}">{esc(val)}</a>')
    for link in profile.get("links") or []:
        url = str(link.get("url") or "")
        label = str(link.get("label") or url or "link")
        if url:
            url_chips.append(f'<a class="chip-link" href="{esc(url)}">{esc(label)}</a>')
        else:
            url_chips.append(f'<span class="chip-link">{esc(label)}</span>')
    for key in ("location", "email"):
        val = profile.get(key)
        if val:
            if key == "email":
                url_chips.append(f'<a class="chip-link" href="mailto:{esc(val)}">{esc(val)}</a>')
            else:
                url_chips.append(f'<span class="chip-link">{esc(val)}</span>')

    stat_blocks = "\n      ".join(
        f'<div class="stat"><div class="stat-value">{esc(value)}</div>'
        f'<div class="stat-label">{esc(label)}</div>'
        f'<div class="stat-sub">{esc(sub)}</div></div>'
        for label, value, sub in stats
    )

    # --- summary of work experience ---
    summary_raw = (data.get("summary") or "").strip()
    summary_html = (
        f'<p class="summary">{esc(summary_raw)}</p>' if summary_raw else ""
    )

    rows: list[str] = []
    for job in jobs:
        j_start, j_end = parse_ym(job.get("start")), parse_ym(job.get("end"))
        today = date.today()
        if j_start and j_end:
            start_label = f"{j_start[0]}年{j_start[1]}月"
            end_label = (
                "現在"
                if j_end >= (today.year, today.month)
                else f"{j_end[0]}年{j_end[1]}月"
            )
            period = esc(start_label if start_label == end_label else f"{start_label}〜{end_label}")
        else:
            period = esc(format_period(job))
        duration = ""
        if j_start:
            if j_end is None:
                j_end = (today.year, today.month)
            duration = esc(format_months(
                (j_end[0] - j_start[0]) * 12 + (j_end[1] - j_start[1]) + 1
            ))
        overview = esc("".join(
            line.strip() for line in str(job.get("overview") or "").splitlines() if line.strip()
        ))
        roles = esc(join(job.get("roles"), " / "))
        stack = esc(join(job.get("stack"), ", "))
        result = esc(pick_result(job))
        rows.append(
            "        <tr>"
            f'<td class="period">{period}<span class="dur">{duration}</span></td>'
            f'<td><div class="proj">{esc(job.get("project"))}</div>'
            f'<div class="overview">{overview}</div></td>'
            f'<td class="role">{roles}</td>'
            f'<td class="stack">{stack}</td>'
            f'<td class="result">{result}</td>'
            "</tr>"
        )
    table = ""
    if rows:
        table = f"""
  <div class="table-wrap">
    <table class="timeline">
      <thead>
        <tr><th>期間</th><th>プロジェクト</th><th>役割</th><th>使用技術</th><th>主な成果</th></tr>
      </thead>
      <tbody>
{chr(10).join(rows)}
      </tbody>
    </table>
  </div>"""

    # --- appeal points ---
    strengths = [str(s) for s in data.get("strengths") or []]
    appeal_html = ""
    if strengths:
        lis = "\n      ".join(f"<li>{esc(s)}</li>" for s in strengths)
        appeal_html = f'<ul class="bullets">\n      {lis}\n    </ul>'

    # --- likes (好きな技術・こと) ---
    like_items = []
    for item in data.get("likes") or []:
        if isinstance(item, dict):
            label = str(item.get("label") or item.get("name") or "")
            url = str(item.get("url") or "")
        else:
            label, url = str(item), ""
        if not label:
            continue
        like_items.append(
            f'<li><a href="{esc(url)}">{esc(label)}</a></li>' if url else f"<li>{esc(label)}</li>"
        )
    likes_html = ""
    if like_items:
        likes_html = '<ul class="like-list">\n      ' + "\n      ".join(like_items) + "\n    </ul>"

    # --- outputs (発信・制作物) ---
    output_items = []
    for item in data.get("outputs") or []:
        label = str(item.get("label") or item.get("title") or "output")
        url = str(item.get("url") or "")
        desc = str(item.get("description") or item.get("desc") or "")
        inner = f'<a href="{esc(url)}">{esc(label)}</a>' if url else f"<strong>{esc(label)}</strong>"
        output_items.append(
            f"<li>{inner}" + (f'<span class="desc">{esc(desc)}</span>' if desc else "") + "</li>"
        )
    outputs_html = ""
    if output_items:
        outputs_html = f'<ul class="outputs">\n      {"\n      ".join(output_items)}\n    </ul>'

    # --- experienced tech ---
    usage: dict[str, int] = {}
    for job in jobs:
        for tech in {str(t).strip() for t in job.get("stack") or [] if t}:
            usage[tech] = usage.get(tech, 0) + 1
    categorized: set[str] = set()
    skill_groups: list[str] = []
    for group in data.get("skills") or []:
        chips: list[str] = []
        for item in group.get("items") or []:
            name_s = str(item)
            categorized.add(name_s)
            count = usage.get(name_s, 0)
            badge = f'<span class="chip-count">{count}</span>' if count else ""
            cls = "chip emph" if name_s in emphasis else "chip"
            chips.append(f'<span class="{cls}">{esc(name_s)}{badge}</span>')
        if chips:
            skill_groups.append(
                f'<div class="skill-group"><div class="skill-cat">{esc(group.get("category", ""))}</div>'
                f'<div class="chips">{" ".join(chips)}</div></div>'
            )
    extra = [t for t in techs if t not in categorized]
    if extra:
        chips = []
        for tech in extra:
            count = usage.get(tech, 0)
            badge = f'<span class="chip-count">{count}</span>' if count else ""
            cls = "chip emph" if tech in emphasis else "chip"
            chips.append(f'<span class="{cls}">{esc(tech)}{badge}</span>')
        skill_groups.append(
            '<div class="skill-group"><div class="skill-cat">その他使用技術</div>'
            f'<div class="chips">{" ".join(chips)}</div></div>'
        )
    tech_html = "\n    ".join(skill_groups)

    sections = []
    if summary_html or table:
        sections.append(
            f'<section>\n  <h2>職務要約</h2>\n  {summary_html}\n  <h2>職務経歴サマリ</h2>{table}\n</section>'
        )
    if appeal_html:
        sections.append(f'<section>\n  <h2>アピールポイント</h2>\n  {appeal_html}\n</section>')
    if likes_html:
        sections.append(f'<section>\n  <h2>好きな技術・こと</h2>\n  {likes_html}\n</section>')
    if outputs_html:
        sections.append(f'<section>\n  <h2>アウトプット</h2>\n  {outputs_html}\n</section>')
    if tech_html:
        sections.append(f'<section>\n  <h2>経験技術</h2>\n    {tech_html}\n</section>')

    page_title = heading

    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{page_title} - Summary</title>
  <style>{SUMMARY_CSS}  </style>
</head>
<body>
  <main class="page">
  <header class="hero">
    <div class="hero-main">
      <h1>{heading}</h1>
      {f'<p class="title">{title}</p>' if (title and show_name) else ''}
      <div class="contact">
      {" ".join(url_chips)}
      </div>
    </div>
    <div class="stats">
      {stat_blocks}
    </div>
  </header>
{chr(10).join(sections)}
  <p class="footnote">generated from skillsheet.yaml by scripts/render.py</p>
  </main>
</body>
</html>
"""


def render_markdown(data: dict) -> str:
    profile = data.get("profile") or {}
    emphasis = set(data.get("emphasis") or [])
    lines: list[str] = [
        "<!-- generated from skillsheet.yaml by scripts/render.py -->",
        "",
        f"# {profile.get('name') or 'Your Name'}",
    ]
    if profile.get("title"):
        lines.append(str(profile["title"]))

    contact: list[str] = []
    for key in ("location", "email"):
        if profile.get(key):
            contact.append(str(profile[key]))
    for key in ("github", "portfolio"):
        val = profile.get(key)
        if val:
            val = str(val)
            url = val if val.startswith("http") else f"https://{val}"
            contact.append(f"[{val}]({url})")
    for link in profile.get("links") or []:
        label = link.get("label") or link.get("url")
        url = link.get("url") or "#"
        if label:
            contact.append(f"[{label}]({url})")
    if contact:
        lines.append(" · ".join(contact))
    lines.append("")

    summary = (data.get("summary") or "").strip()
    if summary:
        lines += ["## 職務要約", summary, ""]

    if data.get("skills"):
        lines.append("## スキル")
        for group in data["skills"]:
            items = [
                f"**{item}**" if item in emphasis else str(item)
                for item in group.get("items") or []
            ]
            if not items:
                continue
            lines.append(f"**{group.get('category', '')}** — " + ", ".join(items))
        lines.append("")

    if data.get("strengths") or data.get("team_experience"):
        lines.append("## 強み")
        lines.extend(f"- {s}" for s in data.get("strengths") or [])
        if data.get("strengths") and data.get("team_experience"):
            lines.append("")
        if data.get("team_experience"):
            lines.append("### チームでの経験")
            lines.extend(f"- {s}" for s in data.get("team_experience") or [])
        lines.append("")

    if data.get("experience"):
        lines += ["## 職務経歴", ""]
        for job in data["experience"]:
            lines.append(f"### {job.get('project')} — {format_period(job)}")
            meta: list[str] = []
            if job.get("roles"):
                meta.append(f"**役割:** {' / '.join(str(r) for r in job['roles'])}")
            if job.get("phases"):
                meta.append(f"**工程:** {'・'.join(str(p) for p in job['phases'])}")
            if meta:
                lines.append(" ｜ ".join(meta))
            if job.get("stack"):
                lines.append(f"**Stack:** {', '.join(str(s) for s in job['stack'])}")
            lines.append("")
            overview_lines = [
                line.strip()
                for line in str(job.get("overview") or "").splitlines()
                if line.strip()
            ]
            if overview_lines:
                lines.append("".join(overview_lines))
                lines.append("")
            for key, label in DETAIL_FIELDS:
                items = job.get(key) or []
                if not items:
                    continue
                lines.append(f"**{label}**")
                lines.extend(f"- {x}" for x in items)
                lines.append("")

    if data.get("education"):
        lines.append("## 学歴")
        for edu in data["education"]:
            degree = edu.get("degree", "")
            graduated = edu.get("graduated", "")
            lines.append(f"{degree} — {graduated}" if graduated else str(degree))
            lines.extend(f"- {note}" for note in edu.get("notes") or [])
        lines.append("")

    other = data.get("other") or {}
    other_items: list[str] = []
    if other.get("ai_usage"):
        other_items.append(f"- **生成AI:** {'、'.join(str(x) for x in other['ai_usage'])}")
    if data.get("desired_roles"):
        other_items.append(
            f"- **希望職種:** {' / '.join(str(x) for x in data['desired_roles'])}"
        )
    languages = other.get("languages") or []
    other_items.append(
        f"- **外国語:** {'、'.join(str(x) for x in languages) if languages else 'なし'}"
    )
    lines += ["## その他", *other_items, ""]

    return "\n".join(lines).rstrip() + "\n"


def render_html(data: dict, *, show_name: bool = True) -> str:
    profile = data.get("profile") or {}
    summary_raw = (data.get("summary") or "").strip()
    summary = "<br>".join(esc(line) for line in summary_raw.splitlines() if line.strip())
    title = esc(profile.get("title") or "Skillsheet") if not show_name else esc(profile.get("name") or "Skillsheet")
    body = "\n".join(
        [
            render_profile(profile, show_name=show_name),
            f"<section><h2>職務要約</h2><p class=\"summary\">{summary}</p></section>" if summary else "",
            render_skills(data.get("skills") or []),
            render_strengths(data.get("strengths") or [], data.get("team_experience") or []),
            render_experience(data.get("experience") or []),
            render_education(data.get("education") or []),
            render_other(data.get("other") or {}),
        ]
    )
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} - Skillsheet</title>
  <style>
    :root {{
      --ink: #1f2937;
      --muted: #6b7280;
      --line: #d1d5db;
      --accent: #0f766e;
      --bg: #ffffff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: #f3f4f6;
      color: var(--ink);
      font: 14px/1.65 -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Noto Sans JP", "Segoe UI", sans-serif;
    }}
    .page {{
      max-width: 980px;
      margin: 24px auto;
      background: var(--bg);
      padding: 40px 44px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
    }}
    h1 {{ margin: 0; font-size: 28px; letter-spacing: .02em; }}
    h2 {{
      margin: 28px 0 10px;
      font-size: 15px;
      color: var(--accent);
      border-bottom: 1px solid var(--line);
      padding-bottom: 4px;
      letter-spacing: .04em;
    }}
    h3 {{ margin: 0; font-size: 15px; }}
    p {{ margin: 0 0 8px; }}
    a {{ color: var(--accent); text-decoration: none; }}
    .title {{ margin-top: 4px; font-size: 15px; font-weight: 600; }}
    .contact {{ margin-top: 6px; color: var(--muted); font-size: 13px; }}
    .summary {{ margin-top: 4px; }}
    .skills {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .skills th, .skills td {{ padding: 6px 8px; vertical-align: top; border-bottom: 1px solid #eef0f2; }}
    .skills th {{ width: 150px; text-align: left; color: #374151; font-weight: 600; white-space: nowrap; }}
    .bullets {{ margin: 6px 0 0; padding-left: 18px; }}
    .bullets li {{ margin: 3px 0; }}
    .subhead {{ margin: 12px 0 0; font-size: 13px; color: #374151; }}
    .job {{ padding: 14px 0; border-bottom: 1px solid #eef0f2; break-inside: avoid; }}
    .job:last-child {{ border-bottom: none; }}
    .job-head {{ display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }}
    .period {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
    .meta, .stack, .overview {{ margin: 4px 0 0; font-size: 13px; color: #374151; }}
    .overview {{ margin-top: 8px; }}
    .meta-label {{ color: var(--muted); }}
    .meta-sep {{ color: var(--muted); margin: 0 4px; }}
    .detail {{ margin-top: 10px; }}
    .detail-label {{ font-size: 12px; font-weight: 700; color: var(--accent); letter-spacing: .04em; }}
    .detail .bullets {{ margin-top: 2px; font-size: 13px; }}
    .edu-item {{ display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }}
    .edu-degree {{ font-weight: 600; }}
    .edu-meta {{ color: var(--muted); font-size: 13px; }}
    .edu-note {{ margin-top: 6px; color: #374151; font-size: 13px; }}
    @media print {{
      body {{ background: #fff; font-size: 12px; line-height: 1.5; }}
      .page {{ margin: 0; max-width: none; padding: 0; box-shadow: none; }}
      a {{ color: inherit; }}
      h2 {{ margin: 14px 0 5px; break-after: avoid; }}
      h3 {{ font-size: 14px; }}
      .job {{ padding: 7px 0; break-inside: auto; }}
      .job-head, .detail-label {{ break-after: avoid; }}
      .detail {{ margin-top: 7px; break-inside: avoid; }}
      .detail-label {{ font-size: 11px; }}
      .detail .bullets {{ font-size: 12px; line-height: 1.45; }}
      .meta, .stack, .overview {{ font-size: 12px; }}
      .skills th, .skills td {{ padding: 4px 6px; }}
    }}
    @page {{ margin: 12mm 11mm; size: A4; }}
  </style>
</head>
<body>
  <main class="page">
{body}
  </main>
</body>
</html>
"""


def contact_text(profile: dict) -> str:
    parts: list[str] = []
    for key in ("location", "email"):
        val = profile.get(key)
        if val:
            parts.append(str(val))
    for key in ("github", "portfolio"):
        val = profile.get(key)
        if val:
            parts.append(str(val))
    for link in profile.get("links") or []:
        label = link.get("label") or link.get("url")
        url = link.get("url")
        if label and url:
            parts.append(f"{label}: {url}")
        elif label:
            parts.append(str(label))
    return " · ".join(parts)


def _docx_helpers():
    """Import python-docx lazily so the other outputs still work without it."""
    from docx import Document
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    return Document, WD_TAB_ALIGNMENT, OxmlElement, qn, Cm, Pt, RGBColor


def render_docx(data: dict, path: Path) -> None:
    try:
        Document, WD_TAB_ALIGNMENT, OxmlElement, qn, Cm, Pt, RGBColor = _docx_helpers()
    except ImportError as e:
        raise RuntimeError("python-docx is required for Word output (pip install python-docx)") from e

    font_name = "Yu Gothic"
    ink, muted, accent, line_color = "1F2937", "6B7280", "0F766E", "D1D5DB"
    emphasis = set(data.get("emphasis") or [])
    profile = data.get("profile") or {}

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(1.7)
    section.left_margin = section.right_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = font_name
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.12
    normal_rfonts = normal.element.get_or_add_rPr().get_or_add_rFonts()
    normal_rfonts.set(qn("w:eastAsia"), font_name)

    def clear_theme_fonts(rfonts):
        for attr in ("asciiTheme", "eastAsiaTheme", "hAnsiTheme", "cstheme"):
            key = qn(f"w:{attr}")
            if key in rfonts.attrib:
                del rfonts.attrib[key]

    clear_theme_fonts(normal_rfonts)

    for style_name, size, color in (
        ("Heading 1", 12, accent),
        ("Heading 2", 11.5, ink),
    ):
        style = doc.styles[style_name]
        style.font.name = font_name
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(12 if style_name == "Heading 1" else 8)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.keep_with_next = True
        style_rfonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        style_rfonts.set(qn("w:eastAsia"), font_name)
        clear_theme_fonts(style_rfonts)

    def fmt(run, size: float = 10, bold: bool = False, color: str = ink):
        run.font.name = font_name
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)
        run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), font_name)

    def para(text: str = "", size: float = 10, bold: bool = False, color: str = ink,
             space_after: float = 2):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        if text:
            fmt(p.add_run(text), size, bold, color)
        return p

    def bullet(text: object, size: float = 9.5):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.first_line_indent = Cm(-0.4)
        p.paragraph_format.space_after = Pt(1)
        fmt(p.add_run(f"・{text}"), size)

    def rule():
        p = doc.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), line_color)
        pBdr.append(bottom)
        pPr.append(pBdr)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(5)

    def section_heading(title: str):
        p = doc.add_paragraph(title, style="Heading 1")
        p.paragraph_format.keep_with_next = True

    # Header
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    fmt(p.add_run(profile.get("name") or "Your Name"), 21, True, ink)
    if profile.get("title"):
        para(str(profile["title"]), 11.5, True, ink, 2)
    contact = contact_text(profile)
    if contact:
        para(contact, 9, False, muted, 3)
    rule()

    summary = (data.get("summary") or "").strip()
    if summary:
        section_heading("職務要約")
        p = doc.add_paragraph()
        lines = [ln.strip() for ln in summary.splitlines() if ln.strip()]
        for i, line in enumerate(lines):
            if i:
                p.add_run().add_break()
            fmt(p.add_run(line), 10)

    if data.get("skills"):
        section_heading("スキル")
        for group in data["skills"]:
            items = group.get("items") or []
            if not items:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(1)
            fmt(p.add_run(f"{group.get('category', '')}: "), 9.5, True, ink)
            for i, item in enumerate(items):
                if i:
                    fmt(p.add_run(", "), 9.5)
                fmt(p.add_run(str(item)), 9.5, str(item) in emphasis)

    if data.get("strengths") or data.get("team_experience"):
        section_heading("強み")
        for strength in data.get("strengths") or []:
            bullet(strength)
        if data.get("team_experience"):
            p = para("チームでの経験", 10, True, ink, 2)
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.keep_with_next = True
            for item in data["team_experience"]:
                bullet(item)

    if data.get("experience"):
        section_heading("職務経歴")
        for job in data["experience"]:
            p = doc.add_paragraph(style="Heading 2")
            p.paragraph_format.tab_stops.add_tab_stop(Cm(17.4), WD_TAB_ALIGNMENT.RIGHT)
            fmt(p.add_run(str(job.get("project") or "")), 11.5, True, ink)
            period = format_period(job)
            if period:
                fmt(p.add_run("\t" + period), 9, False, muted)

            meta: list[str] = []
            if job.get("roles"):
                meta.append(f"役割: {' / '.join(str(r) for r in job['roles'])}")
            if job.get("phases"):
                meta.append(f"工程: {'・'.join(str(x) for x in job['phases'])}")
            if meta:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(1)
                fmt(p.add_run(" ｜ ".join(meta)), 9, False, "374151")
            if job.get("stack"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(2)
                fmt(p.add_run("Stack: "), 9, True, muted)
                fmt(p.add_run(", ".join(str(x) for x in job["stack"])), 9, False, "374151")

            overview = "".join(
                ln.strip() for ln in str(job.get("overview") or "").splitlines() if ln.strip()
            )
            if overview:
                para(overview, 10, False, ink, 3)

            for key, label in DETAIL_FIELDS:
                items = job.get(key) or []
                if not items:
                    continue
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(5)
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.keep_with_next = True
                fmt(p.add_run(label), 9.5, True, accent)
                for item in items:
                    bullet(item)

    if data.get("education"):
        section_heading("学歴")
        for edu in data["education"]:
            p = doc.add_paragraph()
            p.paragraph_format.tab_stops.add_tab_stop(Cm(17.4), WD_TAB_ALIGNMENT.RIGHT)
            fmt(p.add_run(str(edu.get("degree") or "")), 10, True, ink)
            if edu.get("graduated"):
                fmt(p.add_run("\t" + str(edu["graduated"])), 9, False, muted)
            for note in edu.get("notes") or []:
                bullet(note, 9.5)

    other = data.get("other") or {}
    has_other = bool(other.get("ai_usage") or other.get("languages") or data.get("desired_roles"))
    if has_other:
        section_heading("その他")
        if data.get("desired_roles"):
            para(f"希望職種: {' / '.join(str(x) for x in data['desired_roles'])}", 9.5)
        if other.get("ai_usage"):
            para(f"生成AI: {'、'.join(str(x) for x in other['ai_usage'])}", 9.5)
        languages = other.get("languages") or []
        para(f"外国語: {'、'.join(str(x) for x in languages) if languages else 'なし'}", 9.5)

    doc.save(path)


def _xlsx_estimate_height(text: object, width: float = 100) -> float:
    lines = 0
    for part in str(text).split("\n"):
        units = sum(2 if ord(ch) > 127 else 1 for ch in part)
        lines += max(1, math.ceil(units / width))
    return max(16, lines * 13.5 + 4)


def render_xlsx(data: dict, path: Path) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.worksheet.properties import PageSetupProperties
    except ImportError as e:
        raise RuntimeError("openpyxl is required for Excel output (pip install openpyxl)") from e

    font_name = "Yu Gothic"
    ink, muted, accent = "FF1F2937", "FF6B7280", "FF0F766E"
    light, line = "FFF0FDFA", "FFD1D5DB"
    emphasis = set(data.get("emphasis") or [])
    profile = data.get("profile") or {}

    body = Font(name=font_name, size=10, color=ink)
    small = Font(name=font_name, size=9, color=ink)
    small_muted = Font(name=font_name, size=9, color=muted)
    bold = Font(name=font_name, size=10, color=ink, bold=True)
    label_font = Font(name=font_name, size=9.5, color=accent, bold=True)
    section_font = Font(name=font_name, size=11, color="FFFFFFFF", bold=True)
    title_font = Font(name=font_name, size=20, color=ink, bold=True)
    subtitle_font = Font(name=font_name, size=11.5, color=ink, bold=True)

    top = Alignment(vertical="top", wrap_text=True)
    top_right = Alignment(vertical="top", horizontal="right", wrap_text=True)
    center = Alignment(vertical="center", wrap_text=True)

    section_fill = PatternFill("solid", fgColor=accent)
    job_fill = PatternFill("solid", fgColor=light)
    thin_bottom = Border(bottom=Side(style="thin", color=line))

    wb = Workbook()
    ws = wb.active
    ws.title = "Skillsheet"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    ws.sheet_properties.tabColor = accent
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.orientation = "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = 0.4
    ws.page_margins.right = 0.4
    ws.page_margins.top = 0.5
    ws.page_margins.bottom = 0.5

    for col, width in zip("ABCDE", (18, 30, 30, 30, 30)):
        ws.column_dimensions[col].width = width

    row = 1

    def write(r: int, c1: int, c2: int, value: object, *, font=body, fill=None,
              align=top, height: float | None = None):
        if c2 > c1:
            ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
        cell = ws.cell(row=r, column=c1, value=value)
        cell.font = font
        cell.alignment = align
        if fill is not None:
            cell.fill = fill
        if height is not None:
            ws.row_dimensions[r].height = height

    def section(title: str):
        nonlocal row
        write(row, 1, 5, title, font=section_font, fill=section_fill, align=center, height=20)
        row += 1

    def labeled(label: str, value: object, *, value_font=body, fill=None):
        nonlocal row
        write(row, 1, 1, label, font=label_font, fill=fill)
        write(row, 2, 5, value, font=value_font, fill=fill,
              height=_xlsx_estimate_height(value))
        row += 1

    # Header
    write(row, 1, 5, profile.get("name") or "Your Name", font=title_font, height=28)
    row += 1
    if profile.get("title"):
        write(row, 1, 5, profile["title"], font=subtitle_font, height=19)
        row += 1
    contact = contact_text(profile)
    if contact:
        write(row, 1, 5, contact, font=small_muted, height=16)
        row += 1
    row += 1

    summary = (data.get("summary") or "").strip()
    if summary:
        section("職務要約")
        lines = [ln.strip() for ln in summary.splitlines() if ln.strip()]
        text = "\n".join(lines)
        write(row, 1, 5, text, font=body, height=_xlsx_estimate_height(text, 130))
        row += 1
        row += 1

    if data.get("skills"):
        section("スキル")
        for group in data["skills"]:
            items = group.get("items") or []
            if not items:
                continue
            text = ", ".join(str(x) for x in items)
            write(row, 1, 1, group.get("category", ""), font=bold)
            write(row, 2, 5, text, font=small, height=_xlsx_estimate_height(text))
            row += 1
        row += 1

    if data.get("strengths") or data.get("team_experience"):
        section("強み")
        first = True
        for strength in data.get("strengths") or []:
            write(row, 1, 1, "強み" if first else "", font=label_font)
            write(row, 2, 5, f"・{strength}", font=body,
                  height=_xlsx_estimate_height(f"・{strength}"))
            row += 1
            first = False
        if data.get("team_experience"):
            write(row, 1, 1, "チームでの経験", font=label_font)
            write(row, 2, 5, "", font=small)
            row += 1
            for item in data["team_experience"]:
                write(row, 1, 1, "", font=small)
                write(row, 2, 5, f"・{item}", font=body,
                      height=_xlsx_estimate_height(f"・{item}"))
                row += 1
        row += 1

    if data.get("experience"):
        section("職務経歴")
        for job in data["experience"]:
            write(row, 1, 3, job.get("project") or "", font=bold, fill=job_fill, height=20)
            write(row, 4, 5, format_period(job), font=small_muted, fill=job_fill,
                  align=top_right, height=20)
            row += 1
            meta: list[str] = []
            if job.get("roles"):
                meta.append(f"役割: {' / '.join(str(x) for x in job['roles'])}")
            if job.get("phases"):
                meta.append(f"工程: {'・'.join(str(x) for x in job['phases'])}")
            if meta:
                labeled("役割 / 工程", " ｜ ".join(meta), value_font=small)
            if job.get("stack"):
                labeled("Stack", ", ".join(str(x) for x in job["stack"]), value_font=small)
            overview = "".join(
                ln.strip() for ln in str(job.get("overview") or "").splitlines() if ln.strip()
            )
            if overview:
                labeled("概要", overview)
            for key, label in DETAIL_FIELDS:
                items = job.get(key) or []
                for i, item in enumerate(items):
                    write(row, 1, 1, label if i == 0 else "", font=label_font)
                    write(row, 2, 5, f"・{item}", font=body,
                          height=_xlsx_estimate_height(f"・{item}"))
                    row += 1
            row += 1

    if data.get("education"):
        section("学歴")
        for edu in data["education"]:
            write(row, 1, 3, edu.get("degree") or "", font=bold, height=18)
            write(row, 4, 5, edu.get("graduated") or "", font=small_muted, align=top_right,
                  height=18)
            row += 1
            for note in edu.get("notes") or []:
                write(row, 1, 1, "", font=small)
                write(row, 2, 5, f"・{note}", font=body,
                      height=_xlsx_estimate_height(f"・{note}"))
                row += 1
        row += 1

    other = data.get("other") or {}
    if other.get("ai_usage") or other.get("languages") or data.get("desired_roles"):
        section("その他")
        if data.get("desired_roles"):
            labeled("希望職種", " / ".join(str(x) for x in data["desired_roles"]))
        if other.get("ai_usage"):
            labeled("生成AI", "、".join(str(x) for x in other["ai_usage"]))
        languages = other.get("languages") or []
        labeled("外国語", "、".join(str(x) for x in languages) if languages else "なし")

    last_row = max(1, row - 1)
    ws.print_area = f"A1:E{last_row}"
    ws.print_title_rows = "1:3"
    wb.properties.title = f"{profile.get('name') or 'Skillsheet'} - Skillsheet"
    wb.properties.creator = "skillsheet"
    wb.save(path)


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    chrome = shutil.which("google-chrome-stable") or shutil.which("google-chrome") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("No Chrome/Chromium found for PDF export (looked for google-chrome-stable/google-chrome/chromium-browser)")
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html-only", action="store_true", help="Render only Markdown and HTML")
    parser.add_argument("--no-docx", action="store_true", help="Skip Word (.docx) output")
    parser.add_argument("--no-xlsx", action="store_true", help="Skip Excel (.xlsx) output")
    parser.add_argument(
        "--public",
        action="store_true",
        help="Also write dist/index.html without the profile name (for GitHub Pages)",
    )
    parser.add_argument("--src", default=str(SRC))
    args = parser.parse_args()

    src = Path(args.src)
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    DIST.mkdir(parents=True, exist_ok=True)
    md_path = DIST / "skillsheet.md"
    html_path = DIST / "skillsheet.html"
    summary_path = DIST / "summary.html"
    pdf_path = DIST / "skillsheet.pdf"
    docx_path = DIST / "skillsheet.docx"
    xlsx_path = DIST / "skillsheet.xlsx"

    md_path.write_text(render_markdown(data), encoding="utf-8")
    print(f"wrote {md_path}")

    html_path.write_text(render_html(data), encoding="utf-8")
    print(f"wrote {html_path}")

    summary_path.write_text(render_summary_html(data, show_name=False), encoding="utf-8")
    print(f"wrote {summary_path}")

    if args.public:
        index_path = DIST / "index.html"
        index_path.write_text(render_html(data, show_name=False), encoding="utf-8")
        print(f"wrote {index_path}")

    if args.html_only:
        return 0

    failed = False

    if not args.no_docx:
        try:
            render_docx(data, docx_path)
            print(f"wrote {docx_path}")
        except Exception as e:
            print(f"Word generation skipped/failed: {e}", file=sys.stderr)
            failed = True

    if not args.no_xlsx:
        try:
            render_xlsx(data, xlsx_path)
            print(f"wrote {xlsx_path}")
        except Exception as e:
            print(f"Excel generation skipped/failed: {e}", file=sys.stderr)
            failed = True

    try:
        render_pdf(html_path, pdf_path)
        print(f"wrote {pdf_path}")
    except Exception as e:
        print(f"PDF generation skipped/failed: {e}", file=sys.stderr)
        print("HTML was generated successfully.", file=sys.stderr)
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Render skillsheet.yaml to skillsheet.md, dist/skillsheet.html, dist/skillsheet.pdf.

Usage:
  python3 scripts/render.py                # render md + html + pdf
  python3 scripts/render.py --html-only    # render md + html (no pdf)

Requires: python3, pyyaml. PDF requires google-chrome-stable (headless).
"""

from __future__ import annotations

import argparse
import html
import shutil
import subprocess
import sys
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


def render_profile(profile: dict) -> str:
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
    return f"""
<header class=\"page-header\">
  <h1>{name}</h1>
  <p class=\"title\">{title}</p>
  {f'<p class=\"contact\">{contact}</p>' if contact else ''}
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


def render_strengths(strengths: list[str]) -> str:
    if not strengths:
        return ""
    lis = "\n      ".join(f"<li>{esc(s)}</li>" for s in strengths)
    return f"""
<section>
  <h2>強み</h2>
  <ul class=\"bullets\">
      {lis}
  </ul>
</section>
"""


def render_experience(experience: list[dict]) -> str:
    blocks = []
    for item in experience or []:
        project = esc(item.get("project"))
        period = esc(item.get("period"))
        roles = esc(join(item.get("roles"), " / "))
        phases = esc(join(item.get("phases"), "・"))
        stack = esc(join(item.get("stack")))
        highlights = item.get("highlights") or []
        hl = "\n          ".join(f"<li>{esc(h)}</li>" for h in highlights)
        meta = f'<span class="meta-label">役割:</span> {roles}'
        if phases:
            meta += f' <span class="meta-sep">｜</span> <span class="meta-label">工程:</span> {phases}'
        blocks.append(
            f"""
    <article class=\"job\">
      <div class=\"job-head\">
        <h3>{project}</h3>
        <span class=\"period\">{period}</span>
      </div>
      <p class=\"meta\">{meta}</p>
      <p class=\"stack\"><span class=\"meta-label\">Stack:</span> {stack}</p>
      <ul class=\"bullets\">
          {hl}
      </ul>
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

    if data.get("strengths"):
        lines.append("## 強み")
        lines.extend(f"- {s}" for s in data["strengths"])
        lines.append("")

    if data.get("experience"):
        lines += ["## 職務経歴", ""]
        for job in data["experience"]:
            lines.append(f"### {job.get('project')} — {job.get('period')}")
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
            lines.extend(f"- {h}" for h in job.get("highlights") or [])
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


def render_html(data: dict) -> str:
    profile = data.get("profile") or {}
    summary_raw = (data.get("summary") or "").strip()
    summary = "<br>".join(esc(line) for line in summary_raw.splitlines() if line.strip())
    title = esc(profile.get("name") or "Skillsheet")
    body = "\n".join(
        [
            render_profile(profile),
            f"<section><h2>職務要約</h2><p class=\"summary\">{summary}</p></section>" if summary else "",
            render_skills(data.get("skills") or []),
            render_strengths(data.get("strengths") or []),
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
    .job {{ padding: 14px 0; border-bottom: 1px solid #eef0f2; break-inside: avoid; }}
    .job:last-child {{ border-bottom: none; }}
    .job-head {{ display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }}
    .period {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
    .meta, .stack {{ margin: 4px 0 0; font-size: 13px; color: #374151; }}
    .meta-label {{ color: var(--muted); }}
    .meta-sep {{ color: var(--muted); margin: 0 4px; }}
    .edu-item {{ display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }}
    .edu-degree {{ font-weight: 600; }}
    .edu-meta {{ color: var(--muted); font-size: 13px; }}
    .edu-note {{ margin-top: 6px; color: #374151; font-size: 13px; }}
    @media print {{
      body {{ background: #fff; font-size: 12.5px; line-height: 1.5; }}
      .page {{ margin: 0; max-width: none; padding: 0; box-shadow: none; }}
      a {{ color: inherit; }}
      h2 {{ margin: 16px 0 6px; break-after: avoid; }}
      .job {{ padding: 8px 0; break-inside: avoid; }}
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
    parser.add_argument("--html-only", action="store_true", help="Skip PDF generation")
    parser.add_argument("--src", default=str(SRC))
    args = parser.parse_args()

    src = Path(args.src)
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    DIST.mkdir(parents=True, exist_ok=True)
    md_path = ROOT / "skillsheet.md"
    html_path = DIST / "skillsheet.html"
    pdf_path = DIST / "skillsheet.pdf"

    md_path.write_text(render_markdown(data), encoding="utf-8")
    print(f"wrote {md_path}")

    html_path.write_text(render_html(data), encoding="utf-8")
    print(f"wrote {html_path}")

    if not args.html_only:
        try:
            render_pdf(html_path, pdf_path)
            print(f"wrote {pdf_path}")
        except Exception as e:
            print(f"PDF generation skipped/failed: {e}", file=sys.stderr)
            print("HTML was generated successfully.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

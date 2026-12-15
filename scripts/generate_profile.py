#!/usr/bin/env python3
"""
Automated GitHub Profile SVG & Telemetry Generator for Nipunbhadane123.

Uses Python standard library only (no external pip dependencies required).
- Fetches public contribution calendar from https://github.com/users/<username>/contributions
- Fetches public user & repo stats from GitHub REST API
- Writes data/contributions.json
- Generates GitHub-sanitizer-compliant animated SVGs in assets/:
  * assets/hero-banner.svg
  * assets/wave-telemetry.svg
  * assets/terminal-info.svg
  * assets/tech-radar.svg
  * assets/architecture-pillars.svg
  * assets/telemetry-metrics.svg
  * assets/contrib-heatmap.svg
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import random
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "Nipunbhadane123"
DISPLAY_NAME = "Nipun Bhadane"
USER_AGENT = "Nipunbhadane123-Profile-Generator/1.0"

COLORS = {
    "bg_deep": "#030712",
    "bg_card": "#0d1117",
    "bg_panel": "#0f172a",
    "border": "#30363d",
    "indigo": "#6366f1",
    "violet": "#7c3aed",
    "cyan": "#22d3ee",
    "pink": "#ff007f",
    "emerald": "#00ff88",
    "amber": "#ffb800",
    "text": "#f0f6fc",
    "text_soft": "#c9d1d9",
    "muted": "#8b949e",
}


def http_get_text(url: str, accept: str = "text/html") -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_contributions(username: str) -> dict:
    """Parse GitHub's public contributions HTML fragment into structured stats."""
    url = f"https://github.com/users/{username}/contributions"
    page = http_get_text(url)

    tips: dict[str, int] = {}
    for m in re.finditer(
        r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', page, re.DOTALL
    ):
        target, body = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        cm = re.match(r"^(\d+|No)\s+contribution", body)
        if cm:
            tips[target] = 0 if cm.group(1) == "No" else int(cm.group(1))

    days = []
    for m in re.finditer(r"<td\b([^>]*)>", page):
        attrs = m.group(1)
        if "ContributionCalendar-day" not in attrs:
            continue
        dm = re.search(r'data-date="([^"]+)"', attrs)
        lm = re.search(r'data-level="(\d+)"', attrs)
        im = re.search(r'id="([^"]+)"', attrs)
        if not dm:
            continue
        date = dm.group(1)
        level = int(lm.group(1)) if lm else 0
        cell_id = im.group(1) if im else ""
        count = tips.get(cell_id, 0)
        if count == 0 and level > 0:
            count = level
        days.append({"date": date, "count": count, "level": level})

    days.sort(key=lambda d: d["date"])
    if not days:
        raise RuntimeError("No contribution cells found in GitHub response")

    total = sum(d["count"] for d in days)
    active_days = sum(1 for d in days if d["count"] > 0)
    best = max(days, key=lambda d: d["count"])

    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["count"] > 0 else 0
        longest = max(longest, cur)

    today = dt.date.today().isoformat()
    current = 0
    for d in reversed(days):
        if d["date"] > today:
            continue
        if d["count"] > 0:
            current += 1
        elif d["date"] != today:
            break

    monthly: dict[str, int] = {}
    for d in days:
        key = d["date"][:7]
        monthly[key] = monthly.get(key, 0) + d["count"]

    return {
        "username": username,
        "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "total": total,
        "active_days": active_days,
        "best_day": {"date": best["date"], "count": best["count"]},
        "current_streak": current,
        "longest_streak": longest,
        "monthly": monthly,
        "days": days,
    }


def fetch_github_summary(username: str) -> dict:
    """Fetch public user metadata and repo stats from GitHub REST API."""
    user_raw = http_get_text(
        f"https://api.github.com/users/{username}",
        accept="application/vnd.github+json",
    )
    user = json.loads(user_raw)
    repos_raw = http_get_text(
        f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated",
        accept="application/vnd.github+json",
    )
    repos = json.loads(repos_raw)
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    non_fork = sum(1 for r in repos if not r.get("fork", False))
    langs: dict[str, int] = {}
    for r in repos:
        if not r.get("fork") and r.get("language"):
            lang = r["language"]
            langs[lang] = langs.get(lang, 0) + 1
    top_langs = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)
    return {
        "public_repos": int(user.get("public_repos", len(repos))),
        "non_fork_repos": non_fork,
        "followers": int(user.get("followers", 0)),
        "total_stars": total_stars,
        "top_languages": [k for k, _ in top_langs[:5]],
    }


def sanitize_svg_text(text: str) -> str:
    """Escape XML entities and replace raw ampersands so GitHub SVG sanitizer stays happy."""
    safe = text.replace("&", "+")
    return html.escape(safe, quote=False)


def render_waving_header(display_name: str, out_path: Path) -> None:
    w, h = 880, 210
    wave1_a = "M 0 148 C 180 198, 340 108, 520 156 C 680 198, 780 128, 880 156 L 880 0 L 0 0 Z"
    wave1_b = "M 0 160 C 200 112, 360 198, 540 144 C 700 104, 800 184, 880 144 L 880 0 L 0 0 Z"
    wave2_a = "M 0 168 C 210 128, 390 202, 580 162 C 740 132, 820 188, 880 164 L 880 0 L 0 0 Z"
    wave2_b = "M 0 154 C 190 194, 370 126, 560 170 C 720 202, 810 140, 880 172 L 880 0 L 0 0 Z"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="wh-grad" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#0f172a"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#22d3ee"/>',
        "    </linearGradient>",
        '    <linearGradient id="wh-grad2" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#1e1b4b"/>',
        '      <stop offset="50%" stop-color="#7c3aed"/>',
        '      <stop offset="100%" stop-color="#06b6d4"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <path d="{wave2_a}" fill="url(#wh-grad2)" opacity="0.45">'
        f'<animate attributeName="d" values="{wave2_a}; {wave2_b}; {wave2_a}" dur="9s" repeatCount="indefinite"/></path>',
        f'  <path d="{wave1_a}" fill="url(#wh-grad)">'
        f'<animate attributeName="d" values="{wave1_a}; {wave1_b}; {wave1_a}" dur="7s" repeatCount="indefinite"/></path>',
        f'  <text x="{w // 2}" y="86" text-anchor="middle" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="46" font-weight="800" fill="#ffffff" letter-spacing="1">{sanitize_svg_text(display_name)}</text>',
        f'  <text x="{w // 2}" y="122" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="15.5" font-weight="600" fill="#e0e7ff">AI/ML Engineer | Full-Stack Developer | HealthTech + FinTech</text>',
        "</svg>",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_waving_footer(out_path: Path) -> None:
    w, h = 880, 110
    wave1_a = "M 0 56 C 180 14, 340 86, 520 42 C 680 10, 780 72, 880 44 L 880 110 L 0 110 Z"
    wave1_b = "M 0 42 C 200 84, 360 12, 540 54 C 700 86, 800 22, 880 56 L 880 110 L 0 110 Z"
    wave2_a = "M 0 40 C 210 74, 390 12, 580 48 C 740 76, 820 26, 880 46 L 880 110 L 0 110 Z"
    wave2_b = "M 0 54 C 190 18, 370 76, 560 36 C 720 12, 810 66, 880 34 L 880 110 L 0 110 Z"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="wf-grad" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#22d3ee"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#0f172a"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <path d="{wave2_a}" fill="url(#wf-grad)" opacity="0.45">'
        f'<animate attributeName="d" values="{wave2_a}; {wave2_b}; {wave2_a}" dur="9s" repeatCount="indefinite"/></path>',
        f'  <path d="{wave1_a}" fill="url(#wf-grad)">'
        f'<animate attributeName="d" values="{wave1_a}; {wave1_b}; {wave1_a}" dur="7s" repeatCount="indefinite"/></path>',
        "</svg>",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_hero_banner(display_name: str, out_path: Path) -> None:
    w, h = 880, 220
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="hero-bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#160829"/>',
        '      <stop offset="50%" stop-color="#090e1f"/>',
        '      <stop offset="100%" stop-color="#030712"/>',
        "    </linearGradient>",
        '    <linearGradient id="hero-border" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#22d3ee"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#ff007f"/>',
        "    </linearGradient>",
        '    <linearGradient id="title-grad" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#ffffff"/>',
        '      <stop offset="45%" stop-color="#22d3ee"/>',
        '      <stop offset="100%" stop-color="#a78bfa"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="16" fill="url(#hero-bg)" stroke="url(#hero-border)" stroke-width="1.5"/>',
        '  <path d="M 8 24 L 8 8 L 24 8" fill="none" stroke="#22d3ee" stroke-width="2"/>',
        f'  <path d="M {w-24} 8 L {w-8} 8 L {w-8} 24" fill="none" stroke="#ff007f" stroke-width="2"/>',
        f'  <path d="M 8 {h-24} L 8 {h-8} L 24 {h-8}" fill="none" stroke="#ff007f" stroke-width="2"/>',
        f'  <path d="M {w-24} {h-8} L {w-8} {h-8} L {w-8} {h-24}" fill="none" stroke="#22d3ee" stroke-width="2"/>',
    ]

    rng = random.Random(123)
    for _ in range(34):
        sx = rng.randint(20, w - 20)
        sy = rng.randint(18, h - 18)
        sr = round(rng.uniform(0.7, 1.7), 1)
        dur = round(rng.uniform(1.3, 3.0), 1)
        lines.append(
            f'  <circle cx="{sx}" cy="{sy}" r="{sr}" fill="#ffffff" opacity="0.3">'
            f'<animate attributeName="opacity" values="0.1;0.9;0.1" dur="{dur}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    lines.extend(
        [
            '  <g transform="translate(108, 110)">',
            '    <circle cx="0" cy="0" r="60" fill="none" stroke="#22d3ee" stroke-opacity="0.45" stroke-width="1.5" stroke-dasharray="9 6">',
            '      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="14s" repeatCount="indefinite"/>',
            "    </circle>",
            '    <circle cx="0" cy="0" r="48" fill="none" stroke="#6366f1" stroke-opacity="0.65" stroke-width="1.5" stroke-dasharray="12 7">',
            '      <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="9s" repeatCount="indefinite"/>',
            "    </circle>",
            '    <circle cx="0" cy="0" r="36" fill="#22d3ee" opacity="0.2">',
            '      <animate attributeName="r" values="33;39;33" dur="3s" repeatCount="indefinite"/>',
            "    </circle>",
            '    <circle cx="0" cy="0" r="32" fill="#0f172a" stroke="#22d3ee" stroke-width="1.2"/>',
            '    <path d="M -11 10 L -11 -10 L 11 10 L 11 -10" fill="none" stroke="#22d3ee" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
            "  </g>",
            '  <g transform="translate(202, 58)">',
            f'    <text x="0" y="24" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="28" font-weight="900" fill="url(#title-grad)" letter-spacing="2.5">{sanitize_svg_text(display_name.upper())}</text>',
            '    <text x="0" y="52" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="bold" fill="#8b949e" letter-spacing="1.4">AI/ML ENGINEER | FULL-STACK DEVELOPER | HEALTHTECH + FINTECH</text>',
            '    <g transform="translate(0, 74)">',
            '      <rect x="0" y="0" width="540" height="32" rx="8" fill="#0d1424" stroke="#00ff88" stroke-width="1" opacity="0.95"/>',
            '      <circle cx="18" cy="16" r="4.5" fill="#00ff88">',
            '        <animate attributeName="opacity" values="0.35;1;0.35" dur="1.6s" repeatCount="indefinite"/>',
            "      </circle>",
            '      <text x="32" y="20" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" font-weight="bold" fill="#00ff88" letter-spacing="0.5">BUILDING INTELLIGENT HEALTHTECH, FINTECH + ML SYSTEMS</text>',
            "    </g>",
            "  </g>",
            "</svg>",
        ]
    )
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_wave_telemetry(contrib: dict, out_path: Path) -> None:
    w, h = 880, 196
    w1_a = "M 40 132 C 140 42, 240 158, 340 62 C 440 148, 540 42, 640 118 C 740 34, 800 92, 840 66"
    w1_b = "M 40 108 C 140 142, 240 52, 340 118 C 440 42, 540 132, 640 52 C 740 112, 800 44, 840 86"
    w2_a = "M 40 90 C 140 148, 240 52, 340 128 C 440 62, 540 138, 640 62 C 740 128, 800 72, 840 108"
    w2_b = "M 40 138 C 140 62, 240 128, 340 52 C 440 118, 540 72, 640 128 C 740 52, 800 108, 840 72"

    beacons = [
        ("HEALTHTECH AI", 340, 62, "#22d3ee"),
        ("FINTECH + FULL-STACK", 540, 44, "#ff007f"),
        (f"BEST DAY: {contrib['best_day']['count']} COMMITS", 735, 36, "#00ff88"),
    ]

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="wave-bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#160829"/>',
        '      <stop offset="50%" stop-color="#070b18"/>',
        '      <stop offset="100%" stop-color="#030712"/>',
        "    </linearGradient>",
        '    <linearGradient id="wave-border" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#22d3ee"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#ff007f"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="14" fill="url(#wave-bg)" stroke="url(#wave-border)" stroke-width="1.5"/>',
        '  <g transform="translate(20, 26)">',
        '    <circle cx="0" cy="-4" r="4.5" fill="#22d3ee">',
        '      <animate attributeName="opacity" values="0.3;1;0.3" dur="1.5s" repeatCount="indefinite"/>',
        "    </circle>",
        '    <text x="14" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="#f0f6fc" letter-spacing="1">LIVE ENGINEERING TELEMETRY | BUILD STREAM</text>',
        "  </g>",
        f'  <text x="{w-20}" y="26" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="600" fill="#22d3ee" text-anchor="end">SYS://ACTIVE</text>',
        '  <line x1="20" y1="36" x2="860" y2="36" stroke="#1f293d" stroke-width="1"/>',
        '  <g stroke="#ffffff" stroke-opacity="0.05" stroke-width="1">',
        '    <line x1="40" y1="70" x2="840" y2="70"/>',
        '    <line x1="40" y1="105" x2="840" y2="105"/>',
        '    <line x1="40" y1="140" x2="840" y2="140"/>',
        '    <line x1="240" y1="45" x2="240" y2="165"/>',
        '    <line x1="440" y1="45" x2="440" y2="165"/>',
        '    <line x1="640" y1="45" x2="640" y2="165"/>',
        "  </g>",
        f'  <path d="{w1_a}" fill="none" stroke="#22d3ee" stroke-width="3">'
        f'<animate attributeName="d" values="{w1_a}; {w1_b}; {w1_a}" dur="5s" repeatCount="indefinite"/></path>',
        f'  <path d="{w2_a}" fill="none" stroke="#ff007f" stroke-width="2.4" opacity="0.85">'
        f'<animate attributeName="d" values="{w2_a}; {w2_b}; {w2_a}" dur="6s" repeatCount="indefinite"/></path>',
    ]

    for title, bx, by, color in beacons:
        box_w = max(126, len(title) * 7 + 18)
        lines.append(
            f'  <g transform="translate({bx}, {by})">'
            f'<circle cx="0" cy="0" r="4.5" fill="{color}"/>'
            f'<circle cx="0" cy="0" r="10" fill="none" stroke="{color}" stroke-width="1.2" opacity="0.8">'
            f'<animate attributeName="r" values="4;16" dur="1.8s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.8;0" dur="1.8s" repeatCount="indefinite"/>'
            "</circle>"
            f'<rect x="{-box_w // 2}" y="-28" width="{box_w}" height="20" rx="4" fill="#0d1424" stroke="{color}" stroke-width="1" opacity="0.92"/>'
            f'<text x="0" y="-14" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="bold" fill="#ffffff" text-anchor="middle">{sanitize_svg_text(title)}</text>'
            "</g>"
        )

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_terminal_info(username: str, display_name: str, summary: dict, contrib: dict, out_path: Path) -> None:
    w = 500
    line_h = 26
    title = f"{username.lower()}@github"
    rows = [
        ("", ""),
        ("Name", display_name),
        ("Role", "AI/ML Engineer + Full-Stack Developer"),
        ("Focus", "HealthTech AI | FinTech | ML Security"),
        ("", ""),
        ("Featured", "HealthGuard for Rural India (Telemedicine)"),
        ("", "ZenoTrade (Real-Time Stock Trading App)"),
        ("", "Cardiovascular Prediction + NetworkSecurity"),
        ("", ""),
        ("Stack", "Python | TypeScript | JavaScript | SQL"),
        ("ML/Web", "PyTorch | Scikit-Learn | React | FastAPI"),
        ("Awards", "BRAHMAX 1.0 2025 | AICTE Intern"),
        ("", ""),
        ("Stats", f"{summary['public_repos']} Repos | {summary['total_stars']} Stars | {contrib['total']} Yearly Commits"),
        ("Email", "nipunbhadane3@gmail.com"),
    ]
    palette = ["#ff7b72", "#ffa657", "#d29922", "#39d353", "#22d3ee", "#6366f1", "#f778ba", "#c9d1d9"]
    blanks = sum(1 for k, v in rows if not k and not v)
    non_blanks = len(rows) - blanks
    h = round(106 + blanks * line_h * 0.45 + non_blanks * line_h + 36)

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13">',
        "<style>"
        ".ln{opacity:0;transform:translateX(-8px);animation:in .45s ease-out forwards}"
        "@keyframes in{to{opacity:1;transform:none}}"
        "</style>",
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="#0d1117" stroke="#30363d"/>',
        '<circle cx="22" cy="21" r="6" fill="#ff5f57"/>'
        '<circle cx="42" cy="21" r="6" fill="#febc2e"/>'
        '<circle cx="62" cy="21" r="6" fill="#28c840"/>',
        f'<text x="{w // 2}" y="25" text-anchor="middle" fill="#8b949e" font-size="12">{sanitize_svg_text(title)} ~ whoami</text>',
        f'<line x1="1" y1="40" x2="{w-1}" y2="40" stroke="#30363d"/>',
    ]

    y = 70
    delay = 0.12
    parts.append(
        f'<g class="ln" style="animation-delay:{delay:.2f}s">'
        f'<text x="22" y="{y}" fill="#22d3ee" font-weight="bold">{sanitize_svg_text(title)}</text>'
        f'<text x="22" y="{y+15}" fill="#30363d">{"-" * len(title)}</text></g>'
    )
    y += 32

    for key, val in rows:
        delay += 0.12
        if not key and not val:
            y += line_h * 0.45
            continue
        if key:
            parts.append(
                f'<g class="ln" style="animation-delay:{delay:.2f}s">'
                f'<text x="22" y="{y}">'
                f'<tspan fill="#39d353" font-weight="bold">{sanitize_svg_text(key)}</tspan>'
                f'<tspan fill="#8b949e">: </tspan>'
                f'<tspan x="116" fill="#c9d1d9">{sanitize_svg_text(val)}</tspan>'
                "</text></g>"
            )
        else:
            parts.append(
                f'<g class="ln" style="animation-delay:{delay:.2f}s">'
                f'<text x="116" y="{y}" fill="#8b949e">{sanitize_svg_text(val)}</text></g>'
            )
        y += line_h

    delay += 0.2
    y += 6
    sw = 28
    x0 = (w - sw * len(palette)) / 2
    blocks = "".join(
        f'<rect x="{x0 + i * sw:.0f}" y="{y}" width="{sw}" height="14" rx="2" fill="{c}"/>'
        for i, c in enumerate(palette)
    )
    parts.append(f'<g class="ln" style="animation-delay:{delay:.2f}s">{blocks}</g>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def render_tech_radar(out_path: Path) -> None:
    w, h = 440, 440
    cx, cy = 220, 230
    beacons = [
        ("Python + ML/AI", cx + 65, cy - 68, "#22d3ee"),
        ("TypeScript + React", cx - 108, cy - 48, "#ff007f"),
        ("FastAPI + Node.js", cx + 68, cy + 84, "#a78bfa"),
        ("Cloud + Docker", cx - 95, cy + 72, "#00ff88"),
    ]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="radar-bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#160829"/>',
        '      <stop offset="50%" stop-color="#070b18"/>',
        '      <stop offset="100%" stop-color="#030712"/>',
        "    </linearGradient>",
        '    <linearGradient id="radar-border" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#22d3ee"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#ff007f"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="14" fill="url(#radar-bg)" stroke="url(#radar-border)" stroke-width="1.5"/>',
        '  <g transform="translate(20, 26)">',
        '    <text x="0" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="#f0f6fc" letter-spacing="1">TECH SKILL RADAR HUD</text>',
        f'    <text x="{w-40}" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" font-weight="600" fill="#22d3ee" text-anchor="end">SYS://RADAR.v4</text>',
        "  </g>",
        '  <line x1="20" y1="36" x2="420" y2="36" stroke="#1f293d" stroke-width="1"/>',
        f'  <circle cx="{cx}" cy="{cy}" r="50" fill="none" stroke="#22d3ee" stroke-opacity="0.22" stroke-width="1.2"/>',
        f'  <circle cx="{cx}" cy="{cy}" r="100" fill="none" stroke="#22d3ee" stroke-opacity="0.22" stroke-width="1.2"/>',
        f'  <circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="#22d3ee" stroke-opacity="0.22" stroke-width="1.2"/>',
        f'  <line x1="{cx-165}" y1="{cy}" x2="{cx+165}" y2="{cy}" stroke="#22d3ee" stroke-opacity="0.25" stroke-width="1" stroke-dasharray="4 4"/>',
        f'  <line x1="{cx}" y1="{cy-165}" x2="{cx}" y2="{cy+165}" stroke="#22d3ee" stroke-opacity="0.25" stroke-width="1" stroke-dasharray="4 4"/>',
        f'  <g transform="rotate(0 {cx} {cy})">',
        f'    <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="5s" repeatCount="indefinite"/>',
        f'    <line x1="{cx}" y1="{cy}" x2="{cx+150}" y2="{cy}" stroke="#22d3ee" stroke-width="2" opacity="0.9"/>',
        "  </g>",
    ]
    for label, bx, by, color in beacons:
        bw = len(label) * 6.5 + 18
        lines.append(
            "  <g>"
            f'<circle cx="{bx}" cy="{by}" r="5" fill="none" stroke="{color}" stroke-width="1.5" opacity="0.8">'
            '<animate attributeName="r" values="4;18;4" dur="2s" repeatCount="indefinite"/>'
            "</circle>"
            f'<circle cx="{bx}" cy="{by}" r="4.5" fill="{color}"/>'
            f'<rect x="{bx+10}" y="{by-10}" width="{bw:.0f}" height="20" rx="4" fill="#0d1424" stroke="{color}" stroke-width="1" opacity="0.92"/>'
            f'<text x="{bx+16}" y="{by+3}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="bold" fill="#ffffff">{sanitize_svg_text(label)}</text>'
            "</g>"
        )
    lines.extend(
        [
            f'  <g transform="translate(20, {h-20})">',
            '    <text x="0" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" font-weight="600" fill="#22d3ee">RADAR SCANNER: ACTIVE</text>',
            f'    <text x="{w-40}" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" font-weight="600" fill="#22d3ee" text-anchor="end">4 DOMAINS LOCKED</text>',
            "  </g>",
            "</svg>",
        ]
    )
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_architecture_pillars(out_path: Path) -> None:
    w, h = 440, 440
    pillars = [
        ("AI + HEALTHTECH SYSTEMS", "HealthGuard | Telemedicine | Medical Chatbots", "#22d3ee", "#00ff88", "ai"),
        ("FULL-STACK WEB + FINTECH", "ZenoTrade | React | TypeScript | Real-Time UI", "#ff007f", "#6366f1", "web"),
        ("ML + NETWORK SECURITY", "Cardiovascular ML | Threat Detection | Python", "#ffb800", "#22d3ee", "ml"),
    ]
    defs = [
        '    <linearGradient id="arch-bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#160829"/>',
        '      <stop offset="50%" stop-color="#070b18"/>',
        '      <stop offset="100%" stop-color="#030712"/>',
        "    </linearGradient>",
        '    <linearGradient id="arch-border" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#ff007f"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#22d3ee"/>',
        "    </linearGradient>",
    ]
    cards = []
    for idx, (title, desc, c1, c2, kind) in enumerate(pillars):
        py = idx * 118
        gid = f"pillar-grad-{idx}"
        defs.extend(
            [
                f'    <linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="0%">',
                f'      <stop offset="0%" stop-color="{c1}"/>',
                f'      <stop offset="100%" stop-color="{c2}"/>',
                "    </linearGradient>",
            ]
        )
        if kind == "ai":
            icon = (
                f'<g transform="translate(22, {py+18})">'
                f'<circle cx="10" cy="10" r="4" fill="{c1}"/>'
                f'<circle cx="2" cy="4" r="2.5" fill="{c2}"/>'
                f'<circle cx="18" cy="4" r="2.5" fill="{c2}"/>'
                f'<circle cx="10" cy="18" r="2.5" fill="{c2}"/>'
                f'<line x1="10" y1="10" x2="2" y2="4" stroke="{c1}" stroke-width="1.2"/>'
                f'<line x1="10" y1="10" x2="18" y2="4" stroke="{c1}" stroke-width="1.2"/>'
                f'<line x1="10" y1="10" x2="10" y2="18" stroke="{c1}" stroke-width="1.2"/></g>'
            )
        elif kind == "web":
            icon = (
                f'<g transform="translate(20, {py+18})">'
                f'<path d="M 6 4 L 1 10 L 6 16" fill="none" stroke="{c1}" stroke-width="2"/>'
                f'<path d="M 14 4 L 19 10 L 14 16" fill="none" stroke="{c1}" stroke-width="2"/>'
                f'<line x1="12" y1="3" x2="8" y2="17" stroke="{c2}" stroke-width="2"/></g>'
            )
        else:
            icon = (
                f'<g transform="translate(20, {py+18})">'
                f'<rect x="1" y="2" width="18" height="4" rx="2" fill="{c1}"/>'
                f'<rect x="1" y="8" width="18" height="4" rx="2" fill="{c2}"/>'
                f'<rect x="1" y="14" width="18" height="4" rx="2" fill="{c1}"/></g>'
            )
        cards.append(
            f"    <g>"
            f'<rect x="0" y="{py}" width="400" height="100" rx="10" fill="#0d1424" stroke="#1f293d" stroke-width="1"/>'
            f'<rect x="0" y="{py}" width="5" height="100" rx="2" fill="url(#{gid})"/>'
            f"{icon}"
            f'<text x="50" y="{py+32}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="bold" fill="#f0f6fc">{sanitize_svg_text(title)}</text>'
            f'<text x="20" y="{py+60}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="bold" fill="#8b949e">{sanitize_svg_text(desc)}</text>'
            f'<rect x="20" y="{py+78}" width="360" height="3" rx="1.5" fill="url(#{gid})" opacity="0.65"/>'
            "</g>"
        )

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        *defs,
        "  </defs>",
        f'  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="14" fill="url(#arch-bg)" stroke="url(#arch-border)" stroke-width="1.5"/>',
        '  <g transform="translate(20, 26)">',
        '    <text x="0" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="#f0f6fc" letter-spacing="1">// ARCHITECTURE PILLARS</text>',
        f'    <text x="{w-40}" y="0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" font-weight="600" fill="#22d3ee" text-anchor="end">SYS://STACK</text>',
        "  </g>",
        '  <line x1="20" y1="36" x2="420" y2="36" stroke="#1f293d" stroke-width="1"/>',
        '  <g transform="translate(20, 56)">',
        *cards,
        "  </g>",
        "</svg>",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_telemetry_metrics(summary: dict, contrib: dict, out_path: Path) -> None:
    w, h = 880, 156
    metrics = [
        ("PUBLIC REPOS", f"{summary['public_repos']} Active", "#22d3ee", 28),
        ("YEARLY COMMITS", f"{contrib['total']} Total", "#6366f1", 34),
        ("LONGEST STREAK", f"{contrib['longest_streak']} Days", "#00ff88", 44),
        ("TOTAL STARS", f"{summary['total_stars']} Stars", "#ff007f", 50),
    ]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        "  <defs>",
        '    <linearGradient id="met-bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#160829"/>',
        '      <stop offset="50%" stop-color="#070b18"/>',
        '      <stop offset="100%" stop-color="#030712"/>',
        "    </linearGradient>",
        '    <linearGradient id="met-border" x1="0%" y1="0%" x2="100%" y2="0%">',
        '      <stop offset="0%" stop-color="#22d3ee"/>',
        '      <stop offset="50%" stop-color="#6366f1"/>',
        '      <stop offset="100%" stop-color="#ff007f"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w-4}" height="{h-4}" rx="14" fill="url(#met-bg)" stroke="url(#met-border)" stroke-width="1.5"/>',
    ]
    for i, (label, val, color, offset) in enumerate(metrics):
        px = 22 + i * 211
        py = 23
        lines.append(
            f'  <g transform="translate({px}, {py})">'
            '<rect x="0" y="0" width="198" height="110" rx="10" fill="#0d1424" stroke="#1f293d" stroke-width="1"/>'
            '<circle cx="44" cy="55" r="30" fill="none" stroke="#1f293d" stroke-width="6"/>'
            f'<circle cx="44" cy="55" r="30" fill="none" stroke="{color}" stroke-width="6" stroke-dasharray="189" stroke-dashoffset="189" stroke-linecap="round" transform="rotate(-90 44 55)">'
            f'<animate attributeName="stroke-dashoffset" values="189;{offset}" dur="1.2s" begin="{0.15 + i*0.1:.2f}s" fill="freeze"/>'
            "</circle>"
            f'<text x="88" y="48" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="bold" fill="#8b949e" letter-spacing="0.8">{sanitize_svg_text(label)}</text>'
            f'<text x="88" y="70" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13.5" font-weight="bold" fill="{color}">{sanitize_svg_text(val)}</text>'
            "</g>"
        )
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def render_contrib_heatmap(contrib: dict, out_path: Path) -> None:
    palette = ["#161b22", "#1e1b4b", "#4338ca", "#6366f1", "#22d3ee", "#00ff88"]
    days = contrib["days"]
    first = dt.date.fromisoformat(days[0]["date"])
    start_week = first - dt.timedelta(days=(first.weekday() + 1) % 7)

    cells = []
    month_marks = []
    seen_months = set()
    for d in days:
        date = dt.date.fromisoformat(d["date"])
        week = (date - start_week).days // 7
        row = (date.weekday() + 1) % 7
        lvl = int(d["level"])
        lvl = min(lvl + 1, 5) if lvl == 4 else lvl
        cells.append((week, row, lvl))
        if date.day <= 7:
            ym = date.strftime("%Y-%m")
            if ym not in seen_months:
                seen_months.add(ym)
                month_marks.append((week, date.strftime("%b")))

    cell = 13
    gap = 3
    left = 46
    top = 40
    weeks = max(c[0] for c in cells) + 1
    w = left + weeks * (cell + gap) + 16
    h = top + 7 * (cell + gap) + 46

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12">',
        "<style>"
        ".c{opacity:0;animation:drop .45s ease-out forwards}"
        "@keyframes drop{from{opacity:0;transform:translate(-5px,-5px)}to{opacity:1;transform:none}}"
        "</style>",
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="#0d1117" stroke="#30363d"/>',
    ]

    for week, label in month_marks:
        parts.append(f'<text x="{left + week * (cell + gap)}" y="24" fill="#8b949e">{label}</text>')
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(f'<text x="10" y="{top + row * (cell + gap) + cell - 2}" fill="#8b949e">{label}</text>')

    for week, row, lvl in cells:
        x = left + week * (cell + gap)
        y = top + row * (cell + gap)
        delay = (week + row) * 0.011
        parts.append(
            f'<rect class="c" style="animation-delay:{delay:.3f}s" x="{x}" y="{y}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{palette[lvl]}"/>'
        )

    fy = h - 16
    stats = f"{contrib['total']:,} contributions in the last year | longest streak {contrib['longest_streak']}d"
    if contrib["current_streak"] > 0:
        stats += f" | current {contrib['current_streak']}d"
    parts.append(f'<text x="{left}" y="{fy}" fill="#c9d1d9">{sanitize_svg_text(stats)}</text>')

    lx = w - 16 - 5 * (cell + gap) - 78
    parts.append(f'<text x="{lx - 40}" y="{fy}" fill="#8b949e">Less</text>')
    for i in range(5):
        parts.append(
            f'<rect x="{lx + i * (cell + gap)}" y="{fy - cell + 2}" width="{cell}" height="{cell}" rx="3" fill="{palette[i]}"/>'
        )
    parts.append(f'<text x="{lx + 5 * (cell + gap) + 6}" y="{fy}" fill="#8b949e">More</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Nipunbhadane123 profile SVGs")
    parser.add_argument("--username", default=USERNAME)
    parser.add_argument("--name", default=DISPLAY_NAME)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    assets_dir = root / "assets"
    data_dir = root / "data"
    assets_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    contrib = fetch_contributions(args.username)
    (data_dir / "contributions.json").write_text(json.dumps(contrib, indent=2), encoding="utf-8")

    try:
        summary = fetch_github_summary(args.username)
    except urllib.error.URLError:
        summary = {"public_repos": 26, "non_fork_repos": 22, "followers": 7, "total_stars": 7, "top_languages": ["Python", "TypeScript", "JavaScript"]}

    render_waving_header(args.name, assets_dir / "waving-header.svg")
    render_waving_footer(assets_dir / "waving-footer.svg")
    render_hero_banner(args.name, assets_dir / "hero-banner.svg")
    render_wave_telemetry(contrib, assets_dir / "wave-telemetry.svg")
    render_terminal_info(args.username, args.name, summary, contrib, assets_dir / "terminal-info.svg")
    render_tech_radar(assets_dir / "tech-radar.svg")
    render_architecture_pillars(assets_dir / "architecture-pillars.svg")
    render_telemetry_metrics(summary, contrib, assets_dir / "telemetry-metrics.svg")
    render_contrib_heatmap(contrib, assets_dir / "contrib-heatmap.svg")
    print("Generated all profile assets and data/contributions.json successfully.")


if __name__ == "__main__":
    main()

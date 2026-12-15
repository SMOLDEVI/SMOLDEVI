#!/usr/bin/env python3
"""
Ultra-Flat Pure Monochrome GitHub Profile SVG Generator for SMOLDEVI.
Zero external dependencies (Python 3.10+ stdlib only).
Transparent canvas, no card boxes or borders — only razor-thin 1px hairlines
dividing sections into a single unified flat layout for GitHub Dark & Light themes.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import pathlib
import sys
import textwrap
import urllib.request
from typing import Any

USERNAME = os.environ.get("GITHUB_USERNAME", "SMOLDEVI")
DISPLAY_NAME = "Dsagar"
TYPING_LINES = [
    "Just smol developer",
    "Trying to be my best",
]
STACK_ITEMS = ["Rust", "Python", "C++", "C#", "Java"]
FEATURED_REPOS = [
    {
        "name": "AudioSwitcher",
        "fallback_desc": "Fast native Windows tray audio output switcher & wireless battery monitor.",
    },
    {
        "name": "FastyFileManager",
        "fallback_desc": "Super fast native file manager written in Rust.",
    },
    {
        "name": "RDV-IDE",
        "fallback_desc": "Lightweight Python IDE built with PyQt6.",
    },
]

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "dot_bg": "#0d1117",
        "hairline": "#21262d",
        "grid": "#191e24",
        "text_primary": "#f0f2f5",
        "text_secondary": "#9ca3af",
        "text_muted": "#646d7a",
        "line": "#e5e7eb",
        "area_top": "#f0f2f5",
        "area_opacity": "0.08",
        "lang_shades": ["#f0f2f5", "#b0b6c0", "#777f8b", "#4b525e", "#2d333c"],
    },
    "light": {
        "dot_bg": "#ffffff",
        "hairline": "#e5e7eb",
        "grid": "#f0f1f3",
        "text_primary": "#09090b",
        "text_secondary": "#52525b",
        "text_muted": "#8e8e98",
        "line": "#18181b",
        "area_top": "#18181b",
        "area_opacity": "0.06",
        "lang_shades": ["#18181b", "#52525b", "#868690", "#b8b8c0", "#dedee2"],
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        primaryLanguage {
          name
        }
        latestRelease {
          tagName
        }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
  }
}
"""


def github_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "SMOLDEVI-Profile-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    return data["data"]


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    if not days:
        return {
            "current": 0,
            "current_range": "—",
            "longest": 0,
            "longest_range": "—",
        }

    parsed = sorted(
        [(dt.date.fromisoformat(d["date"]), int(d["contributionCount"])) for d in days],
        key=lambda x: x[0],
    )

    longest = 0
    longest_start = None
    longest_end = None
    run = 0
    run_start = None
    for d, cnt in parsed:
        if cnt > 0:
            if run == 0:
                run_start = d
            run += 1
            if run >= longest:
                longest = run
                longest_start = run_start
                longest_end = d
        else:
            run = 0
            run_start = None

    today = parsed[-1][0]
    idx = len(parsed) - 1
    if parsed[idx][1] == 0 and idx > 0 and parsed[idx - 1][1] > 0:
        idx -= 1

    current = 0
    cur_end = parsed[idx][0] if parsed[idx][1] > 0 else None
    cur_start = cur_end
    while idx >= 0 and parsed[idx][1] > 0:
        current += 1
        cur_start = parsed[idx][0]
        idx -= 1

    def fmt_range(start: dt.date | None, end: dt.date | None) -> str:
        if not start or not end:
            return "—"
        if start == end:
            return start.strftime("%b %d")
        if start.year == end.year:
            return f"{start.strftime('%b %d')} – {end.strftime('%b %d')}"
        return f"{start.strftime('%b %d, %y')} – {end.strftime('%b %d, %y')}"

    return {
        "current": current,
        "current_range": fmt_range(cur_start, cur_end) if current > 0 else f"as of {today.strftime('%b %d')}",
        "longest": longest,
        "longest_range": fmt_range(longest_start, longest_end),
    }


def compute_top_languages(repos: list[dict[str, Any]], exclude_repo: str) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for repo in repos:
        if repo["name"].lower() == exclude_repo.lower():
            continue
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = int(edge["size"])
            if size > 0:
                totals[name] = totals.get(name, 0) + size

    total_bytes = sum(totals.values())
    if total_bytes == 0:
        return [("Rust", 100.0)]

    sorted_langs = sorted(totals.items(), key=lambda x: x[1], reverse=True)
    top = sorted_langs[:4]
    others_bytes = sum(sz for _, sz in sorted_langs[4:])
    if others_bytes > 0 and len(sorted_langs) > 5:
        top.append(("Other", others_bytes))
    elif len(sorted_langs) == 5:
        top.append(sorted_langs[4])

    return [(name, (sz / total_bytes) * 100.0) for name, sz in top]


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def build_typing_smil(lines: list[str], x_start: float, y_baseline: float, char_w: float, t: dict[str, Any]) -> str:
    frames: list[tuple[int, int]] = []
    for line_idx, line in enumerate(lines):
        n = len(line)
        for c in range(0, n + 1):
            frames.append((line_idx, c))
        for _ in range(25):
            frames.append((line_idx, n))
        for c in range(n - 1, -1, -2):
            frames.append((line_idx, c))
        frames.append((line_idx, 0))
        for _ in range(4):
            frames.append((line_idx, 0))

    total_frames = len(frames)
    dur_s = round(total_frames * 0.08, 2)
    key_times = ";".join(f"{i / total_frames:.4f}" for i in range(total_frames))
    cursor_xs = ";".join(f"{x_start + c * char_w:.1f}" for _, c in frames)

    parts = ["<defs>"]
    for line_idx, line in enumerate(lines):
        widths = ";".join(
            f"{(c * char_w if li == line_idx else 0.0):.1f}"
            for li, c in frames
        )
        parts.append(
            f'<clipPath id="type-clip-{line_idx}">'
            f'<rect x="{x_start:.1f}" y="{y_baseline - 16:.1f}" width="0" height="24">'
            f'<animate attributeName="width" values="{widths}" keyTimes="{key_times}" '
            f'dur="{dur_s}s" calcMode="discrete" repeatCount="indefinite"/>'
            f"</rect></clipPath>"
        )
    parts.append("</defs>")

    for line_idx, line in enumerate(lines):
        parts.append(
            f'<text x="{x_start:.1f}" y="{y_baseline:.1f}" clip-path="url(#type-clip-{line_idx})" '
            f'font-family="{FONT_MONO}" font-size="13.5" fill="{t["text_secondary"]}" '
            f'textLength="{len(line) * char_w:.1f}" lengthAdjust="spacing">{esc(line)}</text>'
        )

    parts.append(
        f'<rect x="{x_start:.1f}" y="{y_baseline - 12.5:.1f}" width="1.75" height="15" fill="{t["text_primary"]}">'
        f'<animate attributeName="x" values="{cursor_xs}" keyTimes="{key_times}" '
        f'dur="{dur_s}s" calcMode="discrete" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.55;1" '
        f'dur="0.9s" repeatCount="indefinite"/>'
        f"</rect>"
    )
    return "\n  ".join(parts)


def render_header_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 840, 142
    typing_svg = build_typing_smil(TYPING_LINES, x_start=18.0, y_baseline=82.0, char_w=8.1, t=t)

    # Flat monochrome inline stack list separated by subtle middots (zero pills / zero boxes)
    stack_parts: list[str] = []
    sx = 74.0
    for idx, item in enumerate(STACK_ITEMS):
        if idx > 0:
            stack_parts.append(
                f'<text x="{sx:.1f}" y="122" font-family="{FONT_MONO}" font-size="11.5" '
                f'fill="{t["text_muted"]}">/</text>'
            )
            sx += 16.0
        stack_parts.append(
            f'<text x="{sx:.1f}" y="122" font-family="{FONT_MONO}" font-size="12" '
            f'font-weight="500" fill="{t["text_primary"]}">{esc(item)}</text>'
        )
        sx += len(item) * 7.6 + 10.0

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(DISPLAY_NAME)} — GitHub Profile">
  <!-- Flat transparent canvas, hairline dividers only -->
  <text x="0" y="16" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.6" fill="{t["text_muted"]}">PROFILE // {esc(USERNAME.upper())}</text>
  <text x="{w}" y="16" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t["text_muted"]}">@{esc(USERNAME)}</text>

  <text x="0" y="56" font-family="{FONT_SANS}" font-size="34" font-weight="700" letter-spacing="-0.8" fill="{t["text_primary"]}">{esc(DISPLAY_NAME)}</text>

  <text x="0" y="82" font-family="{FONT_MONO}" font-size="13.5" fill="{t["text_muted"]}">&gt;</text>
  {typing_svg}

  <line x1="0" y1="100.5" x2="{w}" y2="100.5" stroke="{t["hairline"]}" stroke-width="1"/>

  <text x="0" y="122" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4" fill="{t["text_muted"]}">STACK</text>
  {"".join(stack_parts)}

  <line x1="0" y1="{h - 0.5}" x2="{w}" y2="{h - 0.5}" stroke="{t["hairline"]}" stroke-width="1"/>
</svg>
"""


def build_smooth_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    if len(points) == 1:
        x, y = points[0]
        return f"M {x:.1f} {y:.1f}"
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        min_y = min(p1[1], p2[1])
        max_y = max(p1[1], p2[1])
        cp1y = max(min_y, min(max_y, cp1y))
        cp2y = max(min_y, min(max_y, cp2y))
        d.append(f"C {cp1x:.1f} {cp1y:.1f}, {cp2x:.1f} {cp2y:.1f}, {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def render_stats_svg(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 840, 344
    mid_x = 420.0
    left_end = mid_x - 24.0
    right_start = mid_x + 24.0
    top_end = 192.0
    bot_start = top_end

    # --- Top-Left: Overview & Streak ---
    kpis = [
        ("COMMITS", str(stats["commits"])),
        ("REPOS", str(stats["public_repos"])),
        ("STARS", str(stats["stars"])),
        ("PRS", str(stats["prs"])),
    ]
    kpi_svg: list[str] = []
    col_w = left_end / 4.0
    for idx, (label, val) in enumerate(kpis):
        kx = idx * col_w
        kpi_svg.append(
            f'<text x="{kx:.1f}" y="70" font-family="{FONT_MONO}" font-size="23" font-weight="700" '
            f'fill="{t["text_primary"]}">{esc(val)}</text>'
            f'<text x="{kx:.1f}" y="88" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.0" '
            f'fill="{t["text_muted"]}">{esc(label)}</text>'
        )

    streak_cols = [
        ("CURRENT STREAK", f'{stats["streak"]["current"]}d', stats["streak"]["current_range"]),
        ("LONGEST STREAK", f'{stats["streak"]["longest"]}d', stats["streak"]["longest_range"]),
        ("YEAR TOTAL", str(stats["total_contributions"]), "contributions"),
    ]
    streak_svg: list[str] = []
    s_col_w = left_end / 3.0
    for idx, (label, val, sub) in enumerate(streak_cols):
        sx = idx * s_col_w
        if idx > 0:
            div_x = sx - 12.0
            streak_svg.append(
                f'<line x1="{div_x:.1f}" y1="120" x2="{div_x:.1f}" y2="174" stroke="{t["hairline"]}" stroke-width="1"/>'
            )
        streak_svg.append(
            f'<text x="{sx:.1f}" y="130" font-family="{FONT_MONO}" font-size="9" letter-spacing="0.9" '
            f'fill="{t["text_muted"]}">{esc(label)}</text>'
            f'<text x="{sx:.1f}" y="154" font-family="{FONT_MONO}" font-size="19" font-weight="700" '
            f'fill="{t["text_primary"]}">{esc(val)}</text>'
            f'<text x="{sx:.1f}" y="171" font-family="{FONT_SANS}" font-size="10.5" '
            f'fill="{t["text_secondary"]}">{esc(sub)}</text>'
        )

    # --- Top-Right: Top Languages ---
    langs: list[tuple[str, float]] = stats["languages"]
    shades: list[str] = t["lang_shades"]
    bar_x = right_start
    bar_y = 48
    bar_total_w = w - right_start
    bar_gap = 2.0

    bar_segs: list[str] = []
    usable_w = bar_total_w - bar_gap * max(0, len(langs) - 1)
    cur_x = float(bar_x)
    for idx, (_, pct) in enumerate(langs):
        seg_w = max(4.0, usable_w * (pct / 100.0))
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_total_w) - cur_x)
        color = shades[idx % len(shades)]
        bar_segs.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="4.5" rx="1" fill="{color}"/>'
        )
        cur_x += seg_w + bar_gap

    lang_rows: list[str] = []
    row_y = 80
    for idx, (name, pct) in enumerate(langs):
        color = shades[idx % len(shades)]
        lang_rows.append(
            f'<rect x="{bar_x:.1f}" y="{row_y - 7.5}" width="7" height="7" rx="1" fill="{color}"/>'
            f'<text x="{bar_x + 15:.1f}" y="{row_y}" font-family="{FONT_SANS}" font-size="12" font-weight="500" '
            f'fill="{t["text_primary"]}">{esc(name)}</text>'
            f'<text x="{w}" y="{row_y}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="11.5" fill="{t["text_secondary"]}">{pct:.1f}%</text>'
        )
        row_y += 23

    # --- Bottom: Activity Last 30 Days ---
    recent: list[tuple[str, int]] = stats["recent_30d"]
    total_30d = sum(c for _, c in recent)
    max_30d = max((c for _, c in recent), default=0)
    y_max = max(4, int(math.ceil(max_30d / 2.0) * 2))

    chart_l = 26.0
    chart_r = float(w)
    chart_t = bot_start + 44.0
    chart_b = h - 34.0
    chart_w = chart_r - chart_l
    chart_h = chart_b - chart_t

    grid_svg: list[str] = []
    for frac, lbl in [(0.0, str(y_max)), (0.5, str(y_max // 2)), (1.0, "0")]:
        gy = chart_t + frac * chart_h
        grid_svg.append(
            f'<line x1="{chart_l:.1f}" y1="{gy:.1f}" x2="{chart_r:.1f}" y2="{gy:.1f}" '
            f'stroke="{t["grid"]}" stroke-width="1"/>'
            f'<text x="{chart_l - 8:.1f}" y="{gy + 3.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="9.5" fill="{t["text_muted"]}">{lbl}</text>'
        )

    pts: list[tuple[float, float]] = []
    n_pts = max(1, len(recent))
    for i, (_, cnt) in enumerate(recent):
        px = chart_l + (i / max(1, n_pts - 1)) * chart_w
        py = chart_b - (cnt / y_max) * chart_h
        pts.append((px, py))

    line_path = build_smooth_path(pts)
    area_path = (
        f"{line_path} L {pts[-1][0]:.1f} {chart_b:.1f} L {pts[0][0]:.1f} {chart_b:.1f} Z"
        if pts
        else ""
    )

    dots_svg: list[str] = []
    for i, (_, cnt) in enumerate(recent):
        if cnt > 0:
            px, py = pts[i]
            r = 2.8 if cnt == max_30d else 1.8
            dots_svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{t["dot_bg"]}" '
                f'stroke="{t["line"]}" stroke-width="1.5"/>'
            )

    x_ticks: list[str] = []
    if recent:
        tick_indices = [0, len(recent) // 2, len(recent) - 1]
        for idx_pos, i in enumerate(tick_indices):
            d_str = dt.date.fromisoformat(recent[i][0]).strftime("%b %d")
            tx = pts[i][0]
            anchor = "start" if idx_pos == 0 else ("end" if idx_pos == 2 else "middle")
            x_ticks.append(
                f'<text x="{tx:.1f}" y="{chart_b + 16:.1f}" text-anchor="{anchor}" '
                f'font-family="{FONT_MONO}" font-size="9.5" fill="{t["text_muted"]}">{d_str}</text>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub Statistics">
  <defs>
    <linearGradient id="area-grad-{theme_name}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["area_top"]}" stop-opacity="{t["area_opacity"]}"/>
      <stop offset="100%" stop-color="{t["area_top"]}" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <!-- Flat transparent canvas with hairline grid -->
  <text x="0" y="24" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4" fill="{t["text_muted"]}">OVERVIEW</text>
  <text x="{left_end:.1f}" y="24" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t["text_muted"]}">LAST 12M</text>
  {"".join(kpi_svg)}
  <line x1="0" y1="106.5" x2="{left_end:.1f}" y2="106.5" stroke="{t["hairline"]}" stroke-width="1"/>
  {"".join(streak_svg)}

  <!-- Center vertical hairline -->
  <line x1="{mid_x + 0.5:.1f}" y1="14" x2="{mid_x + 0.5:.1f}" y2="{top_end - 14:.1f}" stroke="{t["hairline"]}" stroke-width="1"/>

  <!-- Top-Right: Languages -->
  <text x="{right_start:.1f}" y="24" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4" fill="{t["text_muted"]}">TOP LANGUAGES</text>
  <text x="{w}" y="24" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t["text_muted"]}">PUBLIC REPOS</text>
  {"".join(bar_segs)}
  {"".join(lang_rows)}

  <!-- Section horizontal hairline -->
  <line x1="0" y1="{top_end + 0.5:.1f}" x2="{w}" y2="{top_end + 0.5:.1f}" stroke="{t["hairline"]}" stroke-width="1"/>

  <!-- Bottom: Activity -->
  <text x="0" y="{bot_start + 24:.1f}" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4" fill="{t["text_muted"]}">ACTIVITY · LAST 30 DAYS</text>
  <text x="{w}" y="{bot_start + 24:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t["text_secondary"]}">{total_30d} contributions · peak {max_30d}/d</text>
  {"".join(grid_svg)}
  <path d="{area_path}" fill="url(#area-grad-{theme_name})"/>
  <path d="{line_path}" fill="none" stroke="{t["line"]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
  {"".join(dots_svg)}
  {"".join(x_ticks)}

  <!-- Bottom hairline separating into Projects -->
  <line x1="0" y1="{h - 0.5}" x2="{w}" y2="{h - 0.5}" stroke="{t["hairline"]}" stroke-width="1"/>
</svg>
"""


def render_project_card_svg(theme_name: str, repo: dict[str, Any], col_index: int, total_cols: int) -> str:
    """
    Ultra-flat seamless column (no rounded box or background).
    Only thin vertical hairlines separate adjacent columns, and a bottom hairline closes the section.
    """
    t = THEMES[theme_name]
    w, h = 280, 126
    pad_l = 0 if col_index == 0 else 18
    pad_r = 0 if col_index == total_cols - 1 else 18
    right_edge = w - pad_r

    name = repo["name"]
    desc = (repo.get("description") or "").strip() or repo["fallback_desc"]
    wrapped = textwrap.wrap(desc, width=34)[:2]
    if len(wrapped) == 2 and len(desc) > len(" ".join(wrapped)) + 2:
        wrapped[1] = wrapped[1].rstrip("., ") + "…"

    desc_lines = []
    for idx, line in enumerate(wrapped):
        desc_lines.append(
            f'<text x="{pad_l}" y="{60 + idx * 17}" font-family="{FONT_SANS}" font-size="11.5" '
            f'fill="{t["text_secondary"]}">{esc(line)}</text>'
        )

    lang = repo.get("language") or "Code"
    stars = int(repo.get("stars", 0))
    release_tag = repo.get("release_tag")
    right_meta = f"★ {stars}" if not release_tag else f"{release_tag} · ★ {stars}"

    right_divider = (
        f'<line x1="{w - 0.5}" y1="16" x2="{w - 0.5}" y2="{h - 16}" stroke="{t["hairline"]}" stroke-width="1"/>'
        if col_index < total_cols - 1
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(name)}">
  <text x="{pad_l}" y="34" font-family="{FONT_SANS}" font-size="14" font-weight="600" fill="{t["text_primary"]}">{esc(name)}</text>
  <text x="{right_edge}" y="33" text-anchor="end" font-family="{FONT_MONO}" font-size="12" fill="{t["text_muted"]}">↗</text>

  {"".join(desc_lines)}

  <circle cx="{pad_l + 3.5}" cy="103" r="2.6" fill="{t["text_secondary"]}"/>
  <text x="{pad_l + 12}" y="106.5" font-family="{FONT_MONO}" font-size="10.5" fill="{t["text_secondary"]}">{esc(lang)}</text>
  <text x="{right_edge}" y="106.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t["text_muted"]}">{esc(right_meta)}</text>

  {right_divider}
  <line x1="0" y1="{h - 0.5}" x2="{w}" y2="{h - 0.5}" stroke="{t["hairline"]}" stroke-width="1"/>
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    data = github_graphql(GRAPHQL_QUERY, {"login": USERNAME}, token)
    user = data["user"]
    if not user:
        print(f"Error: user '{USERNAME}' not found.", file=sys.stderr)
        return 1

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    all_days = [day for week in cal["weeks"] for day in week["contributionDays"]]
    recent_30d = [(d["date"], int(d["contributionCount"])) for d in all_days[-30:]]
    streaks = compute_streaks(all_days)

    repos_nodes = user["repositories"]["nodes"]
    total_stars = sum(int(r["stargazerCount"]) for r in repos_nodes)
    top_langs = compute_top_languages(repos_nodes, exclude_repo=USERNAME)

    stats = {
        "commits": int(cc["totalCommitContributions"]),
        "prs": int(cc["totalPullRequestContributions"]),
        "public_repos": int(user["repositories"]["totalCount"]),
        "stars": total_stars,
        "total_contributions": int(cal["totalContributions"]),
        "streak": streaks,
        "languages": top_langs,
        "recent_30d": recent_30d,
    }

    repo_by_name = {r["name"].lower(): r for r in repos_nodes}
    featured_data: list[dict[str, Any]] = []
    for cfg in FEATURED_REPOS:
        node = repo_by_name.get(cfg["name"].lower(), {})
        featured_data.append(
            {
                "name": node.get("name", cfg["name"]),
                "description": node.get("description") or cfg["fallback_desc"],
                "fallback_desc": cfg["fallback_desc"],
                "language": (node.get("primaryLanguage") or {}).get("name", "Code"),
                "stars": node.get("stargazerCount", 0),
                "release_tag": (node.get("latestRelease") or {}).get("tagName"),
            }
        )

    out_dir = pathlib.Path(__file__).resolve().parent.parent / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        (out_dir / f"header-{theme_name}.svg").write_text(
            render_header_svg(theme_name), encoding="utf-8"
        )
        (out_dir / f"stats-{theme_name}.svg").write_text(
            render_stats_svg(theme_name, stats), encoding="utf-8"
        )
        for idx, repo in enumerate(featured_data):
            slug = repo["name"].lower()
            (out_dir / f"project-{slug}-{theme_name}.svg").write_text(
                render_project_card_svg(theme_name, repo, idx, len(featured_data)),
                encoding="utf-8",
            )

    print(
        f"Generated flat monochrome SVGs in {out_dir}: commits={stats['commits']}, "
        f"repos={stats['public_repos']}, stars={stats['stars']}, "
        f"streak={stats['streak']['current']}d/{stats['streak']['longest']}d"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

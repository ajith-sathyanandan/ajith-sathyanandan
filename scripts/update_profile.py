#!/usr/bin/env python3
"""Refresh Ajith's GitHub profile README and terminal dashboard.

Uses only Python's standard library. It reads public GitHub data and:
1. Regenerates assets/terminal-dashboard.svg.
2. Replaces the AUTO-PROJECTS section in README.md.

Environment variables:
- GITHUB_USERNAME: profile username (default: ajith-sathyanandan)
- GH_TOKEN or GITHUB_TOKEN: optional API token supplied by GitHub Actions
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
SVG_PATH = ROOT / "assets" / "terminal-dashboard.svg"

USERNAME = os.getenv("GITHUB_USERNAME", "ajith-sathyanandan")
TOKEN = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
API = "https://api.github.com"

CONTACT_EMAIL = "ajithsathyapriya@gmail.com"
LINKEDIN = "linkedin.com/in/ajith-sathyanandan-a48771294"
LOCATION = "Coimbatore, Tamil Nadu, India"

FALLBACK_REPOS = [
    {
        "name": "web-app-feature-enhancement-case-study",
        "html_url": f"https://github.com/{USERNAME}/web-app-feature-enhancement-case-study",
        "description": "Recreated demo implementations of web application feature enhancements.",
        "language": "JavaScript",
        "stargazers_count": 1,
        "forks_count": 0,
        "fork": False,
        "archived": False,
    },
    {
        "name": "Patient-Account-Management-System",
        "html_url": f"https://github.com/{USERNAME}/Patient-Account-Management-System",
        "description": "Healthcare system for managing patient information, appointments and billing.",
        "language": "Java",
        "stargazers_count": 0,
        "forks_count": 0,
        "fork": False,
        "archived": False,
    },
    {
        "name": "engageiq-student-insight-app",
        "html_url": f"https://github.com/{USERNAME}/engageiq-student-insight-app",
        "description": "Flutter and Firebase student insight dashboard.",
        "language": "Dart",
        "stargazers_count": 1,
        "forks_count": 0,
        "fork": False,
        "archived": False,
    },
    {
        "name": "IBMZDATATHON",
        "html_url": f"https://github.com/{USERNAME}/IBMZDATATHON",
        "description": "Data-driven project developed for the IBM Z Datathon.",
        "language": "Python",
        "stargazers_count": 0,
        "forks_count": 0,
        "fork": False,
        "archived": False,
    },
    {
        "name": "SKCET",
        "html_url": f"https://github.com/{USERNAME}/SKCET",
        "description": "Academic projects, exercises and technical resources.",
        "language": "Various",
        "stargazers_count": 0,
        "forks_count": 0,
        "fork": False,
        "archived": False,
    },
]


def api_get(path: str) -> Any:
    url = path if path.startswith("http") else API + path
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API error {exc.code}: {body[:300]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Unable to reach GitHub API: {exc}") from exc


def fetch_all_repositories() -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {
                "per_page": 100,
                "page": page,
                "sort": "updated",
                "direction": "desc",
                "type": "owner",
            }
        )
        batch = api_get(f"/users/{USERNAME}/repos?{query}")
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected repository response")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def select_repositories(repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    clean = [
        repo
        for repo in repos
        if not repo.get("fork")
        and not repo.get("archived")
        and repo.get("name", "").lower() != USERNAME.lower()
    ]

    # Prefer the projects most representative of Ajith's work when available,
    # then fill remaining slots using recently updated public repositories.
    preferred_names = [
        "restaurant-table-reservation-system",
        "engageiq-student-insight-app",
        "web-app-feature-enhancement-case-study",
        "patient-account-management-system",
        "ibmzdatathon",
        "skcet",
    ]
    by_name = {repo.get("name", "").lower(): repo for repo in clean}
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()

    for preferred in preferred_names:
        repo = by_name.get(preferred)
        if repo:
            selected.append(repo)
            seen.add(repo["name"].lower())

    for repo in clean:
        key = repo.get("name", "").lower()
        if key not in seen:
            selected.append(repo)
            seen.add(key)
        if len(selected) >= 6:
            break

    return selected[:6] or FALLBACK_REPOS


def aggregate_languages(repos: list[dict[str, Any]]) -> Counter[str]:
    totals: Counter[str] = Counter()
    for repo in repos:
        name = repo.get("name")
        if not name:
            continue
        try:
            languages = api_get(f"/repos/{USERNAME}/{urllib.parse.quote(name)}/languages")
            if isinstance(languages, dict):
                totals.update({str(k): int(v) for k, v in languages.items()})
        except Exception as exc:
            print(f"Warning: language data unavailable for {name}: {exc}", file=sys.stderr)
            language = repo.get("language")
            if language:
                totals[str(language)] += 1
    return totals


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def shorten(text: str | None, limit: int) -> str:
    text = " ".join((text or "No description provided.").split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def split_lines(text: str, width: int, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) >= max_lines - 1:
                break
    if current and len(lines) < max_lines:
        remaining_words = words[sum(len(line.split()) for line in lines):]
        final = " ".join(remaining_words)
        if len(final) > width:
            final = final[: width - 1].rstrip() + "…"
        lines.append(final)
    return lines[:max_lines]


def profile_age(created_at: str | None) -> str:
    if not created_at:
        return "ACTIVE"
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        days = max(0, (datetime.now(timezone.utc) - created).days)
        years, remainder = divmod(days, 365)
        months = remainder // 30
        return f"{years}y {months}m"
    except ValueError:
        return "ACTIVE"


def language_percentages(totals: Counter[str]) -> list[tuple[str, float]]:
    total_bytes = sum(totals.values())
    if total_bytes <= 0:
        return [("JavaScript", 30.0), ("Dart", 25.0), ("Java", 25.0), ("Python", 20.0)]
    return [
        (language, bytes_count * 100.0 / total_bytes)
        for language, bytes_count in totals.most_common(5)
    ]


def text(x: int, y: int, content: str, *, size: int = 15, fill: str = "#d7fbe8",
         weight: str = "400", anchor: str = "start", opacity: float = 1.0) -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Menlo, '
        f'Consolas, monospace" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" opacity="{opacity}">{esc(content)}</text>'
    )


def panel(x: int, y: int, width: int, height: int, title: str) -> list[str]:
    return [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="12" '
        f'fill="#07110d" stroke="#1f7a49" stroke-width="1.4"/>',
        text(x + 16, y + 27, f"> {title}", size=16, fill="#42f58d", weight="700"),
    ]


def render_svg(
    user: dict[str, Any],
    all_repos: list[dict[str, Any]],
    projects: list[dict[str, Any]],
    language_totals: Counter[str],
) -> str:
    width, height = 1200, 980
    stars = sum(int(repo.get("stargazers_count", 0) or 0) for repo in all_repos)
    forks = sum(int(repo.get("forks_count", 0) or 0) for repo in all_repos)
    repo_count = int(user.get("public_repos", len(all_repos)) or len(all_repos))
    followers = int(user.get("followers", 0) or 0)
    age = profile_age(user.get("created_at"))
    synced = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    languages = language_percentages(language_totals)

    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Ajith Sathyanandan AI terminal GitHub profile</title>',
        '<desc id="desc">Automatically updated GitHub profile dashboard with repositories, statistics and technology interests.</desc>',
        '<defs>',
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0%" stop-color="#030906"/>',
        '<stop offset="55%" stop-color="#07110d"/>',
        '<stop offset="100%" stop-color="#020604"/>',
        '</linearGradient>',
        '<linearGradient id="cyanGreen" x1="0" y1="0" x2="1" y2="0">',
        '<stop offset="0%" stop-color="#2fe6ff"/>',
        '<stop offset="100%" stop-color="#42f58d"/>',
        '</linearGradient>',
        '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">',
        '<feGaussianBlur stdDeviation="4" result="blur"/>',
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        '</filter>',
        '<pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse">',
        '<path d="M 22 0 L 0 0 0 22" fill="none" stroke="#0f291b" stroke-width="0.7" opacity="0.38"/>',
        '</pattern>',
        '</defs>',
        f'<rect width="{width}" height="{height}" rx="18" fill="url(#bg)" stroke="#285f43" stroke-width="2"/>',
        f'<rect width="{width}" height="{height}" rx="18" fill="url(#grid)" opacity="0.55"/>',
    ]

    # Header panel
    svg += panel(18, 18, 1164, 172, "AI-TERMINAL ~ ajith@github")
    ascii_ai = [
        " █████╗ ██╗",
        "██╔══██╗██║",
        "███████║██║",
        "██╔══██║██║",
        "██║  ██║██║",
    ]
    for index, line in enumerate(ascii_ai):
        svg.append(text(42, 72 + index * 20, line, size=18, fill="#42f58d", weight="700"))

    svg.append(text(255, 66, "Building intelligent solutions.", size=18, fill="#d7fbe8"))
    svg.append(text(255, 96, "Enhancing real-world experiences.", size=18, fill="#a8d9bf"))
    svg.append(text(255, 132, "> profile --status online", size=16, fill="#2fe6ff"))
    svg.append(text(255, 160, "AI & Full-Stack Developer  |  Computer Science Student", size=15, fill="#78f5b0"))

    # Status bars
    svg.append(text(720, 50, "SYSTEM STATUS", size=14, fill="#42f58d", weight="700"))
    statuses = [("FOCUS", 98), ("BUILDING", 92), ("LEARNING", 100), ("COFFEE", 87)]
    for i, (label, value) in enumerate(statuses):
        y = 78 + i * 25
        svg.append(text(720, y, label, size=13, fill="#a8d9bf"))
        svg.append(f'<rect x="815" y="{y-11}" width="145" height="9" rx="4" fill="#10271a"/>')
        svg.append(f'<rect x="815" y="{y-11}" width="{145 * value / 100:.1f}" height="9" rx="4" fill="#42f58d"/>')
        svg.append(text(977, y, f"{value}%", size=13, fill="#42f58d", anchor="end"))

    # Live metrics
    svg.append(text(1015, 50, "LIVE", size=14, fill="#2fe6ff", weight="700"))
    metrics = [
        ("Profile age", age),
        ("Repositories", repo_count),
        ("Stars", stars),
        ("Followers", followers),
        ("Forks", forks),
    ]
    for i, (label, value) in enumerate(metrics):
        y = 76 + i * 21
        svg.append(text(1015, y, label, size=12, fill="#88c6a5"))
        svg.append(text(1150, y, str(value), size=13, fill="#d7fbe8", anchor="end", weight="700"))

    # Whoami
    svg += panel(18, 210, 350, 215, "whoami")
    who_lines = [
        "@ajith-sathyanandan",
        "Computer Science Engineering student",
        "AI & Full-Stack Developer",
        "Problem Solver",
        "Always Learning",
    ]
    for i, line in enumerate(who_lines):
        color = "#2fe6ff" if i == 0 else "#d7fbe8"
        svg.append(text(38, 257 + i * 27, line, size=14, fill=color, weight="700" if i == 0 else "400"))

    # Brain wireframe
    cx, cy = 290, 338
    for radius in (22, 38, 54):
        svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{radius}" ry="{radius*0.66}" fill="none" stroke="#1f7a49" opacity="0.55"/>')
    for angle in range(0, 360, 30):
        import math
        x2 = cx + 55 * math.cos(math.radians(angle))
        y2 = cy + 37 * math.sin(math.radians(angle))
        svg.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#1f7a49" opacity="0.5"/>')
        svg.append(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="2.5" fill="#42f58d"/>')

    # AI stack
    svg += panel(386, 210, 796, 215, "ai_stack")
    stack = [
        ("Python", "#ffd43b"),
        ("Machine Learning", "#42f58d"),
        ("LLMs", "#2fe6ff"),
        ("RAG", "#8bffbe"),
        ("AI Agents", "#74e0ff"),
        ("Java", "#ff9d3d"),
        ("React", "#61dafb"),
        ("Spring Boot", "#6db33f"),
        ("Flutter", "#54c5f8"),
        ("Firebase", "#ffca28"),
        ("MySQL", "#44a8d8"),
        ("Git", "#f05032"),
    ]
    for i, (name, color) in enumerate(stack):
        col = i % 6
        row = i // 6
        x = 408 + col * 124
        y = 270 + row * 78
        svg.append(f'<rect x="{x}" y="{y-24}" width="105" height="48" rx="10" fill="#0b1912" stroke="{color}" stroke-opacity="0.55"/>')
        svg.append(f'<circle cx="{x+15}" cy="{y}" r="5" fill="{color}"/>')
        svg.append(text(x + 27, y + 5, name, size=12, fill="#d7fbe8"))

    # ML tools / actual development focus
    svg += panel(18, 445, 350, 220, "development_focus")
    focus_lines = [
        "Full-stack application development",
        "REST APIs and role-based access",
        "Database-backed product features",
        "Testing and technical documentation",
        "AI integration and automation",
        "Clean architecture and system design",
    ]
    for i, line in enumerate(focus_lines):
        y = 494 + i * 27
        svg.append(text(38, y, "›", size=18, fill="#42f58d", weight="700"))
        svg.append(text(57, y, line, size=13, fill="#d7fbe8"))

    # Project list
    svg += panel(386, 445, 796, 285, "projects  // auto-updated")
    for i, repo in enumerate(projects[:6]):
        y = 492 + i * 37
        name = shorten(str(repo.get("name", "repository")), 43)
        description = shorten(str(repo.get("description") or "No description provided."), 62)
        language = str(repo.get("language") or "Various")
        svg.append(text(408, y, "↳", size=15, fill="#42f58d"))
        svg.append(text(432, y, name, size=13, fill="#2fe6ff", weight="700"))
        svg.append(text(1147, y, language, size=12, fill="#b9f6d2", anchor="end"))
        svg.append(text(432, y + 17, description, size=11, fill="#91b8a2"))

    # Connect
    svg += panel(18, 685, 350, 220, "connect")
    connect_lines = [
        ("✉", CONTACT_EMAIL),
        ("in", LINKEDIN),
        ("⌖", LOCATION),
        ("◷", "UTC +05:30"),
    ]
    for i, (icon, value) in enumerate(connect_lines):
        y = 736 + i * 38
        svg.append(text(38, y, icon, size=15, fill="#2fe6ff", weight="700"))
        svg.append(text(70, y, value, size=12, fill="#d7fbe8"))

    # Currently exploring + languages
    svg += panel(386, 750, 796, 155, "currently_exploring")
    exploring = [
        "LLMs & prompt engineering",
        "RAG and vector search",
        "AI agents & tool use",
        "AI-powered full-stack apps",
    ]
    for i, item in enumerate(exploring):
        col = i % 2
        row = i // 2
        x = 408 + col * 360
        y = 799 + row * 34
        svg.append(text(x, y, "•", size=18, fill="#42f58d"))
        svg.append(text(x + 20, y, item, size=13, fill="#d7fbe8"))

    # Language bars
    bar_x, bar_y = 810, 788
    max_width = 320
    for i, (language, percentage) in enumerate(languages[:4]):
        y = bar_y + i * 26
        svg.append(text(bar_x, y, shorten(language, 13), size=11, fill="#91b8a2"))
        svg.append(f'<rect x="{bar_x+105}" y="{y-10}" width="{max_width}" height="8" rx="4" fill="#10271a"/>')
        svg.append(f'<rect x="{bar_x+105}" y="{y-10}" width="{max_width * percentage / 100:.1f}" height="8" rx="4" fill="url(#cyanGreen)"/>')
        svg.append(text(1150, y, f"{percentage:.1f}%", size=11, fill="#d7fbe8", anchor="end"))

    # Footer system log
    svg.append(f'<rect x="18" y="925" width="1164" height="37" rx="9" fill="#07110d" stroke="#1f7a49"/>')
    svg.append(text(36, 949, "> system.log", size=13, fill="#42f58d", weight="700"))
    svg.append(text(150, 949, f"[{synced}] profile refreshed successfully.", size=12, fill="#a8d9bf"))
    svg.append(text(1155, 949, "READY TO BUILD THE FUTURE 🚀", size=12, fill="#d4e94e", anchor="end", weight="700"))

    svg.append("</svg>")
    return "\n".join(svg)


def render_projects_markdown(projects: list[dict[str, Any]]) -> str:
    cells: list[str] = []
    for repo in projects[:6]:
        name = str(repo.get("name", "repository"))
        url = str(repo.get("html_url") or f"https://github.com/{USERNAME}/{name}")
        description = shorten(str(repo.get("description") or "No description provided."), 170)
        language = str(repo.get("language") or "Various")
        stars = int(repo.get("stargazers_count", 0) or 0)
        cells.append(
            "\n".join(
                [
                    f"### [{name}]({url})",
                    "",
                    description,
                    "",
                    f"`{language}` · ⭐ {stars}",
                ]
            )
        )

    rows: list[str] = ['<table>']
    for index in range(0, len(cells), 2):
        rows.append("<tr>")
        for cell in cells[index:index + 2]:
            rows.append('<td width="50%" valign="top">')
            rows.append("")
            rows.append(cell)
            rows.append("")
            rows.append("</td>")
        if index + 1 >= len(cells):
            rows.append('<td width="50%" valign="top"></td>')
        rows.append("</tr>")
    rows.append("</table>")
    return "\n".join(rows)


def update_readme(projects: list[dict[str, Any]]) -> None:
    content = README.read_text(encoding="utf-8")
    replacement = (
        "<!-- AUTO-PROJECTS:START -->\n"
        + render_projects_markdown(projects)
        + "\n<!-- AUTO-PROJECTS:END -->"
    )
    updated, count = re.subn(
        r"<!-- AUTO-PROJECTS:START -->.*?<!-- AUTO-PROJECTS:END -->",
        replacement,
        content,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError("README auto-project markers were not found exactly once")
    README.write_text(updated, encoding="utf-8")


def main() -> None:
    try:
        user = api_get(f"/users/{USERNAME}")
        all_repos = fetch_all_repositories()
        projects = select_repositories(all_repos)
        languages = aggregate_languages(all_repos)
    except Exception as exc:
        print(f"Warning: using fallback data because GitHub data could not be loaded: {exc}", file=sys.stderr)
        user = {
            "public_repos": len(FALLBACK_REPOS),
            "followers": 2,
            "created_at": "2021-01-01T00:00:00Z",
        }
        all_repos = FALLBACK_REPOS
        projects = FALLBACK_REPOS
        languages = Counter({"JavaScript": 35, "Dart": 28, "Java": 23, "Python": 14})

    SVG_PATH.parent.mkdir(parents=True, exist_ok=True)
    SVG_PATH.write_text(
        render_svg(user, all_repos, projects, languages),
        encoding="utf-8",
    )
    update_readme(projects)
    print(f"Updated {SVG_PATH.relative_to(ROOT)}")
    print(f"Updated {README.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

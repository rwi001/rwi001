#!/usr/bin/env python3
"""Animated GitHub Profile README SVG card generator.

Generates all animated SVG cards into profile/cards/ using:
- GitHub GraphQL API (when GITHUB_TOKEN is set), plus public REST/HTML fallbacks
  and clearly labelled sample data when offline or unauthenticated.
- Font subsetting & exact hmtx width measurement via fontTools.
- Avatar color-tile sampling via Pillow.
- Pure SVG + CSS keyframes + SMIL (no JS, GitHub image-sandbox safe).
- prefers-reduced-motion support and STATIC=1 final-frame mode.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from PIL import Image

# ---------------------------------------------------------------------------
# Paths & Environment
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent
FONTS_DIR = ROOT_DIR / "fonts"
CARDS_DIR = ROOT_DIR / "cards"
ICONS_PATH = ROOT_DIR / "icons.json"

STATIC_MODE = os.environ.get("STATIC", "0").strip() in ("1", "true", "True", "yes")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""

# ---------------------------------------------------------------------------
# Design Tokens (Charcoal + Warm Accents, zero purple/cyan neon)
# ---------------------------------------------------------------------------
BG_CARD = "#0F1012"
BG_ELEVATED = "#17191D"
BORDER_CARD = "#26292E"
TEXT_MAIN = "#F3EEE6"
TEXT_MUTED = "#A29C94"
TEXT_DARK = "#0F1012"

TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"

HEAT_COLORS = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
LANG_PALETTE = [TANGERINE, BUTTER, SAGE, BLUSH, "#E06D53", "#D9C5A0"]

# ---------------------------------------------------------------------------
# Profile Configuration (extracted from Ravi's current README & GitHub repos)
# ---------------------------------------------------------------------------
PROFILE_CONFIG: dict[str, Any] = {
    "username": "rwi001",
    "name": "Ravi Sharma",
    "roles": [
        "Full Stack Java Dev",
        "MERN Stack Engineer",
        "AI & FastAPI Builder",
        "DSA Problem Solver",
    ],
    "location": "Kerala, India",
    "college": "MCA · CUCEK (2024–2026)",
    "learning": "LangChain · System Design · Spring Boot",
    "status": "Open to SDE",
    "email": "rwi.sharma001@gmail.com",
    "fun_fact": "Ask me about React — and honestly, I think I'm funny :D",
    "chat_messages": [
        ("Q", "Hey Ravi! What is your core tech stack?"),
        ("A", "Full Stack Java & MERN — React, Node.js, Spring, MongoDB & MySQL."),
        ("Q", "What are you building lately?"),
        ("A", "AI resume screeners with FastAPI + LangChain, plus full-stack apps."),
        ("Q", "Where and what are you studying?"),
        ("A", "Pursuing MCA at CUCEK, Kerala (2024–2026), shipping code daily."),
        ("Q", "Ask you about anything? Any fun fact?"),
        ("A", "Ask me about React — and honestly, I think I am funny :)"),
    ],
    "header_orbit_icons": [
        "openjdk",
        "react",
        "nodedotjs",
        "python",
        "mongodb",
        "javascript",
        "docker",
        "git",
    ],
    "tech_rings": [
        {
            "title": "FRONTEND & UI",
            "color": TANGERINE,
            "tilt": -13,
            "direction": 1,
            "dur": 24,
            "tools": [
                "react", "javascript", "typescript", "html5", "css", "tailwindcss",
                "nextdotjs", "redux", "vite", "figma", "bootstrap", "mui",
            ],
        },
        {
            "title": "BACKEND & DATA",
            "color": BUTTER,
            "tilt": 11,
            "direction": -1,
            "dur": 26,
            "tools": [
                "openjdk", "springboot", "nodedotjs", "express", "python", "fastapi",
                "mongodb", "mysql", "postgresql", "redis", "langchain", "c",
            ],
        },
        {
            "title": "TOOLS & CLOUD",
            "color": SAGE,
            "tilt": -13,
            "direction": 1,
            "dur": 24,
            "tools": [
                "git", "github", "linux", "docker", "postman", "intellijidea",
                "vercel", "razorpay", "apachemaven", "hibernate", "npm", "githubactions",
            ],
        },
    ],
    "cp_platforms": [
        {
            "slug": "leetcode",
            "name": "LeetCode",
            "handle": "@rwi001",
            "accent": TANGERINE,
            "metric_label": "Problems Solved",
            "default_value": "225",
            "sub": "104 Easy · 103 Med · 18 Hard",
            "progress": 0.75,
            "goal": "225 / 300 goal",
        },
        {
            "slug": "codechef",
            "name": "CodeChef",
            "handle": "@rwi123",
            "accent": BLUSH,
            "metric_label": "Problems Solved",
            "default_value": "140+",
            "sub": "Competitive DSA & Contests",
            "progress": 0.70,
            "goal": "140+ / 200 goal",
        },
        {
            "slug": "geeksforgeeks",
            "name": "GeeksforGeeks",
            "handle": "rwi001",
            "accent": SAGE,
            "metric_label": "DSA Practice",
            "default_value": "Active",
            "sub": "Core CS · Algorithms · Java",
            "progress": 0.68,
            "goal": "Daily DSA streak",
        },
        {
            "slug": "hackerrank",
            "name": "HackerRank",
            "handle": "rwi_sharma001",
            "accent": BUTTER,
            "metric_label": "Verified Track",
            "default_value": "Java · SQL",
            "sub": "Problem Solving & Core Java",
            "progress": 0.80,
            "goal": "Gold track progress",
        },
    ],
    "projects": [
        {
            "name": "Resume-Screening",
            "url": "https://github.com/rwi001/Resume-Screening",
            "accent": TANGERINE,
            "desc": "AI resume screener built with FastAPI, LangChain & GPT-4o-mini generating job-match scores & skill-gap analysis in <3s.",
            "lang": "Python / FastAPI",
            "tech": ["fastapi", "langchain", "mongodb", "python"],
        },
        {
            "name": "Pizza-Delivery-Application",
            "url": "https://github.com/rwi001/Pizza-Delivery-Application",
            "accent": BLUSH,
            "desc": "Full-stack MERN pizza ordering platform with user/admin auth, custom builder, Razorpay payments & live order tracking.",
            "lang": "JavaScript / MERN",
            "tech": ["react", "nodedotjs", "express", "mongodb"],
        },
        {
            "name": "Malware-Analysis",
            "url": "https://github.com/rwi001/Malware-Analysis",
            "accent": SAGE,
            "desc": "Automated ML malware detection system classifying executables using structural, permission & behavioral features.",
            "lang": "Python / ML",
            "tech": ["python", "scikitlearn", "pandas", "numpy"],
        },
        {
            "name": "Intelli-Read-",
            "url": "https://github.com/rwi001/Intelli-Read-",
            "accent": BUTTER,
            "desc": "Secure AI-based online book reading platform with user dashboard, authentication flow & curated reader workspace.",
            "lang": "Web / Full Stack",
            "tech": ["html5", "css", "javascript", "openjdk"],
        },
    ],
    "links": [
        {"slug": "gmail", "label": "Email", "sub": "rwi.sharma001", "url": "mailto:rwi.sharma001@gmail.com", "accent": TANGERINE},
        {"slug": "linkedin", "label": "LinkedIn", "sub": "ravi-kumar", "url": "https://linkedin.com/in/ravi-kumar-1a976b284", "accent": BUTTER},
        {"slug": "leetcode", "label": "LeetCode", "sub": "@rwi001", "url": "https://leetcode.com/u/rwi001/", "accent": TANGERINE},
        {"slug": "codechef", "label": "CodeChef", "sub": "@rwi123", "url": "https://www.codechef.com/users/rwi123", "accent": BLUSH},
        {"slug": "geeksforgeeks", "label": "GFG", "sub": "rwi001", "url": "https://www.geeksforgeeks.org/user/rwi001/", "accent": SAGE},
        {"slug": "hackerrank", "label": "HackerRank", "sub": "rwi_sharma001", "url": "https://www.hackerrank.com/rwi_sharma001", "accent": SAGE},
        {"slug": "x", "label": "X / Twitter", "sub": "@rwi_007", "url": "https://twitter.com/rwi_007", "accent": BUTTER},
    ],
}

# Clearly labelled fallback sample data (used only if live API / HTML fetch fails)
SAMPLE_DATA: dict[str, Any] = {
    "data_source": "sample_fallback",
    "followers": 5,
    "stars": 4,
    "repos": 16,
    "contributed_to": 2,
    "commits": 240,
    "prs": 12,
    "issues": 6,
    "account_years": 4.1,
    "created_at": "2022-11-06T04:56:03Z",
    "languages": [
        {"name": "Java", "bytes": 185000, "pct": 38.5},
        {"name": "JavaScript", "bytes": 124000, "pct": 25.8},
        {"name": "Python", "bytes": 82000, "pct": 17.1},
        {"name": "HTML", "bytes": 46000, "pct": 9.6},
        {"name": "CSS", "bytes": 28000, "pct": 5.8},
        {"name": "TypeScript", "bytes": 15000, "pct": 3.2},
    ],
    "achievements": [
        {"name": "Pull Shark", "tier": "x2", "earned": True},
    ],
}


# ---------------------------------------------------------------------------
# XML / Color / Math Helpers
# ---------------------------------------------------------------------------
def esc(text: Any) -> str:
    """Escape XML entities cleanly without double-escaping."""
    s = str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def shade_hex(hx: str, factor: float) -> str:
    r, g, b = hex_to_rgb(hx)
    return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))


def ensure_contrast_on_cream(hx: str) -> str:
    """Darken very light brand colors so icons stay crisp on cream 3D balls."""
    r, g, b = hex_to_rgb(hx)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    if lum > 0.68:
        return shade_hex(hx, 0.56)
    if lum > 0.55:
        return shade_hex(hx, 0.72)
    return hx


def fmt_num(n: int) -> str:
    if n >= 10000:
        return f"{n/1000:.1f}k"
    return f"{n:,}"


# ---------------------------------------------------------------------------
# Font Management (hmtx measurement + exact-character WOFF subsetting)
# ---------------------------------------------------------------------------
class FontManager:
    def __init__(self, fonts_dir: Path) -> None:
        self.specs = {
            "b500": ("bricolage-500.woff", "Bricolage Grotesque", 500),
            "b700": ("bricolage-700.woff", "Bricolage Grotesque", 700),
            "b800": ("bricolage-800.woff", "Bricolage Grotesque", 800),
            "mono": ("fragment-mono-400.woff", "Fragment Mono", 400),
        }
        self.paths: dict[str, Path] = {}
        self.fonts: dict[str, TTFont] = {}
        self.cmaps: dict[str, dict[int, str]] = {}
        self.hmtx: dict[str, dict[str, tuple[int, int]]] = {}
        self.upms: dict[str, int] = {}

        for key, (fname, _fam, _wt) in self.specs.items():
            p = fonts_dir / fname
            self.paths[key] = p
            tt = TTFont(str(p))
            self.fonts[key] = tt
            self.cmaps[key] = tt.getBestCmap() or {}
            self.hmtx[key] = tt["hmtx"].metrics
            self.upms[key] = tt["head"].unitsPerEm

    def measure(self, text: str, font_key: str, size: float) -> float:
        """Return exact advance width in px from the font's hmtx table."""
        cmap = self.cmaps[font_key]
        hmtx = self.hmtx[font_key]
        upm = self.upms[font_key]
        fallback_w = int(upm * 0.58)
        total = 0
        for ch in text:
            gname = cmap.get(ord(ch))
            if gname and gname in hmtx:
                total += hmtx[gname][0]
            else:
                total += fallback_w
        return (total / upm) * size

    def fit_ellipsis(self, text: str, font_key: str, size: float, max_w: float) -> str:
        if self.measure(text, font_key, size) <= max_w:
            return text
        ell = "…"
        cur = text
        while cur and self.measure(cur + ell, font_key, size) > max_w:
            cur = cur[:-1]
        return cur.rstrip() + ell

    def wrap_lines(self, text: str, font_key: str, size: float, max_w: float, max_lines: int = 2) -> list[str]:
        words = text.split()
        lines: list[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip() if cur else w
            if self.measure(cand, font_key, size) <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = w
                if len(lines) == max_lines - 1:
                    break
        if len(lines) < max_lines and cur:
            rem_idx = sum(len(l.split()) for l in lines)
            remaining = " ".join(words[rem_idx:])
            lines.append(self.fit_ellipsis(remaining, font_key, size, max_w))
        elif len(lines) == max_lines:
            lines[-1] = self.fit_ellipsis(lines[-1], font_key, size, max_w)
        return lines

    def subset_woff_b64(self, font_key: str, chars: set[str]) -> str:
        text = "".join(sorted(chars | {" "}))
        tt = TTFont(str(self.paths[font_key]))
        opt = Options(layout_features=["kern", "liga", "calt"], flavor="woff")
        sub = Subsetter(opt)
        sub.populate(text=text)
        sub.subset(tt)
        buf = io.BytesIO()
        tt.save(buf)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def css_font_faces(self, used_chars: dict[str, set[str]]) -> str:
        blocks = []
        for key, chars in used_chars.items():
            if not chars:
                continue
            _fname, family, weight = self.specs[key]
            b64 = self.subset_woff_b64(key, chars)
            blocks.append(
                f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
                f"src:url(data:font/woff;base64,{b64}) format('woff');}}"
            )
        return "\n".join(blocks)


# ---------------------------------------------------------------------------
# SVG Card Builder
# ---------------------------------------------------------------------------
class SvgCard:
    def __init__(
        self,
        width: int,
        height: int,
        fonts: FontManager,
        icons: dict[str, Any],
        radius: int = 18,
        bg: str = BG_CARD,
        border: str = BORDER_CARD,
    ) -> None:
        self.w = width
        self.h = height
        self.fonts = fonts
        self.icons = icons
        self.radius = radius
        self.bg = bg
        self.border = border
        self.defs: list[str] = []
        self.styles: list[str] = []
        self.body: list[str] = []
        self.used_chars: dict[str, set[str]] = {k: set() for k in fonts.specs}

    def track(self, font_key: str, s: str) -> None:
        self.used_chars[font_key].update(s)

    def font_css(self, font_key: str) -> tuple[str, int]:
        _fn, fam, wt = self.fonts.specs[font_key]
        return fam, wt

    def text(
        self,
        x: float,
        y: float,
        content: str,
        font_key: str = "mono",
        size: float = 14,
        fill: str = TEXT_MAIN,
        anchor: str = "start",
        cls: str = "",
        extra: str = "",
    ) -> str:
        self.track(font_key, content)
        fam, wt = self.font_css(font_key)
        c_attr = f' class="{esc(cls)}"' if cls else ""
        ex = f" {extra}" if extra else ""
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="\'{fam}\',sans-serif" '
            f'font-weight="{wt}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{c_attr}{ex}>{esc(content)}</text>'
        )

    def brand_icon(
        self,
        slug: str,
        cx: float,
        cy: float,
        size: float,
        fill: str | None = None,
        opacity: float = 1.0,
    ) -> str:
        info = self.icons.get(slug)
        if not info:
            return ""
        col = fill or info["hex"]
        sc = size / 24.0
        tx = cx - size / 2.0
        ty = cy - size / 2.0
        op = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
        return (
            f'<g transform="translate({tx:.2f},{ty:.2f}) scale({sc:.4f})"{op}>'
            f'<path d="{esc(info["path"])}" fill="{col}"/></g>'
        )

    def render(self) -> str:
        faces = self.fonts.css_font_faces(self.used_chars)
        rm_rule = (
            "@media (prefers-reduced-motion: reduce){"
            "*,*::before,*::after{animation-duration:0.001ms !important;"
            "animation-iteration-count:1 !important;transition:none !important;}"
            ".rm-show{opacity:1 !important;transform:none !important;}"
            ".rm-hide{opacity:0 !important;display:none !important;}"
            "}"
        )
        style_block = "\n".join([faces] + ([] if STATIC_MODE else self.styles) + [rm_rule])
        defs_block = "\n".join(self.defs)
        body_block = "\n".join(self.body)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img">\n'
            f"<defs>\n{defs_block}\n</defs>\n"
            f"<style>\n{style_block}\n</style>\n"
            f'<rect x="0.75" y="0.75" width="{self.w - 1.5:.2f}" height="{self.h - 1.5:.2f}" '
            f'rx="{self.radius}" fill="{self.bg}" stroke="{self.border}" stroke-width="1.5"/>\n'
            f"{body_block}\n"
            f"</svg>\n"
        )


# ---------------------------------------------------------------------------
# Data Fetching (GraphQL + Public Fallbacks + Avatar + Achievements + LeetCode)
# ---------------------------------------------------------------------------
def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 10) -> bytes:
    hdrs = {"User-Agent": "rwi001-profile-renderer/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def http_post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, timeout: int = 12) -> Any:
    hdrs = {"Content-Type": "application/json", "User-Agent": "rwi001-profile-renderer/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_synthetic_calendar() -> list[dict[str, Any]]:
    """Deterministic fallback 53-week calendar if offline."""
    today = dt.date.today()
    start = today - dt.timedelta(days=today.weekday() + 1 + 52 * 7)
    if today.weekday() == 6:
        start = today - dt.timedelta(days=52 * 7)
    rng = random.Random(42)
    days = []
    cur = start
    while cur <= today:
        v = 0 if rng.random() < 0.58 else rng.choice([1, 1, 2, 3, 4, 6, 8])
        lvl = 0 if v == 0 else min(4, 1 + v // 2)
        days.append({"date": cur.isoformat(), "count": v, "level": lvl})
        cur += dt.timedelta(days=1)
    return days


def fetch_public_contributions(username: str) -> list[dict[str, Any]]:
    html_text = http_get(f"https://github.com/users/{username}/contributions").decode("utf-8", "ignore")
    # Map component id -> date & level
    cell_pat = re.compile(
        r'id="(contribution-day-component-\d+-\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"'
    )
    alt_pat = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-\d+-\d+)"[^>]*data-level="(\d+)"'
    )
    cells: dict[str, tuple[str, int]] = {}
    for cid, dstr, lvl in cell_pat.findall(html_text):
        cells[cid] = (dstr, int(lvl))
    if not cells:
        for dstr, cid, lvl in alt_pat.findall(html_text):
            cells[cid] = (dstr, int(lvl))

    tip_pat = re.compile(r'<tool-tip[^>]*for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]+)</tool-tip>')
    counts: dict[str, int] = {}
    for cid, tip in tip_pat.findall(html_text):
        m = re.match(r"(\d+)\s+contribution", tip.strip())
        counts[cid] = int(m.group(1)) if m else 0

    days = []
    for cid, (dstr, lvl) in cells.items():
        cnt = counts.get(cid, lvl * 2 if lvl > 0 else 0)
        days.append({"date": dstr, "count": cnt, "level": lvl})
    days.sort(key=lambda d: d["date"])
    return days


def fetch_achievements(username: str) -> list[dict[str, Any]]:
    try:
        page = http_get(f"https://github.com/{username}?tab=achievements").decode("utf-8", "ignore")
        blocks = re.findall(
            r'alt="Achievement:\s*([^"]+)"(.*?)(?=alt="Achievement:|</details>|</div>\s*</div>\s*</turbo-frame>)',
            page,
            re.S,
        )
        seen: dict[str, str] = {}
        for name, snippet in blocks:
            name = name.strip()
            m_tier = re.search(r'achievement-tier-label[^>]*>\s*([^<\s]+)', snippet)
            tier = m_tier.group(1).strip() if m_tier else "x1"
            if name not in seen:
                seen[name] = tier
        if seen:
            return [{"name": k, "tier": v, "earned": True} for k, v in seen.items()]
    except Exception:
        pass
    return list(SAMPLE_DATA["achievements"])


def fetch_avatar_image(username: str, avatar_url: str | None = None) -> Image.Image:
    urls = [u for u in [avatar_url, f"https://avatars.githubusercontent.com/{username}?s=400"] if u]
    for u in urls:
        try:
            raw = http_get(u, timeout=10)
            return Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            continue
    # Fallback gradient avatar if offline
    img = Image.new("RGB", (240, 240), (28, 30, 34))
    px = img.load()
    for y in range(240):
        for x in range(240):
            dx, dy = (x - 120) / 120.0, (y - 120) / 120.0
            d = math.hypot(dx, dy)
            r = int(255 * max(0.0, 1.0 - d * 0.7))
            g = int(145 * max(0.0, 1.0 - abs(dx) * 0.8))
            b = int(70 + 80 * (1.0 - min(1.0, d)))
            px[x, y] = (r, g, b)
    return img


def fetch_leetcode_stats(username: str) -> dict[str, Any] | None:
    try:
        res = http_post_json(
            "https://leetcode.com/graphql",
            {
                "query": "query($u:String!){matchedUser(username:$u){submitStats{acSubmissionNum{difficulty count}}}}",
                "variables": {"u": username},
            },
            timeout=6,
        )
        nums = res["data"]["matchedUser"]["submitStats"]["acSubmissionNum"]
        by_d = {item["difficulty"]: item["count"] for item in nums}
        return {
            "total": by_d.get("All", 0),
            "easy": by_d.get("Easy", 0),
            "medium": by_d.get("Medium", 0),
            "hard": by_d.get("Hard", 0),
        }
    except Exception:
        return None


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    if not days:
        return {
            "total": 0,
            "current": 0,
            "current_range": "—",
            "longest": 0,
            "longest_range": "—",
            "year_range": "—",
        }
    total = sum(d["count"] for d in days)
    d0 = dt.date.fromisoformat(days[0]["date"])
    d1 = dt.date.fromisoformat(days[-1]["date"])
    year_range = f"{d0.strftime('%b %d, %Y')} – {d1.strftime('%b %d, %Y')}"

    # Longest streak
    best_len, best_start, best_end = 0, None, None
    cur_len, cur_start = 0, None
    for d in days:
        if d["count"] > 0:
            if cur_len == 0:
                cur_start = d["date"]
            cur_len += 1
            if cur_len > best_len:
                best_len = cur_len
                best_start = cur_start
                best_end = d["date"]
        else:
            cur_len = 0
            cur_start = None

    # Current streak (allow today == 0 if yesterday > 0)
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0 and idx - 1 >= 0 and days[idx - 1]["count"] > 0:
        idx -= 1
    c_len = 0
    c_end = days[idx]["date"] if idx >= 0 else None
    c_start = None
    while idx >= 0 and days[idx]["count"] > 0:
        c_start = days[idx]["date"]
        c_len += 1
        idx -= 1

    def fmt_range(s: str | None, e: str | None) -> str:
        if not s or not e:
            return "No active streak"
        ds = dt.date.fromisoformat(s)
        de = dt.date.fromisoformat(e)
        if ds == de:
            return ds.strftime("%b %d, %Y")
        return f"{ds.strftime('%b %d')} – {de.strftime('%b %d, %Y')}"

    return {
        "total": total,
        "current": c_len,
        "current_range": fmt_range(c_start, c_end) if c_len > 0 else "Reset · Ready to start",
        "longest": best_len,
        "longest_range": fmt_range(best_start, best_end),
        "year_range": year_range,
    }


def fetch_all_data(username: str) -> dict[str, Any]:
    data: dict[str, Any] = dict(SAMPLE_DATA)
    data["calendar"] = build_synthetic_calendar()
    avatar_url: str | None = None

    # 1. Try GitHub GraphQL API when GITHUB_TOKEN is available
    if GITHUB_TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            name
            avatarUrl
            createdAt
            followers { totalCount }
            repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
            pullRequests(first: 1) { totalCount }
            issues(first: 1) { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
              totalCount
              nodes {
                stargazerCount
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name } }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              totalPullRequestContributions
              totalIssueContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays { date contributionCount contributionLevel }
                }
              }
            }
          }
        }
        """
        try:
            res = http_post_json(
                "https://api.github.com/graphql",
                {"query": query, "variables": {"login": username}},
                headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
            )
            u = res["data"]["user"]
            if u:
                data["data_source"] = "github_graphql"
                avatar_url = u.get("avatarUrl")
                data["followers"] = u["followers"]["totalCount"]
                data["contributed_to"] = u["repositoriesContributedTo"]["totalCount"]
                data["prs"] = u["pullRequests"]["totalCount"]
                data["issues"] = u["issues"]["totalCount"]
                data["created_at"] = u["createdAt"]
                repos_node = u["repositories"]
                data["repos"] = repos_node["totalCount"]
                data["stars"] = sum(r["stargazerCount"] for r in repos_node["nodes"])

                lang_bytes: dict[str, int] = {}
                for r in repos_node["nodes"]:
                    rtot = sum(edge["size"] for edge in r["languages"]["edges"])
                    scale = min(1.0, 500_000 / rtot) if rtot > 500_000 else 1.0
                    for edge in r["languages"]["edges"]:
                        nm = edge["node"]["name"]
                        lang_bytes[nm] = lang_bytes.get(nm, 0) + int(edge["size"] * scale)
                if lang_bytes:
                    tot_b = sum(lang_bytes.values())
                    sorted_l = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
                    data["languages"] = [
                        {"name": k, "bytes": v, "pct": round(100.0 * v / tot_b, 1)} for k, v in sorted_l
                    ]

                cc = u["contributionsCollection"]
                data["commits"] = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
                lvl_map = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
                cal = []
                for wk in cc["contributionCalendar"]["weeks"]:
                    for day in wk["contributionDays"]:
                        cal.append({
                            "date": day["date"],
                            "count": day["contributionCount"],
                            "level": lvl_map.get(day["contributionLevel"], 0),
                        })
                if cal:
                    data["calendar"] = cal
        except Exception as e:
            print(f"[warn] GraphQL fetch failed, falling back to public REST/HTML: {e}")

    # 2. Public GitHub REST + HTML contributions fallback if GraphQL didn't run
    if data["data_source"] != "github_graphql":
        try:
            u = json.loads(http_get(f"https://api.github.com/users/{username}").decode("utf-8"))
            repos = json.loads(
                http_get(f"https://api.github.com/users/{username}/repos?per_page=100").decode("utf-8")
            )
            data["data_source"] = "github_public_rest"
            avatar_url = u.get("avatar_url")
            data["followers"] = u.get("followers", data["followers"])
            data["repos"] = u.get("public_repos", len(repos))
            data["created_at"] = u.get("created_at", data["created_at"])
            data["stars"] = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))

            # Fetch per-repo /languages bytes (capped per repo so vendored repos don't skew 95%)
            lang_bytes: dict[str, int] = {}
            for r in repos:
                if r.get("fork"):
                    continue
                try:
                    rl = json.loads(http_get(r["languages_url"], timeout=6).decode("utf-8"))
                    rtot = sum(rl.values())
                    scale = min(1.0, 500_000 / rtot) if rtot > 500_000 else 1.0
                    for k, v in rl.items():
                        lang_bytes[k] = lang_bytes.get(k, 0) + int(v * scale)
                except Exception:
                    if r.get("language"):
                        lang_bytes[r["language"]] = lang_bytes.get(r["language"], 0) + min(500_000, max(1000, r.get("size", 10) * 100))
            if lang_bytes:
                tot_s = sum(lang_bytes.values())
                sorted_l = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
                data["languages"] = [
                    {"name": k, "bytes": v, "pct": round(100.0 * v / tot_s, 1)} for k, v in sorted_l
                ]
        except Exception as e:
            print(f"[warn] Public REST fetch failed: {e}")

        try:
            cal = fetch_public_contributions(username)
            if cal:
                data["calendar"] = cal
                data["commits"] = max(sum(d["count"] for d in cal), data["commits"])
        except Exception as e:
            print(f"[warn] Public contributions HTML scrape failed: {e}")

    # Account age in years
    try:
        created = dt.datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
        now = dt.datetime.now(dt.timezone.utc)
        data["account_years"] = round((now - created).days / 365.25, 1)
    except Exception:
        pass

    data["streaks"] = compute_streaks(data["calendar"])
    data["achievements"] = fetch_achievements(username)
    data["avatar_img"] = fetch_avatar_image(username, avatar_url)
    data["leetcode"] = fetch_leetcode_stats(username)
    return data


# ---------------------------------------------------------------------------
# Card 1: Header (01-header.svg)
# ---------------------------------------------------------------------------
def build_header_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 380, fonts, icons)
    cx, cy = 212.0, 190.0
    avatar_r = 84.0

    # Prepare circular-clipped real photo data URI + ~450 sampled color tiles
    avatar_img: Image.Image = data["avatar_img"]
    photo_sq = avatar_img.resize((200, 200), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    photo_sq.save(buf, format="JPEG", quality=88)
    photo_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    sample_grid = avatar_img.resize((24, 24), Image.Resampling.BILINEAR)
    px = sample_grid.load()
    rng = random.Random(101)
    tile_step = (avatar_r * 2.0) / 24.0
    tiles_svg: list[str] = []
    for row in range(24):
        for col in range(24):
            tx = cx - avatar_r + (col + 0.5) * tile_step
            ty = cy - avatar_r + (row + 0.5) * tile_step
            if math.hypot(tx - cx, ty - cy) <= avatar_r - 1.5:
                r, g, b = px[col, row]
                fill = rgb_to_hex(r, g, b)
                dx = rng.uniform(-145.0, 145.0)
                dy = rng.uniform(-145.0, 145.0)
                rot = rng.uniform(-190.0, 190.0)
                delay = (math.hypot(tx - cx, ty - cy) / avatar_r) * 0.65 + rng.uniform(0.0, 0.35)
                if STATIC_MODE:
                    continue
                tiles_svg.append(
                    f'<rect x="{tx - tile_step * 0.54:.1f}" y="{ty - tile_step * 0.54:.1f}" '
                    f'width="{tile_step * 1.12:.1f}" height="{tile_step * 1.12:.1f}" rx="1.4" fill="{fill}" '
                    f'class="av-tile rm-hide" style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;--r:{rot:.1f}deg;'
                    f'animation-delay:{delay:.2f}s"/>'
                )

    card.defs.append(f"""
    <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="{avatar_r}"/></clipPath>
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="45%" stop-color="{BUTTER}" stop-opacity="0.38"/>
      <stop offset="55%" stop-color="#FFFFFF" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """)

    # Typewriter role keyframe timings (4 roles on 12s cycle)
    roles: list[str] = PROFILE_CONFIG["roles"]
    role_widths = [fonts.measure(r, "mono", 18) + 6 for r in roles]
    card.defs.append(
        "".join(
            f'<clipPath id="roleClip{i}"><rect x="425" y="164" width="0" height="32">'
            + ("" if STATIC_MODE else "")
            + "</rect></clipPath>"
            for i in range(len(roles))
        )
    )

    card.styles.append("""
    .av-tile {
      transform-box: fill-box;
      transform-origin: center;
      animation: avTileCycle 14s cubic-bezier(.22,.8,.3,1) infinite;
    }
    @keyframes avTileCycle {
      0%   { opacity: 0; transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.25); }
      14%  { opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }
      28%  { opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }
      34%  { opacity: 0; transform: translate(0px, 0px) rotate(0deg) scale(1); }
      74%  { opacity: 0; transform: translate(0px, 0px) rotate(0deg) scale(1); }
      80%  { opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }
      94%  { opacity: 0; transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.25); }
      100% { opacity: 0; transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.25); }
    }
    .av-photo { animation: avPhotoCycle 14s ease-in-out infinite; }
    @keyframes avPhotoCycle {
      0%, 22% { opacity: 0; }
      34%, 76% { opacity: 1; }
      84%, 100% { opacity: 0; }
    }
    .av-scan { animation: avScanMove 14s ease-in-out infinite; }
    @keyframes avScanMove {
      0%, 35% { opacity: 0; transform: translate(-180px, -180px); }
      38% { opacity: 0.9; }
      52% { opacity: 0.9; transform: translate(180px, 180px); }
      56%, 100% { opacity: 0; transform: translate(180px, 180px); }
    }
    .cursor-blink { animation: curBlink 0.9s steps(1, end) infinite; }
    @keyframes curBlink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    .status-pulse { animation: stPulse 2s ease-out infinite; transform-origin: 243px 278px; }
    @keyframes stPulse { 0% { opacity: 0.85; transform: scale(1); } 100% { opacity: 0; transform: scale(2.2); } }
    """)

    # 52 weekly radial contribution halo bars
    cal = data["calendar"]
    weekly_totals: list[int] = []
    for w in range(52):
        chunk = cal[w * 7 : (w + 1) * 7]
        weekly_totals.append(sum(d["count"] for d in chunk) if chunk else 0)
    max_wk = max(weekly_totals) if any(weekly_totals) else 1
    halo_bars: list[str] = []
    for w in range(52):
        ang = -math.pi / 2 + (2 * math.pi * w) / 52.0
        val = weekly_totals[w]
        frac = min(1.0, val / max(1, max_wk))
        lvl = 0 if val == 0 else min(5, 1 + int(frac * 4.99))
        col = HEAT_COLORS[lvl]
        r1 = 104.0
        r2 = r1 + 6.0 + frac * 22.0
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        x2, y2 = cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)
        halo_bars.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    card.body.append(f'<g opacity="0.92">{"".join(halo_bars)}</g>')

    # Orbiting dashed circle + 8 tech logos
    orbit_r = 148.0
    card.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" stroke="{BORDER_CARD}" '
        f'stroke-width="1.5" stroke-dasharray="4 6"/>'
    )
    orbit_items: list[str] = []
    orbit_slugs = PROFILE_CONFIG["header_orbit_icons"]
    for idx, slug in enumerate(orbit_slugs):
        ang = (2 * math.pi * idx) / len(orbit_slugs)
        ox = cx + orbit_r * math.cos(ang)
        oy = cy + orbit_r * math.sin(ang)
        info = icons.get(slug, {"hex": TEXT_MAIN})
        icon_col = TANGERINE if info["hex"] in ("#000000", "#181717", "#0A0A0A") else info["hex"]
        counter_rot = "" if STATIC_MODE else (
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {ox:.1f} {oy:.1f}" to="-360 {ox:.1f} {oy:.1f}" dur="28s" repeatCount="indefinite"/>'
        )
        orbit_items.append(
            f'<g><circle cx="{ox:.1f}" cy="{oy:.1f}" r="14" fill="{BG_ELEVATED}" stroke="#2F333B" stroke-width="1.2"/>'
            f'<g>{counter_rot}{card.brand_icon(slug, ox, oy, 15, fill=icon_col)}</g></g>'
        )
    orbit_anim = "" if STATIC_MODE else (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="28s" repeatCount="indefinite"/>'
    )
    card.body.append(f'<g>{orbit_anim}{"".join(orbit_items)}</g>')

    # Spinning gradient ring around avatar
    ring_anim = "" if STATIC_MODE else (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="8s" repeatCount="indefinite"/>'
    )
    card.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="92" fill="none" stroke="url(#ringGrad)" stroke-width="4" '
        f'stroke-dasharray="210 28 90 28" stroke-linecap="round">{ring_anim}</circle>'
    )

    # Avatar dark backing + crossfading photo + ~450 tiles + scan sweep
    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="{avatar_r}" fill="#15171B"/>')
    photo_cls = "" if STATIC_MODE else ' class="av-photo rm-show"'
    card.body.append(
        f'<g clip-path="url(#avClip)">'
        f'<image href="data:image/jpeg;base64,{photo_b64}" x="{cx - avatar_r}" y="{cy - avatar_r}" '
        f'width="{avatar_r * 2}" height="{avatar_r * 2}" preserveAspectRatio="xMidYMid slice"{photo_cls}/>'
        + ("" if STATIC_MODE else "".join(tiles_svg))
        + (
            ""
            if STATIC_MODE
            else f'<rect x="{cx - avatar_r - 20}" y="{cy - avatar_r - 20}" width="{avatar_r * 2 + 40}" '
            f'height="38" fill="url(#scanGrad)" transform="rotate(-35 {cx} {cy})" class="av-scan rm-hide"/>'
        )
        + "</g>"
    )

    # Small status bubble
    st_text = PROFILE_CONFIG["status"]
    st_w = fonts.measure(st_text, "mono", 11) + 34
    st_x, st_y = 228.0, 265.0
    card.body.append(
        f'<rect x="{st_x}" y="{st_y}" width="{st_w:.1f}" height="26" rx="13" '
        f'fill="{BG_ELEVATED}" stroke="#2F333B" stroke-width="1.2"/>'
        + ("" if STATIC_MODE else f'<circle cx="243" cy="278" r="4" fill="{SAGE}" class="status-pulse rm-hide"/>')
        + f'<circle cx="243" cy="278" r="4" fill="{SAGE}"/>'
        + card.text(254, 282, st_text, font_key="mono", size=11, fill=TEXT_MAIN)
    )

    # Right-side content (x = 425 .. 1235)
    rx = 425.0
    card.track("mono", "~/github $ whoami")
    fam_m, wt_m = card.font_css("mono")
    card.body.append(
        f'<text x="{rx}" y="66" font-family="\'{fam_m}\',sans-serif" font-weight="{wt_m}" '
        f'font-size="14" xml:space="preserve">'
        f'<tspan fill="{SAGE}">~</tspan>'
        f'<tspan fill="{BUTTER}">/github</tspan>'
        f'<tspan fill="{TEXT_MUTED}"> $ whoami</tspan></text>'
    )

    # Name in Bricolage 800 at 70px
    card.body.append(card.text(rx, 140, PROFILE_CONFIG["name"], font_key="b800", size=70, fill=TEXT_MAIN))

    # Monospace typewriter cycling 4 roles + tangerine block cursor
    if STATIC_MODE:
        r0 = roles[0]
        rw0 = fonts.measure(r0, "mono", 18)
        card.body.append(card.text(rx, 184, r0, font_key="mono", size=18, fill=TANGERINE))
        card.body.append(f'<rect x="{rx + rw0 + 6:.1f}" y="168" width="10" height="20" rx="2" fill="{TANGERINE}"/>')
    else:
        # Animate 4 roles sequentially across 16s via SMIL discrete visibility + clip width reveal
        total_dur = 16.0
        for i, role in enumerate(roles):
            rw = fonts.measure(role, "mono", 18) + 4
            t_start = i * 4.0
            k0 = t_start / total_dur
            k1 = (t_start + 1.1) / total_dur
            k2 = (t_start + 3.1) / total_dur
            k3 = (t_start + 3.85) / total_dur
            # Build clean keyTimes/values for role opacity and clip width
            kt = f"0;{k0:.4f};{k0+0.001:.4f};{k3:.4f};{k3+0.001:.4f};1" if k0 > 0 else f"0;{k3:.4f};{k3+0.001:.4f};1"
            ov = "0;0;1;1;0;0" if k0 > 0 else "1;1;0;0"
            clip_id = f"rclip{i}"
            steps_kt = [0.0]
            steps_w = [0.0]
            if k0 > 0:
                steps_kt.append(k0)
                steps_w.append(0.0)
            n_chars = len(role)
            for sc in range(1, n_chars + 1):
                steps_kt.append(k0 + (k1 - k0) * (sc / n_chars))
                steps_w.append(rw * (sc / n_chars))
            steps_kt.append(k2)
            steps_w.append(rw)
            steps_kt.append(k3)
            steps_w.append(0.0)
            if steps_kt[-1] < 1.0:
                steps_kt.append(1.0)
                steps_w.append(0.0)
            kt_str = ";".join(f"{v:.4f}" for v in steps_kt)
            w_str = ";".join(f"{v:.1f}" for v in steps_w)
            x_str = ";".join(f"{rx + v + 4:.1f}" for v in steps_w)
            card.defs.append(
                f'<clipPath id="{clip_id}"><rect x="{rx}" y="164" width="0" height="28">'
                f'<animate attributeName="width" dur="{total_dur}s" repeatCount="indefinite" '
                f'calcMode="discrete" keyTimes="{kt_str}" values="{w_str}"/></rect></clipPath>'
            )
            cls_r = "rm-show" if i == 0 else "rm-hide"
            card.body.append(
                f'<g clip-path="url(#{clip_id})" class="{cls_r}" opacity="{"1" if i == 0 else "0"}">'
                f'<animate attributeName="opacity" dur="{total_dur}s" repeatCount="indefinite" '
                f'calcMode="discrete" keyTimes="{kt}" values="{ov}"/>'
                + card.text(rx, 184, role, font_key="mono", size=18, fill=TANGERINE)
                + "</g>"
            )
            if i == 0:
                # Single synchronized tangerine block cursor tracking active role width
                pass
        # Unified cursor tracking all 4 roles
        c_kt: list[float] = []
        c_x: list[float] = []
        for i, role in enumerate(roles):
            rw = fonts.measure(role, "mono", 18) + 4
            t_start = i * 4.0
            k0 = t_start / total_dur
            k1 = (t_start + 1.1) / total_dur
            k2 = (t_start + 3.1) / total_dur
            k3 = (t_start + 3.85) / total_dur
            n_chars = len(role)
            for sc in range(0, n_chars + 1):
                c_kt.append(k0 + (k1 - k0) * (sc / n_chars))
                c_x.append(rx + rw * (sc / n_chars) + 4)
            c_kt.append(k2)
            c_x.append(rx + rw + 4)
            c_kt.append(k3)
            c_x.append(rx + 4)
        c_kt.append(1.0)
        c_x.append(rx + 4)
        card.body.append(
            f'<rect x="{rx + 4:.1f}" y="168" width="10" height="20" rx="2" fill="{TANGERINE}" class="cursor-blink">'
            f'<animate attributeName="x" dur="{total_dur}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{";".join(f"{v:.4f}" for v in c_kt)}" values="{";".join(f"{v:.1f}" for v in c_x)}"/>'
            f"</rect>"
        )

    # Location, College, Learning rows with small drawn icons
    info_rows = [
        (
            224,
            TANGERINE,
            '<path d="M7 1.5a4.5 4.5 0 0 1 4.5 4.5c0 3.4-4.5 7.5-4.5 7.5S2.5 9.4 2.5 6A4.5 4.5 0 0 1 7 1.5z" fill="none" stroke="{c}" stroke-width="1.5"/>'
            '<circle cx="7" cy="6" r="1.4" fill="{c}"/>',
            PROFILE_CONFIG["location"],
        ),
        (
            252,
            BUTTER,
            '<path d="M1.5 5.5L7 2.5l5.5 3L7 8.5 1.5 5.5z" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/>'
            '<path d="M3.5 7v3.2c0 1.2 1.6 2 3.5 2s3.5-.8 3.5-2V7" fill="none" stroke="{c}" stroke-width="1.5"/>',
            PROFILE_CONFIG["college"],
        ),
        (
            280,
            SAGE,
            '<path d="M2 3.5h4.2c.8 0 1.3.4 1.3 1.1v7.2c0-.5-.6-.8-1.3-.8H2V3.5zM13 3.5H8.8c-.8 0-1.3.4-1.3 1.1v7.2c0-.5.6-.8 1.3-.8H13V3.5z" fill="none" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/>',
            f"Learning: {PROFILE_CONFIG['learning']}",
        ),
    ]
    for y_row, col, ico_svg, label in info_rows:
        card.body.append(
            f'<g transform="translate({rx},{y_row - 12})">{ico_svg.format(c=col)}</g>'
            + card.text(rx + 24, y_row, label, font_key="b500", size=14.5, fill=TEXT_MAIN)
        )

    # Bottom 4 stat pills
    stats_items = [
        ("FOLLOWERS", fmt_num(data["followers"]), TANGERINE),
        ("TOTAL STARS", fmt_num(data["stars"]), BUTTER),
        ("PUBLIC REPOS", fmt_num(data["repos"]), SAGE),
        ("YEAR CONTRIBS", fmt_num(data["streaks"]["total"]), BLUSH),
    ]
    pill_w = 192.0
    pill_gap = 14.0
    for idx, (lbl, val, acc) in enumerate(stats_items):
        px_x = rx + idx * (pill_w + pill_gap)
        card.body.append(
            f'<rect x="{px_x:.1f}" y="306" width="{pill_w}" height="46" rx="11" '
            f'fill="{BG_ELEVATED}" stroke="{BORDER_CARD}" stroke-width="1.2"/>'
            f'<rect x="{px_x:.1f}" y="315" width="3.5" height="28" rx="1.75" fill="{acc}"/>'
            + card.text(px_x + 15, 323, lbl, font_key="mono", size=10.5, fill=TEXT_MUTED)
            + card.text(px_x + 15, 344, val, font_key="b700", size=18, fill=TEXT_MAIN)
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 2: About as a Chat App (02-about.svg)
# ---------------------------------------------------------------------------
def build_about_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 456, fonts, icons)

    avatar_img: Image.Image = data["avatar_img"].resize((72, 72), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    avatar_img.save(buf, format="JPEG", quality=85)
    av_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    card.defs.append("""
    <clipPath id="chatAvClip"><circle cx="44" cy="33" r="18"/></clipPath>
    <clipPath id="chatTopClip"><rect x="1" y="1" width="1278" height="64" rx="17"/></clipPath>
    """)

    card.styles.append("""
    .dot1 { animation: dotBounce 0.9s infinite ease-in-out; }
    .dot2 { animation: dotBounce 0.9s 0.15s infinite ease-in-out; }
    .dot3 { animation: dotBounce 0.9s 0.30s infinite ease-in-out; }
    @keyframes dotBounce {
      0%, 60%, 100% { transform: translateY(0px); opacity: 0.45; }
      30% { transform: translateY(-4px); opacity: 1; }
    }
    """)

    # Header bar
    card.body.append(
        f'<g clip-path="url(#chatTopClip)">'
        f'<rect x="1" y="1" width="1278" height="64" fill="#15171B"/>'
        f'<line x1="1" y1="64" x2="1279" y2="64" stroke="{BORDER_CARD}" stroke-width="1.2"/>'
        f'</g>'
        f'<image href="data:image/jpeg;base64,{av_b64}" x="26" y="15" width="36" height="36" '
        f'clip-path="url(#chatAvClip)" preserveAspectRatio="xMidYMid slice"/>'
        f'<circle cx="57" cy="45" r="5.5" fill="{SAGE}" stroke="#15171B" stroke-width="2"/>'
        + card.text(76, 30, PROFILE_CONFIG["name"], font_key="b700", size=16, fill=TEXT_MAIN)
        + card.text(76, 48, "online · usually replies in a commit", font_key="mono", size=11.5, fill=SAGE)
        + card.text(1240, 38, f"@{PROFILE_CONFIG['username']} · Java & MERN", font_key="mono", size=12, fill=TEXT_MUTED, anchor="end")
    )

    msgs = PROFILE_CONFIG["chat_messages"]
    loop_dur = 22.0
    for idx, (side, msg_text) in enumerate(msgs):
        y_top = 82.0 + idx * 45.0
        txt_w = fonts.measure(msg_text, "b500", 14.5)
        bw = min(980.0, txt_w + 34.0)
        is_left = side == "Q"
        bx = 40.0 if is_left else (1240.0 - bw)
        fill_bg = "#1B1E23" if is_left else TANGERINE
        stroke_bg = "#2A2E35" if is_left else "#FF9D5C"
        fill_txt = TEXT_MAIN if is_left else TEXT_DARK
        tx = bx + 17.0

        # Typing indicator timing before bubble appears
        t_type_start = idx * 1.95
        t_pop = t_type_start + 1.05
        t_fade_start = 20.2
        t_fade_end = 21.6

        if STATIC_MODE:
            card.body.append(
                f'<rect x="{bx:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="35" rx="14" '
                f'fill="{fill_bg}" stroke="{stroke_bg}" stroke-width="1"/>'
                + card.text(tx, y_top + 22.5, msg_text, font_key="b500", size=14.5, fill=fill_txt)
            )
            continue

        # Typing indicator pill
        tx_pill = 40.0 if is_left else (1240.0 - 58.0)
        p_k0 = t_type_start / loop_dur
        p_k1 = (t_type_start + 0.15) / loop_dur
        p_k2 = t_pop / loop_dur
        p_k3 = (t_pop + 0.1) / loop_dur
        pill_kt = (
            f"0;{p_k0:.4f};{p_k1:.4f};{p_k2:.4f};{p_k3:.4f};1"
            if p_k0 > 0
            else f"0;{p_k2:.4f};{p_k3:.4f};1"
        )
        pill_ov = "0;0;1;1;0;0" if p_k0 > 0 else "1;1;0;0"
        dot_col = TEXT_MUTED if is_left else TANGERINE
        card.body.append(
            f'<g class="rm-hide" opacity="0">'
            f'<animate attributeName="opacity" dur="{loop_dur}s" repeatCount="indefinite" '
            f'keyTimes="{pill_kt}" values="{pill_ov}"/>'
            f'<rect x="{tx_pill:.1f}" y="{y_top + 2:.1f}" width="58" height="30" rx="15" '
            f'fill="#1B1E23" stroke="#2A2E35" stroke-width="1"/>'
            f'<circle cx="{tx_pill + 17:.1f}" cy="{y_top + 17:.1f}" r="3.2" fill="{dot_col}" class="dot1"/>'
            f'<circle cx="{tx_pill + 29:.1f}" cy="{y_top + 17:.1f}" r="3.2" fill="{dot_col}" class="dot2"/>'
            f'<circle cx="{tx_pill + 41:.1f}" cy="{y_top + 17:.1f}" r="3.2" fill="{dot_col}" class="dot3"/>'
            f"</g>"
        )

        # Bubble appearance
        b_k0 = t_pop / loop_dur
        b_k1 = (t_pop + 0.3) / loop_dur
        b_k2 = t_fade_start / loop_dur
        b_k3 = t_fade_end / loop_dur
        b_kt = f"0;{b_k0:.4f};{b_k1:.4f};{b_k2:.4f};{b_k3:.4f};1"
        b_ov = "0;0;1;1;0;0"
        card.body.append(
            f'<g class="rm-show" opacity="0">'
            f'<animate attributeName="opacity" dur="{loop_dur}s" repeatCount="indefinite" '
            f'keyTimes="{b_kt}" values="{b_ov}"/>'
            f'<rect x="{bx:.1f}" y="{y_top:.1f}" width="{bw:.1f}" height="35" rx="14" '
            f'fill="{fill_bg}" stroke="{stroke_bg}" stroke-width="1"/>'
            + card.text(tx, y_top + 22.5, msg_text, font_key="b500", size=14.5, fill=fill_txt)
            + "</g>"
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 3: Tech Stack — 36 tools on 3 tilted 3D rings (03-tech-stack.svg)
# ---------------------------------------------------------------------------
def build_tech_stack_card(fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 440, fonts, icons)

    card.defs.append(f"""
    <radialGradient id="creamBall" cx="34%" cy="28%" r="72%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#EDE6DA"/>
      <stop offset="100%" stop-color="#B7AD9E"/>
    </radialGradient>
    <radialGradient id="coreHub" cx="40%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#252830"/>
      <stop offset="100%" stop-color="#121417"/>
    </radialGradient>
    <radialGradient id="ballShadow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    """)

    # Header
    card.body.append(
        card.text(36, 40, "TECH STACK", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(165, 40, "36 tools · 3 tilted 3D orbital rings", font_key="mono", size=12, fill=TEXT_MUTED)
    )

    centers_x = [230.0, 640.0, 1050.0]
    cy = 248.0
    rx, ry = 160.0, 54.0
    n_samples = 24

    for r_idx, ring in enumerate(PROFILE_CONFIG["tech_rings"]):
        cx = centers_x[r_idx]
        tilt_deg = ring["tilt"]
        tilt_rad = math.radians(tilt_deg)
        cos_t, sin_t = math.cos(tilt_rad), math.sin(tilt_rad)
        direction = ring["direction"]
        dur = ring["dur"]
        tools: list[str] = ring["tools"]
        title_col = ring["color"]

        # Ring title above ring in small colored mono text
        card.body.append(
            card.text(cx, 92, f"{ring['title']} ({len(tools)})", font_key="mono", size=12.5, fill=title_col, anchor="middle")
        )

        # Back arc + front arc of tilted orbit ellipse
        back_arc = (
            f'<path d="M {-rx} 0 A {rx} {ry} 0 0 1 {rx} 0" fill="none" stroke="#282C33" '
            f'stroke-width="1.6" stroke-dasharray="4 5" transform="translate({cx},{cy}) rotate({tilt_deg})"/>'
        )
        front_arc = (
            f'<path d="M {-rx} 0 A {rx} {ry} 0 0 0 {rx} 0" fill="none" stroke="{title_col}" '
            f'stroke-opacity="0.45" stroke-width="1.8" transform="translate({cx},{cy}) rotate({tilt_deg})"/>'
        )
        # Central hub emblem between back and front layers so depth occlusion is unmistakable
        hub = (
            f'<g transform="translate({cx},{cy})">'
            f'<circle r="34" fill="url(#coreHub)" stroke="{title_col}" stroke-opacity="0.4" stroke-width="1.6"/>'
            f'<circle r="24" fill="none" stroke="{BORDER_CARD}" stroke-width="1"/>'
            + card.text(0, 5, f"{len(tools)}", font_key="b800", size=18, fill=title_col, anchor="middle")
            + "</g>"
        )

        back_balls: list[str] = []
        front_balls: list[str] = []

        for t_idx, slug in enumerate(tools):
            info = icons.get(slug, {"hex": "#333333", "path": "", "title": slug})
            logo_col = ensure_contrast_on_cream(info["hex"])
            base_ang = (2 * math.pi * t_idx) / len(tools)

            def sample_pos(ang: float) -> tuple[float, float, float, float]:
                lx = rx * math.cos(ang)
                ly = ry * math.sin(ang)
                px = cx + lx * cos_t - ly * sin_t
                py = cy + lx * sin_t + ly * cos_t
                depth = math.sin(ang)  # -1 back, +1 front
                sc = 0.66 + 0.42 * ((depth + 1.0) / 2.0)  # 0.66 .. 1.08
                op = 0.48 + 0.52 * ((depth + 1.0) / 2.0)  # 0.48 .. 1.00
                return px, py, sc, op

            def make_ball_inner(sc_static: float = 1.0) -> str:
                return (
                    f'<ellipse cx="0" cy="22" rx="16" ry="5" fill="url(#ballShadow)"/>'
                    f'<circle cx="0" cy="0" r="20" fill="url(#creamBall)" stroke="#9A9082" stroke-width="0.9"/>'
                    f'<ellipse cx="-6" cy="-7" rx="8" ry="4.5" fill="#FFFFFF" opacity="0.65" transform="rotate(-28 -6 -7)"/>'
                    + card.brand_icon(slug, 0, 0, 20, fill=logo_col)
                )

            if STATIC_MODE:
                px, py, sc, op = sample_pos(base_ang)
                layer = front_balls if math.sin(base_ang) >= 0 else back_balls
                layer.append(
                    f'<g transform="translate({px:.1f},{py:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
                    f"{make_ball_inner()}</g>"
                )
            else:
                pts_tr: list[str] = []
                pts_sc: list[str] = []
                pts_op_front: list[str] = []
                pts_op_back: list[str] = []
                kt_list: list[str] = []
                for s in range(n_samples + 1):
                    frac = s / n_samples
                    ang = base_ang + direction * 2 * math.pi * frac
                    px, py, sc, op = sample_pos(ang)
                    kt_list.append(f"{frac:.4f}")
                    pts_tr.append(f"{px:.1f} {py:.1f}")
                    pts_sc.append(f"{sc:.3f}")
                    is_front = math.sin(ang) >= 0
                    pts_op_front.append(f"{op:.2f}" if is_front else "0")
                    pts_op_back.append("0" if is_front else f"{op:.2f}")

                kt_s = ";".join(kt_list)
                tr_s = ";".join(pts_tr)
                sc_s = ";".join(pts_sc)
                inner = make_ball_inner()

                back_balls.append(
                    f'<g opacity="0">'
                    f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{";".join(pts_op_back)}"/>'
                    f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{tr_s}"/>'
                    f'<animateTransform attributeName="transform" additive="sum" type="scale" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{sc_s}"/>'
                    f"{inner}</g>"
                )
                front_balls.append(
                    f'<g opacity="0">'
                    f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{";".join(pts_op_front)}"/>'
                    f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{tr_s}"/>'
                    f'<animateTransform attributeName="transform" additive="sum" type="scale" dur="{dur}s" repeatCount="indefinite" keyTimes="{kt_s}" values="{sc_s}"/>'
                    f"{inner}</g>"
                )

        card.body.append(back_arc)
        card.body.append(f'<g>{"".join(back_balls)}</g>')
        card.body.append(hub)
        card.body.append(front_arc)
        card.body.append(f'<g>{"".join(front_balls)}</g>')

    # Subtle bottom summary bar
    summary = "Java · Spring Boot · React · Node.js · Express · MongoDB · MySQL · FastAPI · LangChain · Docker"
    card.body.append(card.text(640, 414, summary, font_key="mono", size=11.5, fill=TEXT_MUTED, anchor="middle"))
    return card.render()


# ---------------------------------------------------------------------------
# Card 4a: GitHub Stats Isometric 3D Bars + Gold Rank Coin (04a-stats.svg)
# ---------------------------------------------------------------------------
def compute_rank(data: dict[str, Any]) -> str:
    score = (
        data["commits"] * 0.5
        + data["prs"] * 4.0
        + data["stars"] * 5.0
        + data["repos"] * 2.0
        + data["followers"] * 2.0
    )
    if score >= 1200:
        return "S"
    if score >= 700:
        return "A+"
    if score >= 350:
        return "A"
    if score >= 180:
        return "A-"
    if score >= 80:
        return "B+"
    return "B"


def build_stats_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(630, 340, fonts, icons)
    card.defs.append(f"""
    <radialGradient id="goldCoin" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFF5C0"/>
      <stop offset="48%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="#B97B16"/>
    </radialGradient>
    <linearGradient id="coinRim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFE793"/>
      <stop offset="100%" stop-color="#8D5B0B"/>
    </linearGradient>
    """)
    card.styles.append("""
    .coin-flip { transform-origin: 518px 175px; animation: coinFlip 6s ease-in-out infinite; }
    @keyframes coinFlip {
      0%, 72%, 100% { transform: scaleX(1); }
      82% { transform: scaleX(0.08); }
      92% { transform: scaleX(1); }
    }
    """)

    card.body.append(
        card.text(28, 38, "GITHUB STATS", font_key="b700", size=16, fill=TEXT_MAIN)
        + card.text(28, 57, "isometric log-scaled metrics", font_key="mono", size=11, fill=TEXT_MUTED)
    )

    # Isometric floor grid
    floor_y = 270.0
    for gy in [270, 250, 230]:
        card.body.append(f'<line x1="40" y1="{gy}" x2="412" y2="{gy}" stroke="#1D2026" stroke-width="1"/>')

    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("PRs", data["prs"], BUTTER),
        ("Issues", data["issues"], SAGE),
        ("Stars", data["stars"], BLUSH),
        ("Repos", data["repos"], "#E5B887"),
        ("Contrib", data["contributed_to"], "#9CC4A7"),
    ]
    max_log = max(math.log1p(v) for _, v, _ in metrics) or 1.0

    bw = 20.0  # half-width of isometric diamond
    bh_iso = 9.0  # half-height of isometric diamond top

    for idx, (label, val, col) in enumerate(metrics):
        bx = 76.0 + idx * 59.0
        h = 18.0 + (math.log1p(val) / max_log) * 140.0
        col_top = col
        col_left = shade_hex(col, 0.78)
        col_right = shade_hex(col, 0.56)

        # Final coordinates
        top_y = floor_y - h
        top_pts = f"{bx},{top_y - bh_iso:.1f} {bx + bw},{top_y:.1f} {bx},{top_y + bh_iso:.1f} {bx - bw},{top_y:.1f}"
        left_pts = f"{bx - bw},{top_y:.1f} {bx},{top_y + bh_iso:.1f} {bx},{floor_y + bh_iso:.1f} {bx - bw},{floor_y:.1f}"
        right_pts = f"{bx},{top_y + bh_iso:.1f} {bx + bw},{top_y:.1f} {bx + bw},{floor_y:.1f} {bx},{floor_y + bh_iso:.1f}"

        if STATIC_MODE:
            card.body.append(
                f'<polygon points="{left_pts}" fill="{col_left}"/>'
                f'<polygon points="{right_pts}" fill="{col_right}"/>'
                f'<polygon points="{top_pts}" fill="{col_top}"/>'
                + card.text(bx, top_y - 16, str(val), font_key="mono", size=11.5, fill=TEXT_MAIN, anchor="middle")
                + card.text(bx, floor_y + 28, label, font_key="mono", size=10.5, fill=TEXT_MUTED, anchor="middle")
            )
        else:
            # Start flat on floor_y and animate up via SMIL points morph
            flat_top = f"{bx},{floor_y - bh_iso:.1f} {bx + bw},{floor_y:.1f} {bx},{floor_y + bh_iso:.1f} {bx - bw},{floor_y:.1f}"
            flat_left = f"{bx - bw},{floor_y:.1f} {bx},{floor_y + bh_iso:.1f} {bx},{floor_y + bh_iso:.1f} {bx - bw},{floor_y:.1f}"
            flat_right = f"{bx},{floor_y + bh_iso:.1f} {bx + bw},{floor_y:.1f} {bx + bw},{floor_y:.1f} {bx},{floor_y + bh_iso:.1f}"
            delay = idx * 0.12
            card.body.append(
                f'<polygon points="{top_pts}" fill="{col_left}">'
                f'<animate attributeName="points" from="{flat_left}" to="{left_pts}" dur="0.7s" begin="{delay:.2f}s" fill="freeze"/></polygon>'
                f'<polygon points="{right_pts}" fill="{col_right}">'
                f'<animate attributeName="points" from="{flat_right}" to="{right_pts}" dur="0.7s" begin="{delay:.2f}s" fill="freeze"/></polygon>'
                f'<polygon points="{top_pts}" fill="{col_top}">'
                f'<animate attributeName="points" from="{flat_top}" to="{top_pts}" dur="0.7s" begin="{delay:.2f}s" fill="freeze"/></polygon>'
                + f'<g class="rm-show" opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.35s" begin="{delay + 0.55:.2f}s" fill="freeze"/>'
                + card.text(bx, top_y - 16, str(val), font_key="mono", size=11.5, fill=TEXT_MAIN, anchor="middle")
                + "</g>"
                + card.text(bx, floor_y + 28, label, font_key="mono", size=10.5, fill=TEXT_MUTED, anchor="middle")
            )

    # Gold 3D Rank Coin on right
    rank = compute_rank(data)
    rcx, rcy = 518.0, 175.0
    coin_cls = "" if STATIC_MODE else ' class="coin-flip"'
    card.body.append(
        f'<g{coin_cls}>'
        f'<circle cx="{rcx + 5}" cy="{rcy + 5}" r="66" fill="url(#coinRim)"/>'
        f'<circle cx="{rcx}" cy="{rcy}" r="66" fill="url(#goldCoin)" stroke="#FFEFA8" stroke-width="2"/>'
        f'<circle cx="{rcx}" cy="{rcy}" r="54" fill="none" stroke="#9B6710" stroke-opacity="0.45" stroke-width="1.8" stroke-dasharray="6 4"/>'
        + card.text(rcx, rcy + 14, rank, font_key="b800", size=46, fill="#4E3102", anchor="middle")
        + card.text(rcx, rcy + 36, "RANK", font_key="mono", size=10.5, fill="#6A4506", anchor="middle")
        + "</g>"
        + card.text(rcx, 275, "Developer Tier", font_key="mono", size=11, fill=TEXT_MUTED, anchor="middle")
    )
    return card.render()


# ---------------------------------------------------------------------------
# Card 4b: Most Used Languages Tilted 3D Donut (04b-langs.svg)
# ---------------------------------------------------------------------------
def build_langs_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(630, 340, fonts, icons)
    card.body.append(
        card.text(28, 38, "MOST USED LANGUAGES", font_key="b700", size=16, fill=TEXT_MAIN)
        + card.text(28, 57, "tilted 3D repo breakdown", font_key="mono", size=11, fill=TEXT_MUTED)
    )

    langs = data["languages"][:6]
    tot = sum(l["pct"] for l in langs) or 100.0
    cx, cy = 190.0, 184.0
    rx, ry = 114.0, 62.0
    irx, iry = 54.0, 29.0
    depth = 22.0

    def pt(a: float, x_r: float, y_r: float, dy: float = 0.0) -> tuple[float, float]:
        return cx + x_r * math.cos(a), cy + dy + y_r * math.sin(a)

    # Build slices starting at -90 deg
    cur_a = -math.pi / 2
    slices = []
    for idx, lang in enumerate(langs):
        span = (lang["pct"] / tot) * 2 * math.pi
        slices.append((idx, lang, cur_a, cur_a + span, LANG_PALETTE[idx % len(LANG_PALETTE)]))
        cur_a += span

    # Helper to emit a 3D wall segment for any sub-arc in front half (sin(a) >= 0, i.e., 0..pi)
    def front_wall_path(a0: float, a1: float, dy_off: float = 0.0) -> str:
        # Intersect [a0, a1] with front intervals [0, pi] and [2pi, 3pi]
        segs = []
        for k in (-2, 0, 2):
            lo = max(a0, k * math.pi)
            hi = min(a1, (k + 1) * math.pi)
            if hi > lo + 0.01:
                segs.append((lo, hi))
        paths = []
        for lo, hi in segs:
            x0, y0 = pt(lo, rx, ry, dy_off)
            x1, y1 = pt(hi, rx, ry, dy_off)
            large = 1 if (hi - lo) > math.pi else 0
            paths.append(
                f"M {x0:.1f},{y0:.1f} A {rx},{ry} 0 {large} 1 {x1:.1f},{y1:.1f} "
                f"L {x1:.1f},{y1 + depth:.1f} A {rx},{ry} 0 {large} 0 {x0:.1f},{y0 + depth:.1f} Z"
            )
        return " ".join(paths)

    # Draw back-half slices (idx != 0) first, then lifted top slice (idx == 0) on top for clean 3D depth
    draw_order = [s for s in slices if s[0] != 0] + [s for s in slices if s[0] == 0]
    walls_svg: list[str] = []
    tops_svg: list[str] = []

    for idx, lang, a0, a1, col in draw_order:
        ox0, oy0 = pt(a0, rx, ry)
        ox1, oy1 = pt(a1, rx, ry)
        ix1, iy1 = pt(a1, irx, iry)
        ix0, iy0 = pt(a0, irx, iry)
        large = 1 if (a1 - a0) > math.pi else 0
        top_d = (
            f"M {ox0:.1f},{oy0:.1f} A {rx},{ry} 0 {large} 1 {ox1:.1f},{oy1:.1f} "
            f"L {ix1:.1f},{iy1:.1f} A {irx},{iry} 0 {large} 0 {ix0:.1f},{iy0:.1f} Z"
        )
        wall_d = front_wall_path(a0, a1)
        wall_col = shade_hex(col, 0.65)

        if idx == 0:
            if STATIC_MODE:
                lift_g = '<g transform="translate(0,-10)">'
                anim_lift = ""
            else:
                lift_g = "<g>"
                anim_lift = (
                    '<animateTransform attributeName="transform" type="translate" '
                    'values="0 0;0 -11;0 -11;0 0;0 0" keyTimes="0;0.2;0.55;0.75;1" dur="6s" repeatCount="indefinite"/>'
                )
            tops_svg.append(
                f"{lift_g}{anim_lift}"
                + (f'<path d="{wall_d}" fill="{wall_col}"/>' if wall_d else "")
                + f'<path d="{top_d}" fill="{col}" stroke="{BG_CARD}" stroke-width="1.4"/>'
                + "</g>"
            )
        else:
            if wall_d:
                walls_svg.append(f'<path d="{wall_d}" fill="{wall_col}"/>')
            tops_svg.append(f'<path d="{top_d}" fill="{col}" stroke="{BG_CARD}" stroke-width="1.4"/>')

    card.body.append("".join(walls_svg) + "".join(tops_svg))

    # Right-side percentage legend
    lx = 342.0
    for idx, lang, _a0, _a1, col in slices:
        ly = 94.0 + idx * 38.0
        nm = fonts.fit_ellipsis(lang["name"], "b500", 13.5, 160)
        pct_str = f"{lang['pct']:.1f}%"
        bar_w = max(8.0, 250.0 * (lang["pct"] / 100.0))
        card.body.append(
            f'<rect x="{lx}" y="{ly - 10}" width="10" height="10" rx="3" fill="{col}"/>'
            + card.text(lx + 18, ly, nm, font_key="b500", size=13.5, fill=TEXT_MAIN)
            + card.text(596, ly, pct_str, font_key="mono", size=12.5, fill=TEXT_MUTED, anchor="end")
            + f'<rect x="{lx}" y="{ly + 8}" width="254" height="4" rx="2" fill="#1C1E22"/>'
            + f'<rect x="{lx}" y="{ly + 8}" width="{bar_w:.1f}" height="4" rx="2" fill="{col}"/>'
        )
    return card.render()


# ---------------------------------------------------------------------------
# Card 5: Streak Card (05-streak.svg)
# ---------------------------------------------------------------------------
def build_streak_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 235, fonts, icons)
    st = data["streaks"]

    card.styles.append("""
    .flame-outer { transform-origin: 640px 80px; animation: flameSway 1.6s ease-in-out infinite alternate; }
    .flame-inner { transform-origin: 640px 82px; animation: flameSway 1.1s 0.2s ease-in-out infinite alternate-reverse; }
    @keyframes flameSway {
      0% { transform: scale(1, 1) rotate(-3deg); }
      100% { transform: scale(1.06, 1.12) rotate(3deg); }
    }
    """)

    # Dividers
    card.body.append(
        f'<line x1="415" y1="30" x2="415" y2="205" stroke="{BORDER_CARD}" stroke-width="1.2"/>'
        f'<line x1="865" y1="30" x2="865" y2="205" stroke="{BORDER_CARD}" stroke-width="1.2"/>'
    )

    # Left: Total Contributions
    card.body.append(
        card.text(208, 62, "TOTAL CONTRIBUTIONS", font_key="mono", size=12, fill=TEXT_MUTED, anchor="middle")
        + card.text(208, 128, fmt_num(st["total"]), font_key="b800", size=54, fill=TEXT_MAIN, anchor="middle")
        + card.text(208, 174, st["year_range"], font_key="mono", size=11.5, fill=SAGE, anchor="middle")
    )

    # Center: Current Streak with Progress Ring + Animated Flame
    ring_r = 58.0
    circ = 2 * math.pi * ring_r
    goal_days = 30.0
    frac = min(1.0, max(0.08, st["current"] / goal_days)) if st["current"] > 0 else 0.04
    dash_off = circ * (1.0 - frac)

    card.body.append(
        f'<circle cx="640" cy="112" r="{ring_r}" fill="none" stroke="#1E2025" stroke-width="7"/>'
        f'<circle cx="640" cy="112" r="{ring_r}" fill="none" stroke="{TANGERINE}" stroke-width="7" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{dash_off:.1f}" '
        f'transform="rotate(-90 640 112)">'
        + ("" if STATIC_MODE else f'<animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{dash_off:.1f}" dur="1.2s" fill="freeze"/>')
        + "</circle>"
    )

    # Multi-layer flickering flame centered above number inside ring
    flame_o_cls = "" if STATIC_MODE else ' class="flame-outer"'
    flame_i_cls = "" if STATIC_MODE else ' class="flame-inner"'
    card.body.append(
        f'<path d="M640 58 C647 68 652 74 649 82 C647 87 643 89 640 89 C635 89 631 85 631 79 '
        f'C631 73 636 66 640 58 Z" fill="{TANGERINE}"{flame_o_cls}/>'
        f'<path d="M640 69 C644 75 645 79 644 83 C643 86 641 87 640 87 C637 87 636 84 636 81 '
        f'C636 77 638 73 640 69 Z" fill="{BUTTER}"{flame_i_cls}/>'
        + card.text(640, 134, str(st["current"]), font_key="b800", size=44, fill=TANGERINE, anchor="middle")
        + card.text(640, 190, "CURRENT STREAK", font_key="mono", size=12, fill=TEXT_MAIN, anchor="middle")
        + card.text(640, 212, st["current_range"], font_key="mono", size=11.5, fill=TEXT_MUTED, anchor="middle")
    )

    # Right: Longest Streak
    card.body.append(
        card.text(1072, 62, "LONGEST STREAK", font_key="mono", size=12, fill=TEXT_MUTED, anchor="middle")
        + card.text(1072, 128, f"{st['longest']}d", font_key="b800", size=54, fill=BUTTER, anchor="middle")
        + card.text(1072, 174, st["longest_range"], font_key="mono", size=11.5, fill=TEXT_MUTED, anchor="middle")
    )
    return card.render()


# ---------------------------------------------------------------------------
# Card 6: Contribution Tetris (06-tetris.svg)
# ---------------------------------------------------------------------------
def build_tetris_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 360, fonts, icons)
    cal = data["calendar"]
    # Ensure up to 53 weeks (371 days) aligned by week column
    if len(cal) > 371:
        cal = cal[-371:]

    # Group into 53 columns of 7 days (Sunday..Saturday)
    cols: list[list[dict[str, Any]]] = [[] for _ in range(53)]
    first_date = dt.date.fromisoformat(cal[0]["date"]) if cal else dt.date.today()
    start_wd = (first_date.weekday() + 1) % 7  # Sun=0..Sat=6
    for idx, day in enumerate(cal):
        pos = start_wd + idx
        c_idx = pos // 7
        r_idx = pos % 7
        if c_idx < 53:
            cols[c_idx].append({**day, "row": r_idx, "col": c_idx})

    x0, y0 = 110.0, 132.0
    pitch, cell = 20.0, 16.0
    max_cnt = max((d["count"] for d in cal), default=1) or 1
    busiest = max(cal, key=lambda d: d["count"]) if cal else {"date": "", "count": 0}
    today_date = cal[-1]["date"] if cal else ""

    def heat_color(day: dict[str, Any]) -> str:
        cnt = day["count"]
        if cnt == 0:
            return HEAT_COLORS[0]
        frac = cnt / max_cnt
        idx = min(5, max(1, int(day["level"] + (1 if frac > 0.72 else 0))))
        return HEAT_COLORS[idx]

    card.defs.append(f"""
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <mask id="gridSweepMask">
      <rect x="{x0}" y="{y0}" width="{53 * pitch}" height="{7 * pitch}" fill="#000000"/>
    </mask>
    """)

    # Header & Less-to-More legend
    card.body.append(
        card.text(36, 40, "CONTRIBUTION TETRIS", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(255, 40, "53 weeks · gantry crane builder", font_key="mono", size=12, fill=TEXT_MUTED)
        + card.text(1020, 40, "Less", font_key="mono", size=11, fill=TEXT_MUTED, anchor="end")
        + "".join(
            f'<rect x="{1030 + i * 20}" y="28" width="14" height="14" rx="3" fill="{hc}"/>'
            for i, hc in enumerate(HEAT_COLORS)
        )
        + card.text(1158, 40, "More", font_key="mono", size=11, fill=TEXT_MUTED)
    )

    # Month labels & weekday labels
    last_mx = -100.0
    prev_m = None
    for c_idx, cdays in enumerate(cols):
        if not cdays:
            continue
        m_num = int(cdays[0]["date"][5:7])
        if m_num != prev_m:
            prev_m = m_num
            mx = x0 + c_idx * pitch
            if mx - last_mx >= 46.0 and mx <= x0 + 51 * pitch:
                m_lbl = dt.date.fromisoformat(cdays[0]["date"]).strftime("%b")
                card.body.append(card.text(mx, 118, m_lbl, font_key="mono", size=10.5, fill=TEXT_MUTED))
                last_mx = mx

    for r_idx, wd_lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        card.body.append(card.text(94, y0 + r_idx * pitch + 12, wd_lbl, font_key="mono", size=10.5, fill=TEXT_MUTED, anchor="end"))

    # Steel rail above grid
    rail_y = 78.0
    card.body.append(
        f'<line x1="{x0 - 16}" y1="{rail_y}" x2="{x0 + 53 * pitch + 16}" y2="{rail_y}" stroke="#2F343D" stroke-width="4" stroke-linecap="round"/>'
        f'<line x1="{x0 - 16}" y1="{rail_y - 2}" x2="{x0 + 53 * pitch + 16}" y2="{rail_y - 2}" stroke="#4A515E" stroke-width="1"/>'
    )

    # 16s loop choreography for crane + column-by-column drops + sweep + clear
    loop_dur = 16.0
    card.styles.append("""
    .today-pulse { animation: todayRing 1.8s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
    @keyframes todayRing { 0%,100%{opacity:0.45; transform:scale(1);} 50%{opacity:1; transform:scale(1.16);} }
    """)

    # Collect grid cells & mask rects
    cells_svg: list[str] = []
    mask_rects: list[str] = []
    busiest_xy = (x0, y0)

    for c_idx, cdays in enumerate(cols):
        col_t_start = (c_idx / 53.0) * 0.54  # 0.00 .. 0.54 of 16s loop
        for d in cdays:
            r_idx = d["row"]
            cx = x0 + c_idx * pitch
            cy = y0 + r_idx * pitch
            col = heat_color(d)
            if d["date"] == busiest["date"]:
                busiest_xy = (cx, cy)

            if d["count"] > 0:
                mask_rects.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3" fill="#FFFFFF"/>')

            if STATIC_MODE:
                cells_svg.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3" fill="{col}"/>')
            else:
                drop_delay = col_t_start + (6 - r_idx) * 0.004
                k0 = max(0.0, drop_delay)
                k1 = min(0.62, k0 + 0.035)
                k2 = min(0.65, k1 + 0.015)
                k3 = 0.86
                k4 = 0.94
                drop_dy = -(cy - (rail_y + 20))
                cells_svg.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3" fill="{col}" opacity="0">'
                    f'<animate attributeName="opacity" dur="{loop_dur}s" repeatCount="indefinite" '
                    f'keyTimes="0;{k0:.4f};{k0+0.005:.4f};{k3:.4f};{k4:.4f};1" values="0;0;1;1;0;0"/>'
                    f'<animateTransform attributeName="transform" type="translate" dur="{loop_dur}s" repeatCount="indefinite" '
                    f'keyTimes="0;{k0:.4f};{k1:.4f};{k2:.4f};{k3:.4f};{k4:.4f};1" '
                    f'values="0 {drop_dy:.1f};0 {drop_dy:.1f};0 4;0 0;0 0;0 -6;0 {drop_dy:.1f}"/>'
                    f'<animateTransform attributeName="transform" additive="sum" type="scale" dur="{loop_dur}s" repeatCount="indefinite" '
                    f'keyTimes="0;{k3:.4f};{k4:.4f};1" values="1;1;1.22;1"/>'
                    f"</rect>"
                )
            if d["date"] == today_date:
                cells_svg.append(
                    f'<rect x="{cx - 2:.1f}" y="{cy - 2:.1f}" width="{cell + 4}" height="{cell + 4}" rx="4" '
                    f'fill="none" stroke="{TANGERINE}" stroke-width="1.8" class="today-pulse"/>'
                )

    # Update mask with active squares for light sweep
    card.defs[-1] = f"""
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <mask id="gridSweepMask">
      {"".join(mask_rects)}
    </mask>
    """

    card.body.append(f'<g>{"".join(cells_svg)}</g>')

    # Light sweep passing through contributed squares via mask
    if not STATIC_MODE:
        card.body.append(
            f'<g mask="url(#gridSweepMask)" class="rm-hide">'
            f'<rect x="{x0 - 180}" y="{y0 - 20}" width="150" height="{7 * pitch + 40}" fill="url(#sweepGrad)" '
            f'transform="skewX(-18)">'
            f'<animate attributeName="x" dur="{loop_dur}s" repeatCount="indefinite" '
            f'keyTimes="0;0.58;0.78;1" values="{x0 - 180};{x0 - 180};{x0 + 53 * pitch + 140};{x0 + 53 * pitch + 140}"/>'
            f"</rect></g>"
        )

    # Gantry crane (yellow trolley, cable, claw, mini block)
    crane_x_end = x0 + 52 * pitch + cell / 2
    crane_x_start = x0 + cell / 2
    crane_static_x = crane_x_end if STATIC_MODE else crane_x_start
    crane_anim = "" if STATIC_MODE else (
        f'<animateTransform attributeName="transform" type="translate" dur="{loop_dur}s" repeatCount="indefinite" '
        f'keyTimes="0;0.54;0.86;0.96;1" '
        f'values="{crane_x_start:.1f} 0;{crane_x_end:.1f} 0;{crane_x_end:.1f} 0;{crane_x_start:.1f} 0;{crane_x_start:.1f} 0"/>'
    )
    crane_start_tx = f' transform="translate({crane_static_x:.1f},0)"' if STATIC_MODE else ""
    card.body.append(
        f'<g{crane_start_tx}>{crane_anim}'
        f'<rect x="-17" y="{rail_y - 9}" width="34" height="14" rx="4" fill="{BUTTER}" stroke="#9E7B16" stroke-width="1.2"/>'
        f'<circle cx="-10" cy="{rail_y}" r="3" fill="{TEXT_DARK}"/>'
        f'<circle cx="10" cy="{rail_y}" r="3" fill="{TEXT_DARK}"/>'
        f'<line x1="0" y1="{rail_y + 5}" x2="0" y2="{rail_y + 24}" stroke="{TEXT_MUTED}" stroke-width="2"/>'
        f'<path d="M-7,{rail_y + 24} L0,{rail_y + 20} L7,{rail_y + 24} L5,{rail_y + 30} M-7,{rail_y + 24} L-5,{rail_y + 30}" '
        f'fill="none" stroke="{BUTTER}" stroke-width="1.8" stroke-linecap="round"/>'
        f'<rect x="-5" y="{rail_y + 26}" width="10" height="10" rx="2" fill="{TANGERINE}"/>'
        f"</g>"
    )

    # Busiest day tooltip below the grid (guaranteed zero overlap with cells/crane)
    if busiest["count"] > 0:
        bx, by = busiest_xy
        tip_txt = f"Peak: {busiest['count']} contribs on {busiest['date']}"
        tip_w = fonts.measure(tip_txt, "mono", 11.5) + 26
        tx_box = max(x0, min(x0 + 53 * pitch - tip_w, bx + cell / 2 - tip_w / 2))
        ty_box = 296.0
        card.body.append(
            f'<line x1="{bx + cell / 2:.1f}" y1="{by + cell + 2:.1f}" x2="{bx + cell / 2:.1f}" y2="{ty_box:.1f}" '
            f'stroke="{TANGERINE}" stroke-opacity="0.65" stroke-width="1.2" stroke-dasharray="3 3"/>'
            f'<rect x="{tx_box:.1f}" y="{ty_box:.1f}" width="{tip_w:.1f}" height="28" rx="8" '
            f'fill="{BG_ELEVATED}" stroke="{TANGERINE}" stroke-width="1.2"/>'
            + card.text(tx_box + 13, ty_box + 18, tip_txt, font_key="mono", size=11.5, fill=BUTTER)
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 7: Contribution Activity 60-Day 3D Extruded Ribbon (07-activity.svg)
# ---------------------------------------------------------------------------
def build_activity_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 320, fonts, icons)
    cal = data["calendar"][-60:]
    if not cal:
        cal = build_synthetic_calendar()[-60:]
    n = len(cal)
    max_v = max((d["count"] for d in cal), default=1) or 1

    card.defs.append(f"""
    <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#1C1E22" stop-opacity="0.88"/>
    </linearGradient>
    """)

    card.body.append(
        card.text(36, 40, "CONTRIBUTION ACTIVITY", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(285, 40, "last 60 days · 3D extruded ridge", font_key="mono", size=12, fill=TEXT_MUTED)
    )

    x_left, x_right = 88.0, 1140.0
    y_floor = 262.0
    dx_ext, dy_ext = 48.0, -34.0  # 3D extrusion depth
    max_h = 138.0
    step_x = (x_right - x_left) / max(1, n - 1)

    # Isometric floor grid
    for f_i in range(5):
        t = f_i / 4.0
        gx0, gy0 = x_left + dx_ext * t, y_floor + dy_ext * t
        gx1, gy1 = x_right + dx_ext * t, y_floor + dy_ext * t
        card.body.append(f'<line x1="{gx0:.1f}" y1="{gy0:.1f}" x2="{gx1:.1f}" y2="{gy1:.1f}" stroke="#1E2128" stroke-width="1"/>')
    for i in range(0, n, 6):
        fx = x_left + i * step_x
        card.body.append(
            f'<line x1="{fx:.1f}" y1="{y_floor:.1f}" x2="{fx + dx_ext:.1f}" y2="{y_floor + dy_ext:.1f}" stroke="#1E2128" stroke-width="1"/>'
        )

    front_pts: list[tuple[float, float]] = []
    back_pts: list[tuple[float, float]] = []
    flat_front_pts: list[tuple[float, float]] = []
    peak_idx = 0
    for i, d in enumerate(cal):
        if d["count"] > cal[peak_idx]["count"]:
            peak_idx = i
        px = x_left + i * step_x
        h = 6.0 + (d["count"] / max_v) * max_h if d["count"] > 0 else 4.0
        py = y_floor - h
        front_pts.append((px, py))
        back_pts.append((px + dx_ext, py + dy_ext))
        flat_front_pts.append((px, y_floor - 4.0))

    # Front face polygon
    front_poly = (
        " ".join(f"{x:.1f},{y:.1f}" for x, y in front_pts)
        + f" {x_right:.1f},{y_floor:.1f} {x_left:.1f},{y_floor:.1f}"
    )
    flat_poly = (
        " ".join(f"{x:.1f},{y:.1f}" for x, y in flat_front_pts)
        + f" {x_right:.1f},{y_floor:.1f} {x_left:.1f},{y_floor:.1f}"
    )

    # Shaded roof quads (butter -> tangerine by height)
    roof_quads: list[str] = []
    r1, g1, b1 = hex_to_rgb(BUTTER)
    r2, g2, b2 = hex_to_rgb(TANGERINE)
    for i in range(n - 1):
        fx0, fy0 = front_pts[i]
        fx1, fy1 = front_pts[i + 1]
        bx0, by0 = back_pts[i]
        bx1, by1 = back_pts[i + 1]
        avg_h = ((y_floor - fy0) + (y_floor - fy1)) / (2.0 * max_h)
        t = min(1.0, max(0.0, avg_h))
        qcol = rgb_to_hex(int(r1 + (r2 - r1) * t), int(g1 + (g2 - g1) * t), int(b1 + (b2 - b1) * t))
        pts_q = f"{fx0:.1f},{fy0:.1f} {fx1:.1f},{fy1:.1f} {bx1:.1f},{by1:.1f} {bx0:.1f},{by0:.1f}"
        roof_quads.append(f'<polygon points="{pts_q}" fill="{qcol}" stroke="{qcol}" stroke-width="0.5"/>')

    # Right end cap
    rx0, ry0 = front_pts[-1]
    rbx, rby = back_pts[-1]
    end_cap = f"{rx0:.1f},{ry0:.1f} {rbx:.1f},{rby:.1f} {x_right + dx_ext:.1f},{y_floor + dy_ext:.1f} {x_right:.1f},{y_floor:.1f}"

    ridge_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in front_pts)
    card.styles.append(f"""
    .ribbon-rise {{ transform-origin: 640px {y_floor}px; animation: ribRise 1.1s cubic-bezier(.22,.8,.3,1) forwards; }}
    @keyframes ribRise {{ 0% {{ transform: scaleY(0.15); }} 100% {{ transform: scaleY(1); }} }}
    """)
    rib_cls = "" if STATIC_MODE else ' class="ribbon-rise rm-show"'
    card.body.append(
        f'<g{rib_cls}>'
        f'<g>{"".join(roof_quads)}</g>'
        f'<polygon points="{end_cap}" fill="{shade_hex(TANGERINE, 0.55)}"/>'
        f'<polygon points="{front_poly}" fill="url(#ribbonFront)"/>'
        f'<path d="{ridge_d}" fill="none" stroke="{BUTTER}" stroke-width="2.2"/>'
        + (
            f'<circle cx="{front_pts[peak_idx][0]:.1f}" cy="{front_pts[peak_idx][1]:.1f}" r="5.5" fill="#FFFFFF" stroke="{TANGERINE}" stroke-width="2.5"/>'
            if STATIC_MODE
            else f'<circle r="6" fill="#FFFFFF" stroke="{TANGERINE}" stroke-width="2.5">'
            f'<animateMotion path="{ridge_d}" dur="7s" repeatCount="indefinite"/></circle>'
        )
        + "</g>"
    )

    pk_x, pk_y = front_pts[peak_idx]

    # Peak tag
    pk_day = cal[peak_idx]
    pk_lbl = f"Peak: {pk_day['count']} ({pk_day['date'][5:]})"
    pw = fonts.measure(pk_lbl, "mono", 11) + 20
    px_box = max(60.0, min(1160.0 - pw, pk_x - pw / 2))
    py_box = max(62.0, pk_y - 42.0)
    card.body.append(
        f'<line x1="{pk_x:.1f}" y1="{pk_y:.1f}" x2="{pk_x:.1f}" y2="{py_box + 24:.1f}" stroke="{BUTTER}" stroke-width="1.2"/>'
        f'<rect x="{px_box:.1f}" y="{py_box:.1f}" width="{pw:.1f}" height="24" rx="7" fill="{BG_ELEVATED}" stroke="{BUTTER}" stroke-width="1.2"/>'
        + card.text(px_box + 10, py_box + 16, pk_lbl, font_key="mono", size=11, fill=BUTTER)
        + card.text(x_left, 294, cal[0]["date"], font_key="mono", size=10.5, fill=TEXT_MUTED)
        + card.text(x_right, 294, cal[-1]["date"], font_key="mono", size=10.5, fill=TEXT_MUTED, anchor="end")
    )
    return card.render()


# ---------------------------------------------------------------------------
# Card 8: Trophy Cabinet (08-trophies.svg)
# ---------------------------------------------------------------------------
def build_trophies_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 320, fonts, icons)

    # 7 auto-ranked metrics: (title, value, silver_thresh, gold_thresh)
    specs = [
        ("Commits", data["commits"], 150, 500),
        ("Stars", data["stars"], 10, 50),
        ("PRs", data["prs"], 10, 30),
        ("Repos", data["repos"], 10, 20),
        ("Followers", data["followers"], 10, 50),
        ("Issues", data["issues"], 5, 25),
        ("Years", data["account_years"], 2.0, 4.0),
    ]

    # Cylindrical metallic gradients for GOLD, SILVER, BRONZE + spotlight
    tiers = {
        "GOLD": ("#9E6A10", "#FFD45C", "#FFF6C4", "#D28E1C", "G"),
        "SILVER": ("#5B626E", "#C6CCD6", "#FFFFFF", "#8B93A1", "S"),
        "BRONZE": ("#6D3F22", "#CC7E4E", "#FFD3B0", "#9A562E", "B"),
    }
    for tname, (c0, c1, c2, c3, _) in tiers.items():
        anim_grad = "" if STATIC_MODE else (
            '<animate attributeName="x1" values="-100%;100%" dur="3.6s" repeatCount="indefinite"/>'
            '<animate attributeName="x2" values="0%;200%" dur="3.6s" repeatCount="indefinite"/>'
        )
        card.defs.append(
            f'<linearGradient id="metal{tname}" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="reflect">'
            f'<stop offset="0%" stop-color="{c0}"/><stop offset="35%" stop-color="{c1}"/>'
            f'<stop offset="52%" stop-color="{c2}"/><stop offset="75%" stop-color="{c3}"/>'
            f'<stop offset="100%" stop-color="{c0}"/>{anim_grad}</linearGradient>'
        )
    card.defs.append("""
    <linearGradient id="spotGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFD45C" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FFD45C" stop-opacity="0"/>
    </linearGradient>
    """)

    card.styles.append("""
    .trophy-float { animation: trFloat 3.4s ease-in-out infinite alternate; }
    @keyframes trFloat { 0% { transform: translateY(0px); } 100% { transform: translateY(-6px); } }
    """)

    card.body.append(
        card.text(36, 40, "TROPHY CABINET", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(200, 40, "7 auto-ranked 3D milestones", font_key="mono", size=12, fill=TEXT_MUTED)
    )

    for idx, (label, val, s_th, g_th) in enumerate(specs):
        cx = 118.0 + idx * 174.0
        if val >= g_th:
            tier = "GOLD"
            next_th = g_th
            pct = 1.0
        elif val >= s_th:
            tier = "SILVER"
            next_th = g_th
            pct = (val - s_th) / max(1e-6, (g_th - s_th))
        else:
            tier = "BRONZE"
            next_th = s_th
            pct = val / max(1e-6, s_th)
        pct = min(1.0, max(0.08, pct))
        _c0, main_col, _c2, _c3, glyph = tiers[tier]

        # Spotlight cone
        card.body.append(
            f'<polygon points="{cx - 18},58 {cx + 18},58 {cx + 62},216 {cx - 62},216" fill="url(#spotGrad)"/>'
        )

        # 3D Pedestal
        card.body.append(
            f'<ellipse cx="{cx}" cy="212" rx="44" ry="10" fill="#17191D" stroke="#2D323A" stroke-width="1.2"/>'
            f'<rect x="{cx - 44}" y="200" width="88" height="12" fill="#1E2128"/>'
            f'<ellipse cx="{cx}" cy="200" rx="44" ry="10" fill="#282C35" stroke="#3D4350" stroke-width="1"/>'
        )

        # Floating 3D Trophy Cup
        float_cls = "" if STATIC_MODE else ' class="trophy-float"'
        delay_st = "" if STATIC_MODE else f' style="animation-delay:{idx * 0.28:.2f}s"'
        grad_ref = f"url(#metal{tier})"
        card.body.append(
            f'<g{float_cls}{delay_st}>'
            # Handles
            f'<path d="M{cx - 22},120 C{cx - 38},118 {cx - 38},142 {cx - 18},144" fill="none" stroke="{grad_ref}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M{cx + 22},120 C{cx + 38},118 {cx + 38},142 {cx + 18},144" fill="none" stroke="{grad_ref}" stroke-width="4.2" stroke-linecap="round"/>'
            # Stem & Base
            f'<rect x="{cx - 5}" y="156" width="10" height="22" fill="{grad_ref}"/>'
            f'<path d="M{cx - 18},184 L{cx + 18},184 L{cx + 12},176 L{cx - 12},176 Z" fill="{grad_ref}"/>'
            # Cup Bowl
            f'<path d="M{cx - 24},112 L{cx + 24},112 C{cx + 24},146 {cx + 14},160 {cx},160 C{cx - 14},160 {cx - 24},146 {cx - 24},112 Z" fill="{grad_ref}"/>'
            f'<ellipse cx="{cx}" cy="112" rx="24" ry="5.5" fill="#1C1E22" stroke="{main_col}" stroke-width="1.5"/>'
            # Engraved Rank
            + card.text(cx, 144, glyph, font_key="b800", size=20, fill="#1E1508", anchor="middle")
            + "</g>"
        )

        # Metric text + tier + progress bar
        val_str = f"{val:.1f}y" if label == "Years" else fmt_num(int(val))
        bar_w = 104.0
        card.body.append(
            card.text(cx, 236, label.upper(), font_key="mono", size=11, fill=TEXT_MUTED, anchor="middle")
            + card.text(cx, 258, f"{val_str} · {tier}", font_key="b700", size=13.5, fill=main_col, anchor="middle")
            + f'<rect x="{cx - bar_w / 2:.1f}" y="272" width="{bar_w}" height="6" rx="3" fill="#1C1E22"/>'
            + f'<rect x="{cx - bar_w / 2:.1f}" y="272" width="{bar_w * pct:.1f}" height="6" rx="3" fill="{main_col}"/>'
            + card.text(cx, 294, f"next: {next_th}", font_key="mono", size=9.5, fill=TEXT_MUTED, anchor="middle")
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 9: GitHub Achievements (09-achievements.svg)
# ---------------------------------------------------------------------------
def build_achievements_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 275, fonts, icons)
    earned_map = {a["name"].lower(): a["tier"] for a in data["achievements"]}

    catalog = [
        ("Pull Shark", TANGERINE, "pull"),
        ("Quickdraw", BUTTER, "bolt"),
        ("YOLO", BLUSH, "rocket"),
        ("Starstruck", BUTTER, "star"),
        ("Pair Extraordinaire", SAGE, "pair"),
        ("Arctic Code Vault", SAGE, "crystal"),
    ]

    card.styles.append("""
    .hex-flip { transform-box: fill-box; transform-origin: center; animation: hexSpin 9s ease-in-out infinite; }
    @keyframes hexSpin {
      0%, 76%, 100% { transform: scaleX(1) rotate(0deg); }
      84% { transform: scaleX(0.12) rotate(6deg); }
      92% { transform: scaleX(1) rotate(0deg); }
    }
    """)

    card.body.append(
        card.text(36, 40, "GITHUB ACHIEVEMENTS", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(260, 40, "hexagon badges & earned tiers", font_key="mono", size=12, fill=TEXT_MUTED)
    )

    def hex_pts(cx: float, cy: float, r: float) -> str:
        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30)
            pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
        return " ".join(pts)

    def draw_glyph(kind: str, cx: float, cy: float, col: str) -> str:
        if kind == "pull":
            return (
                f'<path d="M{cx - 16},{cy + 12} Q{cx - 4},{cy - 18} {cx + 16},{cy - 8} '
                f'Q{cx + 4},{cy + 4} {cx + 14},{cy + 14} Z" fill="{col}"/>'
                f'<circle cx="{cx + 2}" cy="{cy - 2}" r="2.2" fill="{BG_CARD}"/>'
            )
        if kind == "bolt":
            return f'<polygon points="{cx + 4},{cy - 18} {cx - 11},{cy + 2} {cx + 1},{cy + 2} {cx - 4},{cy + 18} {cx + 12},{cy - 2} {cx + 1},{cy - 2}" fill="{col}"/>'
        if kind == "rocket":
            return (
                f'<path d="M{cx},{cy - 18} C{cx + 10},{cy - 8} {cx + 10},{cy + 6} {cx},{cy + 14} '
                f'C{cx - 10},{cy + 6} {cx - 10},{cy - 8} {cx},{cy - 18} Z" fill="{col}"/>'
                f'<circle cx="{cx}" cy="{cy - 3}" r="3.5" fill="{BG_CARD}"/>'
            )
        if kind == "star":
            pts = []
            for k in range(10):
                rr = 17 if k % 2 == 0 else 7.5
                aa = math.radians(-90 + k * 36)
                pts.append(f"{cx + rr * math.cos(aa):.1f},{cy + rr * math.sin(aa):.1f}")
            return f'<polygon points="{" ".join(pts)}" fill="{col}"/>'
        if kind == "pair":
            return (
                f'<circle cx="{cx - 9}" cy="{cy - 4}" r="6" fill="none" stroke="{col}" stroke-width="2.5"/>'
                f'<circle cx="{cx + 9}" cy="{cy - 4}" r="6" fill="none" stroke="{col}" stroke-width="2.5"/>'
                f'<path d="M{cx - 15},{cy + 13} Q{cx},{cy + 4} {cx + 15},{cy + 13}" fill="none" stroke="{col}" stroke-width="2.5" stroke-linecap="round"/>'
            )
        return (
            f'<polygon points="{cx},{cy - 17} {cx + 14},{cy - 5} {cx + 9},{cy + 15} {cx - 9},{cy + 15} {cx - 14},{cy - 5}" '
            f'fill="none" stroke="{col}" stroke-width="2.4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="{col}"/>'
        )

    for idx, (name, col, kind) in enumerate(catalog):
        cx = 135.0 + idx * 202.0
        cy = 142.0
        tier = earned_map.get(name.lower())
        is_earned = tier is not None
        op = "1.0" if is_earned else "0.42"
        flip_cls = "" if (STATIC_MODE or not is_earned) else ' class="hex-flip"'
        delay = "" if STATIC_MODE else f' style="animation-delay:{idx * 0.65:.2f}s"'

        card.body.append(
            f'<g opacity="{op}">'
            f'<g{flip_cls}{delay}>'
            f'<polygon points="{hex_pts(cx, cy, 50)}" fill="{BG_ELEVATED}" stroke="{col if is_earned else BORDER_CARD}" stroke-width="2.4"/>'
            f'<polygon points="{hex_pts(cx, cy, 42)}" fill="none" stroke="{col}" stroke-opacity="0.32" stroke-width="1.2"/>'
            + draw_glyph(kind, cx, cy, col)
            + "</g>"
        )

        # Tier chip (x2 / x3 / Next)
        chip_txt = tier if tier else "Next"
        chip_w = fonts.measure(chip_txt, "mono", 10.5) + 16
        card.body.append(
            f'<rect x="{cx + 18:.1f}" y="{cy - 46:.1f}" width="{chip_w:.1f}" height="20" rx="10" '
            f'fill="{col if is_earned else BG_CARD}" stroke="{col if is_earned else BORDER_CARD}" stroke-width="1.2"/>'
            + card.text(
                cx + 18 + chip_w / 2,
                cy - 32.5,
                chip_txt,
                font_key="mono",
                size=10.5,
                fill=TEXT_DARK if is_earned else TEXT_MUTED,
                anchor="middle",
            )
            + card.text(cx, 224, fonts.fit_ellipsis(name, "b700", 13.5, 175), font_key="b700", size=13.5, fill=TEXT_MAIN, anchor="middle")
            + card.text(cx, 243, "Earned" if is_earned else "Milestone", font_key="mono", size=10.5, fill=col if is_earned else TEXT_MUTED, anchor="middle")
            + "</g>"
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (10-cp.svg)
# ---------------------------------------------------------------------------
def build_cp_card(data: dict[str, Any], fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 255, fonts, icons)
    card.styles.append("""
    .cp-float { animation: cpFloat 4s ease-in-out infinite alternate; }
    @keyframes cpFloat { 0% { transform: translateY(0px); } 100% { transform: translateY(-4px); } }
    .cp-shine { animation: cpShine 5s ease-in-out infinite; }
    @keyframes cpShine {
      0%, 60% { transform: translateX(-340px); opacity: 0; }
      72% { opacity: 0.35; }
      95%, 100% { transform: translateX(340px); opacity: 0; }
    }
    """)
    card.defs.append("""
    <linearGradient id="cpSheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """)

    card.body.append(
        card.text(36, 40, "COMPETITIVE PROGRAMMING", font_key="b700", size=17, fill=TEXT_MAIN)
        + card.text(308, 40, "DSA problem solving & platforms", font_key="mono", size=12, fill=TEXT_MUTED)
    )

    lc_live = data.get("leetcode")
    for idx, plat in enumerate(PROFILE_CONFIG["cp_platforms"]):
        x = 36.0 + idx * 306.0
        y = 64.0
        w, h = 288.0, 166.0
        accent = plat["accent"]
        val = plat["default_value"]
        sub = plat["sub"]
        prog = plat["progress"]
        goal = plat["goal"]
        if plat["slug"] == "leetcode" and lc_live and lc_live.get("total", 0) > 0:
            tot = lc_live["total"]
            val = str(tot)
            sub = f"{lc_live['easy']} Easy · {lc_live['medium']} Med · {lc_live['hard']} Hard"
            prog = min(1.0, tot / 300.0)
            goal = f"{tot} / 300 goal"

        clip_id = f"cpClip{idx}"
        card.defs.append(f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/></clipPath>')

        f_cls = "" if STATIC_MODE else ' class="cp-float"'
        f_delay = "" if STATIC_MODE else f' style="animation-delay:{idx * 0.35:.2f}s"'
        s_delay = "" if STATIC_MODE else f' style="animation-delay:{idx * 0.7:.2f}s"'
        shine = (
            ""
            if STATIC_MODE
            else f'<rect x="{x}" y="{y - 20}" width="110" height="{h + 40}" fill="url(#cpSheen)" '
            f'transform="skewX(-20)" class="cp-shine rm-hide"{s_delay}/>'
        )

        card.body.append(
            f'<g{f_cls}{f_delay}>'
            f'<g clip-path="url(#{clip_id})">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{accent}"/>'
            + card.brand_icon(plat["slug"], x + w - 42, y + h - 40, 74, fill=TEXT_DARK, opacity=0.11)
            + shine
            + "</g>"
            + card.brand_icon(plat["slug"], x + 26, y + 26, 20, fill=TEXT_DARK)
            + card.text(x + 44, y + 31, plat["name"], font_key="b700", size=16, fill=TEXT_DARK)
            + card.text(x + w - 16, y + 30, plat["handle"], font_key="mono", size=11, fill=TEXT_DARK, anchor="end")
            + card.text(x + 18, y + 84, val, font_key="b800", size=34, fill=TEXT_DARK)
            + card.text(x + 18, y + 108, fonts.fit_ellipsis(sub, "b500", 12, w - 36), font_key="b500", size=12, fill="#2A1D12")
            + f'<rect x="{x + 18}" y="{y + 126}" width="{w - 36}" height="7" rx="3.5" fill="#0F1012" fill-opacity="0.18"/>'
            + f'<rect x="{x + 18}" y="{y + 126}" width="{(w - 36) * prog:.1f}" height="7" rx="3.5" fill="{TEXT_DARK}"/>'
            + card.text(x + 18, y + 151, goal, font_key="mono", size=10.5, fill=TEXT_DARK)
            + "</g>"
        )

    return card.render()


# ---------------------------------------------------------------------------
# Card 11: 4 Pinned-Repo Style Solid Project Cards (11a..11d, 630x225 each)
# ---------------------------------------------------------------------------
def build_project_card(proj: dict[str, Any], idx: int, fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(630, 225, fonts, icons, bg=proj["accent"], border=shade_hex(proj["accent"], 0.78))
    card.styles.append("""
    .proj-sheen { animation: pSheen 6s ease-in-out infinite; }
    @keyframes pSheen {
      0%, 65% { transform: translateX(-680px); opacity: 0; }
      78% { opacity: 0.25; }
      100% { transform: translateX(680px); opacity: 0; }
    }
    """)
    card.defs.append(f"""
    <clipPath id="pClip{idx}"><rect x="1" y="1" width="628" height="223" rx="17"/></clipPath>
    <linearGradient id="pSheenG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """)

    if not STATIC_MODE:
        card.body.append(
            f'<g clip-path="url(#pClip{idx})" class="rm-hide">'
            f'<rect x="0" y="-20" width="140" height="265" fill="url(#pSheenG)" transform="skewX(-20)" '
            f'class="proj-sheen" style="animation-delay:{idx * 0.9:.2f}s"/></g>'
        )

    # Repo icon + name + Public chip
    title = fonts.fit_ellipsis(proj["name"], "b800", 23, 450)
    card.body.append(
        '<g transform="translate(26,30)">'
        f'<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z" fill="{TEXT_DARK}" transform="scale(1.3)"/>'
        "</g>"
        + card.text(56, 47, title, font_key="b800", size=23, fill=TEXT_DARK)
        + f'<rect x="530" y="25" width="74" height="26" rx="13" fill="{TEXT_DARK}" fill-opacity="0.14" stroke="{TEXT_DARK}" stroke-opacity="0.32" stroke-width="1"/>'
        + card.text(567, 42, "Public", font_key="mono", size=11.5, fill=TEXT_DARK, anchor="middle")
    )

    # 2-line wrapped description
    lines = fonts.wrap_lines(proj["desc"], "b500", 15, 574, max_lines=2)
    for li, line in enumerate(lines):
        card.body.append(card.text(28, 92 + li * 25, line, font_key="b500", size=15, fill="#1E1710"))

    # Bottom row: Language pill + tech-logo chips
    lang_w = fonts.measure(proj["lang"], "mono", 11.5) + 26
    card.body.append(
        f'<rect x="28" y="164" width="{lang_w:.1f}" height="32" rx="16" fill="{TEXT_DARK}"/>'
        + card.text(28 + lang_w / 2, 184, proj["lang"], font_key="mono", size=11.5, fill=proj["accent"], anchor="middle")
    )

    # Tech logo chips right-aligned
    chip_x = 602.0
    for slug in reversed(proj["tech"][:4]):
        info = icons.get(slug)
        if not info:
            continue
        lbl = fonts.fit_ellipsis(info["title"], "mono", 10.5, 86)
        cw = fonts.measure(lbl, "mono", 10.5) + 34
        chip_x -= cw
        card.body.append(
            f'<rect x="{chip_x:.1f}" y="164" width="{cw:.1f}" height="32" rx="16" '
            f'fill="#FFFFFF" fill-opacity="0.45" stroke="{TEXT_DARK}" stroke-opacity="0.22" stroke-width="1"/>'
            + card.brand_icon(slug, chip_x + 16, 180, 14, fill=TEXT_DARK)
            + card.text(chip_x + 28, 184, lbl, font_key="mono", size=10.5, fill=TEXT_DARK)
        )
        chip_x -= 8.0

    return card.render()


# ---------------------------------------------------------------------------
# Card 12: 7 Link Buttons (12a..12g, 170x68 each) & Card 13: Footer (13-footer.svg)
# ---------------------------------------------------------------------------
def build_link_button_card(link: dict[str, Any], idx: int, fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(170, 68, fonts, icons, radius=14)
    accent = link["accent"]

    card.styles.append("""
    .glow-bar { animation: glowPulse 2.8s ease-in-out infinite alternate; }
    @keyframes glowPulse { 0% { opacity: 0.55; } 100% { opacity: 1; } }
    """)
    card.defs.append(f"""
    <linearGradient id="btnGlow{idx}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.15"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0.15"/>
    </linearGradient>
    """)

    lbl = fonts.fit_ellipsis(link["label"], "b700", 13.5, 108)
    sub = fonts.fit_ellipsis(link["sub"], "mono", 10, 108)
    g_cls = "" if STATIC_MODE else ' class="glow-bar"'
    g_style = "" if STATIC_MODE else f' style="animation-delay:{idx * 0.25:.2f}s"'

    card.body.append(
        f'<rect x="14" y="14" width="32" height="32" rx="9" fill="{BG_ELEVATED}" stroke="{BORDER_CARD}" stroke-width="1"/>'
        + card.brand_icon(link["slug"], 30, 30, 16, fill=accent)
        + card.text(56, 29, lbl, font_key="b700", size=13.5, fill=TEXT_MAIN)
        + card.text(56, 44, sub, font_key="mono", size=10, fill=TEXT_MUTED)
        + f'<rect x="16" y="59" width="138" height="3.2" rx="1.6" fill="url(#btnGlow{idx})"{g_cls}{g_style}/>'
    )
    return card.render()


def build_footer_card(fonts: FontManager, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 92, fonts, icons)
    msg = "Thanks for stopping by — let's build something that scales."
    prompt = "~/rwi001 $ echo"
    px_start = 42.0 + fonts.measure(prompt, "mono", 15) + 14.0
    mw = fonts.measure(msg, "mono", 16) + 6.0

    card.styles.append("""
    .f-cur { animation: fBlink 0.9s steps(1, end) infinite; }
    @keyframes fBlink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    """)

    card.track("mono", "~/rwi001 $ echo")
    fam_m, wt_m = card.font_css("mono")
    card.body.append(
        f'<text x="42" y="52" font-family="\'{fam_m}\',sans-serif" font-weight="{wt_m}" '
        f'font-size="15" xml:space="preserve">'
        f'<tspan fill="{SAGE}">~</tspan>'
        f'<tspan fill="{BUTTER}">/rwi001</tspan>'
        f'<tspan fill="{TEXT_MUTED}"> $ echo</tspan></text>'
    )

    if STATIC_MODE:
        card.body.append(
            card.text(px_start, 52, msg, font_key="mono", size=16, fill=TEXT_MAIN)
            + f'<rect x="{px_start + mw:.1f}" y="37" width="10" height="19" rx="2" fill="{TANGERINE}"/>'
        )
    else:
        n_c = len(msg)
        dur = 10.0
        kt = [0.0]
        ws = [0.0]
        xs = [px_start + 2]
        for i in range(1, n_c + 1):
            t = (i / n_c) * 0.42
            kt.append(t)
            w = mw * (i / n_c)
            ws.append(w)
            xs.append(px_start + w + 2)
        kt.extend([0.88, 0.95, 1.0])
        ws.extend([mw, 0.0, 0.0])
        xs.extend([px_start + mw + 2, px_start + 2, px_start + 2])
        kt_s = ";".join(f"{v:.4f}" for v in kt)
        w_s = ";".join(f"{v:.1f}" for v in ws)
        x_s = ";".join(f"{v:.1f}" for v in xs)

        card.defs.append(
            f'<clipPath id="footerClip"><rect x="{px_start:.1f}" y="30" width="0" height="30">'
            f'<animate attributeName="width" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{kt_s}" values="{w_s}"/></rect></clipPath>'
        )
        card.body.append(
            f'<g clip-path="url(#footerClip)" class="rm-show">'
            + card.text(px_start, 52, msg, font_key="mono", size=16, fill=TEXT_MAIN)
            + "</g>"
            + f'<rect x="{px_start + 2:.1f}" y="37" width="10" height="19" rx="2" fill="{TANGERINE}" class="f-cur">'
            + f'<animate attributeName="x" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" '
            + f'keyTimes="{kt_s}" values="{x_s}"/></rect>'
        )

    return card.render()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    icons = json.loads(ICONS_PATH.read_text(encoding="utf-8"))
    fonts = FontManager(FONTS_DIR)
    data = fetch_all_data(PROFILE_CONFIG["username"])

    print(
        f"[info] Data source: {data['data_source']} | STATIC={int(STATIC_MODE)} | "
        f"contribs={data['streaks']['total']} streak={data['streaks']['current']}/{data['streaks']['longest']}"
    )

    outputs: dict[str, str] = {
        "01-header.svg": build_header_card(data, fonts, icons),
        "02-about.svg": build_about_card(data, fonts, icons),
        "03-tech-stack.svg": build_tech_stack_card(fonts, icons),
        "04a-stats.svg": build_stats_card(data, fonts, icons),
        "04b-langs.svg": build_langs_card(data, fonts, icons),
        "05-streak.svg": build_streak_card(data, fonts, icons),
        "06-tetris.svg": build_tetris_card(data, fonts, icons),
        "07-activity.svg": build_activity_card(data, fonts, icons),
        "08-trophies.svg": build_trophies_card(data, fonts, icons),
        "09-achievements.svg": build_achievements_card(data, fonts, icons),
        "10-cp.svg": build_cp_card(data, fonts, icons),
        "13-footer.svg": build_footer_card(fonts, icons),
    }

    for i, proj in enumerate(PROFILE_CONFIG["projects"]):
        outputs[f"11{chr(ord('a') + i)}-project-{i + 1}.svg"] = build_project_card(proj, i, fonts, icons)

    for i, lnk in enumerate(PROFILE_CONFIG["links"]):
        outputs[f"12{chr(ord('a') + i)}-btn-{i + 1}.svg"] = build_link_button_card(lnk, i, fonts, icons)

    for fname, svg_text in outputs.items():
        # Verify no unescaped '&'
        bad_amp = re.findall(r"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)", svg_text)
        if bad_amp:
            raise ValueError(f"Unescaped & found in {fname}: {bad_amp}")
        out_path = CARDS_DIR / fname
        out_path.write_text(svg_text, encoding="utf-8")
        print(f"  wrote {out_path.relative_to(ROOT_DIR.parent)} ({len(svg_text):,} bytes)")


if __name__ == "__main__":
    main()

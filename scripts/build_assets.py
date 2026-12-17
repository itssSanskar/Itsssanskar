#!/usr/bin/env python3
"""Builds the SVG artwork used by the profile README.

Every image comes in a light and a dark version, picked by the README's
<picture> elements. Fonts (Montserrat and Inter, both SIL Open Font License)
are fetched from Google Fonts, cut down to only the glyphs each image uses,
and embedded as base64, so the images render the same everywhere and need
no third-party server once committed.

Edit the content below, then run:

    python3 scripts/build_assets.py

Standard library only; needs network access to fonts.googleapis.com.
"""

from __future__ import annotations

import base64
import html
import re
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

# --------------------------------------------------------------------------
# Content (all of it from aurelion.business)
# --------------------------------------------------------------------------

HERO_CARDS = [
    # (initial, name, subtitle, chip, x, y, float delay)
    ("S", "Stangate", "AI presence pages", "linkwith.in", 92, 74, "0s"),
    ("P", "PitchConnect", "Founders × investors", "pitchconnect.cc", 914, 62, "-2.2s"),
    ("T", "TravelBuddy", "Travel companions", "roami.space", 112, 424, "-1.1s"),
    ("U", "UrbanLearn", "Local services marketplace", "In testing", 896, 436, "-3.3s"),
]

ROTATING = ["websites", "digital products", "brands", "AI-powered systems"]

VENTURES = [
    {
        "slug": "stangate",
        "num": "01",
        "eyebrow": "VENTURE  ·  2026",
        "name": "Stangate",
        "domain": "linkwith.in",
        "status": "Live",
        "live": True,
        "desc": "Replaces scattered links, outdated portfolios and generic business "
        "cards with one AI-driven presence page.",
    },
    {
        "slug": "pitchconnect",
        "num": "02",
        "eyebrow": "VENTURE  ·  2026",
        "name": "PitchConnect",
        "domain": "pitchconnect.cc",
        "status": "Live",
        "live": True,
        "desc": "Where small businesses meet customers, investors and partners. "
        "Transparent discovery, verified demand, real connections.",
    },
    {
        "slug": "urbanlearn",
        "num": "03",
        "eyebrow": "MARKETPLACE  ·  2026",
        "name": "UrbanLearn",
        "domain": "aurelion.business",
        "status": "In testing",
        "live": False,
        "desc": "India's local services market is massive and unorganized. UrbanLearn "
        "is a verified marketplace for everyday services.",
    },
    {
        "slug": "travelbuddy",
        "num": "04",
        "eyebrow": "TRAVEL  ·  2026",
        "name": "TravelBuddy",
        "domain": "roami.space",
        "status": "Testing + live",
        "live": True,
        "desc": "Connects you with travel companions who share your plans and "
        "interests.",
    },
]

# --------------------------------------------------------------------------
# Themes: monochrome, like the website
# --------------------------------------------------------------------------

THEMES = {
    "light": {
        "bg": "#FAFAF9", "stroke": "#E7E5E4", "dot": "#C9C5C1",
        "ink": "#121212", "ink2": "#292524", "muted": "#57534E", "faint": "#A8A29E",
        "card": "#FFFFFF", "chip": "#F5F5F4", "chipStroke": "#E7E5E4",
        "grid": "#EFEEEC", "bignum": "#E9E7E5",
        "inv": "#121212", "invInk": "#FAFAF9", "invMuted": "#A8A29E", "invDot": "#2F2F2F",
        "shadow": 0.07,
    },
    "dark": {
        "bg": "#0A0A0A", "stroke": "#262626", "dot": "#333333",
        "ink": "#FAFAFA", "ink2": "#E7E5E4", "muted": "#A8A29E", "faint": "#57534E",
        "card": "#141414", "chip": "#1C1C1C", "chipStroke": "#2E2E2E",
        "grid": "#1A1A1A", "bignum": "#1E1E1E",
        "inv": "#FAFAFA", "invInk": "#0A0A0A", "invMuted": "#57534E", "invDot": "#D6D3D1",
        "shadow": 0.55,
    },
}

FAMILIES = {"M": "Montserrat", "I": "Inter"}
FALLBACK = {"M": "Montserrat, 'Arial Black', Arial, sans-serif",
            "I": "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"}

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
_font_cache: dict[tuple[str, int, str], str] = {}


def fetch_font(family: str, weight: int, chars: str) -> str:
    """Returns a base64 woff2 holding only `chars`, via Google Fonts' text= subsetting."""
    key = (family, weight, chars)
    if key in _font_cache:
        return _font_cache[key]
    query = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": chars})
    req = urllib.request.Request(f"https://fonts.googleapis.com/css2?{query}",
                                 headers={"User-Agent": UA})
    css = urllib.request.urlopen(req, timeout=30).read().decode()
    url = re.search(r"url\((https://[^)]+)\)", css).group(1)
    data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                  timeout=30).read()
    _font_cache[key] = base64.b64encode(data).decode()
    return _font_cache[key]


class Svg:
    """Collects elements and the glyphs they use, then writes one SVG file."""

    def __init__(self, w: int, h: int, title: str):
        self.w, self.h, self.title = w, h, title
        self.defs: list[str] = []
        self.body: list[str] = []
        self.css: list[str] = []
        self.glyphs: dict[tuple[str, int], set[str]] = {}

    def text(self, x, y, s, fam="I", wt=400, size=16, fill="#000", anchor="start",
             ls=0.0, extra="") -> str:
        self.glyphs.setdefault((fam, wt), set()).update(s)
        attrs = (f'x="{x}" y="{y}" font-family="{FALLBACK[fam]}" font-weight="{wt}" '
                 f'font-size="{size}" fill="{fill}"')
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        if ls:
            attrs += f' letter-spacing="{ls}"'
        if extra:
            attrs += " " + extra
        return f"<text {attrs}>{html.escape(s, quote=False)}</text>"

    def render(self) -> str:
        faces = []
        for (fam, wt), chars in sorted(self.glyphs.items()):
            b64 = fetch_font(FAMILIES[fam], wt, "".join(sorted(chars | {" "})))
            faces.append(
                f"@font-face{{font-family:'{FAMILIES[fam]}';font-weight:{wt};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
        style = "\n".join(faces + self.css + [
            "@media (prefers-reduced-motion: reduce){*{animation:none !important}}"])
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(self.title)}">\n'
            f"<title>{html.escape(self.title)}</title>\n"
            f"<style>\n{style}\n</style>\n"
            f"<defs>\n" + "\n".join(self.defs) + "\n</defs>\n"
            + "\n".join(self.body) + "\n</svg>\n"
        )


def approx_width(s: str, size: float, fam: str = "I", wt: int = 400) -> float:
    """Rough text width, good enough for layout and wrapping."""
    per = {("I", 400): 0.52, ("I", 500): 0.5, ("I", 600): 0.57,
           ("M", 700): 0.66, ("M", 800): 0.68, ("M", 900): 0.72}[(fam, wt)]
    return sum((0.28 if c == " " else per) for c in s) * size


def wrap(s: str, max_w: float, size: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and approx_width(trial, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def dots_and_fade(svg: Svg, t: dict, w: int, h: int, rx: int, color: str, cy="45%"):
    svg.defs += [
        f'<pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.05" fill="{color}"/></pattern>',
        f'<radialGradient id="fade" cx="50%" cy="{cy}" r="70%">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0.9"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        f'<mask id="fadeMask"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask>',
        f'<clipPath id="frame"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}"/></clipPath>',
    ]


# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------

def hero(theme: str) -> str:
    t = THEMES[theme]
    W, H, RX = 1280, 580, 28
    svg = Svg(W, H, "Sanskar Bansal, founder of Aurelion Flowcore Technologies. "
                    "Bold ideas that start with vision.")
    dots_and_fade(svg, t, W, H, RX, t["dot"])
    svg.defs.append(
        f'<filter id="shadow" x="-30%" y="-40%" width="160%" height="200%">'
        f'<feDropShadow dx="0" dy="8" stdDeviation="12" flood-color="#000" '
        f'flood-opacity="{t["shadow"]}"/></filter>')
    svg.css += [
        "@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}",
        ".float{animation:float 6.5s ease-in-out infinite}",
        "@keyframes rot{0%{opacity:0;transform:translateY(10px)}5%{opacity:1;transform:translateY(0)}"
        "21%{opacity:1;transform:translateY(0)}25%{opacity:0;transform:translateY(-10px)}100%{opacity:0}}",
        ".w{opacity:0;animation:rot 12s cubic-bezier(.2,.7,.2,1) infinite}",
        ".w0{opacity:1}",
        "@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}",
        ".rise{animation:rise 1s cubic-bezier(.2,.7,.2,1) both}",
    ]
    b = svg.body
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RX}" fill="{t["bg"]}" '
             f'stroke="{t["stroke"]}" stroke-width="2"/>')
    b.append(f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#dots)" '
             f'mask="url(#fadeMask)"/></g>')

    # corner labels
    b.append(svg.text(44, 548, "EST. 2026  ·  INDIA", "I", 500, 13, t["faint"], ls=2.5))
    b.append(svg.text(W - 44, 548, "AURELION.BUSINESS  ↗", "I", 500, 13, t["faint"],
                      anchor="end", ls=2.5))

    # centre column
    cx = W // 2
    b.append(f'<g class="rise" style="animation-delay:.05s">'
             + svg.text(cx, 214, "HI, I'M SANSKAR BANSAL — FOUNDER OF", "I", 600, 15,
                        t["muted"], anchor="middle", ls=4) + "</g>")
    b.append(f'<g class="rise" style="animation-delay:.15s">'
             + svg.text(cx, 296, "AURELION FLOWCORE", "M", 900, 78, t["ink"],
                        anchor="middle", ls=-1.5) + "</g>")
    b.append(f'<g class="rise" style="animation-delay:.25s">'
             + svg.text(cx, 344, "Technologies", "M", 700, 30, t["ink2"], anchor="middle")
             + "</g>")
    b.append(f'<g class="rise" style="animation-delay:.35s">'
             + svg.text(cx, 396, "Bold ideas that start with vision.", "M", 600, 26,
                        t["muted"], anchor="middle") + "</g>")

    # "We design & build [rotating]" as one centred group
    lead = "We design & build"
    lead_size, word_size = 19, 19
    pill_w = max(approx_width(w, word_size, "I", 600) for w in ROTATING) + 44
    lead_w = approx_width(lead, lead_size, "I", 500)
    gap = 14
    start = cx - (lead_w + gap + pill_w) / 2
    py = 432
    g = [f'<g class="rise" style="animation-delay:.45s">']
    g.append(svg.text(round(start + lead_w, 1), py + 28, lead, "I", 500, lead_size, t["muted"],
                      anchor="end"))
    px = round(start + lead_w + gap, 1)
    g.append(f'<rect x="{px}" y="{py}" width="{round(pill_w, 1)}" height="42" rx="21" fill="{t["ink"]}"/>')
    for i, word in enumerate(ROTATING):
        g.append(f'<g class="w w{i}" style="animation-delay:{i * 3}s">'
                 + svg.text(round(px + pill_w / 2, 1), py + 28, word, "I", 600, word_size,
                            t["bg"], anchor="middle") + "</g>")
    g.append("</g>")
    b.append("".join(g))

    # floating venture cards
    for initial, name, sub, chip, x, y, delay in HERO_CARDS:
        cw = max(approx_width(sub, 14) + 92, approx_width(name, 17, "I", 600) + 92, 236)
        chip_w = approx_width(chip, 12.5, "I", 500) + 22
        card = [
            f'<g transform="translate({x},{y})"><g class="float" style="animation-delay:{delay}">',
            f'<rect width="{round(cw)}" height="100" rx="16" fill="{t["card"]}" '
            f'stroke="{t["stroke"]}" stroke-width="1.2" filter="url(#shadow)"/>',
            f'<circle cx="36" cy="36" r="17" fill="{t["chip"]}" stroke="{t["chipStroke"]}"/>',
            svg.text(36, 41, initial, "I", 600, 14, t["ink"], anchor="middle"),
            svg.text(66, 33, name, "I", 600, 17, t["ink"]),
            svg.text(66, 53, sub, "I", 400, 14, t["muted"]),
            f'<rect x="18" y="64" width="{round(chip_w)}" height="24" rx="7" fill="{t["chip"]}" '
            f'stroke="{t["chipStroke"]}"/>',
            svg.text(29, 80.5, chip, "I", 500, 12.5, t["ink2"]),
            "</g></g>",
        ]
        b.append("".join(card))
    return svg.render()


# --------------------------------------------------------------------------
# Venture cards
# --------------------------------------------------------------------------

def venture(v: dict, theme: str) -> str:
    t = THEMES[theme]
    W, H, RX, TOP = 640, 336, 22, 150
    svg = Svg(W, H, f'{v["name"]}: {v["desc"]}')
    svg.defs += [
        f'<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">'
        f'<path d="M28 0H0V28" fill="none" stroke="{t["grid"]}" stroke-width="1.2"/></pattern>',
        f'<clipPath id="top"><path d="M1 {TOP}V{RX + 1}a{RX} {RX} 0 0 1 {RX} -{RX}'
        f'H{W - RX - 1}a{RX} {RX} 0 0 1 {RX} {RX}V{TOP}Z"/></clipPath>',
    ]
    svg.css += [
        "@keyframes ping{0%{transform:scale(1);opacity:.55}80%,100%{transform:scale(3.2);opacity:0}}",
        ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2.4s cubic-bezier(0,0,.2,1) infinite}",
    ]
    b = svg.body
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RX}" fill="{t["card"]}" '
             f'stroke="{t["stroke"]}" stroke-width="2"/>')
    b.append(f'<g clip-path="url(#top)"><rect width="{W}" height="{TOP}" fill="{t["bg"]}"/>'
             f'<rect width="{W}" height="{TOP}" fill="url(#grid)"/>'
             + svg.text(W - 32, TOP - 16, v["num"], "M", 900, 112, t["bignum"], anchor="end", ls=-3)
             + "</g>")
    b.append(f'<line x1="1" y1="{TOP}" x2="{W - 1}" y2="{TOP}" stroke="{t["stroke"]}" stroke-width="1.5"/>')

    # status chip, with a pulsing dot when live
    sw = approx_width(v["status"], 13.5, "I", 500) + 44
    b.append(f'<rect x="28" y="28" width="{round(sw)}" height="30" rx="15" fill="{t["card"]}" '
             f'stroke="{t["chipStroke"]}"/>')
    if v["live"]:
        b.append(f'<circle class="ping" cx="45" cy="43" r="4" fill="{t["ink"]}"/>'
                 f'<circle cx="45" cy="43" r="4" fill="{t["ink"]}"/>')
    else:
        b.append(f'<circle cx="45" cy="43" r="3.6" fill="none" stroke="{t["ink"]}" stroke-width="1.6"/>')
    b.append(svg.text(58, 48, v["status"], "I", 500, 13.5, t["ink2"]))

    # domain chip
    dom = f'{v["domain"]}  ↗'
    dw = approx_width(dom, 13.5, "I", 500) + 28
    b.append(f'<rect x="{round(28 + sw + 10)}" y="28" width="{round(dw)}" height="30" rx="15" '
             f'fill="{t["ink"]}"/>')
    b.append(svg.text(round(28 + sw + 24), 48, dom, "I", 500, 13.5, t["card"]))

    # text block
    b.append(svg.text(32, TOP + 44, v["eyebrow"], "I", 600, 13, t["muted"], ls=2.6))
    b.append(svg.text(32, TOP + 90, v["name"], "M", 800, 36, t["ink"], ls=-0.5))
    for i, line in enumerate(wrap(v["desc"], W - 64, 17.5)):
        b.append(svg.text(32, TOP + 126 + i * 26, line, "I", 400, 17.5, t["muted"]))
    return svg.render()


# --------------------------------------------------------------------------
# Closing call to action
# --------------------------------------------------------------------------

def cta(theme: str) -> str:
    t = THEMES[theme]
    W, H, RX = 1280, 300, 28
    svg = Svg(W, H, "Let's build something that should exist. Share what you're building "
                    "and get a thoughtful reply within 24 hours.")
    dots_and_fade(svg, t, W, H, RX, t["invDot"], cy="50%")
    svg.css += [
        "@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(3px,-3px)}}",
        ".nudge{animation:nudge 1.8s ease-in-out infinite}",
    ]
    b = svg.body
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RX}" fill="{t["inv"]}"/>')
    b.append(f'<g clip-path="url(#frame)" opacity=".55"><rect width="{W}" height="{H}" '
             f'fill="url(#dots)" mask="url(#fadeMask)"/></g>')
    b.append(svg.text(64, 84, "/ LET'S CONNECT", "I", 600, 14, t["invMuted"], ls=3.5))
    b.append(svg.text(64, 148, "Let's build something", "M", 800, 50, t["invInk"], ls=-1))
    b.append(svg.text(64, 206, "that should exist.", "M", 800, 50, t["invInk"], ls=-1))
    b.append(svg.text(64, 252, "Share what you're building. You'll get a thoughtful reply within 24 hours.",
                      "I", 400, 18, t["invMuted"]))
    bw, bh, bx, by = 236, 64, W - 64 - 236, (H - 64) // 2
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="32" fill="{t["invInk"]}"/>')
    b.append(svg.text(bx + 40, by + 40, "Let's Talk", "M", 700, 22, t["inv"]))
    b.append(f'<g transform="translate({bx + 178},{by + 32})"><g class="nudge">'
             f'<path d="M-7 7L7 -7M-3 -7H7V3" fill="none" stroke="{t["inv"]}" stroke-width="2.6" '
             f'stroke-linecap="round" stroke-linejoin="round"/></g></g>')
    return svg.render()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = {}
    for theme in THEMES:
        files[f"hero-{theme}.svg"] = hero(theme)
        files[f"cta-{theme}.svg"] = cta(theme)
        for v in VENTURES:
            files[f'venture-{v["slug"]}-{theme}.svg'] = venture(v, theme)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"{name:34s} {len(content.encode()) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()

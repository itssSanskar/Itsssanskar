#!/usr/bin/env python3
"""Builds every image in the profile README, in a light and a dark version.

  hero-*.svg           name banner with drifting pastel blobs and a rotating "I build ..." line
  neofetch-*.svg       terminal that types `neofetch` and prints a spinning pastel ASCII donut
  app-<slug>-*.svg     app-icon tiles for what's shipping
  path-*.svg           the path so far, as a road with level-up stops
  section-<slug>-*.svg pastel section headers
  btn-<slug>.svg       pastel link buttons (one file for both themes)

Fonts (Bricolage Grotesque, DM Sans, IBM Plex Mono; all SIL Open Font License)
are cut down to the glyphs each image uses and embedded, so the images look the
same everywhere and need no third-party server.

Edit the content below, then run:

    python3 scripts/build_assets.py

Standard library only; needs network access to fonts.googleapis.com.
"""

from __future__ import annotations

import base64
import html
import math
import re
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

# --------------------------------------------------------------------------
# Content (facts from aurelion.business)
# --------------------------------------------------------------------------

NAME = "Sanskar Bansal"
ROLE = "FOUNDER  ·  AURELION FLOWCORE TECHNOLOGIES"
BUILDS = [("apps", "lav"), ("software", "mint"), ("brands", "peach"), ("things that should exist", "rose")]
SUBLINE = "designer by craft  ·  builder by habit  ·  shipping since 2024"
STICKERS = [("10+", "projects shipped", "mint"), ("2+", "ventures", "peach"), ("2026", "founded", "butter")]

USER = "sanskar@aurelion"
INFO = [
    ("OS", "Aurelion Flowcore Technologies"),
    ("Host", "India · est. 2026"),
    ("Kernel", "first principles"),
    ("Uptime", "designing since 2024"),
    ("Packages", "10+ projects shipped · 8+ experiments"),
    ("Shell", "react, javascript, supabase, flutter, dart, sql"),
    ("AI", "prompt engineering, lovable, antigravity"),
    ("Design", "ui/ux, product, motion, creative coding"),
    ("Running", "stangate, pitchconnect, travelbuddy"),
    ("Testing", "urbanlearn"),
    ("Previous", "bazaarlink (co-founder, 2025)"),
    ("Next", "an AI company"),
]

APPS = [
    # slug, monogram, name, caption, badge, colours
    ("stangate", "St", "Stangate", "linkwith.in", "LIVE", ("lav", "sky")),
    ("pitchconnect", "Pc", "PitchConnect", "pitchconnect.cc", "LIVE", ("peach", "rose")),
    ("travelbuddy", "Tb", "TravelBuddy", "roami.space", "LIVE", ("mint", "sky")),
    ("urbanlearn", "Ul", "UrbanLearn", "in testing", "BETA", ("butter", "peach")),
    ("spacewrap", "Sw", "Spacewrap", "buildthe.space", "SIDE", ("sky", "lav")),
    ("pannelforge", "Pf", "Pannelforge", "inkthe.space", "SIDE", ("rose", "lav")),
]

PATH = [
    ("2024", "Started designing", "picked up design and began freelancing", "lav"),
    ("2024", "ADM Society", "design and UI/UX internship", "sky"),
    ("2025", "BazaarLink", "co-founder & head of product, made revenue and profit", "mint"),
    ("2026", "Sukashi", "internship: built and launched their website", "butter"),
    ("2026", "Aurelion Flowcore", "founded it, launched PitchConnect and Stangate", "peach"),
    ("NEXT", "An AI company", "the path continues", "rose"),
]

BUTTONS = [
    # slug, label, colour, monospace
    ("web", "aurelion.business", "lav", False),
    ("email", "email", "peach", False),
    ("linkedin", "linkedin", "sky", False),
    ("x", "x.com", "rose", False),
    ("brief", "$ ./start-a-project", "mint", True),
]

SECTIONS = [("shipping", "currently shipping", "lav"), ("path", "the path so far", "mint"),
            ("writing", "writing", "peach")]

# --------------------------------------------------------------------------
# Pastel palette
# --------------------------------------------------------------------------

PASTEL = {"lav": "#C9B8FF", "rose": "#FFC8DD", "peach": "#FFD3B6",
          "butter": "#FFF1A8", "mint": "#B5EAD7", "sky": "#BDE0FE"}
DEEP = {"lav": "#6E5BD6", "rose": "#C94F86", "peach": "#C96A32",
        "butter": "#9A7A00", "mint": "#24865F", "sky": "#2F76B5"}
ON_PASTEL = "#2B2840"

THEMES = {
    "light": {"bg": "#FFFBF5", "ink": "#2B2840", "muted": "#6F6A86", "line": "#ECE6F7",
              "card": "#FFFFFF", "blob": 0.9, "glass": "#FFFFFF", "glassOp": 0.7,
              "accent": DEEP, "chip": "#2B2840", "chipInk": "#FFFFFF",
              "term": {"bg": "#FFFDF8", "bar": "#F4EFFF", "border": "#E6DDFB", "text": "#2B2840",
                       "muted": "#8A84A3", "key": "#6E5BD6", "prompt": "#24865F", "path": "#2F76B5",
                       "donut": ["#E77FA8", "#EE9A68", "#D2AE3C", "#4FB58E", "#5AA3DC", "#9B86EE"]}},
    "dark": {"bg": "#15121F", "ink": "#F4F1FF", "muted": "#A49FBD", "line": "#2C2640",
             "card": "#1E1A2B", "blob": 0.42, "glass": "#FFFFFF", "glassOp": 0.06,
             "accent": PASTEL, "chip": "#F4F1FF", "chipInk": "#15121F",
             "term": {"bg": "#16131F", "bar": "#1F1A2E", "border": "#2E2842", "text": "#F1EEFA",
                      "muted": "#8F88A8", "key": "#C9B8FF", "prompt": "#B5EAD7", "path": "#BDE0FE",
                      "donut": ["#FFC8DD", "#FFD3B6", "#FFF1A8", "#B5EAD7", "#BDE0FE", "#C9B8FF"]}},
}

FAMILIES = {"D": "Bricolage Grotesque", "S": "DM Sans", "M": "IBM Plex Mono"}
STACKS = {"D": "'Bricolage Grotesque', 'Arial Black', sans-serif",
          "S": "'DM Sans', 'Segoe UI', Helvetica, Arial, sans-serif",
          "M": "'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace"}

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
_fonts: dict = {}


def font_b64(fam: str, wt: int, chars: str) -> str:
    key = (fam, wt, chars)
    if key not in _fonts:
        q = urllib.parse.urlencode({"family": f"{FAMILIES[fam]}:wght@{wt}", "text": chars})
        css = urllib.request.urlopen(urllib.request.Request(
            f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": UA}), timeout=30).read().decode()
        url = re.search(r"url\((https://[^)]+)\)", css).group(1)
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read()
        _fonts[key] = base64.b64encode(data).decode()
    return _fonts[key]


_advances: dict = {}
METRIC_CHARS = "".join(chr(c) for c in range(32, 127)) + "·─…→"


def advances(fam: str, wt: int) -> dict:
    """Advance width of each character as a fraction of the em, read from the font's TTF."""
    if (fam, wt) not in _advances:
        q = urllib.parse.urlencode({"family": f"{FAMILIES[fam]}:wght@{wt}", "text": METRIC_CHARS})
        css = urllib.request.urlopen(urllib.request.Request(
            f"https://fonts.googleapis.com/css2?{q}", headers={"User-Agent": "python-urllib/3"}), timeout=30).read().decode()
        ttf = urllib.request.urlopen(re.search(r"url\((https://[^)]+)\)", css).group(1), timeout=30).read()
        u16 = lambda o: int.from_bytes(ttf[o:o + 2], "big")
        u32 = lambda o: int.from_bytes(ttf[o:o + 4], "big")
        tables = {ttf[12 + 16 * i:16 + 16 * i].decode("latin-1"): u32(20 + 16 * i) for i in range(u16(4))}
        upm, n_hm = u16(tables["head"] + 18), u16(tables["hhea"] + 34)
        widths = [u16(tables["hmtx"] + 4 * min(g, n_hm - 1)) for g in range(n_hm)]
        cmap, gid = tables["cmap"], {}
        for k in range(u16(cmap + 2)):
            sub = cmap + u32(cmap + 8 + 8 * k)
            if u16(sub) == 4:
                seg = u16(sub + 6) // 2
                ends, starts = sub + 14, sub + 16 + 2 * seg
                deltas, ranges = starts + 2 * seg, starts + 4 * seg
                for s in range(seg):
                    start, end = u16(starts + 2 * s), u16(ends + 2 * s)
                    delta, ro = u16(deltas + 2 * s), u16(ranges + 2 * s)
                    for c in range(start, min(end, 0xFFFE) + 1):
                        g = u16(ranges + 2 * s + ro + 2 * (c - start)) if ro else c
                        gid[c] = (g + delta) % 65536 if (g or not ro) else 0
            elif u16(sub) == 12:
                for s in range(u32(sub + 12)):
                    start, end, g0 = u32(sub + 16 + 12 * s), u32(sub + 20 + 12 * s), u32(sub + 24 + 12 * s)
                    for c in range(start, end + 1):
                        gid[c] = g0 + c - start
        _advances[(fam, wt)] = {chr(c): widths[min(g, len(widths) - 1)] / upm for c, g in gid.items()}
    return _advances[(fam, wt)]


def width(s: str, size: float, fam: str, wt: int, ls: float = 0.0) -> float:
    """Rendered width of s, letter-spacing included (SVG adds it after every character)."""
    adv = advances(fam, wt)
    return sum(adv.get(c, 0.55) for c in s) * size + ls * len(s)


def wrap(s: str, max_w: float, size: float, fam="S", wt=500) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size, fam, wt) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def esc(s: str) -> str:
    return html.escape(s, quote=False)


class Svg:
    def __init__(self, w: float, h: float, title: str):
        self.w, self.h, self.title = w, h, title
        self.defs: list[str] = []
        self.body: list[str] = []
        self.css: list[str] = []
        self.glyphs: dict = {}

    def text(self, x, y, s, fam="S", wt=500, size=16, fill="#000", anchor="start", ls=0.0, extra=""):
        self.glyphs.setdefault((fam, wt), set()).update(s)
        a = f'x="{round(x, 1)}" y="{round(y, 1)}" font-family="{STACKS[fam]}" font-weight="{wt}" font-size="{size}" fill="{fill}"'
        if anchor != "start":
            a += f' text-anchor="{anchor}"'
        if ls:
            a += f' letter-spacing="{ls}"'
        if extra:
            a += " " + extra
        return f"<text {a}>{esc(s)}</text>"

    def render(self, preserve=False) -> str:
        faces = [f"@font-face{{font-family:'{FAMILIES[f]}';font-weight:{wt};"
                 f"src:url(data:font/woff2;base64,{font_b64(f, wt, ''.join(sorted(ch | {' '})))}) format('woff2');}}"
                 for (f, wt), ch in sorted(self.glyphs.items())]
        css = "\n".join(faces + self.css + ["@media (prefers-reduced-motion: reduce){*{animation:none !important}}"])
        sp = ' xml:space="preserve"' if preserve else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg"{sp} width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(self.title)}">\n'
                f"<title>{esc(self.title)}</title>\n<style>\n{css}\n</style>\n"
                f"<defs>{''.join(self.defs)}</defs>\n" + "\n".join(self.body) + "\n</svg>\n")


def sparkle(cx, cy, r, fill, cls="", style=""):
    """A four-point star."""
    k = r * 0.28
    d = (f"M{cx} {cy - r}Q{cx + k} {cy - k} {cx + r} {cy}Q{cx + k} {cy + k} {cx} {cy + r}"
         f"Q{cx - k} {cy + k} {cx - r} {cy}Q{cx - k} {cy - k} {cx} {cy - r}Z")
    c = f' class="{cls}"' if cls else ""
    s = f' style="{style}"' if style else ""
    return f'<path{c}{s} d="{d}" fill="{fill}"/>'


# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------

def hero(theme: str) -> str:
    t = THEMES[theme]
    W, H, RX = 1280, 440, 32
    svg = Svg(W, H, f"{NAME}, founder of Aurelion Flowcore Technologies. I build apps, software, brands "
                    "and things that should exist.")
    svg.defs += [
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>',
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>',
        '<filter id="soft" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="6" '
        f'stdDeviation="8" flood-color="#2B2840" flood-opacity="{0.12 if theme == "light" else 0.5}"/></filter>',
    ]
    svg.css += [
        "@keyframes d1{to{transform:translate(60px,40px)}}@keyframes d2{to{transform:translate(-50px,-30px)}}"
        "@keyframes d3{to{transform:translate(40px,-50px)}}",
        ".b1{animation:d1 13s ease-in-out infinite alternate}.b2{animation:d2 11s ease-in-out infinite alternate}"
        ".b3{animation:d3 15s ease-in-out infinite alternate}",
        "@keyframes bob{0%,100%{transform:translateY(0) rotate(var(--r))}50%{transform:translateY(-9px) rotate(var(--r))}}",
        ".bob{transform-box:fill-box;transform-origin:center;transform:rotate(var(--r));animation:bob 5s ease-in-out infinite}",
        "@keyframes spin{to{transform:rotate(360deg)}}",
        ".spin{transform-box:fill-box;transform-origin:center;animation:spin 9s linear infinite}",
        "@keyframes word{0%{opacity:0;transform:translateY(14px)}4%{opacity:1;transform:translateY(0)}"
        "21%{opacity:1;transform:translateY(0)}25%{opacity:0;transform:translateY(-14px)}100%{opacity:0}}",
        ".w{opacity:0;animation:word 12s cubic-bezier(.2,.7,.2,1) infinite}.w0{opacity:1}",
        "@keyframes pulse{0%{transform:scale(1);opacity:.6}80%,100%{transform:scale(3);opacity:0}}",
        ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-out infinite}",
    ]
    b = svg.body
    b.append(f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>')
    blobs = [(150, 70, 230, "lav", "b1"), (560, 430, 250, "peach", "b2"), (900, 40, 210, "mint", "b3"),
             (1200, 380, 240, "rose", "b1"), (700, 210, 170, "sky", "b3"), (1080, 210, 150, "butter", "b2")]
    b.append(f'<g filter="url(#blur)" opacity="{t["blob"]}">' + "".join(
        f'<circle class="{c}" cx="{x}" cy="{y}" r="{r}" fill="{PASTEL[k]}"/>' for x, y, r, k, c in blobs) + "</g>")
    b.append(f'<rect width="{W}" height="{H}" fill="none" stroke="{t["line"]}" stroke-width="3" rx="{RX}"/></g>')

    # role pill
    pw = width(ROLE, 15, "S", 700, 2.5) + 58
    b.append(f'<rect x="68" y="50" width="{round(pw)}" height="42" rx="21" fill="{t["glass"]}" '
             f'fill-opacity="{t["glassOp"]}" stroke="{t["line"]}"/>')
    b.append(f'<circle class="pulse" cx="92" cy="71" r="5" fill="{t["accent"]["mint"]}"/><circle cx="92" cy="71" r="5" fill="{t["accent"]["mint"]}"/>')
    b.append(svg.text(108, 76.5, ROLE, "S", 700, 15, t["ink"], ls=2.5))

    # name
    b.append(svg.text(64, 228, NAME, "D", 800, 118, t["ink"], ls=-4))

    # I build [word]
    lead = "I build"
    lx, ly, size = 70, 312, 46
    b.append(svg.text(lx, ly, lead, "D", 600, size, t["ink"], ls=-1))
    px = lx + width(lead, size, "D", 600, -1) + 16
    for i, (word, col) in enumerate(BUILDS):
        ww = width(word, size, "D", 600, -1) + 42
        b.append(f'<g class="w w{i}" style="animation-delay:{i * 3}s">'
                 f'<rect x="{round(px)}" y="{ly - 46}" width="{round(ww)}" height="62" rx="18" fill="{PASTEL[col]}"/>'
                 + svg.text(px + 22, ly, word, "D", 600, size, ON_PASTEL, ls=-1) + "</g>")
    b.append(svg.text(70, 380, SUBLINE, "S", 500, 24, t["muted"]))

    # stickers
    (n1, l1, c1), (n2, l2, c2), (n3, l3, c3) = STICKERS
    b.append(f'<g transform="translate(1010,62)"><g class="bob" style="--r:-7deg" filter="url(#soft)">'
             f'<rect width="190" height="104" rx="22" fill="{PASTEL[c1]}"/>'
             + svg.text(95, 56, n1, "D", 800, 46, ON_PASTEL, "middle", ls=-1)
             + svg.text(95, 86, l1, "S", 700, 16, ON_PASTEL, "middle") + "</g></g>")
    b.append(f'<g transform="translate(1096,186)"><g class="bob" style="--r:6deg;animation-delay:-1.6s" filter="url(#soft)">'
             f'<circle cx="68" cy="68" r="68" fill="{PASTEL[c2]}"/>'
             + svg.text(68, 74, n2, "D", 800, 42, ON_PASTEL, "middle", ls=-1)
             + svg.text(68, 102, l2, "S", 700, 16, ON_PASTEL, "middle") + "</g></g>")
    star = sparkle(80, 80, 80, PASTEL[c3])
    b.append(f'<g transform="translate(936,266)"><g class="bob" style="--r:-4deg;animation-delay:-3.1s" filter="url(#soft)">'
             f'{star}' + svg.text(80, 84, n3, "D", 800, 24, ON_PASTEL, "middle")
             + svg.text(80, 106, l3, "S", 700, 14, ON_PASTEL, "middle") + "</g></g>")
    b.append(f'<g class="spin">{sparkle(905, 120, 18, t["accent"]["lav"])}</g>')
    b.append(f'<g class="spin" style="animation-duration:12s">{sparkle(1238, 150, 11, t["accent"]["rose"])}</g>')
    return svg.render()


# --------------------------------------------------------------------------
# Pastel neofetch
# --------------------------------------------------------------------------

COLS, ROWS, FRAMES, PERIOD = 56, 25, 60, 6.0
SHADES = ".,-~:;=!*#$@"


def donut_frame(a: float, b: float) -> list[str]:
    """One frame of donut.c, returned as text rows."""
    out, zbuf = [" "] * (COLS * ROWS), [0.0] * (COLS * ROWS)
    sa, ca, sb, cb = math.sin(a), math.cos(a), math.sin(b), math.cos(b)
    j = 0.0
    while j < 6.28:
        cj, sj = math.cos(j), math.sin(j)
        i = 0.0
        while i < 6.28:
            si, ci = math.sin(i), math.cos(i)
            h = cj + 2
            d = 1 / (si * h * sa + sj * ca + 5)
            tt = si * h * ca - sj * sa
            x = int(COLS / 2 + 27 * d * (ci * h * cb - tt * sb))
            y = int(ROWS / 2 + 14 * d * (ci * h * sb + tt * cb))
            n = int(8 * ((sj * sa - si * cj * ca) * cb - si * cj * sa - sj * ca - ci * cj * sb))
            if 0 <= y < ROWS and 0 <= x < COLS:
                o = x + COLS * y
                if d > zbuf[o]:
                    zbuf[o] = d
                    out[o] = SHADES[max(n, 0)]
            i += 0.02
        j += 0.07
    return ["".join(out[r * COLS:(r + 1) * COLS]).rstrip() for r in range(ROWS)]


def neofetch(theme: str, frames: list[list[str]]) -> str:
    t = THEMES[theme]["term"]
    W, H = 960, 470
    svg = Svg(W, H, f"neofetch for {USER}: " + "; ".join(f"{k}: {v}" for k, v in INFO))
    stops = "".join(f'<stop offset="{i / (len(t["donut"]) - 1):.2f}" stop-color="{c}"/>' for i, c in enumerate(t["donut"]))
    svg.defs.append(f'<linearGradient id="rainbow" gradientUnits="userSpaceOnUse" x1="90" y1="130" x2="390" y2="400">{stops}</linearGradient>')
    svg.css += [
        "text{white-space:pre}",
        "@keyframes type{from{transform:translateX(0)}to{transform:translateX(var(--w))}}",
        ".type{transform:translateX(var(--w));animation:type .8s steps(8,end) .25s both}",
        "@keyframes show{from{opacity:0}to{opacity:1}}.out{animation:show .25s ease-out both}",
        f"@keyframes frame{{0%{{opacity:1}}{round(100 / FRAMES, 3)}%{{opacity:0}}100%{{opacity:0}}}}",
        f".f{{opacity:0;animation:frame {PERIOD}s step-end infinite}}.f0{{opacity:1}}",
        "@keyframes blink{50%{opacity:0}}.cursor{animation:blink 1.1s step-end infinite}",
        "@media (prefers-reduced-motion: reduce){.f{opacity:0}.f0{opacity:1}}",
    ]
    b = svg.body
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="2"/>')
    b.append(f'<path d="M1 17a16 16 0 0 1 16 -16H{W - 17}a16 16 0 0 1 16 16V40H1Z" fill="{t["bar"]}"/>')
    b.append(f'<line x1="1" y1="40" x2="{W - 1}" y2="40" stroke="{t["border"]}" stroke-width="1.5"/>')
    for k, c in enumerate(["#FFB4B4", "#FFE3A3", "#B5EAD7"]):
        b.append(f'<circle cx="{26 + k * 22}" cy="21" r="7" fill="{c}"/>')
    b.append(svg.text(W / 2, 26, f"{USER}: ~", "M", 400, 13, t["muted"], "middle"))

    prompt = [(USER, t["prompt"], 600), (" ~ ", t["path"], 600), ("$ ", t["muted"], 400)]

    def prompt_at(y):
        parts, x = [], 28.0
        for s, fill, wt in prompt:
            parts.append(svg.text(x, y, s, "M", wt, 14, fill))
            x += len(s) * 8.4
        return parts, x

    parts, x = prompt_at(72)
    b += parts
    b.append(svg.text(x, 72, "neofetch", "M", 400, 14, t["text"]))
    cw = 8 * 8.4 + 4
    b.append(f'<rect class="type" x="{round(x, 1)}" y="57" width="{round(cw, 1)}" height="20" fill="{t["bg"]}" style="--w:{round(cw, 1)}px"/>')

    dx, dy, lh = 28, 96, 13.2
    g = [f'<g class="out" style="animation-delay:1.15s" fill="url(#rainbow)" font-family="{STACKS["M"]}" '
         'font-weight="400" font-size="11.5">']
    for k, rows in enumerate(frames):
        lines = [f'<text x="{dx}" y="{round(dy + r * lh, 1)}">{esc(row)}</text>' for r, row in enumerate(rows) if row.strip()]
        cls = "f f0" if k == 0 else "f"
        g.append(f'<g class="{cls}" style="animation-delay:{round(1.15 + k * PERIOD / FRAMES, 2)}s">' + "".join(lines) + "</g>")
    b.append("".join(g) + "</g>")

    ix, iy, ilh = 440, 112, 21.5
    b.append('<g class="out" style="animation-delay:1.2s">' + svg.text(ix, iy, USER, "M", 600, 15, t["key"])
             + svg.text(ix, iy + ilh, "─" * len(USER), "M", 400, 15, t["muted"]) + "</g>")
    for n, (k, v) in enumerate(INFO):
        y = iy + (n + 2) * ilh
        b.append(f'<g class="out" style="animation-delay:{round(1.25 + n * 0.06, 2)}s">'
                 + svg.text(ix, y, k, "M", 600, 14, t["key"]) + svg.text(ix + 88, y, v, "M", 400, 14, t["text"]) + "</g>")
    by = iy + (len(INFO) + 2) * ilh - 6
    blocks = "".join(f'<rect x="{ix + n * 28}" y="{round(by, 1)}" width="24" height="15" rx="4" fill="{PASTEL[c]}"/>'
                     for n, c in enumerate(["lav", "rose", "peach", "butter", "mint", "sky"]))
    b.append(f'<g class="out" style="animation-delay:{round(1.25 + len(INFO) * 0.06, 2)}s">{blocks}</g>')
    parts, x = prompt_at(H - 26)
    b.append('<g class="out" style="animation-delay:2.1s">' + "".join(parts)
             + f'<rect class="cursor" x="{round(x, 1)}" y="{H - 39}" width="8.4" height="17" fill="{t["text"]}"/></g>')
    svg.glyphs.setdefault(("M", 400), set()).update(SHADES)
    return svg.render(preserve=True)


# --------------------------------------------------------------------------
# App icons
# --------------------------------------------------------------------------

def app_icon(app, theme: str, i: int) -> str:
    slug, mono, name, cap, badge, (c1, c2) = app
    t = THEMES[theme]
    W, H = 200, 250
    svg = Svg(W, H, f"{name} ({cap}), {badge.lower()}")
    svg.defs += [
        f'<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PASTEL[c1]}"/>'
        f'<stop offset="1" stop-color="{PASTEL[c2]}"/></linearGradient>',
        '<linearGradient id="shine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        f'<filter id="sh" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="8" stdDeviation="9" '
        f'flood-color="#2B2840" flood-opacity="{0.14 if theme == "light" else 0.55}"/></filter>',
    ]
    svg.css += ["@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}",
                f".bob{{animation:bob 4.6s ease-in-out {-i * 0.7}s infinite}}"]
    b = svg.body
    b.append('<g class="bob">')
    b.append(f'<rect x="20" y="16" width="160" height="160" rx="46" fill="url(#g)" filter="url(#sh)"/>')
    b.append('<rect x="30" y="22" width="140" height="64" rx="32" fill="url(#shine)"/>')
    b.append(svg.text(100, 122, mono, "D", 800, 70, ON_PASTEL, "middle", ls=-3))
    bw = width(badge, 11.5, "S", 700, 1.5) + 22
    b.append(f'<rect x="{round(186 - bw)}" y="6" width="{round(bw)}" height="26" rx="13" fill="{t["chip"]}"/>')
    b.append(svg.text(186 - bw / 2, 23.5, badge, "S", 700, 11.5, t["chipInk"], "middle", ls=1.5))
    b.append("</g>")
    b.append(svg.text(100, 212, name, "S", 700, 22, t["ink"], "middle"))
    b.append(svg.text(100, 240, cap, "S", 500, 17, t["muted"], "middle"))
    return svg.render()


# --------------------------------------------------------------------------
# The path
# --------------------------------------------------------------------------

def path_svg(theme: str) -> str:
    t = THEMES[theme]
    W, H = 1280, 490
    xs = [112, 323, 534, 745, 956, 1167]
    ys = [300 if i % 2 == 0 else 180 for i in range(len(PATH))]
    pts = [(30, 330)] + list(zip(xs, ys)) + [(1250, 150)]
    d = f"M{pts[0][0]} {pts[0][1]}"
    for k in range(len(pts) - 1):  # Catmull-Rom to Bezier
        p0, p1, p2 = pts[max(k - 1, 0)], pts[k], pts[k + 1]
        p3 = pts[min(k + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]} {p2[1]}"
    svg = Svg(W, H, "The path so far: " + "; ".join(f"{y}: {a}, {s}" for y, a, s, _ in PATH))
    stops = "".join(f'<stop offset="{i / 5:.2f}" stop-color="{PASTEL[c]}"/>'
                    for i, c in enumerate(["lav", "sky", "mint", "butter", "peach", "rose"]))
    svg.defs.append(f'<linearGradient id="road" gradientUnits="userSpaceOnUse" x1="30" y1="0" x2="1250" y2="0">{stops}</linearGradient>')
    svg.css += ["@keyframes drive{to{stroke-dashoffset:-44}}.lane{animation:drive 1.4s linear infinite}",
                "@keyframes blink{50%{opacity:.25}}.next{animation:blink 1.6s ease-in-out infinite}",
                "@keyframes pop{0%,100%{transform:scale(1)}50%{transform:scale(1.12)}}",
                ".pop{transform-box:fill-box;transform-origin:center;animation:pop 3s ease-in-out infinite}"]
    b = svg.body
    b.append(f'<path d="{d}" fill="none" stroke="url(#road)" stroke-width="22" stroke-linecap="round"/>')
    b.append(f'<path class="lane" d="{d}" fill="none" stroke="{t["bg"]}" stroke-width="3" '
             f'stroke-dasharray="14 30" stroke-linecap="round" opacity=".9"/>')
    for i, ((year, title, sub, col), x, y) in enumerate(zip(PATH, xs, ys)):
        last = i == len(PATH) - 1
        acc = t["accent"][col]
        node = (f'<circle cx="{x}" cy="{y}" r="24" fill="{t["card"]}" stroke="{acc}" stroke-width="5"'
                + (' stroke-dasharray="6 6"' if last else "") + "/>")
        label = "?" if last else str(i + 1)
        b.append(f'<g class="{"next" if last else "pop"}" style="animation-delay:{i * 0.4}s">{node}'
                 + svg.text(x, y + 8, label, "D", 800, 22, t["ink"], "middle") + "</g>")
        up = y < 250
        chip_y = 30 if up else 344
        lines = wrap(sub, 204, 18)
        half = max([width(title, 27, "D", 700, -0.5)] + [width(ln, 18, "S", 500) for ln in lines]) / 2
        x = min(max(x, half + 10), W - half - 10)  # keep the label inside the canvas
        lv = "NEXT" if last else f"LV.{i + 1}  ·  {year}"
        cw = width(lv, 14, "S", 700, 1.5) + 30
        b.append(f'<rect x="{round(x - cw / 2)}" y="{chip_y}" width="{round(cw)}" height="30" rx="15" fill="{PASTEL[col]}"/>')
        b.append(svg.text(x, chip_y + 20.5, lv, "S", 700, 14, ON_PASTEL, "middle", ls=1.5))
        b.append(svg.text(x, chip_y + 62, title, "D", 700, 27, t["ink"], "middle", ls=-0.5))
        for k, line in enumerate(lines):
            b.append(svg.text(x, chip_y + 88 + k * 22, line, "S", 500, 18, t["muted"], "middle"))
    return svg.render()


# --------------------------------------------------------------------------
# Section headers
# --------------------------------------------------------------------------

def section(title: str, col: str, theme: str) -> str:
    t = THEMES[theme]
    W, H = 1280, 92
    svg = Svg(W, H, title)
    svg.css += ["@keyframes draw{to{stroke-dashoffset:0}}",
                ".sq{stroke-dasharray:1400;stroke-dashoffset:1400;animation:draw 2.2s ease-out .2s forwards}",
                "@keyframes spin{to{transform:rotate(360deg)}}",
                ".spin{transform-box:fill-box;transform-origin:center;animation:spin 8s linear infinite}"]
    tw = width(title, 34, "D", 800, -0.5) + 88
    b = svg.body
    b.append(f'<rect x="4" y="14" width="{round(tw)}" height="62" rx="31" fill="{PASTEL[col]}"/>')
    b.append(f'<g class="spin">{sparkle(40, 45, 13, ON_PASTEL)}</g>')
    b.append(svg.text(64, 57, title, "D", 800, 34, ON_PASTEL, ls=-0.5))
    x0 = tw + 24
    d = f"M{x0:.0f} 46" + "".join(f"q20 {-14 if k % 2 == 0 else 14} 40 0" for k in range(int((W - x0 - 20) // 40)))
    b.append(f'<path class="sq" d="{d}" fill="none" stroke="{t["accent"][col]}" stroke-width="4" stroke-linecap="round"/>')
    return svg.render()


def button(label: str, col: str, mono: bool, i: int) -> str:
    """A pastel link button. One file serves both themes: dark text on a pastel fill reads on either."""
    fam, wt, size = ("M", 600, 17) if mono else ("S", 700, 18)
    tw = width(label, size, fam, wt)
    W, H = round(tw + 82), 52
    svg = Svg(W, H, label)
    svg.css += ["@keyframes nudge{0%,70%,100%{transform:translate(0,0)}80%{transform:translate(3px,-3px)}}",
                f".arrow{{animation:nudge 3.2s ease-in-out {i * 0.35}s infinite}}"]
    b = svg.body
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{(H - 2) / 2}" fill="{PASTEL[col]}"/>')
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{(H - 2) / 2}" fill="none" stroke="{ON_PASTEL}" stroke-opacity=".08" stroke-width="2"/>')
    b.append(svg.text(24, 33, label, fam, wt, size, ON_PASTEL))
    ax = 24 + tw + 16
    b.append(f'<g class="arrow"><path d="M{ax:.1f} 33L{ax + 12:.1f} 21M{ax + 3:.1f} 21H{ax + 12:.1f}V30" fill="none" '
             f'stroke="{ON_PASTEL}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return svg.render()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    frames = [donut_frame(2 * math.pi * k / FRAMES + 1.0, 2 * math.pi * k / FRAMES) for k in range(FRAMES)]
    files = {}
    for theme in THEMES:
        files[f"hero-{theme}.svg"] = hero(theme)
        files[f"neofetch-{theme}.svg"] = neofetch(theme, frames)
        files[f"path-{theme}.svg"] = path_svg(theme)
        for i, app in enumerate(APPS):
            files[f"app-{app[0]}-{theme}.svg"] = app_icon(app, theme, i)
        for slug, title, col in SECTIONS:
            files[f"section-{slug}-{theme}.svg"] = section(title, col, theme)
    for i, (slug, label, col, mono) in enumerate(BUTTONS):
        files[f"btn-{slug}.svg"] = button(label, col, mono, i)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"{name:34s} {len(content.encode()) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()

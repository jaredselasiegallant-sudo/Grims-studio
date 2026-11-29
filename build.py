#!/usr/bin/env python3
"""Grims Studio static site builder.

Reads content/profile.md and content/projects.md at build time
and emits docs/index.html, docs/applications.html, docs/about.html,
docs/app-<slug>.html (one per app), docs/404.html + assets. No database, no API, no runtime fetch.
Suitable for GitHub Pages (branch source: main + /docs).

Usage:
    python3 build.py [--out docs]
"""
import sys

# PyYAML ships in the system site-packages; ensure it is importable even when
# build.py is run from a minimal virtualenv that does not carry it.
if "yaml" not in sys.modules:
    _sys_path = sys.path
    _candidate = "/usr/lib64/python3.14/site-packages"
    if _candidate not in _sys_path:
        sys.path.insert(0, _candidate)

import argparse
import html
import re
import shutil
from datetime import date
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"

SITE_URL = "https://jaredselasiegallant-sudo.github.io/Grims-studio"

STATUS_ICONS = {
    "running": "●",
    "live": "●",
    "active": "●",
    "in development": "◐",
    "in-development": "◐",
    "planned": "○",
    "concept": "◌",
    "completed": "✓",
    "archived": "■",
}

# Statuses confirmed by repository content. Anything else is not rendered
# as a verified status.
KNOWN_STATUSES = {"active", "in development", "planned", "concept", "completed"}

# Sort verified shipped work first. Stable: original file order kept
# within each group. Statuses are never changed by sorting.
STATUS_RANK = {"active": 0, "completed": 0}

PLACEHOLDER_RE = re.compile(r"YOUR |EXAMPLE|your-account|example\.com", re.I)


def is_real(value: str | None) -> bool:
    if not value:
        return False
    v = str(value).strip()
    if not v:
        return False
    if PLACEHOLDER_RE.search(v):
        return False
    return True


def read_frontmatter(path: Path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].strip()
            return meta, body
    return {}, text


def parse_projects(path: Path):
    """Parse ## Title + '- key: value' entries. Returns list of dicts.

    Supported keys: status, description, technologies (comma-separated),
    category, featured (true/false), features (semicolon-separated),
    platforms (comma-separated), url / demo (live demo),
    repository / github / repository2 (source), download, release_notes,
    version, release_date, file_size, checksum, requirements, image.
    Optional keys may be omitted; unknown download details stay hidden.
    """
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    projects = []
    current = None
    for line in lines:
        h = re.match(r"^##\s+(.+)\s*$", line)
        if h:
            title = h.group(1).strip()
            if title.lower() == "applications":
                current = None
                continue
            current = {"name": title}
            projects.append(current)
            continue
        if current is None:
            continue
        m = re.match(r"^\s*-\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+)\s*$", line)
        if m:
            key = m.group(1).strip().lower()
            val = m.group(2).strip()
            if key in ("technologies", "platforms"):
                current[key] = [t.strip() for t in re.split(r",", val) if t.strip()]
            elif key in ("features",):
                current[key] = [f.strip() for f in re.split(r";", val) if f.strip()]
            elif key in ("featured",):
                current[key] = val.lower() in ("true", "yes", "1")
            else:
                current[key] = val
    # drop entries with placeholder names
    return [p for p in projects if is_real(p.get("name"))]


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "app"


def app_route(p: dict) -> str:
    """Stable flat route for an app detail page (same dir => ./ links work)."""
    return f"app-{slugify(p.get('name', 'app'))}.html"


def monogram(name: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", name)
    if not words:
        return "GS"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def status_icon(status: str) -> str:
    return STATUS_ICONS.get((status or "").strip().lower(), "•")


def split_profile_sections(body_md: str):
    """Split body into intro (# About) + ## sections."""
    sections = {}
    current_key = "about"
    buf = []
    for line in body_md.splitlines():
        h2 = re.match(r"^##\s+(.+)\s*$", line)
        h1 = re.match(r"^#\s+(.+)\s*$", line)
        if h2:
            sections[current_key] = "\n".join(buf).strip()
            current_key = h2.group(1).strip().lower()
            buf = []
        elif h1:
            # skip the top-level title, keep content under current
            continue
        else:
            buf.append(line)
    sections[current_key] = "\n".join(buf).strip()
    return sections


def md_to_html(md_text: str) -> str:
    return markdown.markdown(md_text, extensions=["extra"])


# --------------------------------------------------------------------------
# Shared partials (single source: no duplicated header/footer markup)
# --------------------------------------------------------------------------

def fox_svg(variant: str = "corner") -> str:
    """Kit the fox mascot. Inline SVG rig (.fx-* groups) animated by fox.js.

    Without JS it renders as a complete static illustration.
    variant 'dig' adds the 404 dirt mound in front of the paws.
    """
    dirt = ""
    if variant == "dig":
        dirt = """<g class="fx-dirt">
          <ellipse cx="160" cy="316" rx="78" ry="11" fill="#C89B6A"/>
          <ellipse cx="118" cy="309" rx="15" ry="6" fill="#9A6E42"/>
          <ellipse cx="205" cy="306" rx="11" ry="5" fill="#9A6E42"/>
        </g>"""
    return f"""<svg class="fox fox-{variant}" viewBox="0 0 320 320" role="img" aria-hidden="true" focusable="false">
      <title>Kit, the Grims Studio fox</title>
      <g class="fx-tail">
        <path d="M218 280 C 272 284 296 238 284 184" fill="none" stroke="#EF7A2C" stroke-width="30" stroke-linecap="round"/>
        <circle cx="284" cy="184" r="16" fill="#FFE9D2"/>
      </g>
      <g class="fx-body">
        <path d="M160 166 C 114 166 86 208 86 252 C 86 290 118 308 160 308 C 202 308 234 290 234 252 C 234 208 206 166 160 166 Z" fill="#FF8A3D"/>
        <ellipse cx="160" cy="264" rx="50" ry="40" fill="#FFE9D2"/>
      </g>
      <g class="fx-paws">
        <rect x="122" y="284" width="32" height="26" rx="13" fill="#FFD9B5" stroke="#EF7A2C" stroke-width="1.5"/>
        <rect x="166" y="284" width="32" height="26" rx="13" fill="#FFD9B5" stroke="#EF7A2C" stroke-width="1.5"/>
      </g>
      {dirt}
      <g class="fx-neck">
        <g class="fx-head">
          <g class="fx-ear fx-ear-l">
            <path d="M120 64 L110 18 L156 46 Z" fill="#FF8A3D" stroke="#FF8A3D" stroke-width="6" stroke-linejoin="round"/>
            <path d="M124 54 L116 30 L148 46 Z" fill="#FFCFA8"/>
          </g>
          <g class="fx-ear fx-ear-r">
            <path d="M200 64 L210 18 L164 46 Z" fill="#FF8A3D" stroke="#FF8A3D" stroke-width="6" stroke-linejoin="round"/>
            <path d="M196 54 L204 30 L172 46 Z" fill="#FFCFA8"/>
          </g>
          <path d="M160 52 C 116 52 94 82 94 114 C 94 150 124 170 160 170 C 196 170 226 150 226 114 C 226 82 204 52 160 52 Z" fill="#FF8A3D"/>
          <path d="M160 104 C 134 104 118 120 118 138 C 118 158 138 170 160 170 C 182 170 202 158 202 138 C 202 120 186 104 160 104 Z" fill="#FFE9D2"/>
          <g class="fx-eyes">
            <g class="fx-eye fx-eye-l">
              <ellipse cx="134" cy="100" rx="12" ry="13" fill="#FFFDF8"/>
              <circle class="fx-pupil" cx="134" cy="103" r="5.5" fill="#3A2A21"/>
              <circle cx="137" cy="96" r="2.2" fill="#FFFFFF"/>
            </g>
            <g class="fx-eye fx-eye-r">
              <ellipse cx="186" cy="100" rx="12" ry="13" fill="#FFFDF8"/>
              <circle class="fx-pupil" cx="186" cy="103" r="5.5" fill="#3A2A21"/>
              <circle cx="189" cy="96" r="2.2" fill="#FFFFFF"/>
            </g>
          </g>
          <g class="fx-squint">
            <path d="M122 100 Q134 90 146 100" fill="none" stroke="#3A2A21" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M174 100 Q186 90 198 100" fill="none" stroke="#3A2A21" stroke-width="3.5" stroke-linecap="round"/>
          </g>
          <ellipse cx="112" cy="124" rx="9" ry="5" fill="#FFB3A7" opacity=".85"/>
          <ellipse cx="208" cy="124" rx="9" ry="5" fill="#FFB3A7" opacity=".85"/>
          <path d="M152 122 Q160 116 168 122 Q164 132 160 133 Q156 132 152 122 Z" fill="#3A2A21"/>
          <path d="M160 133 L160 139 M148 141 Q160 150 172 141" fill="none" stroke="#3A2A21" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        </g>
      </g>
    </svg>"""


def site_footer(company: str, email: str, socials: dict) -> str:
    """Inner-page footer. Not navigation chrome: the story spine + the fixed
    back-to-story fox do the navigating. This is just the quiet sign-off."""
    footer_links = []
    if email:
        footer_links.append(f'<a href="mailto:{html.escape(email)}">Email</a>')
    if socials.get("linkedin"):
        footer_links.append(
            f'<a href="{html.escape(socials["linkedin"])}" target="_blank" rel="noopener noreferrer">LinkedIn</a>'
        )
    return f"""<footer class="footer">
    <div class="wrap footer-inner">
      <img class="footer-logo" src="./grims-logo-horizontal.svg" alt="{html.escape(company)}" height="30" />
      <nav aria-label="Footer">
        <a href="./index.html">The story</a>
        <a href="./applications.html">Work</a>
        <a href="./about.html">About</a>
        <a href="./studio.html">Studio</a>
        {''.join(footer_links)}
      </nav>
      <span class="quiet" style="margin-left:auto">© 2026 {html.escape(company)} · Static site</span>
    </div>
  </footer>"""


def story_credit(company: str, email: str) -> str:
    """Closing credit for the home page. Deliberately tiny: the last chapter is
    the ending, this is just the signature under the story."""
    mail = f'<a href="mailto:{html.escape(email)}">Email</a>' if email else ""
    return f"""<footer class="story-credit">
    <img class="footer-logo" src="./grims-logo-horizontal.svg" alt="{html.escape(company)}" height="26" />
    <span class="quiet">© 2026 {html.escape(company)}</span>
    {mail}
  </footer>"""


def back_to_story(href: str = "./index.html#q1-quiet") -> str:
    """Fixed top-left fox icon: the always-available way home on inner pages."""
    return f"""
  <a class="back-fox" href="{html.escape(href)}" aria-label="Back to the story">
    {fox_small()}
    <span class="back-fox__label">Back to the story</span>
  </a>"""


def page_bg() -> str:
    """Ambient page background: three drifting orbs behind the content.
    Animated on scroll and by the cursor in pages.js."""
    return """
  <div class="page-bg" aria-hidden="true">
    <div class="page-bg__grid"></div>
    <span class="page-bg__orb orb--a"></span>
    <span class="page-bg__orb orb--b"></span>
    <span class="page-bg__orb orb--c"></span>
  </div>"""


def page_hero(eyebrow: str, title: str, lede: str, chapter: str) -> str:
    """Inner-page opening: its own h1, one-line summary, and a way back.

    chapter is the home anchor the page belongs to (e.g. q2-us), used by the
    back link so visitors land on the exact chapter they left from.
    """
    return f"""
    <section class="page-hero" aria-label="{html.escape(title)}">
      <div class="page-hero__glow" aria-hidden="true"></div>
      <div class="wrap page-hero__inner">
        <p class="eyebrow">{html.escape(eyebrow)}</p>
        <h1 class="page-hero__title">{html.escape(title)}</h1>
        <p class="page-hero__lede">{html.escape(lede)}</p>
        <p class="page-hero__actions">
          <a class="btn btn-ghost" href="./index.html#{html.escape(chapter)}">← Back to the story</a>
        </p>
      </div>
      <div class="page-hero__fox fox-stage">{fox_svg("corner")}</div>
      <svg class="page-hero__line" viewBox="0 0 1200 40" preserveAspectRatio="none" aria-hidden="true">
        <path data-draw d="M0 30 C 300 30 420 8 600 8 C 780 8 900 30 1200 30" />
      </svg>
    </section>"""


def fox_small() -> str:
    """Compact 24x24 fox glyph: head, dot eyes, small nose. Used in the
    inner-page story foot."""
    return (
        '<svg class="story-foot__fox" viewBox="0 0 24 24" fill="none" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<ellipse cx="12" cy="5" rx="3" ry="3.2" fill="#FF8A3D"/>'
        '<path d="M10.6 5.6L8.7 3.4c-.4.4-.4 1 .1 1.4l1 1.2c.4-.3.7-.1.8.3"/>'
        '<path d="M13.4 5.6L15.3 3.4c.4.4.3 1-.2 1.4l-1 1.2c-.4-.3-.7-.1-.8.3"/>'
        '<circle cx="9" cy="12" r="1.8" fill="#00E5A0"/>'
        '<circle cx="15" cy="12" r="1.8" fill="#00E5A0"/>'
        '<path d="M10.8 13.6h2.4"/><path d="M11.6 15.2h1.2"/>'
        '<path d="M12 17q-1.2 1.6-2.4 2.6"/></svg>'
    )


def story_chapter_foot(*, next_href: str, next_label: str = "") -> str:
    """Slim spine for every non-story page: back to the beginning of the story,
    and a continue-arrow to the next chapter.

    Covers the missing top bar: it lives as a small fixed bar at the bottom of
    each inner page, always within thumb reach.
    """
    return f"""
<div class="story-foot">
  <a class="story-foot__link" href="./index.html#q1-quiet" aria-label="Back to the story">
    {fox_small()}
    <span>Back to the story</span>
  </a>
  <a class="story-foot__next" href="{html.escape(next_href)}" aria-label="Continue to {html.escape(next_label)}">
    <span>{next_label}</span>
    <svg viewBox="0 0 24 24" fill="none" stroke="#EDEAE2" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M9 6l6 6-6 6"/>
    </svg>
  </a>
</div>"""


def base_page(*, title: str, description: str, company: str, tagline: str,
              email: str, socials: dict, body: str,
              canonical: str, scripts: list, foot: str = "",
              footer: str = "", bg: bool = False, page_fade: bool = False,
              body_class: str = "") -> str:
    """One page shell. There is no top navigation anywhere.

    scripts    : ES modules to load, in order (transitions first).
    foot       : fixed story spine (inner pages only).
    footer     : footer markup; defaults to the inner-page footer.
    bg         : ambient animated page background (inner pages only).
    page_fade  : JS-gated body fade so hard navigations feel continuous.
    """
    script_tags = "".join(
        '  <script type="module" src="{0}"></script>\n'.format(
            html.escape(s if str(s).startswith("./") else "./" + str(s))
        )
        for s in scripts
    )
    head_extra = ""
    if page_fade:
        # The class is added by this inline script, so a visitor without JS
        # always sees a fully visible page. The 1.6 s timer is a failsafe if
        # transitions.js never runs (network hiccup, old browser).
        head_extra = (
            '  <style>html.js-fade body{opacity:0}'
            'html.js-fade.page-ready body{opacity:1;transition:opacity .4s ease}</style>\n'
            "  <script>document.documentElement.classList.add('js-fade');"
            "setTimeout(function(){document.documentElement.classList.add('page-ready')},1600);</script>\n"
        )
    footer_html = footer if footer else site_footer(company, email, socials)
    if foot:
        body_class = (body_class + " has-story-foot").strip()
    body_attr = f' class="{body_class}"' if body_class else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:image" content="./og-preview.png" />
{head_extra}  <link rel="modulepreload" href="./anime.esm.min.js" />
  <link rel="stylesheet" href="./style.css" />
  <link rel="stylesheet" href="./story.css" />
  <link rel="icon" href="./grims-mark.svg" type="image/svg+xml" />
  <link rel="canonical" href="{html.escape(canonical)}" />
</head>
<body{body_attr}>
  <a class="skip-link" href="#main">Skip to content</a>
{bg}{back_to_story() if foot else ""}
  <main id="main">
{body}
  </main>
{foot}
{footer_html}
{script_tags}</body>
</html>"""


# --------------------------------------------------------------------------
# App cards (shared by home featured section + applications page)
# --------------------------------------------------------------------------

def status_badge(status: str) -> str:
    if status and status.strip().lower() in KNOWN_STATUSES:
        return (
            f'<span class="badge status"><span aria-hidden="true">'
            f"{status_icon(status)}</span> {html.escape(status.strip())}</span>"
        )
    return '<span class="badge status"><span aria-hidden="true">?</span> TODO: Confirm status</span>'


def shot_html(p: dict, label: str = "screenshot/mockup") -> str:
    pname = p.get("name", "Untitled")
    image = p.get("image", "") if is_real(p.get("image")) else ""
    if image:
        return f'<img src="{html.escape(image)}" alt="{html.escape(pname)} screenshot" loading="lazy" />'
    return (
        f'<div class="shot-placeholder" role="img" aria-label="Screenshot placeholder for {html.escape(pname)}">'
        f'<div class="shot-lett" aria-hidden="true">{html.escape(monogram(pname))}</div>'
        f"<p>No screenshot</p>"
        f'<p class="quiet">Mockup coming soon</p>'
        f"</div>"
    )


def badges_html(p: dict) -> str:
    status = p.get("status", "").strip() if is_real(p.get("status")) else ""
    cat = p.get("category", "").strip() if is_real(p.get("category")) else ""
    badges = status_badge(status)
    if cat:
        badges += f'<span class="badge cat">{html.escape(cat)}</span>'
    return badges


def tags_html(techs: list) -> str:
    if not techs:
        return ""
    return '<div class="tags">' + "".join(f"<span>{html.escape(t)}</span>" for t in techs) + "</div>"


def catalog_card(p: dict) -> str:
    """Slim discovery card: name, badges, short description, detail link."""
    pname = p.get("name", "Untitled")
    slug = slugify(pname)
    desc = p.get("description", "") if is_real(p.get("description")) else ""
    cat = p.get("category", "").strip() if is_real(p.get("category")) else ""
    techs = p.get("technologies", []) if isinstance(p.get("technologies"), list) else []
    feats = p.get("features", []) if isinstance(p.get("features"), list) else []
    featured = bool(p.get("featured"))
    st = p.get("status", "").strip() if is_real(p.get("status")) else ""
    search_blob = " ".join([pname, desc, cat, " ".join(techs), " ".join(feats),
                            st])
    return f"""
        <article class="card project-card{' featured' if featured else ''}" id="{slug}" data-category="{html.escape(cat)}" data-status="{html.escape(st)}" data-search="{html.escape(search_blob)}">
          <div class="card-top">
            <div class="monogram" aria-hidden="true">{html.escape(monogram(pname))}</div>
            <h3>{html.escape(pname)}</h3>
          </div>
          {shot_html(p)}
          <div class="card-badges">{badges_html(p)}</div>
          <p class="desc">{html.escape(desc) if desc else f'<span class="todo">TODO: Add description for {html.escape(pname)}</span>'}</p>
          <p><a class="btn btn-primary" href="./{app_route(p)}">View app details →</a></p>
        </article>"""
def primary_button(p: dict) -> str:
    """Single primary CTA for an app; real URLs only."""
    download = p.get("download", "")
    url = p.get("url", p.get("demo", ""))
    repo = p.get("repository", p.get("github", ""))
    if is_real(download) and str(download).startswith("http"):
        return f'<a class="btn btn-primary" href="{html.escape(download)}" rel="noopener noreferrer">Download →</a>'
    if is_real(url) and str(url).startswith("http"):
        return f'<a class="btn btn-primary" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">Open app ↗</a>'
    if is_real(repo) and str(repo).startswith("http"):
        return f'<a class="btn btn-primary" href="{html.escape(repo)}" target="_blank" rel="noopener noreferrer">View source ↗</a>'
    return '<a class="btn btn-primary" href="./applications.html">View applications →</a>'


def platform_cards(p: dict) -> str:
    """Secondary, platform-specific cards (demo / source repo)."""
    rows = []
    url = p.get("url", p.get("demo", ""))
    repo = p.get("repository", p.get("github", ""))
    repo2 = p.get("repository2", "")
    if is_real(url) and str(url).startswith("http"):
        rows.append(
            f'<a class="plat" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">'
            f'<span class="plat-cap">Web</span><span class="plat-desc">Open in browser</span></a>'
        )
    for r in (repo, repo2):
        if is_real(r) and str(r).startswith("http"):
            label = r.rstrip("/").rsplit("/", 1)[-1]
            rows.append(
                f'<a class="plat" href="{html.escape(r)}" target="_blank" rel="noopener noreferrer">'
                f'<span class="plat-cap">GitHub</span><span class="plat-desc">View source · {html.escape(label)}</span></a>'
            )
    if not rows:
        return '<p class="coming-soon">Platform packages coming soon</p>'
    return '<div class="plat-row">' + "".join(rows) + "</div>"


def version_history(p: dict) -> str:
    """Honest, data-driven release list; no invented changelogs."""
    version = p.get("version", "")
    download = p.get("download", "")
    notes = p.get("release_notes", "")
    has = any(is_real(p.get(k)) for k in ("version", "release_notes", "download", "file_size"))
    if not has:
        return '<p class="coming-soon">Release history coming soon</p>'
    rows = []
    if is_real(version) and is_real(download):
        rows.append(
            f"<li><a href='{html.escape(download)}' rel='noopener noreferrer'>v{version}</a>"
            f"<span class='vh-tag'>Latest release</span></li>"
        )
    if is_real(notes):
        rows.append(
            f"<li><a href='{html.escape(notes)}' target='_blank' rel='noopener noreferrer'>Release notes ↗</a></li>"
        )
    if not rows:
        rows.append("<li>No releases published yet</li>")
    return (
        '<div class="vh"><div class="section-head"><h2>Version history</h2>'
        "<p>Older releases are available on GitHub.</p></div><ul>"
        + "".join(rows)
        + "</ul></div>"
    )


def trust_bar(p: dict) -> str:
    """Explicit security & trust signals, placed near the download area."""
    items = []
    repo = p.get("repository", "")
    dl = p.get("download", "")
    url = p.get("url", p.get("demo", ""))
    if is_real(repo):
        items.append(f'<a href="{html.escape(repo)}" target="_blank" rel="noopener noreferrer">Official GitHub release</a>')
    elif is_real(dl):
        items.append(f'<a href="{html.escape(dl)}" rel="noopener noreferrer">Verified download</a>')
    elif is_real(url):
        items.append(f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">Live demo</a>')
    if not items:
        items.append("<span class='quiet'>Official source is linked below</span>")
    return f'<div class="trust-bar"><span class="trust-dots" aria-hidden="true"></span><span class="trust-text">{html.escape(" · ".join(items))}</span></div>'


def privacy_note(p: dict) -> str:
    """Grounded, content-backed offline/privacy statement."""
    feats = " ".join(p.get("features", []) or []).lower()
    desc = (p.get("description", "") or "").lower()
    if "no account or microtransactions" in feats:
        return "100% offline. No account or microtransactions."
    if "offline" in feats or "offline" in desc:
        return "Works fully offline — local data, no cloud sync."
    return None


def faq_block(p: dict) -> str:
    """FAQ answering the conversion-blockers, using only reported facts."""
    plats = p.get("platforms", []) or []
    req = p.get("requirements", "") or ""
    feats = " ".join(p.get("features", []) or []).lower()
    desc = (p.get("description", "") or "").lower()
    release_notes = is_real(p.get("release_notes", ""))
    items = []
    if plats or req:
        items.append(("What do I need to run this?", ", ".join(plats) if plats else "No requirements published yet."))
    if "no account or microtransactions" in feats:
        items.append(("Do I need an account?", "No account is required."))
    elif "offline" in feats or "offline" in desc:
        items.append(("Do I need an account?", "No — it runs fully offline on your device."))
    items.append(("Where do I find older versions?", "Older releases are published on GitHub." if release_notes else "No older releases have been published yet."))
    items.append(("Is this app on the App Store or Google Play?", "Not distributed through a public app store. The official build is linked in the download area."))
    body = "".join(
        f"<li><details class='faq-item'><summary>{html.escape(q)}</summary>"
        f"<p>{html.escape(a)}</p></details></li>"
        for q, a in items
    )
    return f'<ul class="faq-list">{body}</ul>'


def spec_rows(p: dict) -> str:
    """Key/value technical details, honestly filled from the content."""
    rows = []
    plats = p.get("platforms", []) or []
    req = p.get("requirements", "") or ""
    techs = p.get("technologies", []) or []
    if plats:
        rows.append(("Platforms", ", ".join(plats)))
    if req:
        rows.append(("Requirements", html.escape(req)))
    if techs:
        rows.append(("Built with", ", ".join(techs)))
    if not rows:
        return '<p class="coming-soon">Technical details coming soon</p>'
    return (
        '<div class="spec-grid">'
        + "".join(f"<div class='spec'><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
        + "</div>"
    )


def app_detail_body(p: dict, siblings: list) -> str:
    """Standalone detail/download page body for one app."""
    pname = p.get("name", "Untitled")
    desc = p.get("description", "") if is_real(p.get("description")) else ""
    techs = p.get("technologies", []) if isinstance(p.get("technologies"), list) else []
    feats = p.get("features", []) if isinstance(p.get("features"), list) else []
    plats = p.get("platforms", []) if isinstance(p.get("platforms"), list) else []

    if feats:
        feats_html = "<ul>" + "".join(f"<li>{html.escape(f)}</li>" for f in feats) + "</ul>"
    else:
        feats_html = f'<p class="coming-soon">Key features coming soon</p>'
    if plats:
        plats_html = "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in plats) + "</ul>"
    else:
        plats_html = f'<p class="coming-soon">Supported platforms coming soon</p>'

    primary = primary_button(p)
    plat_cards = platform_cards(p)
    vh = version_history(p)
    trust = trust_bar(p)
    privacy = privacy_note(p)
    faq_html = faq_block(p)
    specs = spec_rows(p)

    more = ""
    if siblings:
        items = "".join(
            f'<li><a href="./{app_route(q)}">{html.escape(q.get("name", "Untitled"))}</a></li>'
            for q in siblings[:3]
        )
        more = f"""
    <section class="block" aria-label="More applications">
      <div class="wrap">
        <div class="section-head"><h2>More applications</h2><p>Same category.</p></div>
        <div class="prose"><ul>{items}</ul></div>
      </div>
    </section>"""

    return f"""
    <section class="block download-hero hero-load section-fox" aria-label="{html.escape(pname)}">
      <div class="wrap">
        <div class="fox-corner fox-in-hero">{fox_svg("corner")}</div>
        <div class="download-hero-top">
          <div class="card-badges">{badges_html(p)}</div>
          <h1 class="page-title">{html.escape(pname)}</h1>
          <p class="lede">{html.escape(desc) if desc else f'<span class="todo">Coming soon · description to follow</span>'}</p>
        </div>
        <div class="download-hero-actions">
          <div class="primary-wrap">{primary}</div>
          <div class="plat-wrap">{plat_cards}</div>
          {f'<div class="privacy-note">{html.escape(privacy)}</div>' if privacy else ""}
        </div>
        {trust}
      </div>
    </section>

    <section class="block" aria-label="Screenshots">
      <div class="wrap">
        <div class="section-head"><h2>Screenshots</h2></div>
        <div class="shot-frame">{shot_html(p, label="screenshot")}</div>
      </div>
    </section>

    <section class="block" aria-label="Description">
      <div class="wrap">
        <div class="section-head"><h2>About</h2></div>
        <div class="prose">
          <p>{html.escape(desc) if desc else f'<span class="todo">Coming soon · description to follow</span>'}</p>
        </div>
      </div>
    </section>

    <section class="block" aria-label="Requirements">
      <div class="wrap">
        <div class="section-head"><h2>Requirements</h2></div>
        <div class="prose">
          {specs}
        </div>
      </div>
    </section>

    <section class="block" aria-label="Version history">
      <div class="wrap">
        <div class="section-head"><h2>Version history</h2><p>Older releases are available on GitHub.</p></div>
        {vh}
      </div>
    </section>

    <section class="block" aria-label="FAQ">
      <div class="wrap">
        <div class="section-head"><h2>FAQ</h2><p>Quick answers before you download.</p></div>
        <div class="prose">{faq_html}</div>
      </div>
    </section>

    {more}

    <section class="block" aria-label="Back to catalog">
      <div class="wrap">
        <p><a class="btn btn-ghost" href="./applications.html">← All applications</a></p>
      </div>
    </section>
    """
# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

def chapter_visual(kind: str) -> str:
    """One bespoke animated ornament per chapter.

    team   : drawable orbits + a path that morphs between two blobs
    work   : a staggered stack of mini app cards
    studio : a blueprint of the bench, line-drawn
    note   : a dashed track the paper plane travels along (motion path)
    """
    if kind == "pillars":
        return """
      <svg class="visual-svg visual-svg--pillars" viewBox="0 0 420 340" aria-hidden="true" focusable="false">
        <circle class="v-line v-line--faint" data-draw cx="210" cy="170" r="132" />
        <path class="v-line" data-draw d="M210 38 V302 M78 170 H342" />
        <g class="v-node">
          <circle cx="210" cy="74" r="26" />
          <path d="M198 74 h24 M210 62 v24" />
        </g>
        <g class="v-node v-node--alt">
          <circle cx="306" cy="170" r="26" />
          <path d="M294 170 h24 M306 158 v24" />
        </g>
        <g class="v-node">
          <circle cx="210" cy="266" r="26" />
          <path d="M198 266 h24 M210 254 v24" />
        </g>
        <g class="v-node v-node--alt">
          <circle cx="114" cy="170" r="26" />
          <path d="M102 170 h24 M114 158 v24" />
        </g>
        <circle class="v-dot" cx="210" cy="170" r="5" />
      </svg>"""
    if kind == "join":
        return """
      <svg class="visual-svg visual-svg--join" viewBox="0 0 420 340" aria-hidden="true" focusable="false">
        <path class="v-line v-line--faint" data-draw d="M40 250 C 120 250 120 110 210 110 C 300 110 300 250 380 250" />
        <g class="v-node">
          <circle cx="110" cy="220" r="22" />
          <circle cx="110" cy="213" r="7" />
          <path d="M94 238 q16 -14 32 0" />
        </g>
        <g class="v-node v-node--alt">
          <circle cx="310" cy="220" r="22" />
          <circle cx="310" cy="213" r="7" />
          <path d="M294 238 q16 -14 32 0" />
        </g>
        <g class="v-node">
          <circle cx="210" cy="120" r="30" />
          <circle cx="210" cy="111" r="10" />
          <path d="M188 146 q22 -18 44 0" />
        </g>
        <path class="v-line" data-draw d="M132 214 C 168 190 180 150 196 138" />
        <path class="v-line" data-draw d="M288 214 C 252 190 240 150 224 138" />
      </svg>"""
    if kind == "team":
        return """
      <svg class="visual-svg visual-svg--team" viewBox="0 0 420 340" aria-hidden="true" focusable="false">
        <circle class="v-line" data-draw cx="210" cy="170" r="132" />
        <circle class="v-line v-line--faint" data-draw cx="210" cy="170" r="96" />
        <path class="v-blob" id="blob-a-team" data-morph
              d="M210 62 C 292 62 340 112 340 170 C 340 236 288 278 210 278 C 132 278 80 236 80 170 C 80 112 128 62 210 62 Z" />
        <path class="v-ghost" id="blob-b-team"
              d="M210 46 C 300 70 352 118 330 190 C 310 254 240 292 168 268 C 96 244 62 176 92 118 C 118 68 150 32 210 46 Z" />
        <g class="v-node">
          <circle cx="150" cy="152" r="27" />
          <circle cx="150" cy="143" r="9" />
          <path d="M127 181 q23 -20 46 0" />
        </g>
        <g class="v-node v-node--alt">
          <circle cx="272" cy="190" r="21" />
          <circle cx="272" cy="183" r="7" />
          <path d="M254 211 q18 -15 36 0" />
        </g>
        <path class="v-line" data-draw d="M152 182 C 192 208 232 212 270 200" />
      </svg>"""
    if kind == "work":
        return """
      <div class="visual-board" aria-hidden="true">
        <article class="mini-card mini-card--a">
          <span class="mini-card__bar"></span>
          <span class="mini-card__mono">GS</span>
          <span class="mini-card__line"></span>
          <span class="mini-card__line mini-card__line--short"></span>
          <span class="mini-card__dot"></span>
        </article>
        <article class="mini-card mini-card--b">
          <span class="mini-card__bar"></span>
          <span class="mini-card__mono">DM</span>
          <span class="mini-card__line"></span>
          <span class="mini-card__line mini-card__line--short"></span>
          <span class="mini-card__dot"></span>
        </article>
        <article class="mini-card mini-card--c">
          <span class="mini-card__bar"></span>
          <span class="mini-card__mono">LX</span>
          <span class="mini-card__line"></span>
          <span class="mini-card__line mini-card__line--short"></span>
          <span class="mini-card__dot"></span>
        </article>
      </div>"""
    if kind == "studio":
        return """
      <svg class="visual-svg visual-svg--studio" viewBox="0 0 420 340" aria-hidden="true" focusable="false">
        <path class="v-line" data-draw d="M70 262 H350 M70 262 V122 H350 V262" />
        <path class="v-line" data-draw d="M108 262 V208 H190 V262" />
        <path class="v-line" data-draw d="M246 152 h74 v58 h-74 z" />
        <circle class="v-line" data-draw cx="283" cy="181" r="18" />
        <path class="v-line v-line--faint" data-draw d="M54 90 H366 M54 300 H366" />
        <g class="v-cross">
          <path d="M36 170 H100 M320 170 H384" />
          <circle cx="210" cy="170" r="88" stroke-dasharray="2 9" />
        </g>
        <circle class="v-dot" cx="350" cy="122" r="4" />
        <circle class="v-dot" cx="70" cy="262" r="4" />
      </svg>"""
    return """
      <svg class="visual-svg visual-svg--note" viewBox="0 0 420 340" aria-hidden="true" focusable="false">
        <path class="v-line v-line--faint" data-draw
              d="M28 286 C 120 286 118 120 214 118 C 314 116 296 236 392 154" />
        <path id="end-track"
              d="M28 286 C 120 286 118 120 214 118 C 314 116 296 236 392 154"
              fill="none" stroke="none" />
        <g class="plane">
          <path d="M0 0 L-58 19 L-19 31 L-8 60 L7 27 L46 21 Z" />
          <path class="plane__fold" d="M-19 31 L46 21" />
        </g>
        <circle class="v-dot" cx="28" cy="286" r="4" />
      </svg>"""


def home_page(ctx: dict) -> str:  # noqa: C901
    """Scroll-driven storytelling homepage. Kit the fox is the silent narrator.

    Edit the chapters list to change the story. Every entry is one full-screen
    scene; `href` is the page that chapter opens.
    """
    email = ctx["email"]
    chapters = [
        {
            "id": "q1-quiet", "act": "quiet", "chapter": "Prologue",
            "eyebrow": "The Quiet World",
            "heading": "Where disciplines collide.",
            "pitch": "GRIMS is a multidisciplinary creative technology studio — developers, designers, researchers and emerging talent, exploring the space where software, design and science meet.",
            "lede": "Where ideas become reality.",
            "cta": "Explore the studio", "href": "#q2-us",
            "next": ("Who we are", "#q2-us"), "visual": None,
        },
        {
            "id": "q2-us", "act": "us", "chapter": "Chapter One",
            "eyebrow": "Who We Are", "heading": "Science, meet craft.",
            "pitch": "We bring different disciplines under one roof and build meaningful digital experiences. Great ideas can come from anywhere — and different skills become more powerful together.",
            "lede": "Curiosity before convention.",
            "cta": "What we explore", "href": "#q3-pillars",
            "next": ("What we explore", "#q3-pillars"), "visual": "team",
        },
        {
            "id": "q3-pillars", "act": "pillars", "chapter": "Chapter Two",
            "eyebrow": "What We Explore", "heading": "Four ways in.",
            "pitch": "Engineering & development. Creative & design. Research & innovation. Emerging talent. Four pillars, one studio — each a door into the same work.",
            "lede": "Different disciplines. Shared curiosity.",
            "cta": "See the work", "href": "#q4-make",
            "next": ("Selected work", "#q4-make"), "visual": "pillars",
        },
        {
            "id": "q4-make", "act": "make", "chapter": "Chapter Three",
            "eyebrow": "Selected Works", "heading": "Made to be used.",
            "pitch": "Offline-first apps, games, and design work — real projects, honestly labeled by status. No accounts, no noise. Just things that work when you do.",
            "lede": "Honest software, honestly labeled.",
            "cta": "See all work", "href": "./applications.html",
            "next": ("Inside the studio", "#q5-studio"), "visual": "work",
        },
        {
            "id": "q5-studio", "act": "studio", "chapter": "Chapter Four",
            "eyebrow": "Inside GRIMS", "heading": "Where it gets built.",
            "pitch": "A small, founder-led studio: a lab bench on one side, a code editor on the other. The craft lives in the space between them.",
            "lede": "Research. Development. Design.",
            "cta": "Step inside", "href": "./studio.html",
            "next": ("Join the studio", "#q6-join"), "visual": "studio",
        },
        {
            "id": "q6-join", "act": "join", "chapter": "Chapter Five",
            "eyebrow": "Join the Studio", "heading": "You have to be curious enough to begin.",
            "pitch": "You don't have to be an expert to start. We welcome students and early-career creatives who want to learn, contribute and build — through mentorship, project collaboration and, when available, internships.",
            "lede": "No forms. Just a direct line.",
            "cta": "Write to us", "href": "mailto:" + email,
            "next": ("The story continues", "#q7-end"), "visual": "join",
        },
        {
            "id": "q7-end", "act": "end", "chapter": "The Note",
            "eyebrow": "The Story Continues", "heading": "The story keeps going.",
            "pitch": "Diagnosis. Cure. Something built to last. If that sounds like your kind of problem — as a collaborator, a client, or a curious mind — write to us.",
            "lede": "One studio. Many ways in.",
            "cta": "Get in touch", "href": "mailto:" + email,
            "next": None, "visual": "note",
        },
    ]

    def chevron(path: str) -> str:
        return (
            '<svg viewBox="0 0 24 24" aria-hidden="true">'
            f'<path d="{path}" fill="none" stroke="currentColor" '
            'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            "</svg>"
        )

    pillars = [
        ("01", "Engineering & Development",
         "Software engineering, web and desktop apps, AI-enabled tools and experimental systems.",
         "./applications.html"),
        ("02", "Creative & Design",
         "Visual identity, UI/UX, motion, illustration and interactive digital product design.",
         "./applications.html"),
        ("03", "Research & Innovation",
         "Biomedical technology, scientific exploration, emerging tech and experimental prototyping.",
         "./studio.html"),
        ("04", "Emerging Talent",
         "Mentorship, learning opportunities and collaborative projects for people developing their skills.",
         "#q6-join"),
    ]

    def pillars_grid() -> str:
        cards = "".join(
            f"""
          <a class="pillar-card" href="{html.escape(href)}">
            <span class="pillar-card__num">{html.escape(num)}</span>
            <h3 class="pillar-card__title">{html.escape(title)}</h3>
            <p class="pillar-card__desc">{html.escape(desc)}</p>
            <span class="pillar-card__more">Explore {chevron("M9 6l6 6-6 6")}</span>
          </a>"""
            for num, title, desc, href in pillars
        )
        return f"""
      <div class="pillars-grid">
        {cards}
      </div>"""

    join_pathways = [
        ("Employment", "Closed", "Formal paid roles — advertised here only when open."),
        ("Internships", "Planned", "Structured, supervised project experience — not yet running."),
        ("Mentorship", "Open", "Guidance and feedback on your work, scope agreed up front."),
        ("Project collaboration", "Open", "Contribute to a specific project; credit and expectations agreed first."),
        ("Community", "Planned", "No formal programme yet — write to us to express interest."),
    ]

    def join_panel() -> str:
        rows = "".join(
            f"""
          <li class="pathway">
            <span class="pathway__name">{html.escape(name)}</span>
            <span class="pathway__status pathway__status--{html.escape(status.lower())}">{html.escape(status)}</span>
            <span class="pathway__desc">{html.escape(desc)}</span>
          </li>"""
            for name, status, desc in join_pathways
        )
        return f"""
      <div class="join-panel">
        <ul class="pathway-list">
          {rows}
        </ul>
        <p class="join-note">No open roles are guaranteed. For anyone under 18, a parent or guardian must be involved, and we never request sensitive personal information by form — email us directly.</p>
      </div>"""

    def chapter(c: dict) -> str:
        cid = c["id"]
        hero = cid == "q1-quiet"
        heading_tag = "h1" if hero else "h2"
        art = ""
        if not hero:
            art = f"""
          <div class="chapter-visual" data-visual="{c['visual']}">{chapter_visual(c['visual'])}</div>
          <div class="fox-stage">{fox_svg("corner")}</div>"""
        nav = ""
        if not hero:
            prev_href = "#q1-quiet" if cid == "q2-us" else "#" + chapters[chapters.index(c) - 1]["id"]
            nav_parts = [
                f'<a class="back" href="{prev_href}">{chevron("M15 18l-6-6 6-6")}<span>Back</span></a>'
            ]
            if c["next"]:
                next_label, next_href = c["next"]
                nav_parts.append(
                    f'<a class="next" href="{next_href}"><span>{html.escape(next_label)}</span>'
                    + chevron("M9 6l6 6-6 6") + "</a>"
                )
            nav = '<div class="chapter-nav">' + "".join(nav_parts) + "</div>"

        inner = f"""
      <div class="chapter-inner{' chapter-inner--hero' if hero else ''}">
        <div class="chapter-art">
          {f'<div class="hero-orbit" aria-hidden="true"><svg viewBox="0 0 600 600"><circle class="v-line v-line--faint" data-draw cx="300" cy="300" r="236"/><circle class="v-line v-line--faint" data-draw cx="300" cy="300" r="170"/><path class="v-line v-line--faint" data-draw d="M56 300 H544 M300 56 V544"/><circle class="v-dot" cx="300" cy="56" r="3"/></svg></div>' if hero else ''}
          {'' if hero else art}
          <div class="fox-stage{' fox--sleeping' if hero else ''}">
            {fox_svg("hero" if hero else "corner")}
            {('<div class="zzz" aria-hidden="true"><span>z</span><span>z</span><span>z</span></div>' if hero else '')}
          </div>
        </div>
        <div class="chapter-copy">
          <p class="eyebrow"><span class="eyebrow__num">{html.escape(c['chapter'])}</span> {html.escape(c['eyebrow'])}</p>
          <{heading_tag} class="chapter-title">{html.escape(c['heading'])}</{heading_tag}>
          <p class="pitch">{html.escape(c['pitch'])}</p>
          <p class="lede">{html.escape(c['lede'])}</p>
          <div class="chapter-actions">
            <a class="lead-btn" href="{html.escape(c['href'])}">{html.escape(c['cta'])} {chevron("M9 6l6 6-6 6")}</a>
            {nav}
          </div>
          {('<p class="scroll-hint" aria-hidden="true">Scroll to begin <span>↓</span></p>' if hero else '')}
        </div>
      </div>"""

        body = f'<div class="hero-pin">{inner}</div>' if hero else inner
        if c["visual"] == "pillars":
            body += pillars_grid()
        elif c["visual"] == "join":
            body += join_panel()
        return f"""
      <section class="chapter{' chapter--hero' if hero else ''}"
               id="{cid}" data-chapter="{cid}" data-act="{c['act']}">
        <div class="scene scene--far" data-parallax="0.06" aria-hidden="true"></div>
        <div class="scene scene--glow" data-parallax="0.14" data-glow aria-hidden="true"></div>
        <div class="scene scene--near" data-parallax="0.22" aria-hidden="true"></div>
        {body}
      </section>"""

    acts = "".join(chapter(c) for c in chapters)
    dots = "".join(
        '<button class="marker" type="button" data-marker="{0}" aria-label="Go to {1}"></button>'.format(
            c["id"], html.escape(c["chapter"] + " — " + c["eyebrow"])
        )
        for c in chapters
    )
    return f"""
    <div class="story-page">
      <div class="story-wrap">
        {acts}
        <div class="marker-track" role="group" aria-label="Story chapters">{dots}</div>
      </div>
    </div>
    """


def applications_page(ctx: dict) -> str:
    # Verified shipped work first; original order otherwise. Statuses unchanged.
    ordered = sorted(ctx["projects"], key=lambda p: STATUS_RANK.get((p.get("status") or "").strip().lower(), 1))
    cards = "\n".join(catalog_card(p) for p in ordered)
    categories = sorted({p.get("category", "").strip() for p in ordered if is_real(p.get("category"))})
    statuses = list(dict.fromkeys(p.get("status", "").strip() for p in ordered if p.get("status")))
    chips = ['<button class="filter-btn" data-filter="all" aria-pressed="true">All</button>']
    for c in categories:
        chips.append(
            f'<button class="filter-btn" data-filter="cat:{html.escape(c)}" aria-pressed="false">{html.escape(c)}</button>'
        )
    for st in statuses:
        chips.append(
            f'<button class="filter-btn" data-filter="status:{html.escape(st)}" aria-pressed="false">{html.escape(st)}</button>'
        )
    filters = chips
    grid = cards if cards else "<div class=\"prose\"><p>No applications listed yet.</p></div>"
    return f"""{page_hero(
        "Chapter Three · Selected Works",
        "Made to be used.",
        "Offline-first apps, games, and design work. No accounts, no noise — just things that work when you do.",
        "q4-make",
    )}
    <section class="block section-fox" aria-label="Applications">
      <div class="wrap">
        <div class="section-head">
          <h2>The catalog</h2>
          <p>Every app, honestly labeled.</p>
          <span class="count-pill" id="result-count" aria-live="polite"></span>
        </div>
        <div class="controls" role="search">
          <div class="search-wrap">
            <label for="app-search">Search apps</label>
            <input type="search" id="app-search" placeholder="Search apps, categories, tech…" autocomplete="off" />
          </div>
          <div class="filter-row" role="group" aria-label="Filter by category and status">
            {''.join(filters)}
          </div>
          <button class="clear-btn" id="clear-filters" type="button">Clear filters</button>
        </div>
        <div class="grid" id="app-grid">
          {grid}
        </div>
        <div class="no-results" id="no-results">
          <p><strong>No apps match your search or filters.</strong></p>
          <p class="quiet">Try a different search term or choose “All”.</p>
        </div>
      </div>
    </section>"""


def about_page(ctx: dict) -> str:
    name = ctx["name"]; role = ctx["role"]; tagline = ctx["tagline"]
    location = ctx["location"]; contact = ctx["contact_links"]
    story = md_to_html(ctx["sections"].get("about", ""))
    research = md_to_html(ctx["sections"].get("research", ""))
    design = md_to_html(ctx["sections"].get("design work", ctx["sections"].get("design", "")))
    return f"""{page_hero(
        "Chapter One · Who We Are",
        "Science, meet craft.",
        f"{name} — {role}. A multidisciplinary creative technology studio across software, design and science.",
        "q2-us",
    )}
    <section class="block section-fox" aria-label="About">
      <div class="wrap">
        <div class="section-head"><h2>About</h2><p>{html.escape(tagline)}</p></div>
        <div class="prose">
          <h3>{role}</h3>
          <p class="quiet">{html.escape(location)}</p>
          {story}
        </div>
      </div>
    </section>
    <section class="block" aria-label="Quick reference">
      <div class="wrap">
        <div class="section-head"><h2>Quick reference</h2></div>
        <div class="two-col">
          <div class="mini"><h3>Research</h3>{research if research else '<p class="todo">TODO: Add research details.</p>'}</div>
          <div class="mini"><h3>Design work</h3>{design if design else '<p class="todo">TODO: Add design examples.</p>'}</div>
        </div>
      </div>
    </section>
    <section class="block" id="contact" aria-label="Contact">
      <div class="wrap">
        <div class="section-head"><h2>Contact</h2><p>Direct line, no forms.</p></div>
        <div class="prose contact-box">{''.join(contact) if contact else "<p class='todo'>TODO: Add email and LinkedIn links.</p>"}</div>
      </div>
    </section>"""

def studio_page(ctx: dict) -> str:
    name = ctx["name"]; company = ctx["company"]; role = ctx["role"]
    tagline = ctx["tagline"]; location = ctx["location"]
    email = ctx["email"]; socials = ctx["socials"]
    sections = ctx["sections"]
    contact = ctx["contact_links"]
    story = md_to_html(sections.get("about", ""))
    research = md_to_html(sections.get("research", ""))
    leadership = md_to_html(sections.get("leadership", ""))
    skills = md_to_html(sections.get("skills", ""))
    design = md_to_html(sections.get("design work", sections.get("design", "")))
    return f"""{page_hero(
        "Chapter Four · Inside GRIMS",
        "Where it gets built.",
        "A small, founder-led creative technology studio: a lab bench on one side, a code editor on the other.",
        "q5-studio",
    )}
    <section class="block section-fox" aria-label="Studio">
      <div class="wrap">
        <div class="section-head">
          <h2>{html.escape(role)}</h2>
          <p>{html.escape(tagline)}</p>
        </div>
        <div class="prose">
          <h3>{name}</h3>
          <p class="quiet">{html.escape(location)}</p>
          <p><strong>GRIMS is a multidisciplinary creative technology studio</strong> bringing together developers, designers, researchers and emerging talent to explore ideas and build meaningful digital experiences — across software, interactive experiences, digital design, scientific exploration and experimental research.</p>
          {story}
        </div>
      </div>
    </section>
    <section class="block" aria-label="Research">
      <div class="wrap">
        <div class="section-head"><h2>Research</h2><p>BSc Biomedical Science, 2026, UCC.</p></div>
        <div class="two-col">
          <div class="mini"><h3>Research</h3>{research if research else '<p class="todo">TODO: Add research details.</p>'}</div>
          <div class="mini"><h3>Leadership</h3>{leadership if leadership else '<p class="todo">TODO: Add leadership details.</p>'}</div>
        </div>
      </div>
    </section>
    <section class="block" aria-label="Skills + design">
      <div class="wrap">
        <div class="section-head"><h2>Skills &amp; Design</h2><p>Tools of the trade.</p></div>
        <div class="two-col">
          <div class="mini"><h3>Skills</h3>{skills if skills else '<p class="todo">TODO: Add skills.</p>'}</div>
          <div class="mini"><h3>Design Work</h3>{design if design else '<p class="todo">TODO: Add design examples.</p>'}</div>
        </div>
      </div>
    </section>
    <section class="block" id="contact" aria-label="Contact">
      <div class="wrap">
        <div class="section-head"><h2>Contact</h2><p>Direct line, no forms.</p></div>
        <div class="prose contact-box">{''.join(contact) if contact else "<p class='todo'>TODO: Add email and LinkedIn links.</p>"}</div>
      </div>
    </section>"""




def not_found_page(ctx: dict) -> str:
    return f"""<section class="block" aria-label="Page not found">
      <div class="wrap">
        <div class="section-head"><h1 class="page-title">Not found</h1><p>Diagnosis: missing page.</p></div>
        <div class="nf-stage">
          {fox_svg("dig")}
          <p><strong>Kit sniffed through every den — there's nothing at this address.</strong></p>
          <p class="quiet">It may have moved, or the link is wrong.</p>
          <p><a class="btn btn-primary" href="./index.html">Back to Home</a></p>
        </div>
      </div>
    </section>"""


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def build(out_dir: Path):
    profile_path = CONTENT / "profile.md"
    projects_path = CONTENT / "projects.md"
    if not profile_path.exists():
        raise SystemExit("content/profile.md missing")
    meta, body_md = read_frontmatter(profile_path)
    projects = parse_projects(projects_path)

    name = meta.get("name", "") if is_real(meta.get("name")) else ""
    company = meta.get("company_name", "Grims Studio") if is_real(meta.get("company_name")) else "Grims Studio"
    role = meta.get("role", "") if is_real(meta.get("role")) else ""
    tagline = meta.get("tagline", "") if is_real(meta.get("tagline")) else ""
    location = meta.get("location", "") if is_real(meta.get("location")) else ""
    email = meta.get("email", "") if is_real(meta.get("email")) else ""
    socials = meta.get("socials", {}) or {}
    socials = {k: v for k, v in socials.items() if is_real(v)}
    sections = split_profile_sections(body_md)

    contact_links = []
    if email:
        contact_links.append(f'<a class="btn btn-ghost" href="mailto:{html.escape(email)}">Email</a>')
    if socials.get("linkedin"):
        contact_links.append(
            f'<a class="btn btn-ghost" href="{html.escape(socials["linkedin"])}" target="_blank" rel="noopener noreferrer">LinkedIn</a>'
        )
    if socials.get("github"):
        contact_links.append(
            f'<a class="btn btn-ghost" href="{html.escape(socials["github"])}" target="_blank" rel="noopener noreferrer">GitHub</a>'
        )

    ctx = {
        "name": name, "company": company, "role": role, "tagline": tagline,
        "location": location, "email": email, "socials": socials,
        "sections": sections, "projects": projects, "contact_links": contact_links,
    }

    pages = [
        # Home: the story. No top bar, no inner-page spine, its own credit.
        dict(filename="index.html", title=f"{company} — {tagline} {name}".strip(),
             description=f"{company} is a multidisciplinary creative technology studio exploring software, design, science and creative expression. {tagline}",
             body=home_page(ctx), scripts=["./transitions.js", "./story.js"],
             foot="", footer=story_credit(company, email), bg=False,
             page_fade=True, body_class="story-body"),
        # Inner pages: a fixed fox + story spine replace the missing top bar.
        dict(filename="applications.html", title=f"Applications — {company}",
             description=f"Browse all {company} applications: offline-first apps, games, and design work by {name}.",
             body=applications_page(ctx), scripts=["./transitions.js", "./pages.js"],
             foot=story_chapter_foot(next_href="./studio.html", next_label="The Studio"),
             bg=True, page_fade=True),
        dict(filename="studio.html", title=f"{company} — {tagline}".strip(),
             description=f"{company}: {tagline} Offline-first, privacy-conscious apps by {name}, {role}.",
             body=studio_page(ctx), scripts=["./transitions.js", "./pages.js"],
             foot=story_chapter_foot(next_href="./index.html#q6-join", next_label="Join the studio"),
             bg=True, page_fade=True),
        dict(filename="about.html", title=f"About {name} — {company}",
             description=f"About {name}, {role} based in {location}: biomedical research, leadership, skills, and contact.",
             body=about_page(ctx), scripts=["./transitions.js", "./pages.js"],
             foot=story_chapter_foot(next_href="./applications.html", next_label="The Work"),
             bg=True, page_fade=True),
        dict(filename="404.html", title=f"Page not found — {company}",
             description=f"The requested {company} page could not be found.",
             body=not_found_page(ctx), scripts=["./transitions.js", "./pages.js"],
             foot=story_chapter_foot(next_href="./index.html#q1-quiet", next_label="The story"),
             bg=True, page_fade=True),
    ]

    # One standalone detail/download page per app, data-driven.
    # Siblings share a category (no invented relationships).
    for p in projects:
        pname = p.get("name", "Untitled")
        cat = p.get("category", "").strip() if is_real(p.get("category")) else ""
        siblings = [q for q in projects
                    if q is not p and cat and is_real(q.get("category"))
                    and q.get("category", "").strip() == cat]
        desc = p.get("description", "") if is_real(p.get("description")) else ""
        pages.append(
            dict(filename=app_route(p), title=f"{pname} — {company}",
                 description=f"{pname} ({p.get('status', 'status TBD')}) by {company}: {desc[:140]}",
                 body=app_detail_body(p, siblings), scripts=["./transitions.js", "./pages.js"],
                 foot=story_chapter_foot(next_href="./studio.html", next_label="The Studio"),
                 bg=True, page_fade=True),
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    for page in pages:
        filename = page.pop("filename")
        markup = base_page(
            company=company, tagline=tagline, email=email, socials=socials,
            canonical=f"{SITE_URL}/{filename}" if filename != "404.html" else SITE_URL,
            **page,
        )
        (out_dir / filename).write_text(markup, encoding="utf-8")
    # Assets that ship. Retired engines (app.js, fox.js, anime.umd) are not
    # copied; remove stale copies from previous builds.
    assets = ("style.css", "story.css", "story.js", "pages.js", "transitions.js",
              "anime.esm.min.js", "grims-mark.svg", "grims-logo-horizontal.svg",
              "og-preview.png", "googlee8fcbc5f56b1ecd1.html")
    for asset in assets:
        src = ROOT / "assets" / asset
        if src.exists():
            shutil.copy(src, out_dir / asset)
    for stale in ("app.js", "fox.js", "anime.umd.min.js"):
        (out_dir / stale).unlink(missing_ok=True)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    shots_src = ROOT / "assets" / "screenshots"
    if shots_src.is_dir():
        shutil.copytree(shots_src, out_dir / "screenshots", dirs_exist_ok=True)
    # SEO: sitemap + robots for Google indexing (404 excluded from sitemap)
    today = date.today().isoformat()
    sitemap_files = ["index.html", "applications.html", "studio.html", "about.html"]
    sitemap_files += [app_route(p) for p in projects]
    urls = "\n".join(
        f"  <url><loc>{SITE_URL}/{f}</loc><lastmod>{today}</lastmod></url>"
        for f in sitemap_files
    )
    (out_dir / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        encoding="utf-8",
    )
    (out_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"Built {len(pages)} pages with {len(projects)} projects into {out_dir}.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs")
    args = ap.parse_args()
    build(ROOT / args.out)


if __name__ == "__main__":
    main()

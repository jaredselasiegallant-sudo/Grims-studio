#!/usr/bin/env python3
"""GRIMS Studio static site builder — studio edition.

Reads content/profile.md and content/projects.md at build time and emits the
single-page studio experience plus a 404, redirect stubs for retired
download/app routes, and optimised assets. No database, no API, no runtime
fetches beyond same-origin assets.

Deploys from the existing GitHub Pages arrangement: branch source main + /docs,
or the Pages workflow that uploads docs/ as an artifact.

Usage:
    python3 build.py [--out docs]
"""
import argparse
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"

SITE_URL = "https://jaredselasiegallant-sudo.github.io/Grims-studio"
BRAND_LINE = "Where disciplines collide. Where ideas become reality."

KNOWN_STATUSES = {"active", "in development", "planned", "concept", "completed"}

NAV = [
    ("studio", "The Studio"),
    ("disciplines", "Disciplines"),
    ("work", "Selected Work"),
    ("about", "About"),
    ("contact", "Contact"),
]

VALUES = [
    ("01", "Curiosity before convention",
     "We start with questions, not templates. The interesting answer is rarely the obvious one."),
    ("02", "Build through collaboration",
     "Different disciplines make better work. Designers, developers and researchers share the same table."),
    ("03", "Learn by making",
     "Prototypes teach faster than presentations. We build small, test honestly and iterate."),
    ("04", "Experiment with purpose",
     "Curiosity needs direction. We explore ideas that can become useful, durable things."),
    ("05", "Respect craft and detail",
     "The last ten percent is the work. Typography, performance, accessibility and finish matter."),
]

DISCIPLINES = [
    {
        "num": "01",
        "code": "EN",
        "title": "Engineering &amp; Development",
        "short": "Engineering",
        "body": "Software engineering, web and desktop applications, mobile experiences, AI-enabled tools, systems and experimental software.",
        "items": ["Web &amp; desktop", "Mobile", "AI-enabled tools", "Systems"],
    },
    {
        "num": "02",
        "code": "CR",
        "title": "Creative &amp; Design",
        "short": "Creative",
        "body": "Visual identity, UI/UX, digital art direction, motion graphics, illustration and interactive experiences.",
        "items": ["Brand &amp; identity", "UI/UX", "Motion", "Illustration"],
    },
    {
        "num": "03",
        "code": "RE",
        "title": "Research &amp; Innovation",
        "short": "Research",
        "body": "Biomedical technology, scientific exploration, emerging technologies, prototyping and experimental research.",
        "items": ["Biomedical", "Scientific exploration", "Prototyping", "Emerging tech"],
    },
    {
        "num": "04",
        "code": "ET",
        "title": "Emerging Talent",
        "short": "Emerging talent",
        "body": "Mentorship, learning, internships and collaborative opportunities for people developing their abilities.",
        "items": ["Mentorship", "Learning", "Collaboration", "When available"],
    },
]


# --------------------------------------------------------------------------
# Content parsing
# --------------------------------------------------------------------------

def is_real(value) -> bool:
    if not value:
        return False
    v = str(value).strip()
    if not v:
        return False
    return not re.search(r"YOUR |EXAMPLE|your-account|example\.com", v, re.I)


def read_frontmatter(path: Path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return yaml.safe_load(parts[1]) or {}, parts[2].strip()
    return {}, text


def parse_projects(path: Path):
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
        if not m:
            continue
        key = m.group(1).strip().lower()
        val = m.group(2).strip()
        if key in ("technologies", "platforms"):
            current[key] = [t.strip() for t in val.split(",") if t.strip()]
        elif key == "features":
            current[key] = [f.strip() for f in val.split(";") if f.strip()]
        elif key in ("featured",):
            current[key] = val.lower() in ("true", "yes", "1")
        else:
            current[key] = val
    return [p for p in projects if is_real(p.get("name"))]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "app"


def monogram(name: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", name)
    if not words:
        return "GS"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def http_link(value) -> str:
    if is_real(value) and str(value).strip().startswith("http"):
        return str(value).strip()
    return ""


# --------------------------------------------------------------------------
# Shared chrome
# --------------------------------------------------------------------------

def header(home_href: str, contact_href: str, prefix: str = "") -> str:
    desktop = "".join(
        f'<a href="{prefix}#{anchor}">{label}</a>' for anchor, label in NAV
    )
    mobile = "".join(
        f'<a href="{prefix}#{anchor}"><span>{i:02d}</span>{label}</a>'
        for i, (anchor, label) in enumerate(NAV, 1)
    )
    return f"""
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{esc(home_href)}" aria-label="GRIMS Studio — home">
        <img src="./brand/grims-logo-horizontal.svg" alt="GRIMS Studio" width="1665" height="694" />
      </a>
      <nav class="nav-desktop" aria-label="Primary">
        {desktop}
      </nav>
      <div class="header-actions">
        <a class="btn btn--primary btn--sm btn--contact" href="{esc(contact_href)}">Contact <span aria-hidden="true">↗</span></a>
        <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="menu" aria-label="Open navigation menu">
          <span></span><span></span><span></span>
        </button>
      </div>
    </div>
  </header>

  <div class="menu" id="menu">
    <nav class="menu__nav" aria-label="Mobile">
      {mobile}
    </nav>
    <div class="menu__foot">
      <a href="mailto:jaredselasiegallant@gmail.com">jaredselasiegallant@gmail.com</a>
      <a href="https://linkedin.com/in/jared-gallant" target="_blank" rel="noopener noreferrer">LinkedIn</a>
      <span>Cape Coast, Ghana</span>
    </div>
  </div>"""


def footer(ctx: dict, prefix: str = "") -> str:
    year = date.today().year
    socials = ctx["socials"]
    social_links = ""
    if socials.get("linkedin"):
        social_links += f'<li><a href="{esc(socials["linkedin"])}" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a></li>'
    if socials.get("github"):
        social_links += f'<li><a href="{esc(socials["github"])}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></li>'
    return f"""
  <footer class="site-footer">
    <div class="footer-top">
      <div class="footer-brand">
        <a class="brand" href="{prefix}#home" aria-label="GRIMS Studio — back to top">
          <img src="./brand/grims-logo-horizontal.svg" alt="GRIMS Studio" width="1665" height="694" />
        </a>
        <p>Creative technology studio. Engineering, design, research and emerging talent — built in Cape Coast, Ghana.</p>
        <a class="footer-mail" href="mailto:{esc(ctx['email'])}">{esc(ctx['email'])}</a>
      </div>
      <div class="footer-col">
        <h3>Studio</h3>
        <ul>
          <li><a href="{prefix}#studio">The Studio</a></li>
          <li><a href="{prefix}#disciplines">Disciplines</a></li>
          <li><a href="{prefix}#work">Selected Work</a></li>
          <li><a href="{prefix}#about">About</a></li>
          <li><a href="{prefix}#contact">Contact</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h3>Disciplines</h3>
        <ul>
          <li><a href="{prefix}#disciplines">Engineering</a></li>
          <li><a href="{prefix}#disciplines">Creative</a></li>
          <li><a href="{prefix}#disciplines">Research</a></li>
          <li><a href="{prefix}#disciplines">Emerging Talent</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h3>Connect</h3>
        <ul>
          {social_links}
          <li><a href="mailto:{esc(ctx['email'])}">Email ↗</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-word" aria-hidden="true">
      <span>GRIMS</span>
      <em>Cape Coast · GH</em>
    </div>
    <div class="footer-base">
      <span>© {year} {esc(ctx['company'])} · Independent studio</span>
      <span>Where disciplines collide.</span>
      <a href="{prefix}#home">Back to top ↑</a>
    </div>
  </footer>"""


def base_page(ctx: dict, *, title: str, description: str, body: str,
              canonical: str, body_class: str = "", is_home: bool = True,
              robots: str = "index,follow") -> str:
    socials = ctx["socials"]
    same_as = [v for v in (socials.get("linkedin"), socials.get("github")) if v]
    organisation = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": ctx["company"],
        "url": SITE_URL + "/",
        "description": description,
        "email": ctx["email"],
        "founder": {"@type": "Person", "name": ctx["name"]},
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Cape Coast",
            "addressCountry": "GH",
        },
    }
    if same_as:
        organisation["sameAs"] = same_as
    jsonld = json.dumps(organisation, ensure_ascii=False).replace("</", "<\\/")

    home_href = "#home" if is_home else "./index.html"
    contact_href = "#contact" if is_home else "./index.html#contact"
    prefix = "" if is_home else "./index.html"

    return f"""<!doctype html>
<html lang="en" class="no-js">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <meta name="robots" content="{esc(robots)}" />
  <meta name="theme-color" content="#080808" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{SITE_URL}/og-preview.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="GRIMS Studio — red fox mascot on a black, white and red brutalist poster" />
  <meta property="og:site_name" content="GRIMS Studio" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{SITE_URL}/og-preview.png" />
  <link rel="canonical" href="{esc(canonical)}" />
  <link rel="icon" href="./brand/grims-mark.svg" type="image/svg+xml" />
  <link rel="preload" href="./fonts/anton-400.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="preload" href="./fonts/space-grotesk-400.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="preload" href="./fonts/ibm-plex-mono-500.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="./site.css" />
  <script type="importmap">{{
    "imports": {{ "three": "./vendor/three.module.min.js" }}
  }}</script>
  <script>
    document.documentElement.classList.replace('no-js', 'js');
    window.setTimeout(function () {{
      document.documentElement.classList.add('is-ready');
      if (!document.documentElement.classList.contains('anim-ready')) {{
        document.documentElement.classList.add('reveal-failsafe');
      }}
    }}, 1700);
  </script>
  <script type="application/ld+json">{jsonld}</script>
</head>
<body class="{esc(body_class)}">
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="progress" aria-hidden="true"><span class="progress__bar" id="progress-bar"></span></div>
{header(home_href, contact_href, prefix)}
  <main id="main">
{body}
  </main>
{footer(ctx, prefix)}
  <div class="toast" id="toast" role="status" aria-live="polite"></div>
  <script type="module" src="./site.js"></script>
  <script type="module" src="./mascot.js"></script>
</body>
</html>"""


# --------------------------------------------------------------------------
# Home page sections
# --------------------------------------------------------------------------

def marquee() -> str:
    items = [
        "Where disciplines collide",
        "Software",
        "Design",
        "Research",
        "Interactive media",
        "Emerging talent",
        "Cape Coast / GH",
    ]
    seq = "".join(f'<i aria-hidden="true"></i><span>{item}</span>' for item in items)
    seq = f'<div class="marquee__seq">{seq}{seq}</div>'
    return f"""
  <div class="marquee" aria-hidden="true">
    <div class="marquee__track">{seq}{seq}</div>
  </div>"""


def hero(ctx: dict) -> str:
    return f"""
    <section class="hero" id="home" aria-labelledby="hero-title">
      <div class="hero__copy">
        <div class="hero__meta" data-enter style="--d:.04s">
          <span>Creative technology studio <span class="dot">■</span></span>
          <span>Cape Coast, Ghana</span>
        </div>
        <a class="hero__logo" href="#home" aria-label="GRIMS Studio" data-enter style="--d:.1s">
          <img src="./brand/grims-logo-horizontal.svg" alt="GRIMS Studio" width="1665" height="694" />
        </a>
        <h1 class="hero__title" id="hero-title" data-enter style="--d:.16s">
          <span class="line">Where</span>
          <span class="line line--outline">disciplines</span>
          <span class="line line--red">collide.</span>
        </h1>
        <p class="hero__sub" data-enter style="--d:.24s">Where ideas <em>become reality.</em></p>
        <ul class="hero__tags" aria-label="Studio disciplines" data-enter style="--d:.3s">
          <li>Creative technology</li>
          <li>Design</li>
          <li>Research</li>
          <li>Innovation</li>
        </ul>
        <div class="hero__actions" data-enter style="--d:.36s">
          <a class="btn btn--primary btn--lg" href="#studio">Explore the studio <span aria-hidden="true">→</span></a>
          <a class="btn btn--ghost" href="#about">Our approach</a>
          <a class="link-arrow" href="#contact">Contact <span class="arr" aria-hidden="true">↗</span></a>
        </div>
        <p class="hero__statement" data-enter style="--d:.44s">
          <strong>We don't just build technology.</strong> We build the people and ideas that move it forward.
        </p>
      </div>

      <div class="hero__stage" data-mascot-stage data-enter style="--d:.2s" role="group" aria-label="Kit, the GRIMS Studio fox mascot">
        <div class="stage-frame">
          <div class="stage-halftone" aria-hidden="true"></div>
          <div class="stage-grid" aria-hidden="true"></div>
          <div class="stage-speed" aria-hidden="true"></div>
          <div class="stage-meta" aria-hidden="true">
            <span><span class="red">■</span> KIT / 001</span>
            <span>Studio mascot</span>
          </div>
          <div class="stage-big" aria-hidden="true">FOX</div>
          <div class="mascot-wrap">
            <span class="mascot-shadow" aria-hidden="true"></span>
            <img class="mascot-poster" src="./mascot/fox-poster.webp" alt="Kit, the GRIMS Studio fox mascot: a low-poly red, white and black sculpture sitting with its tail curled" width="600" height="600" decoding="async" />
            <canvas class="mascot-canvas" id="mascot-canvas" aria-hidden="true"></canvas>
          </div>
          <div class="stage-sticker" aria-hidden="true">Live 3D<br />reactive mascot</div>
          <div class="stage-status" aria-hidden="true">
            <span class="status-dot"></span>
            <span data-mascot-status>Loading Kit</span>
          </div>
          <span class="sr-only" data-mascot-note>Static poster fallback</span>
        </div>
        <span class="hero__rail" aria-hidden="true">GRIMS Studio / creative technology</span>
      </div>
    </section>"""


def studio_section(ctx: dict) -> str:
    return f"""
    <section class="section section--studio" id="studio" aria-labelledby="studio-title">
      <div class="wrap">
        <div class="kicker" data-reveal>
          <span class="kicker__num">01</span>
          <span>The Studio</span>
          <span class="kicker__rule" aria-hidden="true"></span>
          <span class="kicker__end">Who we are</span>
        </div>
        <div class="studio-grid">
          <h2 class="display display--xl" id="studio-title" data-reveal>
            A studio built on <span class="mark">curiosity.</span>
          </h2>
          <div class="studio-copy" data-reveal style="--i:1">
            <p class="lead">GRIMS Studio is a multidisciplinary creative technology studio bringing together developers, designers, researchers and emerging talent to explore ideas and build meaningful work.</p>
            <p>We operate across software, digital design, interactive experiences, scientific exploration and experimental technology. We believe the most interesting ideas often emerge when different disciplines meet.</p>
            <p>We are driven by curiosity, collaboration and the willingness to turn ideas into tangible experiences.</p>
          </div>
        </div>

        <blockquote class="pullquote" data-reveal>
          We don't just build technology. We build the people and ideas that move it forward.
          <cite>GRIMS / studio principle</cite>
        </blockquote>

        <div class="approach-grid">
          <article class="approach" data-reveal style="--i:0">
            <span class="approach__num">01 / Multidisciplinary</span>
            <h3>Different doors, one studio</h3>
            <p>Developers, designers, researchers and emerging talent work inside the same practice — not four separate silos.</p>
          </article>
          <article class="approach" data-reveal style="--i:1">
            <span class="approach__num">02 / Research-led</span>
            <h3>Questions before answers</h3>
            <p>We start with context, evidence and honest constraints, then prototype the clearest path forward.</p>
          </article>
          <article class="approach" data-reveal style="--i:2">
            <span class="approach__num">03 / Build to learn</span>
            <h3>Real work, honestly labelled</h3>
            <p>We make tangible things, state their real status, and keep only what earns its place.</p>
          </article>
        </div>
      </div>
    </section>"""


def disciplines_section() -> str:
    cards = []
    for i, d in enumerate(DISCIPLINES):
        items = "".join(f"<li>{item}</li>" for item in d["items"])
        cards.append(f"""
          <article class="discipline" data-reveal style="--i:{i}" aria-labelledby="disc-{d['num']}">
            <span class="discipline__num" aria-hidden="true">{d['num']}</span>
            <span class="div-mark" aria-hidden="true">{d['code']}</span>
            <h3 id="disc-{d['num']}">{d['title']}</h3>
            <p>{d['body']}</p>
            <ul class="work-tech" aria-label="{d['short']} focus areas">{items}</ul>
            <span class="discipline__foot">Division {d['num']} / GRIMS</span>
          </article>""")
    return f"""
    <section class="section section--ink" id="disciplines" aria-labelledby="disciplines-title">
      <div class="wrap">
        <div class="kicker" data-reveal>
          <span class="kicker__num">02</span>
          <span>Disciplines</span>
          <span class="kicker__rule" aria-hidden="true"></span>
          <span class="kicker__end">Four ways in</span>
        </div>
        <div class="disciplines-head">
          <h2 class="display display--xl" id="disciplines-title" data-reveal>Four ways <span class="accent">in.</span></h2>
          <p data-reveal style="--i:1">Engineering &amp; development. Creative &amp; design. Research &amp; innovation. Emerging talent. One studio, four doors into the same work.</p>
        </div>
        <div class="disciplines-grid">
          {''.join(cards)}
        </div>
        <div class="discipline-notes">
          <p data-reveal><strong>Research, stated honestly.</strong> Research &amp; innovation covers interests, concepts and active exploration. It does not imply medical validation, clinical outcomes or approved products.</p>
          <p data-reveal style="--i:1"><strong>Emerging talent, without invented programmes.</strong> Mentorship, internships and collaboration are offered when they genuinely exist. Nothing here is a promise of employment or a formal scheme.</p>
        </div>
      </div>
    </section>"""


def status_chip(status: str) -> str:
    s = (status or "").strip()
    key = slugify(s) if s else "tbc"
    label = s if s else "Status TBC"
    return f'<span class="chip chip--status chip--{esc(key)}">{esc(label)}</span>'


def work_item(p: dict, index: int) -> str:
    name = p.get("name", "Untitled")
    desc = p.get("description", "") if is_real(p.get("description")) else ""
    status = p.get("status", "") if is_real(p.get("status")) else ""
    discipline = p.get("discipline", "") if is_real(p.get("discipline")) else (
        p.get("category", "") if is_real(p.get("category")) else "Studio"
    )
    techs = p.get("technologies", []) if isinstance(p.get("technologies"), list) else []
    image = p.get("image", "") if is_real(p.get("image")) else ""
    url = http_link(p.get("url", p.get("demo", "")))
    repo = http_link(p.get("repository", p.get("github", "")))
    repo2 = http_link(p.get("repository2", ""))

    tech_html = "".join(f"<li>{esc(t)}</li>" for t in techs)

    if image:
        media = f"""
          <div class="work-media">
            <img src="{esc(image)}" alt="{esc(name)} — project visual" width="1280" height="900" loading="lazy" decoding="async" />
          </div>"""
    else:
        media = f"""
          <div class="work-media" role="img" aria-label="No public visual for {esc(name)} yet">
            <div class="work-plate">
              <span class="work-plate__tag">{esc(discipline)}</span>
              <span class="work-plate__mono" aria-hidden="true">{esc(monogram(name))}</span>
              <span class="work-plate__label">No public visual yet</span>
            </div>
          </div>"""

    actions = []
    if url:
        actions.append(f'<a class="link-arrow" href="{esc(url)}" target="_blank" rel="noopener noreferrer">Visit live site <span class="arr" aria-hidden="true">↗</span></a>')
    if repo:
        actions.append(f'<a class="link-arrow" href="{esc(repo)}" target="_blank" rel="noopener noreferrer">View source <span class="arr" aria-hidden="true">↗</span></a>')
    if repo2:
        actions.append(f'<a class="link-arrow" href="{esc(repo2)}" target="_blank" rel="noopener noreferrer">React Native build <span class="arr" aria-hidden="true">↗</span></a>')
    if not actions:
        actions.append('<span class="work-note">No public link yet</span>')

    return f"""
        <article class="work-item" data-reveal style="--i:{index}">
          <span class="work-num" aria-hidden="true">{index + 1:02d}</span>
          <div class="work-body">
            <div class="work-tags">
              {status_chip(status)}
              <span class="chip chip--discipline">{esc(discipline)}</span>
            </div>
            <h3>{esc(name)}</h3>
            <p class="work-desc">{esc(desc)}</p>
            {f'<ul class="work-tech" aria-label="Built with">{tech_html}</ul>' if tech_html else ''}
            <div class="work-actions">
              {''.join(actions)}
            </div>
          </div>
          {media}
        </article>"""


def work_section(ctx: dict) -> str:
    projects = ctx["projects"]
    # Featured work first, then the rest in source order. Statuses stay honest.
    ordered = sorted(projects, key=lambda p: 0 if p.get("featured") else 1)
    items = "".join(work_item(p, i) for i, p in enumerate(ordered))
    if not items:
        items = '<p class="work-note">Selected work is being prepared.</p>'
    return f"""
    <section class="section" id="work" aria-labelledby="work-title">
      <div class="wrap">
        <div class="kicker" data-reveal>
          <span class="kicker__num">03</span>
          <span>Selected Work</span>
          <span class="kicker__rule" aria-hidden="true"></span>
          <span class="kicker__end">Studio portfolio</span>
        </div>
        <div class="work-head">
          <h2 class="display display--xl" id="work-title" data-reveal>Selected <span class="accent">work.</span></h2>
          <p class="work-head__note" data-reveal style="--i:1">A studio portfolio, not a catalogue. Every project is listed with its real status. No download buttons, no invented clients, no borrowed results.</p>
        </div>
        <div class="work-list">
          {items}
        </div>
        <div class="work-foot" data-reveal>
          <p>More experiments live in the studio, not on a shelf. If you want to talk through a project, a prototype or a research question, write directly.</p>
          <a class="link-arrow" href="#contact">Start a conversation <span class="arr" aria-hidden="true">↗</span></a>
        </div>
      </div>
    </section>"""


def about_section(ctx: dict) -> str:
    socials = ctx["socials"]
    link_parts = [f'<a class="btn btn--ghost btn--sm" href="mailto:{esc(ctx["email"])}">Email</a>']
    if socials.get("linkedin"):
        link_parts.append(f'<a class="btn btn--ghost btn--sm" href="{esc(socials["linkedin"])}" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a>')
    if socials.get("github"):
        link_parts.append(f'<a class="btn btn--ghost btn--sm" href="{esc(socials["github"])}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>')
    values = "".join(
        f"""
          <article class="value" data-reveal style="--i:{i}">
            <span class="value__num">{num}</span>
            <h4>{esc(title)}</h4>
            <p>{esc(desc)}</p>
          </article>"""
        for i, (num, title, desc) in enumerate(VALUES)
    )
    return f"""
    <section class="section" id="about" aria-labelledby="about-title">
      <div class="wrap">
        <div class="kicker" data-reveal>
          <span class="kicker__num">04</span>
          <span>About the Studio</span>
          <span class="kicker__rule" aria-hidden="true"></span>
          <span class="kicker__end">People &amp; purpose</span>
        </div>
        <div class="about-grid">
          <div data-reveal>
            <div class="founder-card">
              <div class="founder-card__top">
                <span class="founder-mark"><img src="./brand/grims-mark.svg" alt="" width="16" height="16" /></span>
                <span class="founder-card__label">Founder<br />&amp; lead</span>
              </div>
              <h3>{esc(ctx['name'])}</h3>
              <p class="founder-card__role">{esc(ctx['role'])}</p>
              <div class="founder-card__meta">
                <span><span>Based</span><span>{esc(ctx['location'])}</span></span>
                <span><span>Studio</span><span>Independent</span></span>
                <span><span>Focus</span><span>Technology / design / research</span></span>
              </div>
              <div class="founder-card__links">
                {''.join(link_parts)}
              </div>
            </div>
          </div>

          <div class="about-copy" data-reveal style="--i:1">
            <h2 class="display display--lg" id="about-title">Founder-led.<br />Curiosity-driven.</h2>
            <p><strong>GRIMS Studio is an independent creative technology studio based in Cape Coast, Ghana.</strong> It was founded by {esc(ctx['name'])}, a biomedical sciences researcher and developer, as a place for software, design, research and emerging talent to meet.</p>
            <p>Alongside studio work, Jared leads media and communications for the Association of Biomedical Sciences Students (ABSS) at the University of Cape Coast, and founded its editorial sub-committee, producing the weekly publication <em>VOBS</em>.</p>
            <p>The studio is currently building its body of work and is open to collaborations that fit its disciplines. Its research background is in biomedical science — including histopathology and the effects of heavy-metal contamination from illegal mining (<em>galamsey</em>) — treated as exploration, not as clinical claims.</p>

            <dl class="about-facts">
              <div class="about-fact">
                <dt>Base</dt>
                <dd>Cape Coast, Ghana</dd>
              </div>
              <div class="about-fact">
                <dt>Practice</dt>
                <dd>Software · design · research</dd>
              </div>
              <div class="about-fact">
                <dt>Background</dt>
                <dd>BSc Biomedical Science (2026), University of Cape Coast</dd>
              </div>
              <div class="about-fact">
                <dt>Current stage</dt>
                <dd>Independent, founder-led, building</dd>
              </div>
            </dl>
          </div>
        </div>

        <div class="values-head" data-reveal>
          <h3>What we stand for</h3>
          <span>05 principles / one studio</span>
        </div>
        <div class="values-grid">
          {values}
        </div>

        <dl class="stage-band" data-reveal>
          <div class="stage-band__cell"><dt>Studio</dt><dd>Independent</dd></div>
          <div class="stage-band__cell"><dt>Based</dt><dd>Cape Coast</dd></div>
          <div class="stage-band__cell"><dt>Stage</dt><dd>Building &amp; collaborating</dd></div>
          <div class="stage-band__cell"><dt>Open to</dt><dd>Good ideas</dd></div>
        </dl>
      </div>
    </section>"""


def contact_section(ctx: dict) -> str:
    socials = ctx["socials"]
    linkedin = (
        f'<a class="btn btn--ghost" href="{esc(socials["linkedin"])}" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a>'
        if socials.get("linkedin") else ""
    )
    github = (
        f'<a class="btn btn--ghost" href="{esc(socials["github"])}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>'
        if socials.get("github") else ""
    )
    return f"""
    <section class="section section--contact" id="contact" aria-labelledby="contact-title">
      <div class="wrap">
        <div class="kicker" data-reveal>
          <span class="kicker__num">05</span>
          <span>Contact / Collaborate</span>
          <span class="kicker__rule" aria-hidden="true"></span>
          <span class="kicker__end">Direct line</span>
        </div>
        <div class="contact-head">
          <h2 class="display display--xl" id="contact-title" data-reveal>Let's make<br />something.</h2>
          <p data-reveal style="--i:1">A project, a research question, a collaboration, or a first step into the studio — the door is the same. No forms, no funnels, no account.</p>
        </div>
        <a class="contact-mail" href="mailto:{esc(ctx['email'])}" data-reveal>
          {esc(ctx['email'])} <span class="arr" aria-hidden="true">↗</span>
        </a>
        <div class="contact-grid">
          <div data-reveal>
            <h3>What to write about</h3>
            <ul class="contact-list">
              <li><span>01</span>General enquiries</li>
              <li><span>02</span>Creative &amp; technical collaboration</li>
              <li><span>03</span>Research conversations</li>
              <li><span>04</span>Project proposals</li>
              <li><span>05</span>Emerging-talent conversations</li>
            </ul>
          </div>
          <div class="contact-direct" data-reveal style="--i:1">
            <h3>The direct line</h3>
            <p>Email is the studio's front door. Every message reaches a person, not a ticket queue. Nothing here implies that roles, internships or applications are open.</p>
            <div class="contact-actions">
              <a class="btn btn--yellow" href="mailto:{esc(ctx['email'])}">Write to the studio <span aria-hidden="true">↗</span></a>
              <button class="btn btn--ghost" type="button" data-copy-email="{esc(ctx['email'])}">Copy email</button>
              {linkedin}
              {github}
            </div>
          </div>
        </div>
      </div>
    </section>"""


def home_page(ctx: dict) -> str:
    return (
        hero(ctx)
        + marquee()
        + studio_section(ctx)
        + disciplines_section()
        + work_section(ctx)
        + about_section(ctx)
        + contact_section(ctx)
    )


def not_found_page(ctx: dict) -> str:
    return f"""
    <section class="notfound" aria-labelledby="notfound-title">
      <div class="notfound__copy">
        <p class="kicker"><span class="kicker__num">404</span><span>Signal lost</span></p>
        <p class="notfound__code" aria-hidden="true">404</p>
        <h1 class="display display--lg" id="notfound-title">Kit lost the scent.</h1>
        <p>This page has moved, was retired with the old download catalogue, or never existed. The studio is still here.</p>
        <div class="notfound__actions">
          <a class="btn btn--primary" href="./index.html">Back to the studio <span aria-hidden="true">→</span></a>
          <a class="btn btn--ghost" href="./index.html#work">See selected work</a>
        </div>
      </div>
      <div class="notfound__art">
        <img src="./mascot/fox-poster.webp" alt="Kit, the GRIMS Studio fox mascot" width="600" height="600" />
      </div>
    </section>"""


def redirect_page(target: str, label: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Moved — GRIMS Studio</title>
  <meta name="robots" content="noindex,follow" />
  <link rel="canonical" href="{SITE_URL}/{target}" />
  <meta http-equiv="refresh" content="0; url=./{target}" />
  <style>
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #080808; color: #f5f3ee;
      font: 600 14px/1.6 ui-monospace, monospace; letter-spacing: .08em;
      text-transform: uppercase; text-align: center; padding: 24px; }}
    a {{ color: #f5d328; }}
    .bar {{ width: 54px; height: 8px; background: #e5232e; margin: 0 auto 22px; }}
  </style>
  <script>location.replace("./{target}");</script>
</head>
<body>
  <main>
    <div class="bar" aria-hidden="true"></div>
    <p>This page has moved to the studio.</p>
    <p><a href="./{target}">{label} →</a></p>
  </main>
</body>
</html>"""


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def tidy(markup: str) -> str:
    """Strip template indentation from blank lines."""
    return "\n".join(line.rstrip() for line in markup.splitlines()) + "\n"


def build(out_dir: Path):
    profile_path = CONTENT / "profile.md"
    if not profile_path.exists():
        raise SystemExit("content/profile.md missing")

    meta, _body = read_frontmatter(profile_path)
    projects = parse_projects(CONTENT / "projects.md")

    def real(key, fallback=""):
        value = meta.get(key, fallback)
        return value if is_real(value) else fallback

    socials = {k: v for k, v in (meta.get("socials", {}) or {}).items() if is_real(v)}
    ctx = {
        "name": real("name", "Jared Selasie Gallant"),
        "company": real("company_name", "GRIMS Studio"),
        "role": real("role", "Biomedical Sciences Researcher & Developer"),
        "tagline": real("tagline", BRAND_LINE),
        "location": real("location", "Cape Coast, Ghana"),
        "email": real("email", "jaredselasiegallant@gmail.com"),
        "socials": socials,
        "projects": projects,
    }

    out_dir.mkdir(parents=True, exist_ok=True)

    title = f"{ctx['company']} — Creative technology studio"
    description = (
        "GRIMS Studio is a multidisciplinary creative technology studio in Cape Coast, Ghana — "
        "engineering, design, research and emerging talent. Where disciplines collide. "
        "Where ideas become reality."
    )
    home = base_page(
        ctx,
        title=title,
        description=description,
        body=home_page(ctx),
        canonical=f"{SITE_URL}/",
        body_class="home",
        is_home=True,
    )
    (out_dir / "index.html").write_text(tidy(home), encoding="utf-8")

    not_found = base_page(
        ctx,
        title=f"Page not found — {ctx['company']}",
        description="The requested GRIMS Studio page could not be found.",
        body=not_found_page(ctx),
        canonical=f"{SITE_URL}/404.html",
        body_class="page-404",
        is_home=False,
        robots="noindex,follow",
    )
    (out_dir / "404.html").write_text(tidy(not_found), encoding="utf-8")

    # Retire the download experience: redirect every old route to a studio section.
    retired_routes = {
        "applications.html": ("index.html#work", "Selected work"),
        "studio.html": ("index.html#studio", "The Studio"),
        "about.html": ("index.html#about", "About"),
    }
    for p in projects:
        retired_routes[f"app-{slugify(p.get('name', 'app'))}.html"] = ("index.html#work", "Selected work")

    for filename, (target, label) in retired_routes.items():
        (out_dir / filename).write_text(redirect_page(target, label), encoding="utf-8")

    # Remove stale generated routes from earlier builds (e.g. removed apps).
    for old in out_dir.glob("app-*.html"):
        if old.name not in retired_routes:
            old.unlink(missing_ok=True)

    # Copy the shipped assets, directory-aware.
    for directory in ("fonts", "vendor", "mascot", "brand", "screenshots"):
        src = ASSETS / directory
        if src.is_dir():
            # The source directory is authoritative; clear stale copies from
            # earlier builds before copying (e.g. a loader left at vendor/).
            target = out_dir / directory
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(src, target)
    for asset in ("site.css", "site.js", "mascot.js", "noise.png", "og-preview.png",
                  "googlee8fcbc5f56b1ecd1.html"):
        src = ASSETS / asset
        if src.exists():
            shutil.copy(src, out_dir / asset)

    # Remove retired engines and duplicated brand files from docs/.
    for stale in ("style.css", "story.css", "story.js", "pages.js", "transitions.js",
                  "anime.umd.min.js", "anime.esm.min.js", "app.js", "fox.js",
                  "grims-mark.svg", "grims-logo-horizontal.svg", "og-preview-old.png"):
        (out_dir / stale).unlink(missing_ok=True)

    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    today = date.today().isoformat()
    (out_dir / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}/</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>\n'
        '</urlset>\n',
        encoding="utf-8",
    )
    (out_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"Built studio site with {len(projects)} projects into {out_dir} "
          f"({len(retired_routes)} retired routes redirected).")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs")
    args = parser.parse_args()
    build(ROOT / args.out)


if __name__ == "__main__":
    main()

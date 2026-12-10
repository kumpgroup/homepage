"""Rebuild KUMP's static pages from its public JSON content and templates."""
import json
import os
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from sections import interior
from projects import render_projects

BASE = Path(__file__).resolve().parent.parent / "dist"
NAV = (
    ("research", "Research"), ("projects", "Projects"), ("publications", "Publications"),
    ("people", "People"), ("facilities", "The lab"), ("news", "News"), ("about", "About"),
    ("contact", "Contact"),
)
FEATURED_AREAS = ["spintronics", "photonics", "materials"]


def h(value):
    return escape(str(value or ""), quote=True)


def mark(root):
    return f'<a href="{root}" class="k-wordmark" aria-label="KUMP home"><img src="{root}assets/ui/kump.png" width="34" height="37" alt=""><strong>KUMP</strong></a>'


def nav(section, root):
    items = []
    for key, label in NAV:
        current = ' aria-current="page"' if key == section else ""
        emphasis = ' class="k-contact"' if key == "contact" else ""
        items.append(f'<a href="{root}{key}/"{current}{emphasis}>{label}</a>')
    return f"""<header class="k-head"><div class="k-wrap k-head-inner">
    <div class="k-brand-unit">{mark(root)}<a class="k-affiliation" href="https://www.ku.edu.tr/en/">Koç<br>University</a></div>
    <button type="button" class="k-menu" aria-controls="site-nav" aria-expanded="false"><span class="k-menulines" aria-hidden="true"></span>Menu</button>
    <nav class="k-nav" id="site-nav" aria-label="Primary">{''.join(items)}</nav></div></header>"""


def footer(root, settings):
    pages = " ".join(f'<a href="{root}{key}/">{label}</a>' for key, label in NAV)
    return f"""<footer class="k-foot"><div class="k-wrap">
    <div class="k-foot-main"><div>{mark(root)}<p>{h(settings['groupSubtitle'])}<br>Koç University · Istanbul, Türkiye</p></div>
    <nav class="k-footnav" aria-label="Footer">{pages}</nav></div>
    <div class="k-footline"><span>Koç University · Physics and Electrical &amp; Electronics Engineering</span>
    <a href="mailto:{h(settings['email'])}">{h(settings['email'])}</a></div></div></footer>"""


def home(data, papers):
    areas = {item["id"]: item for item in data["areas"]}
    cards = []
    for key in FEATURED_AREAS:
        area = areas[key]
        cards.append(f"""<a class="k-area" href="research/{key}/">
        <div class="k-cardpic"><img src="{h(area['image'])}" alt="" width="1040" height="520" loading="lazy"></div>
        <h3>{h(area['title'])}</h3><p>{h(area['description'])}</p></a>""")
    # Keep a representative recent title from three different subjects.
    latest = sorted((p for p in papers if p["collection"] == "journal" and p["type"] == "Journal article"),
                    key=lambda p: p["year"], reverse=True)
    highlights = []
    for label in ("Quantum materials & thin films", "Computing & engineering", "Spintronics & magnonics"):
        candidates = [p for p in latest if p["subject"] == label]
        if candidates:
            highlights.append(candidates[0])
    pub_rows = []
    for paper in highlights:
        url = paper.get("url") or "publications/?" + urlencode({"q": paper["title"]})
        pub_rows.append(f"""<article class="k-homerow"><time>{h(paper['year'])}</time><div>
        <h3><a href="{h(url)}">{h(paper['title'])}</a></h3><div class="k-byline">{h(paper['venue'])}</div></div></article>""")
    news_rows = []
    for post in data["news"][:3]:
        news_rows.append(f"""<article class="k-newsline"><time>{h(post['date'])}</time>
        <h3><a href="{h(post['url'])}">{h(post['title'])}</a></h3><span>{h(post['type'])}</span></article>""")
    return f"""
    <section class="k-homehero" aria-labelledby="hero-title"><div class="k-wrap k-herogrid"><div class="k-herocopy">
      <div class="k-eyebrow">Magnonic &amp; Photonic Devices Research Group</div>
      <h1 id="hero-title">The physics of<br><em>light and spin.</em></h1>
      <p>{h(data['settings']['heroDescription'])}</p>
      <div class="k-actions"><a class="k-pill" href="research/">Explore research</a>
      <a class="k-outline" href="publications/">Browse publications</a></div>
    </div></div>
    <figure class="k-herofig"><img src="assets/art/film-wavefield.webp" width="1254" height="1254"
      alt="A wavefield crossing the surface of a layered magnetic film." fetchpriority="high">
      <figcaption>Thin-film wavefield · Concept illustration</figcaption></figure></section>
    <section class="k-home-section"><div class="k-wrap"><div class="k-home-head">
      <h2>Research areas</h2><a class="k-inline" href="research/">All {len(data['areas'])} research areas</a></div>
      <div class="k-cards">{''.join(cards)}</div></div></section>
    <section class="k-home-section k-pubsection"><div class="k-wrap k-pubgrid"><div class="k-feature">
      <h2>Selected papers</h2><p>Explore journal articles, proceedings, talks and posters by subject or collaborator.</p>
      <a class="k-inline" href="publications/">Browse all {len(papers)} CV entries</a></div><div>{''.join(pub_rows)}</div></div></section>
    <section class="k-home-section"><div class="k-wrap"><div class="k-home-head"><h2>Lab news</h2>
      <a class="k-inline" href="news/">All news</a></div>{''.join(news_rows)}</div></section>"""


def shell(section, title, description, root, body, settings):
    local_styles = ""
    local_scripts = ""
    if section == "publications":
        local_styles = f'<link rel="stylesheet" href="{root}assets/ui/publications.css">'
        local_scripts = f'<script defer src="{root}assets/ui/publications.js"></script>'
    elif section != "home":
        local_styles = f'<link rel="stylesheet" href="{root}assets/ui/sections.css">'
        if section == "projects":
            local_styles += f'<link rel="stylesheet" href="{root}assets/ui/projects.css">'
    page_title = "KUMP · Koç University" if section == "home" else f"{title} · KUMP · Koç University"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(page_title)}</title><meta name="description" content="{h(description)}"><meta name="theme-color" content="#102e2a">
<link rel="icon" type="image/png" href="{root}assets/ui/kump.png">
<link rel="preload" href="{root}assets/fonts/Inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/ui/site.css">{local_styles}
<script defer src="{root}assets/ui/site.js"></script>{local_scripts}
<noscript><style>@media (max-width:865px){{.k-head-inner{{display:block;padding-block:12px}}.k-nav{{display:flex;flex-wrap:wrap;gap:2px 12px}}.k-nav a{{min-height:34px}}.k-menu{{display:none}}}}</style></noscript>
</head><body data-page="{section}"><a class="k-skip" href="#main">Skip to content</a>{nav(section,root)}
<main id="main" tabindex="-1">{body}</main>{footer(root,settings)}</body></html>
"""


def related_publications(papers):
    if not papers:
        return ""
    rows = []
    for paper in papers:
        rows.append(f"""<li><a href="{h(paper['url'])}">{h(paper['title'])}</a><br>
        {h(', '.join(paper['authors']))}<br><cite>{h(paper['venue'])}</cite> · {h(paper['year'])}</li>""")
    return f"""<details class="k-extra-publications"><summary>Related publications outside the numbered CV lists ({len(papers)})</summary>
    <ul>{''.join(rows)}</ul></details>"""


def main():
    def read(name):
        return json.loads((BASE / "data" / name).read_text(encoding="utf-8"))
    data, papers = read("site.json"), read("papers.json")
    data["memberProfiles"] = read("member-profiles.json")
    output = subprocess.run(
        ["node", str(BASE / "assets/ui/publications.js"), str(BASE / "data/papers.json"), str(BASE / "data/profiles.json")],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    scientific = [p for p in papers if p["collection"] == "journal"]
    conferences = sum(p["collection"] == "conference" for p in papers)
    articles = sum(p["type"] == "Journal article" for p in scientific)
    proceedings = sum(p["type"] == "Conference paper" for p in scientific)
    publication_page = f"""<header class="k-pubhead"><div class="k-wrap"><h1>Publications</h1>
    <p>The November 2026 CV lists {len(scientific)} scientific publications ({articles} journal articles and {proceedings} proceedings papers)
    and {conferences} conference contributions. Browse by subject or select a collaborator to see their shared work.</p>
    {related_publications(read("additional-papers.json"))}</div></header>{output}"""
    settings = data["settings"]
    descriptions = {
        "home": settings["aboutBody"], "research": "Research areas and methods at KUMP.",
        "projects": "Explore the group's ongoing and completed research projects, their sponsors and their research aims.",
        "people": "Meet KUMP’s principal investigator, postdoctoral researchers, research staff, graduate and undergraduate researchers, and alumni.",
        "facilities": "Laboratory and computational methods used in KUMP research.",
        "news": "Publications, projects and news from KUMP.", "about": settings["aboutBody"],
        "contact": "Contact KUMP for research enquiries and collaborations.", "publications": "Browse publications by subject and collaborator.",
        "404": "Find your way back to the KUMP website.",
    }
    pages = [("home", "", "KUMP", descriptions["home"])]
    pages.extend((key, "", label, descriptions[key]) for key, label in NAV)
    for section, field in (("research", "areas"), ("projects", "projects")):
        pages.extend((section, item["id"], item["title"], item["description"]) for item in data[field])
    pages.append(("projects", "funding", "Funding", "Sponsors, programmes and award periods for ongoing and completed research projects."))
    pages.append(("people", settings["principalInvestigator"], data["resume"]["name"] + " · Brief résumé", data["resume"]["intro"]))
    pages.append(("404", "", "Page not found", descriptions["404"]))
    for section, slug, title, description in pages:
        folder = BASE if section in {"home", "404"} else BASE / section / slug
        root = "./" if folder == BASE else "../../" if slug else "../"
        if section == "404":
            mount = os.environ.get("PAGES_BASE_PATH", "").strip("/")
            root = f"/{mount}/" if mount else "/"
        if section == "home":
            body = home(data, papers)
        elif section == "publications":
            body = publication_page
        elif section == "projects":
            body = render_projects(slug, data, root)
        else:
            body = interior(section, slug, data, root)
        folder.mkdir(exist_ok=True, parents=True)
        target = folder / ("404.html" if section == "404" else "index.html")
        target.write_text(shell(section, title, description, root, body, settings), encoding="utf-8")
    print(f"Built {len(pages)} pages.")


if __name__ == "__main__":
    main()

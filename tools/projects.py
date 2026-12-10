"""Static project and funding views for the public KUMP research catalogue."""
from html import escape
from urllib.parse import quote, urlsplit

STATUS_GROUPS = (
    ("ongoing", "Ongoing projects"),
    ("completed", "Completed projects"),
)


def h(value):
    return escape(str(value if value is not None else ""), quote=True)


def path(root, slug=""):
    return root + "projects/" + (quote(slug, safe="-") + "/" if slug else "")


def groups(projects):
    """Use the source's explicit status, including its classification of in-kind awards."""
    buckets = {key: [] for key, _ in STATUS_GROUPS}
    for project in projects:
        status = project["status"].strip().casefold()
        group = "ongoing" if status == "active" else status
        buckets[group].append(project)
    return [(key, label, buckets[key]) for key, label in STATUS_GROUPS if buckets[key]]


def funding_text(project):
    return project.get("funding") or "Amount not reported"


def support_sources(project):
    sponsor = project.get("sponsor") or project.get("funder") or ""
    programme = project.get("type") or project.get("call") or ""
    return sponsor, programme if programme != sponsor else ""


def nav(root, current):
    links = []
    for key, title in (("", "Projects"), ("funding", "Funding")):
        selected = ' aria-current="page"' if key == current else ""
        links.append(f'<a href="{h(path(root, key))}"{selected}>{title}</a>')
    return '<nav class="kp-tabs" aria-label="Project directory">' + "".join(links) + '</nav>'


def intro(title, copy, root, current):
    return f"""<header class="ks-intro kp-intro"><div class="ks-wrap">
    <h1>{h(title)}</h1><p>{h(copy)}</p></div></header>
    <div class="ks-wrap">{nav(root, current)}</div>"""


def section_links(grouped):
    if len(grouped) < 2:
        return ""
    links = [f'<a href="#{h(key)}">{h(label)} <span>({len(items)})</span></a>'
             for key, label, items in grouped]
    return '<nav class="kp-jump" aria-label="Jump to project status">' + "".join(links) + '</nav>'


def project_list_item(project, root):
    sponsor, programme = support_sources(project)
    meta = " · ".join(filter(None, (sponsor, programme, project.get("duration"))))
    title = project["title"]
    brief = project.get("description") or project.get("body") or project.get("full")
    return f"""<article class="kp-project">
    <div class="kp-project-copy"><h3><a href="{h(path(root, project['id']))}">{h(title)}</a></h3>
    {f'<p>{h(brief)}</p>' if brief and brief != title else ''}
    {f'<p class="kp-meta">{h(meta)}</p>' if meta else ''}</div>
    <dl class="kp-support"><dt>Funding</dt><dd>{h(funding_text(project))}</dd></dl>
    </article>"""


def overview(data, root):
    grouped = groups(data["projects"])
    sections = []
    for key, label, projects in grouped:
        rows = "".join(project_list_item(p, root) for p in projects)
        sections.append(f'<section class="kp-group" id="{key}" aria-labelledby="kp-{key}">'
                        f'<h2 id="kp-{key}">{label}</h2>{rows}</section>')
    return (intro("Projects", "Research funded through ongoing and completed awards, as of November 2026.", root, "") +
            '<div class="ks-wrap kp-body">' + section_links(grouped) + "".join(sections) + '</div>')


def funding_row(project, root):
    sponsor, programme = support_sources(project)
    funding_source = h(sponsor or programme or "Not reported")
    if sponsor and programme:
        funding_source += f'<small>{h(programme)}</small>'
    dates = project.get("duration")
    date_html = f'<small>{h(dates)}</small>' if dates else ''
    return f"""<tr role="row"><th scope="row" role="rowheader">
    <a href="{h(path(root, project['id']))}">{h(project['title'])}</a>{date_html}</th>
    <td role="cell" data-label="Funder and programme">{funding_source}</td>
    <td role="cell" data-label="Support">{h(funding_text(project))}</td></tr>"""


def funding_page(data, root):
    grouped = groups(data["projects"])
    sections = []
    for key, label, projects in grouped:
        rows = "".join(funding_row(p, root) for p in projects)
        sections.append(f"""<section class="kp-group kp-funding-group" id="{key}" aria-labelledby="kp-{key}">
        <h2 id="kp-{key}">{label}</h2>
        <table class="kp-table" role="table" aria-labelledby="kp-{key}"><thead role="rowgroup"><tr role="row">
        <th scope="col" role="columnheader">Project</th><th scope="col" role="columnheader">Funder and programme</th>
        <th scope="col" role="columnheader">Reported support</th></tr></thead>
        <tbody role="rowgroup">{rows}</tbody></table></section>""")
    return (intro("Funding", "Funding and in-kind support for each project, with consortium totals and Koç University allocations identified where reported.", root, "funding") +
            '<div class="ks-wrap kp-body">' + section_links(grouped) + "".join(sections) + '</div>')


def external(url, text):
    if not url:
        return ""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return ""
    return f'<a class="ks-link" href="{h(url)}">{h(text)}</a>'


def detail(project, data, root):
    title, full = project["title"], project.get("full")
    image = project.get("image") or ""
    image_html = ""
    if image.startswith("assets/") and ".." not in image:
        image_html = (f'<div class="ks-detail-art"><img class="ks-img" src="{h(root + image)}" '
                      'alt="" decoding="async"></div>')
    header = f"""<header class="ks-detail-header"><div class="ks-wrap ks-detail-grid">
        <div class="ks-detail-intro"><a href="{h(path(root))}" class="ks-link">All projects</a>
        <h1>{h(title)}</h1>{f'<p>{h(full)}</p>' if full and full != title else ''}</div>{image_html}</div></header>"""
    brief = project.get("body") or project.get("description")
    area = next((a for a in data.get("areas", []) if a["id"] == project.get("field")), None)
    field_link = (f'<a class="ks-link" href="{h(root)}research/{h(quote(area["id"], safe="-"))}/">'
                  f'{h(area["title"])}</a>') if area else ''
    source_link = external(project.get("source"), "Project record")
    links = "".join(item for item in (field_link, source_link) if item)
    sponsor, programme = support_sources(project)
    rows = (("Status", project.get("status")), ("Funder", sponsor), ("Programme", programme),
            ("Funding", funding_text(project)), ("Period", project.get("duration")),
            ("Participation", project.get("role")))
    facts = "".join(f'<div><dt>{h(k)}</dt><dd>{h(v)}</dd></div>' for k, v in rows if v)
    return header + f"""<div class="ks-wrap">{nav(root, None)}</div>
    <div class="ks-wrap ks-reading ks-body"><div class="ks-prose">
    {f'<section class="ks-text-block"><h2>Research objective</h2><p>{h(brief)}</p></section>' if brief else ''}
    {f'<div class="ks-links">{links}</div>' if links else ''}</div>
    <aside class="ks-aside"><section><h2>Project details</h2><dl class="ks-facts">{facts}</dl></section></aside></div>"""


def render_projects(slug, data, root):
    """Return the body including its own .ks wrapper for an index, funding, or project route."""
    if not slug:
        body = overview(data, root)
    elif slug == "funding":
        body = funding_page(data, root)
    else:
        project = next(p for p in data["projects"] if p["id"] == slug)
        body = detail(project, data, root)
    return '<div class="ks kp">' + body + '</div>'

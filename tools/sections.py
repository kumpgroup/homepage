"""Render public KUMP pages as complete, progressively enhanced HTML fragments."""
from html import escape
import re
import unicodedata
from urllib.parse import quote, urlencode, urlsplit

PHOTO_SOURCE = "https://ufukavrupa.org.tr/en/news/two-our-erc-principal-investigators-sedat-nizamoglu-and-mehmet-cengiz-onbasli-have-been"
RELATED_SUBJECT = {
    "spintronics": "spintronics-magnonics",
    "materials": "quantum-materials-thin-films",
    "photonics": "photonics-optoelectronics",
    "computing": "computing-engineering",
    "sensing": "biomedical-sensing-nanomedicine",
}


def h(value):
    return escape(str(value or ""), quote=True)


def ext(url, label, css="ks-link"):
    if not url or urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
        return ""
    return f'<a class="{css}" href="{h(url)}">{h(label)}</a>'


def link(url, label, css="ks-link"):
    return f'<a class="{css}" href="{h(url)}">{h(label)}</a>'


def route(root, page, slug=""):
    return root + page + "/" + (quote(str(slug), safe="-") + "/" if slug else "")


def photo(root, src, alt="", css="ks-img", eager=False):
    if not src or not src.startswith("assets/") or ".." in src:
        return ""
    return (f'<img class="{css}" src="{h(root + src)}" alt="{h(alt)}"'
            f' loading="{"eager" if eager else "lazy"}" decoding="async">')


def intro(title, copy):
    return (f'<header class="ks-intro"><div class="ks-wrap">'
            f'<h1>{h(title)}</h1><p>{h(copy)}</p></div></header>')


def br(text):
    return h(text).replace("\n", "<br>")


def tags(items):
    if not items:
        return ""
    return '<ul class="ks-tags" aria-label="Research topics">' + "".join(
        f'<li>{h(t)}</li>' for t in items if t) + '</ul>'


def para(text):
    if isinstance(text, list):
        return "".join(para(item) for item in text)
    return f'<p>{h(text)}</p>' if text else ""


def section_text(title, text):
    return f'<section class="ks-text-block"><h2>{h(title)}</h2>{para(text)}</section>' if text else ""


def inline_links(items):
    real = list(filter(None, items))
    return '<div class="ks-links">' + "".join(real) + '</div>' if real else ""


def by_id(items, identifier):
    return next((x for x in items if x.get("id") == identifier), None)


def related_index(root, area):
    url = route(root, "publications")
    # Only use a topical link when a research area maps cleanly to the catalogue.
    subject = RELATED_SUBJECT.get(area["id"])
    if subject:
        return link(url + "?" + urlencode({"subject": subject}), "Browse papers in this field")
    return link(url, "Browse publications")


def research(data, root):
    cards = []
    for area in data["areas"]:
        url = route(root, "research", area["id"])
        art = photo(root, area.get("image"))
        cards.append(f"""<article class="ks-area">
            <a href="{h(url)}">{f'<div class="ks-area-art">{art}</div>' if art else ''}
            <h2>{h(area['title'])}</h2></a>
            {para(area.get('description'))}
        </article>""")
    return intro("Research", "Explore the materials, devices, and computational methods we study at Koç University.") + (
        '<div class="ks-wrap ks-area-grid ks-body">' + "".join(cards) + '</div>')


def detail_header(root, parent, title, desc, src):
    image = photo(root, src, "", eager=True)
    breadcrumb = link(route(root, parent), "All research areas" if parent == "research" else "All projects")
    return f"""<header class="ks-detail-header"><div class="ks-wrap ks-detail-grid">
        <div class="ks-detail-intro">{breadcrumb}<h1>{h(title)}</h1>{para(desc)}</div>
        {f'<div class="ks-detail-art">{image}</div>' if image else ''}
    </div></header>"""


def research_detail(area, data, root):
    pids = area.get("projects") or ([area["project"]] if area.get("project") else [])
    if isinstance(pids, str):
        pids = [pids]
    projects = [p for p in data["projects"] if p["id"] in pids or p.get("field") == area["id"]]
    project_links = [link(route(root, "projects", p["id"]), p["title"]) for p in projects]
    side = (f'<section><h2>Related projects</h2>{inline_links(project_links)}</section>' if projects else "")
    side += f'<section><h2>Explore the literature</h2>{related_index(root, area)}</section>'
    if area.get("source"):
        side += f'<section><h2>Source</h2>{ext(area["source"], "Research reference")}</section>'
    return detail_header(root, "research", area["title"], area.get("description"), area.get("image")) + f"""
    <div class="ks-wrap ks-reading ks-body"><div class="ks-prose">
        {section_text(area.get("question") or "Research focus", area.get("body"))}
        {section_text("Methods", area.get("methods"))}{tags(area.get("tags"))}
    </div><aside class="ks-aside">{side}</aside></div>"""


def faculty(data):
    settings = data["settings"]
    return (by_id(data.get("people", []), settings.get("principalInvestigator")) or
            next((p for p in data.get("people", []) if p.get("role") == "pi"), {}))


def person_id(group, name):
    normalized = unicodedata.normalize("NFKD", name.casefold().replace("ı", "i"))
    ascii_name = normalized.encode("ascii", "ignore").decode()
    return group + "-" + re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")


def social_links(profile):
    return [ext(profile.get("linkedin"), "LinkedIn"), ext(profile.get("github"), "GitHub")]


def member_portrait(root, name, portrait, featured=False):
    if not portrait:
        return ""
    image = photo(root, portrait.get("path"), name, "ks-member-photo", eager=featured)
    if not image:
        return ""
    credit = portrait.get("credit") or "Photograph source"
    source = ext(portrait.get("source"), credit) or h(portrait.get("credit"))
    license_name = portrait.get("license")
    license_link = ext(portrait.get("licenseUrl"), license_name) if license_name else ""
    credits = " · ".join(filter(None, [source, license_link or h(license_name)]))
    caption = f"<figcaption>{credits}</figcaption>" if credits else ""
    return f'<figure class="ks-member-portrait">{image}{caption}</figure>'


def group_rows(group, label, records, related, current_topics, member_profiles, root):
    if not records:
        return ""
    rows = []
    for item in records:
        name = item["name"]
        profile = member_profiles.get(name, {})
        position = item.get("role") or item.get("degree")
        category = " · ".join(filter(None, (position, item.get("program"), item.get("institution"))))
        appointment = item.get("currentPosition")
        appointment_html = ""
        if appointment:
            title = appointment["title"] + " · " + appointment["institution"]
            job = ext(appointment.get("source"), title) or h(title)
            credit = f' <small>({h(appointment["credit"])})</small>' if appointment.get("credit") else ""
            appointment_html = f'<p class="ks-appointment"><strong>Current position</strong> {job}{credit}</p>'
            if category.casefold() == title.casefold():
                category = ""
        extra = current_topics.get(name, {}) if group == "students" else {}
        topic = str(item.get("topic") or "").strip()
        thesis = str(extra.get("topic") or "").strip()
        if thesis and thesis.casefold() != topic.casefold():
            topic = (topic.rstrip(".") + ". " if topic else "") + thesis
        note = item.get("note") or ""
        coadvisor = item.get("coadvisor") or extra.get("coadvisor")
        if coadvisor:
            note = " ".join(x for x in (note, "Co-advised by " + coadvisor.rstrip(".") + ".") if x)
        source = item.get("source") or item.get("url")
        cross = ""
        if name in related:
            target_group, target_text = related[name]
            cross = link("#" + person_id(target_group, name), target_text)
        research = item.get("researchProfile", {})
        email = item.get("email")
        contacts = inline_links([
            link("mailto:" + email, email) if email else "",
            *social_links(profile),
            ext(research.get("url"), research.get("label")),
        ])
        foot = inline_links([cross, ext(source, "Thesis record")])
        membership = f'<span class="ks-member-degree">{h(category)}</span>' if category else ""
        date = f'<p class="ks-member-period">{h(item["period"])}</p>' if item.get("period") else ""
        rows.append(f"""<li id="{h(person_id(group, name))}" class="ks-member-row">
            <div><h3>{h(name)}</h3>{membership}{date}{contacts}{member_portrait(root, name, profile.get("portrait"))}</div>
            <div class="ks-member-topic">{appointment_html}{para(item.get('bio') or topic)}{f'<p class="ks-member-note">{h(note)}</p>' if note else ''}{foot}</div>
        </li>""")
    summary = ""
    if group == "theses":
        degrees = []
        for degree, label_name in (("PhD", "PhD theses"), ("MSc", "master’s theses")):
            matches = [record for record in records if record.get("degree") == degree]
            if matches:
                cosupervised = sum(bool(record.get("coadvisor")) for record in matches)
                detail = f" ({cosupervised} co-supervised)" if cosupervised else ""
                degrees.append(f"{len(matches)} {label_name}{detail}")
        if degrees:
            summary = '<p class="ks-thesis-summary">' + h(" and ".join(degrees)) + '.</p>'
    return f'<section class="ks-roster-section" id="{group}" aria-labelledby="{group}-title"><h2 id="{group}-title">{h(label)}</h2>{summary}<ul>{"".join(rows)}</ul></section>'


def people(data, root):
    pi = faculty(data)
    title = pi["name"]
    member_profiles = data["memberProfiles"]
    profile = member_profiles.get(title, {})
    portrait = member_portrait(root, title, profile.get("portrait"), featured=True)
    settings = data["settings"]
    resume_link = link(route(root, "people", pi["id"]), "Brief résumé", "ks-resume-btn")
    profiles = inline_links([resume_link, ext(pi.get("website") or settings.get("profile"), "University profile"),
                             *social_links(profile)])
    roster = data["roster"]
    current_students = roster["currentStudents"]
    current_names = {r["name"] for r in current_students}
    current_topics = {r["name"]: r for r in roster["supervisedTheses"]
                      if r["name"] in current_names and r.get("status") == "current"}
    completed = [r for r in roster["supervisedTheses"] if r.get("status") != "current"]
    current_fellows = [r for r in roster["postdocs"] if r.get("status") == "current"]
    former_fellows = [r for r in roster["postdocs"] if r.get("status") == "former"]
    thesis_links = {r["name"]: ("theses", "Supervised thesis") for r in completed}
    research_staff = roster.get("researchStaff", [])
    current_roles = {r["name"]: ("postdocs", "Current postdoctoral role") for r in current_fellows}
    current_roles.update({r["name"]: ("staff", "Current research staff role") for r in research_staff})
    groups = [
        ("postdocs", "Current postdoctoral researchers", current_fellows, thesis_links),
        ("staff", "Research staff", research_staff, thesis_links),
        ("students", "Current graduate students", current_students, {}),
        ("undergraduates", "Undergraduate researchers", roster.get("undergraduates", []), {}),
        ("theses", "Graduate alumni & supervised theses", completed, current_roles),
        ("former-postdocs", "Former postdoctoral researchers", former_fellows, {}),
    ]
    available = [row for row in groups if row[2]]
    index_links = "".join(f'<li>{link("#" + key, label, "ks-index-link")}</li>' for key, label, _, _ in available)
    sections = "".join(group_rows(key, label, group, refs, current_topics, member_profiles, root)
                       for key, label, group, refs in available)
    return intro("People", "Meet the researchers and students working with Assoc. Prof. Dr. Mehmet Cengiz Onbaşlı, and explore graduate theses and alumni of KUMP.") + f"""
    <div class="ks-wrap ks-body ks-directory">
    <article class="ks-person ks-person-compact">{portrait}
    <div class="ks-person-copy"><p class="ks-meta">Principal investigator</p><h2>{h(title)}</h2>
    {para(pi.get('bio'))}{profiles}</div></article>
    <div class="ks-directory-grid"><nav class="ks-team-index" aria-label="People directory">
    <h2>Directory</h2><ul>{index_links}</ul>
    {link(route(root, 'publications'), 'Publications & collaborators')}</nav>
    <div class="ks-directory-content">{sections}</div></div></div>"""


def resume(data, root):
    cv = data["resume"]
    pi = faculty(data)
    blocks = []
    for section in cv["sections"]:
        rows = []
        for entry in section["items"]:
            label = h(entry.get("label"))
            detail = para(entry.get("detail"))
            period = h(entry.get("period"))
            rows.append(f'<li><div><h3>{label}</h3>{detail}</div>{f"<span>{period}</span>" if period else ""}</li>')
        if rows:
            blocks.append(f'<section class="ks-resume-block"><h2>{h(section["heading"])}</h2><ul>{"".join(rows)}</ul></section>')
    profile = data["memberProfiles"].get(pi["name"], {})
    links = inline_links([ext(x["url"], x["label"]) for x in cv.get("links", [])] + social_links(profile))
    return f"""<header class="ks-resume-head"><div class="ks-wrap">
    {link(route(root, 'people'), 'People directory')}
    <div class="ks-resume-lead"><div><p class="ks-meta">Brief résumé</p><h1>{h(cv.get('name') or pi['name'])}</h1>
    {para(cv.get('title'))}</div></div></div></header>
    <div class="ks-wrap ks-body ks-resume-body"><aside class="ks-resume-overview">
    {photo(root, pi.get('image'), pi['name'] + ' in the laboratory', eager=True)}
    {ext(PHOTO_SOURCE, 'Photograph source · Horizon Europe Türkiye')}
    {para(cv.get('intro'))}{links}</aside><div class="ks-cv-sections">{''.join(blocks)}</div></div>"""


def facilities(data, root):
    items = []
    for f in data["facilities"]:
        items.append(f"""<article class="ks-facility"><h2>{h(f["title"])}</h2>
        <div>{para(f.get("body") or f.get("description"))}
        {ext(f.get('source'), 'Method reference')}</div></article>""")
    s = data["settings"]
    return intro("The lab", "Explore the experimental and computational techniques that connect material growth, physical measurements, and device design.") + f"""
    <div class="ks-wrap ks-body"><div class="ks-facility-list">{''.join(items)}</div>
    <div class="ks-band"><div><h2>Laboratory enquiries</h2><p>Contact KUMP to discuss a method or potential collaboration.</p></div>
    {inline_links([link(route(root, 'contact'), 'Contact KUMP'), ext(s.get('labProfile'), 'University laboratory profile')])}</div></div>"""


def news(data, root):
    entries = []
    for n in data["news"]:
        label = n.get("type") or ""
        t = n.get("title") or ""
        entries.append(f"""<article class="ks-news-item">
            <div class="ks-news-date">{h(n.get('date') or n.get('year'))}</div>
            <div><p class="ks-meta">{h(label)}</p><h2>{ext(n.get('url'), t, 'ks-title-link') or h(t)}</h2>
            {para(n.get('description'))}</div></article>""")
    return intro("News", "Project announcements and research highlights from KUMP.") + (
        '<div class="ks-wrap ks-news-list ks-body">' + "".join(entries) + '</div>')


def about(data, root):
    s = data["settings"]
    pi = faculty(data)
    group_name = s.get("groupSubtitle") or "Magnonic and Photonic Devices Research Group"
    teaching = "".join(
        f'<li><span>{h(t.get("code"))}</span>{h(t.get("title"))}</li>'
        for t in data.get("teaching", []) if t.get("title"))
    teach = (f'<section class="ks-text-block"><h2>Selected courses</h2><ul class="ks-courses">{teaching}</ul></section>'
             if teaching else "")
    return intro("About KUMP", group_name + " at Koç University in Istanbul.") + f"""
    <div class="ks-wrap ks-reading ks-body"><div class="ks-prose">
    {section_text('The group', s.get('aboutBody') or s.get('introBody'))}
    {inline_links([link(route(root, 'research'), 'Research areas'), link(route(root, 'facilities'), 'Laboratory methods')])}
    {teach}</div><aside class="ks-aside">
    <section><h2>Based at</h2><p>{h(s.get('university'))}<br>{h(s.get('departmentLine'))}</p>
    {ext(s.get('labProfile'), 'University laboratory profile')}</section>
    <section><h2>Principal investigator</h2>{link(route(root, 'people', pi['id']), pi.get('name', 'Faculty profile'))}</section>
    </aside></div>"""


def contact(data, root):
    s = data["settings"]
    email = s.get("email")
    mailbox = link("mailto:" + email, email, "ks-mail") if email else ""
    opps = []
    for o in data.get("opportunities", []):
        call = o.get("url")
        if call and call.startswith("mailto:"):
            official = link(call, "Email the group")
        else:
            official = ext(call, "Further information")
        opps.append(f'<article><h3>{h(o["title"])}</h3>{para(o.get("body") or o.get("description"))}{official}</article>')
    return intro("Contact & opportunities", "Get in touch about research at KUMP, graduate study, or a collaboration.") + f"""
    <div class="ks-wrap ks-body"><div class="ks-contact-tiles"><section class="ks-contact-mail"><h2>Contact the group</h2>
    {mailbox}<p>{h(faculty(data).get('name'))}<br>{h(s.get('university'))}</p></section>
    <section class="ks-contact-location"><h2>Visit</h2><address>{br(s.get('address'))}</address>
    {ext(s.get('mapUrl'), 'Campus map')}</section></div>
    {f'<section class="ks-opps"><h2>Research opportunities</h2><div>{"".join(opps)}</div></section>' if opps else ''}
    </div>"""


def interior(page, slug, data, root):
    """Return main contents. Caller supplies the document head, navigation and footer."""
    views = {"research": research, "people": people,
             "facilities": facilities, "news": news, "about": about,
             "contact": contact, "join": contact}
    html = ""
    if slug and page == "research":
        item = by_id(data["areas"], slug)
        if item:
            html = research_detail(item, data, root)
    elif page == "people" and slug:
        if slug == faculty(data).get("id"):
            html = resume(data, root)
    elif page in views:
        html = views[page](data, root)
    if not html:
        html = (intro("Page not found", "This address does not point to a page in the KUMP website.") +
                '<div class="ks-wrap ks-body">' + inline_links([link(root, "KUMP home"), link(route(root, "research"), "Explore research")]) + '</div>')
    return '<div class="ks">' + html + '</div>'

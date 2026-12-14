#!/usr/bin/env python3
"""Bygger den statiska sajten till ./public. Kräver bara Python 3.8+.

    python3 build.py
"""
import datetime
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "public"
sys.path.insert(0, str(SRC))

from content import ABOUT, CONTACT, HOME, MENU_ORDER, SERVICES, SITE  # noqa: E402

ICONS = json.loads((SRC / "icons.json").read_text(encoding="utf-8"))
ICONS["fas-envelope"] = {
    "viewBox": "0 0 512 512",
    "body": '<path d="M502.3 190.8c3.9-3.1 9.7-.2 9.7 4.7V400c0 26.5-21.5 48-48 48H48c-26.5 0-48-21.5-48-48V195.6c0-5 5.7-7.8 9.7-4.7 22.4 17.4 52.1 39.5 154.1 113.6 21.1 15.4 56.7 47.8 92.2 47.6 35.7.3 72-32.8 92.3-47.6 102-74.1 131.6-96.3 154-113.7zM256 320c23.2.4 56.6-29 73.4-41.2 132.7-96.3 142.8-104.7 173.4-128.7 5.8-4.5 9.2-11.5 9.2-18.9v-19c0-26.5-21.5-48-48-48H48C21.5 64 0 85.5 0 112v19c0 7.4 3.4 14.3 9.2 18.9 30.6 23.9 40.7 32.4 173.4 128.7 16.8 12.2 50.2 41.8 73.4 41.4z"></path>',
}
ICONS["fas-chevron-down"] = {
    "viewBox": "0 0 448 512",
    "body": '<path d="M207.029 381.476L12.686 187.132c-9.373-9.373-9.373-24.569 0-33.941l22.667-22.667c9.357-9.357 24.522-9.375 33.901-.04L224 284.505l154.745-154.021c9.379-9.335 24.544-9.317 33.901.04l22.667 22.667c9.373 9.373 9.373 24.569 0 33.941L240.971 381.476c-9.373 9.372-24.569 9.372-33.942 0z"></path>',
}

TODAY = datetime.date.today().isoformat()
YEAR = datetime.date.today().year
e = html.escape


def icon(name, cls="icon"):
    data = ICONS[name]
    body = data["body"]
    if "<path" in body and "fill=" not in body:
        body = body.replace("<path", '<path fill="currentColor"')
    return f'<svg class="{cls}" viewBox="{data["viewBox"]}" aria-hidden="true" focusable="false">{body}</svg>'


def url(path):
    return SITE["url"] + path


def by_group(group):
    slugs = {s["slug"]: s for s in SERVICES}
    return [slugs[slug] for slug in MENU_ORDER[group]]


# ---------------------------------------------------------------- schema.org

BUSINESS_ID = url("/#foretag")


def business_schema():
    return {
        "@type": "LocalBusiness",
        "@id": BUSINESS_ID,
        "name": SITE["name"],
        "legalName": SITE["legal_name"],
        "alternateName": "Sane Fastighets Service",
        "description": HOME["lead"],
        "url": url("/"),
        "logo": url("/assets/icon-512.png"),
        "image": url("/assets/img/kontorsstadning-helsingborg.jpg"),
        "telephone": SITE["phone_intl"],
        "email": SITE["email"],
        "foundingDate": SITE["founded"],
        "taxID": SITE["org_nr"],
        "priceRange": "$$",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": SITE["street"],
            "addressLocality": SITE["city"],
            "addressRegion": SITE["region"],
            "addressCountry": "SE",
        },
        "areaServed": {"@type": "City", "name": "Helsingborg"},
        "sameAs": [SITE["allabolag"]],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Städ- och fastighetstjänster",
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "url": url(f"/{s['slug']}/")}}
                for s in SERVICES
            ],
        },
    }


def breadcrumb_schema(items):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": url(path)}
            for i, (name, path) in enumerate(items)
        ],
    }


def service_schema(s):
    data = {
        "@type": "Service",
        "@id": url(f"/{s['slug']}/#tjanst"),
        "name": f"{s['name']} i Helsingborg",
        "serviceType": s["name"],
        "description": s["card"],
        "url": url(f"/{s['slug']}/"),
        "provider": {"@id": BUSINESS_ID},
        "areaServed": {"@type": "City", "name": "Helsingborg"},
    }
    if s.get("price_value"):
        data["offers"] = {
            "@type": "Offer",
            "priceCurrency": "SEK",
            "priceSpecification": {
                "@type": "UnitPriceSpecification",
                "price": s["price_value"],
                "priceCurrency": "SEK",
                "unitText": s.get("price_unit", "timme"),
                "valueAddedTaxIncluded": not s.get("price_ex_vat", False),
            },
        }
    return data


def jsonld(graph):
    data = {"@context": "https://schema.org", "@graph": graph}
    text = json.dumps(data, ensure_ascii=False, indent=None).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


# ---------------------------------------------------------------- layout

def head(title, description, path, graph, page_class, robots="index, follow", og_image="/assets/img/kontorsstadning-helsingborg.jpg"):
    canonical = url(path)
    return f"""<!doctype html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:locale" content="sv_SE">
<meta property="og:site_name" content="{e(SITE['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{url(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1b2636">
<meta name="geo.region" content="SE-M">
<meta name="geo.placename" content="Helsingborg">
<link rel="icon" href="/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/jost-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/style.css?v={TODAY}">
<script>document.documentElement.classList.add('js')</script>
{jsonld(graph)}
</head>
<body class="{page_class}">
<a class="skip-link" href="#innehall">Hoppa till innehåll</a>
{header(path)}
<main id="innehall">
"""


def nav_dropdown(label, group, path):
    items = ""
    for s in by_group(group):
        href = f"/{s['slug']}/"
        cur = ' aria-current="page"' if path == href else ""
        items += f'<li><a href="{href}"{cur}>{e(s["name"])}</a></li>'
    menu_id = f"meny-{group}"
    return f"""<li class="has-sub">
<button class="sub-toggle" aria-expanded="false" aria-controls="{menu_id}">{label}{icon("fas-chevron-down", "chev")}</button>
<ul class="sub" id="{menu_id}">{items}</ul>
</li>"""


def header(path):
    def link(href, label):
        cur = ' aria-current="page"' if path == href else ""
        return f'<li><a href="{href}"{cur}>{label}</a></li>'

    return f"""<header class="site-header">
<div class="container header-inner">
<a class="brand" href="/" aria-label="Sane Service AB – till startsidan">
<img src="/assets/img/sane-service-logotyp-96.png" width="47" height="48" alt="">
<span>Sane Service AB</span>
</a>
<button class="nav-toggle" aria-expanded="false" aria-controls="huvudmeny"><span class="sr-only">Meny</span><span class="bars" aria-hidden="true"></span></button>
<nav class="main-nav" id="huvudmeny" aria-label="Huvudmeny">
<ul>
{link("/", "Hem")}
{nav_dropdown("Privatperson", "privat", path)}
{nav_dropdown("Företag", "foretag", path)}
{link("/om-oss/", "Om oss")}
{link("/kontakta-oss/", "Kontakta oss")}
<li class="nav-cta"><a class="btn btn-white" href="{SITE['phone_href']}">{icon("fas-phone-alt")} {SITE['phone']}</a></li>
</ul>
</nav>
</div>
</header>"""


def footer():
    def col(title, group):
        links = "".join(f'<li><a href="/{s["slug"]}/">{e(s["name"])}</a></li>' for s in by_group(group))
        return f'<div><h2 class="footer-title">{title}</h2><ul>{links}</ul></div>'

    return f"""</main>
<footer class="site-footer">
<div class="container footer-grid">
<div class="footer-about">
<a class="brand" href="/"><img src="/assets/img/sane-service-logotyp-96.png" width="47" height="48" alt="" loading="lazy"><span>Sane Service AB</span></a>
<p>{e(HOME['lead'])}</p>
<address>
<a href="{SITE['phone_href']}">{icon("fas-phone-alt")} {SITE['phone_display']}</a>
<a href="mailto:{SITE['email']}">{icon("fas-envelope")} {SITE['email']}</a>
<span>{icon("fas-map-marker-alt")} {SITE['street']}, {SITE['city']}</span>
<a href="{SITE['allabolag']}" rel="noopener" target="_blank">{icon("fas-building")} Org.nr: {SITE['org_nr']}</a>
</address>
</div>
{col("Privatperson", "privat")}
{col("Företag", "foretag")}
<div><h2 class="footer-title">Sane Service</h2><ul><li><a href="/">Hem</a></li><li><a href="/om-oss/">Om oss</a></li><li><a href="/kontakta-oss/">Kontakta oss</a></li></ul></div>
</div>
<div class="container footer-bottom"><p>© {YEAR} {SITE['legal_name']}. Alla rättigheter reserverade</p></div>
</footer>
<script src="/assets/js/main.js?v={TODAY}" defer></script>
</body>
</html>
"""


def contact_form(audience, service_name=None):
    du = audience == "du"
    heading = "Vill du bli kontaktad?" if du else "Vill ni bli kontaktade?"
    lead = f"Fyll i formuläret så kontaktar vi {'dig' if du else 'er'} inom 24h."
    subject = f"Ny förfrågan – {service_name or 'Kontakt'} (saneab.se)"
    service_field = f'<input type="hidden" name="Tjänst" value="{e(service_name)}">' if service_name else ""
    company_field = "" if du else """
<label class="field"><span>Företag</span><input type="text" name="Företag" autocomplete="organization"></label>"""
    return f"""<section class="section contact-section" id="kontakt" aria-labelledby="kontakt-rubrik">
<div class="container narrow center reveal">
<h2 id="kontakt-rubrik" class="h-lg">{heading}</h2>
<p>Eller <a class="call-link" href="{SITE['phone_href']}">ring oss direkt</a></p>
<p>{lead}</p>
<form class="contact-form" action="https://formsubmit.co/{SITE['email']}" method="POST" data-endpoint="{SITE['form_endpoint']}">
<input type="hidden" name="_subject" value="{e(subject)}">
<input type="hidden" name="_template" value="table">
<input type="hidden" name="_captcha" value="false">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
{service_field}
<div class="form-grid">
<label class="field"><span>Namn *</span><input type="text" name="Namn" autocomplete="name" required></label>{company_field}
<label class="field"><span>Telefon *</span><input type="tel" name="Telefon" autocomplete="tel" required></label>
<label class="field"><span>E-post *</span><input type="email" name="E-post" autocomplete="email" required></label>
<label class="field{'' if du else ' field-full'}"><span>Adress / ort</span><input type="text" name="Adress" autocomplete="street-address"></label>
<label class="field field-full"><span>Meddelande</span><textarea name="Meddelande" rows="4"></textarea></label>
</div>
<button type="submit" class="btn btn-white">Skicka</button>
<p class="form-status" role="status" aria-live="polite"></p>
</form>
</div>
</section>"""


def usp_list(usps):
    if not usps:
        return ""
    items = "".join(f"<li>{icon(i)}<span>{e(t)}</span></li>" for i, t in usps)
    return f'<ul class="usp-list">{items}</ul>'


def pill(href, label, icon_name, extra=""):
    return f'<a class="btn btn-pill{extra}" href="{href}">{icon(icon_name)}<span>{label}</span></a>'


def figure(img, eager=False):
    src, w, h, alt = img
    loading = "eager" if eager else "lazy"
    return f'<figure class="content-img"><img src="/assets/img/{src}" width="{w}" height="{h}" alt="{e(alt)}" loading="{loading}" decoding="async"></figure>'


# ---------------------------------------------------------------- pages

def service_card(s, foretag=False):
    title = s.get("card_title", s["name"])
    text = s.get("card_foretag") if foretag and s.get("card_foretag") else s["card"]
    ic = s.get("icon_foretag") if foretag and s.get("icon_foretag") else s["icon"]
    return f"""<article class="card reveal">
<a class="card-link" href="/{s['slug']}/">
<span class="card-icon">{icon(ic)}</span>
<h3>{e(title)}</h3>
<p>{e(text)}</p>
</a>
</article>"""


def card_rows(services, foretag=False):
    rows = [services[:4], services[4:]]
    return "".join(
        f'<div class="card-row cols-{len(r)}">{"".join(service_card(s, foretag) for s in r)}</div>' for r in rows if r
    )


def page_home():
    graph = [
        {
            "@type": "WebSite",
            "@id": url("/#webbplats"),
            "url": url("/"),
            "name": SITE["name"],
            "inLanguage": "sv-SE",
            "publisher": {"@id": BUSINESS_ID},
        },
        business_schema(),
        {"@type": "WebPage", "@id": url("/#webbsida"), "url": url("/"), "name": HOME["title"],
         "isPartOf": {"@id": url("/#webbplats")}, "about": {"@id": BUSINESS_ID}, "inLanguage": "sv-SE"},
    ]
    bullets = "".join(f"<li>{icon(i)}<span>{t}</span></li>" for i, t in HOME["bullets"])
    stats = "".join(
        f'<div class="stat"><span class="stat-num"><span class="count" data-to="{n}">{n}</span>{suf}</span><span class="stat-label">{label}</span></div>'
        for n, suf, label in HOME["stats"]
    )
    privat = by_group("privat")
    foretag = by_group("foretag")
    body = f"""<section class="hero home-hero">
<div class="container hero-grid">
<div class="hero-text">
<h1 class="h-xl">{HOME['heading']}</h1>
<p class="hero-lead">{HOME['lead']}</p>
<ul class="hero-bullets">{bullets}</ul>
<p class="hero-tagline">{HOME['tagline']}</p>
<div class="stats">{stats}</div>
<a class="btn btn-white btn-caps" href="#tjanster">Våra tjänster</a>
</div>
<div class="hero-logo">
<img src="/assets/img/sane-service-logotyp.png" width="586" height="600" alt="Sane Service AB logotyp – hus och löv" fetchpriority="high">
</div>
</div>
</section>
<section class="section services" id="tjanster" aria-labelledby="privat-rubrik">
<div class="container">
<header class="section-head reveal"><h2 id="privat-rubrik" class="h-xxl">Våra tjänster</h2><p>För privatpersoner</p></header>
{card_rows(privat)}
</div>
</section>
<section class="section services" aria-labelledby="foretag-rubrik">
<div class="container">
<header class="section-head reveal"><h2 id="foretag-rubrik" class="h-xxl">Våra tjänster</h2><p>För företag</p></header>
{card_rows(foretag, foretag=True)}
</div>
</section>"""
    return head(HOME["title"], HOME["description"], "/", graph, "page-home") + body + footer()


def ingar_block(s):
    sections = s.get("sections") or []
    if not sections:
        return ""
    parts = []
    if s.get("why"):
        w = s["why"]
        items = "".join(f"<li>{e(i)}</li>" for i in w["items"])
        parts.append(f'<h2 class="h-md">{e(w["heading"])}</h2><p>{e(w["text"])}</p><ul class="check-list">{items}</ul>')
    parts.append(f'<h2 class="h-md" id="ingar-rubrik">Vad ingår i {e(s["name"])}?</h2>')
    images_done = False
    for heading, items in sections:
        if heading == "__images__":
            parts.append('<div class="img-row">' + "".join(figure(i) for i in s.get("images", [])) + "</div>")
            images_done = True
            continue
        if heading:
            parts.append(f'<h3 class="h-sm">{e(heading)}</h3>')
        parts.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>")
    parts.append(f'<p class="center">{pill("#kontakt", "Kontakta oss nu!", "far-arrow-alt-circle-up")}</p>')
    if s.get("images") and not images_done:
        parts.append("".join(figure(i) for i in s["images"]))
    return f"""<section class="section ingar" id="ingar" aria-labelledby="ingar-rubrik">
<div class="container narrow prose reveal">
{''.join(parts)}
</div>
</section>"""


def page_service(s):
    path = f"/{s['slug']}/"
    group_label = {"privat": "Privatperson", "foretag": "Företag", "both": "Privatperson & företag"}[s["group"]]
    graph = [
        business_schema(),
        service_schema(s),
        {"@type": "WebPage", "@id": url(path + "#webbsida"), "url": url(path), "name": s["title"],
         "description": s["description"], "inLanguage": "sv-SE", "mainEntity": {"@id": url(path + "#tjanst")}},
        breadcrumb_schema([("Hem", "/"), (s["name"], path)]),
    ]

    if s.get("layout") == "akut":
        body = f"""<section class="hero service-hero">
<div class="container narrow center">
<h1 class="h-xl">{e(s['name'])} <span class="h1-sub">i Helsingborg</span></h1>
<p class="service-lead">{e(s['card'])}</p>
<h2 class="h-lg akut-call">RING OSS GENAST!</h2>
<p><a class="phone-big" href="{SITE['phone_href']}">{icon("fas-phone-alt")} {SITE['phone']}</a></p>
</div>
</section>"""
        return head(s["title"], s["description"], path, graph, "page-service") + body + footer()

    has_ingar = bool(s.get("sections"))
    price = f'<p class="price">{e(s["price"])}</p>' if s.get("price") else ""
    ingar_btn = f'<p>{pill("#ingar", "Läs mer om vad som ingår.", "fas-info-circle", " btn-sm")}</p>' if has_ingar else ""
    body = f"""<section class="hero service-hero">
<div class="container narrow center">
<p class="eyebrow">{group_label}</p>
<h1 class="h-xl">{e(s['name'])} <span class="h1-sub">i Helsingborg</span></h1>
{price}
{usp_list(s.get('usps'))}
<p class="service-lead">{e(s['card'])}</p>
{ingar_btn}
</div>
</section>
{contact_form(s['audience'], s['name'])}
{ingar_block(s)}"""
    return head(s["title"], s["description"], path, graph, "page-service") + body + footer()


def page_about():
    path = "/om-oss/"
    graph = [
        business_schema(),
        {"@type": "AboutPage", "@id": url(path + "#webbsida"), "url": url(path), "name": ABOUT["title"],
         "description": ABOUT["description"], "inLanguage": "sv-SE", "about": {"@id": BUSINESS_ID}},
        breadcrumb_schema([("Hem", "/"), ("Om oss", path)]),
    ]
    paras = "".join(f"<p>{e(p)}</p>" for p in ABOUT["paragraphs"])
    body = f"""<section class="hero service-hero">
<div class="container narrow center">
<h1 class="h-xl">Om oss</h1>
<p class="price">{ABOUT['subtitle']}</p>
</div>
</section>
<section class="section">
<div class="container about-grid">
<div class="prose reveal">{paras}</div>
<div class="reveal">{figure(ABOUT['image'])}</div>
</div>
</section>
<section class="section cta">
<div class="container narrow center reveal">
<h2 class="h-lg">Har du fler frågor?</h2>
<p>Tveka inte att kontakta oss!</p>
<a class="btn btn-white btn-caps" href="/kontakta-oss/">Kontakta oss!</a>
</div>
</section>"""
    return head(ABOUT["title"], ABOUT["description"], path, graph, "page-about") + body + footer()


def page_contact():
    path = "/kontakta-oss/"
    graph = [
        business_schema(),
        {"@type": "ContactPage", "@id": url(path + "#webbsida"), "url": url(path), "name": CONTACT["title"],
         "description": CONTACT["description"], "inLanguage": "sv-SE", "about": {"@id": BUSINESS_ID}},
        breadcrumb_schema([("Hem", "/"), ("Kontakta oss", path)]),
    ]
    info = f"""<ul class="contact-list">
<li><a href="mailto:{SITE['email']}">{icon("fas-envelope")}<span>E-mail: {SITE['email']}</span></a></li>
<li><span class="row">{icon("fas-map-marker-alt")}<span>Adress: {SITE['street']} i {SITE['city']}</span></span></li>
<li><a href="{SITE['allabolag']}" rel="noopener" target="_blank">{icon("fas-building")}<span>Org.nr: {SITE['org_nr']}</span></a></li>
<li><a href="{SITE['phone_href']}">{icon("fas-phone-alt")}<span>Telefon: {SITE['phone_display']}</span></a></li>
</ul>"""
    body = f"""<section class="hero service-hero">
<div class="container narrow center">
<h1 class="h-xl">Kontakta oss</h1>
{info}
</div>
</section>
{contact_form("du")}"""
    return head(CONTACT["title"], CONTACT["description"], path, graph, "page-contact") + body + footer()


def page_404():
    body = """<section class="hero service-hero">
<div class="container narrow center">
<h1 class="h-xl">Sidan hittades inte</h1>
<p class="service-lead">Sidan du letar efter finns inte längre. Här hittar du våra tjänster:</p>
<p><a class="btn btn-white btn-caps" href="/#tjanster">Våra tjänster</a></p>
</div>
</section>"""
    return head("Sidan hittades inte | Sane Service AB", "Sidan kunde inte hittas.", "/404.html", [business_schema()],
                "page-404", robots="noindex, follow") + body + footer()


# ---------------------------------------------------------------- output

def write(path, text):
    target = OUT / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def sitemap(paths):
    entries = "".join(
        f"<url><loc>{url(p)}</loc><lastmod>{TODAY}</lastmod><priority>{'1.0' if p == '/' else '0.8'}</priority></url>\n"
        for p in paths
    )
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n'


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    for name in ("robots.txt", ".htaccess", "site.webmanifest"):
        shutil.copy(SRC / name, OUT / name)

    paths = ["/"]
    write("/", page_home())
    for s in SERVICES:
        p = f"/{s['slug']}/"
        write(p, page_service(s))
        paths.append(p)
    write("/om-oss/", page_about())
    write("/kontakta-oss/", page_contact())
    paths += ["/om-oss/", "/kontakta-oss/"]
    write("/404.html", page_404())
    (OUT / "sitemap.xml").write_text(sitemap(paths), encoding="utf-8")
    print(f"Byggde {len(paths)} sidor till {OUT}")


if __name__ == "__main__":
    main()

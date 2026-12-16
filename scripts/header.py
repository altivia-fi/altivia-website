#!/usr/bin/env python3
"""The site header, defined once and written into every main-site page.

Edit the menu here, never in the pages, then run:

    python3 scripts/header.py           # rewrite the header in every page
    python3 scripts/header.py --check   # exit 1 if any page is out of date

Each page holds the generated header between the HEADER_START and HEADER_END
comments. It also makes sure every page loads assets/header.css, which holds
the header's styles and colours, so the header looks the same on pages with
another stylesheet (the app pages and 404.html use assets/site.css).
"""

import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The Services dropdown: columns of (key, label, link, one-line description,
# "New" badge), each language listed separately. Keys match PAGES below.
SERVICES = {
    "en": {
        "label": "Services",
        "all": ("All services and prices", "/services/"),
        "columns": [
            ("For businesses", [
                ("assistants", "AI assistants", "/services/assistants/", "Calls, WhatsApp, chat and bookings", True),
                ("restaurants", "Restaurant package", "/services/restaurants/", "Bookings and orders to your POS", False),
                ("private-ai", "Private AI", "/private-ai/", "AI on your own documents", False),
                ("automation", "Automation", "/services/#automation", "Repetitive office work automated", False),
            ]),
            ("For founders & agencies", [
                ("rescue", "App rescue", "/services/#rescue", "Apps built with AI tools, fixed", False),
                ("partners", "For agencies", "/partners/", "White-label engineering", False),
            ]),
            ("Computers", [
                ("pc", "PCs & AI workstations", "/services/pc/", "Gaming PCs and local AI, built and fixed", False),
            ]),
        ],
    },
    "fi": {
        "label": "Palvelut",
        "all": ("Kaikki palvelut ja hinnat", "/fi/palvelut/"),
        "columns": [
            ("Yrityksille", [
                ("assistants", "Tekoälyavustajat", "/fi/palvelut/asiakaspalvelu/", "Puhelut, WhatsApp, chat ja varaukset", True),
                ("restaurants", "Ravintolapaketti", "/fi/palvelut/ravintolat/", "Varaukset ja tilaukset kassaan", False),
                ("private-ai", "Yksityinen tekoäly", "/fi/tekoaly/", "Tekoäly omiin dokumentteihin", False),
                ("automation", "Automaatio", "/fi/palvelut/#automation", "Toistuvat toimistotyöt pois", False),
            ]),
            ("Yrittäjille & toimistoille", [
                ("rescue", "Sovellusten pelastus", "/fi/palvelut/#rescue", "Tekoälyllä tehdyt sovellukset kuntoon", False),
                ("partners", "Toimistoille", "/partners/", "White label -kehitys (englanniksi)", False),
            ]),
            ("Tietokoneet", [
                ("pc", "Pelikoneet & tekoälytyöasemat", "/fi/palvelut/tietokoneet/", "Koottuna, asennettuna ja korjattuna", False),
            ]),
        ],
    },
}
NEW_BADGE = {"en": "New", "fi": "Uutta"}

# Small line icons (24×24, drawn with strokes) for the menu, by key.
ICONS = {
    "assistants": '<path d="M4 5h16v10H9l-5 4z" /><path d="M8 9h8M8 12h5" />',
    "restaurants": '<path d="M7 3v18M4.5 3v5a2.5 2.5 0 0 0 5 0V3" /><path d="M17 21V3c-2.2 1.2-3.5 3.8-3.5 7v3.5H17" />',
    "private-ai": '<rect x="4.5" y="10.5" width="15" height="10.5" rx="2.5" /><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5" />',
    "automation": '<path d="M13 2.5L4.5 13.5H12L11 21.5l8.5-11H12z" />',
    "rescue": '<circle cx="12" cy="12" r="8.5" /><circle cx="12" cy="12" r="3.5" /><path d="M6 6l3.5 3.5M14.5 14.5L18 18M18 6l-3.5 3.5M9.5 14.5L6 18" />',
    "partners": '<circle cx="9" cy="8" r="3" /><path d="M3.5 20c0-3 2.5-5.5 5.5-5.5s5.5 2.5 5.5 5.5" /><path d="M15.5 5.3a3 3 0 0 1 0 5.4M17.5 14.8c1.8.8 3 2.7 3 5.2" />',
    "pc": '<rect x="7" y="7" width="10" height="10" rx="1.5" /><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4" />',
    "projects": '<rect x="4" y="4" width="7" height="7" rx="1.5" /><rect x="13" y="4" width="7" height="7" rx="1.5" /><rect x="4" y="13" width="7" height="7" rx="1.5" /><rect x="13" y="13" width="7" height="7" rx="1.5" />',
    "blog": '<path d="M6 3h9l4 4v14H6z" /><path d="M14.5 3v4.5H19M9 12h7M9 16h5" />',
}


def icon(key):
    return f'<span class="m-icon" aria-hidden="true"><svg viewBox="0 0 24 24">{ICONS[key]}</svg></span>'


# Short descriptions for Projects and Blog, shown in the menu on small screens.
NAV_NOTES = {
    "en": {"projects": "Apps we've built and launched", "blog": "Practical guides"},
    "fi": {"projects": "Sovelluksia, joita olemme tehneet", "blog": "Käytännön oppaita (englanniksi)"},
}
# The contact button at the bottom of the menu on small screens.
MENU_CTA = {
    "en": ("Contact us", "We reply within one working day."),
    "fi": ("Ota yhteyttä", "Vastaamme yhden työpäivän kuluessa."),
}

# The other menu links, after Services: key, English label and link, Finnish label and link.
NAV = [
    ("projects", "Projects", "/projects/", "Projektit", "/projects/"),
    ("blog", "Blog", "/blog/", "Blogi", "/blog/"),
]
CONTACT = {"en": "Contact", "fi": "Ota yhteyttä"}
MENU_LABEL = {"en": "Menu", "fi": "Valikko"}
LOGO_LABEL = {"en": "Altivia home", "fi": "Altivia, etusivu"}
NAV_LABEL = {"en": "Main", "fi": "Päävalikko"}
THEME_LABEL = {
    "en": ("Switch to dark mode", "Switch to light mode"),
    "fi": ("Vaihda tummaan tilaan", "Vaihda vaaleaan tilaan"),
}

# Runs before the page is drawn: apply the light or dark choice saved by the switch.
THEME_EARLY = (
    "<script>try { var t = localStorage.getItem('theme'); "
    "if (t === 'light' || t === 'dark') document.documentElement.dataset.theme = t; } catch (e) {}</script>"
)

# The switch: flips between light and dark, saves the choice, and keeps its label
# right (it starts by following the device setting until the visitor picks one).
THEME_SCRIPT = (
    "<script>(function () { var b = document.querySelector('.theme-toggle'), r = document.documentElement, "
    "m = matchMedia('(prefers-color-scheme: dark)'); "
    "function dark() { return r.dataset.theme ? r.dataset.theme === 'dark' : m.matches; } "
    "function label() { b.setAttribute('aria-label', b.dataset[dark() ? 'toLight' : 'toDark']); "
    "b.title = b.getAttribute('aria-label'); } "
    "b.addEventListener('click', function () { r.dataset.theme = dark() ? 'light' : 'dark'; "
    "try { localStorage.setItem('theme', r.dataset.theme); } catch (e) {} label(); }); "
    "m.addEventListener('change', label); label(); })();</script>"
)

# Every page that gets the header: its language, which menu item it is (if
# any), and the same page in the other language. A page with no Finnish
# version sends FI to the Finnish services page.
PAGES = {
    "index.html": ("en", "home", "/fi/palvelut/"),
    "services/index.html": ("en", "services", "/fi/palvelut/"),
    "services/assistants/index.html": ("en", "assistants", "/fi/palvelut/asiakaspalvelu/"),
    "services/pc/index.html": ("en", "pc", "/fi/palvelut/tietokoneet/"),
    "services/restaurants/index.html": ("en", "restaurants", "/fi/palvelut/ravintolat/"),
    "partners/index.html": ("en", "partners", "/fi/palvelut/"),
    "private-ai/index.html": ("en", "private-ai", "/fi/tekoaly/"),
    "projects/index.html": ("en", "projects", "/fi/palvelut/"),
    "fi/palvelut/index.html": ("fi", "services", "/services/"),
    "fi/palvelut/asiakaspalvelu/index.html": ("fi", "assistants", "/services/assistants/"),
    "fi/palvelut/tietokoneet/index.html": ("fi", "pc", "/services/pc/"),
    "fi/palvelut/ravintolat/index.html": ("fi", "restaurants", "/services/restaurants/"),
    "fi/tekoaly/index.html": ("fi", "private-ai", "/private-ai/"),
}

# The app pages and their privacy, terms and data pages count as projects.
for app in ("stoke", "fernhum", "fernhum-pets"):
    for page in sorted((ROOT / app).glob("**/index.html")):
        PAGES[str(page.relative_to(ROOT))] = ("en", "projects", "/fi/palvelut/")
PAGES["404.html"] = ("en", None, "/fi/palvelut/")

# The blog (built by scripts/blog.py): every page in blog/ gets the header too.
PAGES.update(
    {
        str(page.relative_to(ROOT)): ("en", "blog", "/fi/palvelut/")
        for page in sorted((ROOT / "blog").glob("**/index.html"))
    }
)

HEADER_START = "<!-- HEADER_START: generated by scripts/header.py, edit it there -->"
HEADER_END = "<!-- HEADER_END -->"
HEADER_CSS = '<link rel="stylesheet" href="/assets/header.css" />'
MAIN_CSS = re.compile(r'^([ \t]*)<link rel="stylesheet" href="/assets/(?:altivia|site)\.css" />$', re.M)


def with_header_css(source):
    """Load the header's stylesheet right after the page's own one."""
    if HEADER_CSS in source:
        return source
    return MAIN_CSS.sub(lambda m: m.group(0) + "\n" + m.group(1) + HEADER_CSS, source, count=1)


def page_url(path):
    return "/" + path.removesuffix("index.html")


def services_menu(lang, current):
    """The Services button and its dropdown panel (a popover: it opens on click,
    and closes on Escape or a click outside, with no JavaScript)."""
    menu = SERVICES[lang]
    keys = {key for _, items in menu["columns"] for key, *_ in items} | {"services"}
    button_class = "nav-drop current" if current in keys else "nav-drop"
    lines = [
        f'          <button class="{button_class}" type="button" popovertarget="services-menu">',
        f'            {html.escape(menu["label"])}',
        '            <svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.5L6 8l3.5-3.5" /></svg>',
        "          </button>",
        f'          <div class="services-menu" id="services-menu" popover>',
        f'            <p class="services-menu-title">{html.escape(menu["label"])}</p>',
        '            <div class="services-menu-cols">',
    ]
    for heading, items in menu["columns"]:
        lines.append('              <div class="services-menu-col">')
        lines.append(f"                <p>{html.escape(heading)}</p>")
        for key, label, href, line, new in items:
            attr = ' aria-current="page"' if key == current else ""
            badge = f' <span class="badge-new">{NEW_BADGE[lang]}</span>' if new else ""
            cls = ' class="featured"' if new else ""
            lines.append(
                f'                <a href="{href}"{cls}{attr}>{icon(key)}<span class="m-text">'
                f"<strong>{html.escape(label)}{badge}</strong>"
                f'<span class="m-desc">{html.escape(line)}</span></span></a>'
            )
        lines.append("              </div>")
    all_label, all_href = menu["all"]
    all_attr = ' aria-current="page"' if current == "services" else ""
    lines += [
        "            </div>",
        f'            <a class="services-menu-all" href="{all_href}"{all_attr}>{html.escape(all_label)} →</a>',
        "          </div>",
    ]
    return lines


def render(path, source):
    lang, current, other = PAGES[path]
    here = page_url(path)
    contact = "#contact" if 'id="contact"' in source else "/#contact"

    links = services_menu(lang, current)
    # Projects and Blog: plain links on wide screens, two tiles on small ones.
    links.append('          <div class="nav-more">')
    for key, en_label, en_href, fi_label, fi_href in NAV:
        label, href = (en_label, en_href) if lang == "en" else (fi_label, fi_href)
        attr = ' aria-current="page"' if key == current else ""
        links.append(
            f'            <a class="nav-link" href="{href}"{attr}>{icon(key)}<span class="m-text">'
            f'<strong>{html.escape(label)}</strong><span class="m-desc">{html.escape(NAV_NOTES[lang][key])}</span></span></a>'
        )
    links.append("          </div>")
    cta_label, cta_note = MENU_CTA[lang]
    links.append(
        f'          <a class="menu-cta" href="{contact}"><strong>{html.escape(cta_label)} →</strong>'
        f"<span>{html.escape(cta_note)}</span></a>"
    )

    def lang_item(code, href):
        name = "In English" if code == "en" else "Suomeksi"
        if code == lang:
            return f'<span lang="{code}" aria-current="true" title="{name}">{code.upper()}</span>'
        return f'<a href="{href}" hreflang="{code}" lang="{code}" title="{name}" aria-label="{name}">{code.upper()}</a>'

    en_href = here if lang == "en" else other
    fi_href = here if lang == "fi" else other

    return "\n".join(
        [
            f"    {HEADER_START}",
            f"    {THEME_EARLY}",
            '    <header class="top">',
            '      <div class="wrap">',
            f'        <a class="logo" href="/" aria-label="{LOGO_LABEL[lang]}">',
            '          <img src="/assets/altivia-mark.png" alt="" width="29" height="34" />',
            "          <span>ALTIVIA</span>",
            "        </a>",
            # On small screens the menu becomes a popover opened by the menu button (no JavaScript needed).
            f'        <nav class="nav" id="site-menu" popover aria-label="{NAV_LABEL[lang]}">',
            *links,
            "        </nav>",
            f'        <a class="button header-cta" href="{contact}">{CONTACT[lang]}</a>',
            '        <div class="lang-switch" role="group" aria-label="Language / Kieli">',
            f"          {lang_item('en', en_href)}",
            f"          {lang_item('fi', fi_href)}",
            "        </div>",
            f'        <button class="theme-toggle" type="button" data-to-dark="{THEME_LABEL[lang][0]}" data-to-light="{THEME_LABEL[lang][1]}" aria-label="{THEME_LABEL[lang][0]}">',
            '          <svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" /></svg>',
            '          <svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" /></svg>',
            "        </button>",
            f'        <button class="menu-toggle" type="button" popovertarget="site-menu" aria-label="{MENU_LABEL[lang]}">',
            '          <svg viewBox="0 0 24 24" aria-hidden="true"><path class="bars" d="M4 7h16M4 12h16M4 17h16" /><path class="close" d="M6 6l12 12M18 6L6 18" /></svg>',
            "        </button>",
            "      </div>",
            "    </header>",
            # A link to a section of the current page doesn't reload it, so close the open menus by hand.
            "    <script>document.getElementById('site-menu').addEventListener('click', function (e) { if (e.target.closest('a')) document.querySelectorAll('.top :popover-open').forEach(function (p) { p.hidePopover(); }); });</script>",
            f"    {THEME_SCRIPT}",
            f"    {HEADER_END}",
        ]
    )


BLOCK = re.compile(
    r"^[ \t]*(?:" + re.escape(HEADER_START) + r".*?" + re.escape(HEADER_END) + r"|<header class=\"top\">.*?</header>)",
    re.S | re.M,
)


def main():
    check = "--check" in sys.argv
    stale = []
    for path in PAGES:
        file = ROOT / path
        source = file.read_text(encoding="utf-8")
        if len(BLOCK.findall(source)) != 1:
            sys.exit(f"{path}: expected exactly one header")
        updated = with_header_css(BLOCK.sub(lambda _: render(path, source), source, count=1))
        if HEADER_CSS not in updated:
            sys.exit(f"{path}: no stylesheet link to add assets/header.css after")
        if updated != source:
            stale.append(path)
            if not check:
                file.write_text(updated, encoding="utf-8")
    if check and stale:
        sys.exit("Header out of date in: " + ", ".join(stale) + "\nRun: python3 scripts/header.py")
    print("Headers up to date." if check else "Updated: " + (", ".join(stale) or "none"))


if __name__ == "__main__":
    main()

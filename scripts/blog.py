#!/usr/bin/env python3
"""Build the blog from the posts in scripts/posts/.

    python3 scripts/blog.py          # write the blog pages, feed, sitemap, llms.txt and home-page list
    python3 scripts/blog.py --og     # also render the link-preview images with Chrome (needs Google Chrome)

Each post is one file, scripts/posts/NN-slug.html: a JSON block in an HTML
comment at the top, then the article body as HTML. Posts are listed newest
date first; on the same date, in NN order. Its illustration is assets/blog/<slug>.svg (written by hand); its
link-preview image, assets/og/blog/<slug>.png, is made from that with --og.

Generated files are overwritten, so edit the posts and this script, never
the pages in blog/. The header is added afterwards by scripts/header.py.
"""

import datetime
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / "scripts" / "posts"
SITE = "https://altivia.fi"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

MONTHS = "January February March April May June July August September October November December".split()


def esc(text):
    return html.escape(text, quote=True)


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def load_posts():
    posts = []
    for file in sorted(POSTS.glob("*.html")):
        source = file.read_text(encoding="utf-8")
        match = re.match(r"\s*<!--(.*?)-->\s*(.*)", source, re.S)
        if not match:
            sys.exit(f"{file.name}: missing the JSON header comment")
        meta = json.loads(match.group(1))
        meta["body"] = match.group(2).strip()
        meta["slug"] = file.stem.split("-", 1)[1]
        meta["order"] = int(file.stem.split("-", 1)[0])
        meta["url"] = f"/blog/{meta['slug']}/"
        meta["image"] = f"/assets/blog/{meta['slug']}.svg"
        meta["og"] = f"/assets/og/blog/{meta['slug']}.png"
        words = len(re.sub(r"<[^>]+>", " ", meta["body"]).split())
        words += sum(len((q + " " + a).split()) for q, a in meta.get("faq", []))
        meta["minutes"] = max(1, round(words / 220))
        meta.setdefault("updated", meta["date"])
        if not (ROOT / meta["image"].lstrip("/")).exists():
            sys.exit(f"{file.name}: missing illustration {meta['image']}")
        posts.append(meta)
    # Newest first; posts published the same day keep their file order (01 first).
    posts.sort(key=lambda p: p["order"])
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


HEAD_LINKS = """    <link rel="icon" href="/assets/favicon.ico" sizes="any" />
    <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="/assets/altivia-touch-icon.png" />
    <link rel="manifest" href="/manifest.webmanifest" />
    <link rel="alternate" type="application/rss+xml" title="Altivia blog" href="/blog/feed.xml" />
    <link rel="stylesheet" href="/assets/altivia.css" />"""

FOOTER = """    <footer>
      <div class="wrap">
        <span>© 2026 Altivia Oy</span>
        <span>Business ID 3548452-7 · <a href="mailto:contact@altivia.fi">contact@altivia.fi</a> · <a href="/blog/feed.xml">RSS</a> · <a href="/fi/palvelut/" hreflang="fi" lang="fi">Suomeksi</a></span>
      </div>
    </footer>

    <script>
      // Outreach links carry ?ref=<code>. Keep it for the visit and add it to email subjects so replies show which message they came from.
      (function () {
        var ref = new URLSearchParams(location.search).get('ref');
        try {
          if (ref && /^[\\w-]{1,40}$/.test(ref)) sessionStorage.setItem('ref', ref);
          else ref = sessionStorage.getItem('ref');
        } catch (e) {}
        if (!ref || !/^[\\w-]{1,40}$/.test(ref)) return;
        document.querySelectorAll('a[href^="mailto:"]').forEach(function (a) {
          a.href = a.href.replace(/subject=([^&]*)/, 'subject=$1%20%5B' + ref + '%5D');
        });
      })();
    </script>
  </body>
</html>
"""

ORG = {"@type": "Organization", "@id": f"{SITE}/#organization", "name": "Altivia Oy", "url": f"{SITE}/"}


def json_ld(data):
    text = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return '    <script type="application/ld+json">\n' + text + "\n    </script>"


def head(title, description, url, og_image, og_alt, og_type, extra_meta, ld):
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{esc(title)}</title>
    <link rel="canonical" href="{SITE}{url}" />
    <meta name="description" content="{esc(description)}" />
    <meta name="theme-color" content="#0080c3" />
    <meta property="og:type" content="{og_type}" />
    <meta property="og:site_name" content="Altivia" />
    <meta property="og:url" content="{SITE}{url}" />
    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(description)}" />
    <meta property="og:image" content="{SITE}{og_image}" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="{esc(og_alt)}" />
    <meta name="twitter:card" content="summary_large_image" />
{extra_meta}{json_ld(ld)}
{HEAD_LINKS}
  </head>
  <body>
    <header class="top"></header>

"""


def card(post, heading="h3"):
    return f"""            <a class="card post-card" href="{post['url']}">
              <img src="{post['image']}" alt="" width="1200" height="630" loading="lazy" />
              <span class="post-card-body">
                <span class="tag">{esc(post['tag'])}</span>
                <{heading}>{esc(post['title'])}</{heading}>
                <p>{esc(post['description'])}</p>
                <span class="more">Read article · {post['minutes']} min →</span>
              </span>
            </a>"""


def render_post(post, posts):
    url = post["url"]
    faq = post.get("faq", [])
    graph = [
        {
            "@type": "BlogPosting",
            "@id": f"{SITE}{url}#article",
            "mainEntityOfPage": f"{SITE}{url}",
            "headline": post["title"],
            "description": post["description"],
            "image": [f"{SITE}{post['og']}", f"{SITE}{post['image']}"],
            "datePublished": post["date"],
            "dateModified": post["updated"],
            "inLanguage": "en",
            "articleSection": post["tag"],
            "keywords": ", ".join(post.get("keywords", [])),
            "wordCount": post["minutes"] * 220,
            "author": ORG,
            "publisher": {**ORG, "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/icons-512.png"}},
            "isPartOf": {"@type": "Blog", "@id": f"{SITE}/blog/#blog", "name": "Altivia blog", "url": f"{SITE}/blog/"},
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": f"{SITE}{url}"},
            ],
        },
    ]
    if faq:
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                    for q, a in faq
                ],
            }
        )
    extra = (
        f'    <meta property="article:published_time" content="{post["date"]}" />\n'
        f'    <meta property="article:modified_time" content="{post["updated"]}" />\n'
        f'    <meta property="article:section" content="{esc(post["tag"])}" />\n'
    )
    out = head(
        f"{post['title']} · Altivia",
        post["description"],
        url,
        post["og"],
        post["image_alt"],
        "article",
        extra,
        {"@context": "https://schema.org", "@graph": graph},
    )

    faq_html = ""
    if faq:
        items = "\n".join(
            f"""          <details>
            <summary>{esc(q)}</summary>
            <p>{a}</p>
          </details>"""
            for q, a in faq
        )
        faq_html = f"""
        <h2 id="faq">Frequently asked questions</h2>
        <div class="faq">
{items}
        </div>"""

    cta = post["cta"]
    related = [p for p in posts if p is not post and p["tag"] == post["tag"]]
    related += [p for p in posts if p is not post and p not in related]
    related_html = "\n".join(card(p) for p in related[:3])

    updated = ""
    if post["updated"] != post["date"]:
        updated = f' · Updated <time datetime="{post["updated"]}">{nice_date(post["updated"])}</time>'

    out += f"""    <main>
      <article>
        <div class="hero compact post-hero">
          <div class="wrap">
            <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/blog/">Blog</a></nav>
            <p class="eyebrow">{esc(post['tag'])}</p>
            <h1>{esc(post['title'])}</h1>
            <p class="lead">{esc(post['description'])}</p>
            <p class="post-meta">
              <span>By the Altivia team</span>
              <span><time datetime="{post['date']}">{nice_date(post['date'])}</time>{updated}</span>
              <span>{post['minutes']} min read</span>
            </p>
          </div>
        </div>

        <figure class="post-figure">
          <img src="{post['image']}" alt="{esc(post['image_alt'])}" width="1200" height="630" />
        </figure>

        <div class="prose">
{post['body']}
{faq_html}
        </div>
      </article>

      <aside class="post-cta">
        <div class="card">
          <h2>{esc(cta['title'])}</h2>
          <p>{cta['text']}</p>
          <a class="button" href="{esc(cta['href'])}">{esc(cta['label'])}</a>
        </div>
      </aside>

      <section>
        <div class="wrap">
          <p class="eyebrow">Keep reading</p>
          <h2>More from the blog</h2>
          <div class="post-grid">
{related_html}
          </div>
        </div>
      </section>
    </main>

{FOOTER}"""
    return out


def render_index(posts):
    description = (
        "Practical guides from Altivia, a software consultancy in Finland: fixing and launching apps built with AI, "
        "private AI for companies, automation for small businesses, PCs, and how we build our own apps."
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "@id": f"{SITE}/blog/#blog",
        "url": f"{SITE}/blog/",
        "name": "Altivia blog",
        "description": description,
        "inLanguage": "en",
        "publisher": ORG,
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": p["title"],
                "url": f"{SITE}{p['url']}",
                "datePublished": p["date"],
                "image": f"{SITE}{p['og']}",
            }
            for p in posts
        ],
    }
    out = head(
        "Blog: practical guides on AI, apps and automation · Altivia",
        description,
        "/blog/",
        "/assets/og/altivia.png",
        "Altivia: Bridge past & present. Software consultancy in Finland.",
        "website",
        "",
        ld,
    )
    cards = "\n".join(card(p, "h2") for p in posts)
    out += f"""    <main>
      <div class="hero compact">
        <div class="wrap">
          <p class="eyebrow">Blog</p>
          <h1>Practical guides, <span class="blue">no fluff.</span></h1>
          <p class="lead">
            What we've learned fixing apps built with AI, putting AI to work on company documents, automating
            office work and shipping our own apps. Written by the engineers who do the work.
          </p>
        </div>
      </div>

      <section class="projects">
        <div class="wrap">
          <div class="post-grid">
{cards}
          </div>
        </div>
      </section>

      <section class="soft">
        <div class="wrap cta">
          <div>
            <p class="eyebrow">Need a hand?</p>
            <h2>Ask us about your project.</h2>
            <p class="section-lead">One email is enough. We reply within one working day.</p>
          </div>
          <a class="button" href="mailto:contact@altivia.fi?subject=Question%20from%20the%20blog">Email us</a>
        </div>
      </section>
    </main>

{FOOTER}"""
    return out


def render_feed(posts):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = []
    for p in posts:
        d = datetime.datetime.fromisoformat(p["date"] + "T08:00:00+00:00")
        items.append(
            f"""    <item>
      <title>{esc(p['title'])}</title>
      <link>{SITE}{p['url']}</link>
      <guid isPermaLink="true">{SITE}{p['url']}</guid>
      <pubDate>{d.strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>
      <category>{esc(p['tag'])}</category>
      <description>{esc(p['description'])}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Altivia blog</title>
    <link>{SITE}/blog/</link>
    <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml" />
    <description>Practical guides on AI, apps and automation from Altivia, a software consultancy in Finland.</description>
    <language>en</language>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def replace_block(path, start, end, content, anchor):
    """Replace the text between two marker lines, or insert it before `anchor` the first time."""
    file = ROOT / path
    source = file.read_text(encoding="utf-8")
    block = f"{start}\n{content}\n{end}"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if pattern.search(source):
        source = pattern.sub(lambda _: block, source, count=1)
    elif anchor in source:
        source = source.replace(anchor, block + "\n" + anchor, 1)
    else:
        sys.exit(f"{path}: can't find where to put the blog block")
    file.write_text(source, encoding="utf-8")


def update_sitemap(posts):
    lines = [f"  <url><loc>{SITE}/blog/</loc><lastmod>{posts[0]['updated']}</lastmod></url>"]
    lines += [f"  <url><loc>{SITE}{p['url']}</loc><lastmod>{p['updated']}</lastmod></url>" for p in posts]
    replace_block("sitemap.xml", "  <!-- BLOG_START -->", "  <!-- BLOG_END -->", "\n".join(lines), "</urlset>")


def update_llms(posts):
    lines = [
        "## Blog",
        "",
        "- [Blog](https://altivia.fi/blog/): practical guides written by Altivia's engineers. RSS: https://altivia.fi/blog/feed.xml",
    ]
    lines += [f"- [{p['title']}]({SITE}{p['url']}): {p['summary']}" for p in posts]
    replace_block("llms.txt", "<!-- BLOG_START -->", "<!-- BLOG_END -->", "\n".join(lines) + "\n", "## Optional")


def update_home(posts):
    cards = "\n".join(card(p) for p in posts[:3])
    content = f"""      <section id="blog" class="soft">
        <div class="wrap">
          <p class="eyebrow">Blog</p>
          <h2>Practical guides</h2>
          <p class="section-lead">What we've learned fixing, building and automating, written up so you can use it.</p>
          <div class="post-grid">
{cards}
          </div>
          <p class="work-all"><a class="button ghost" href="/blog/">All articles</a></p>
        </div>
      </section>"""
    replace_block(
        "index.html",
        "      <!-- BLOG_START: generated by scripts/blog.py -->",
        "      <!-- BLOG_END -->",
        content,
        '      <section id="contact">',
    )


def render_og(posts):
    """Render a 1200x630 link-preview PNG per post: logo, title and illustration."""
    out_dir = ROOT / "assets" / "og" / "blog"
    out_dir.mkdir(parents=True, exist_ok=True)
    mark = (ROOT / "assets" / "altivia-mark.png").as_uri()
    with tempfile.TemporaryDirectory() as tmp:
        for p in posts:
            image = (ROOT / p["image"].lstrip("/")).as_uri()
            page = pathlib.Path(tmp) / f"{p['slug']}.html"
            page.write_text(
                f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;color:#212121;
background:radial-gradient(ellipse 70% 80% at 100% 0%,#e6f3fa,#fff 70%);position:relative}}
.logo{{position:absolute;left:72px;top:58px;display:flex;align-items:center;gap:14px;font-size:30px;letter-spacing:.08em}}
.logo img{{height:46px}}
.tag{{position:absolute;left:72px;top:160px;font-weight:800;font-size:20px;letter-spacing:.14em;text-transform:uppercase;color:#006aa3}}
h1{{position:absolute;left:72px;top:196px;width:560px;margin:0;font-size:{58 if len(p['short']) < 48 else 50}px;line-height:1.06;letter-spacing:-.02em;font-weight:800}}
.art{{position:absolute;right:48px;top:176px;width:500px;height:262.5px;border-radius:22px;overflow:hidden;box-shadow:0 18px 50px rgba(0,60,100,.16);border:1px solid #e3e9ee}}
.art img{{width:100%;height:100%;display:block}}
.url{{position:absolute;left:72px;bottom:56px;font-size:22px;color:#5d6b73}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:12px;background:#0080c3}}
</style><div class="logo"><img src="{mark}"><span>ALTIVIA</span></div>
<div class="tag">{esc(p['tag'])}</div><h1>{esc(p['short'])}</h1>
<div class="art"><img src="{image}"></div><div class="url">altivia.fi/blog</div><div class="bar"></div>""",
                encoding="utf-8",
            )
            target = out_dir / f"{p['slug']}.png"
            subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                 "--window-size=1200,630", f"--screenshot={target}", page.as_uri()],
                check=True,
                capture_output=True,
            )
            print("Rendered", target.relative_to(ROOT))


def main():
    posts = load_posts()
    if "--og" in sys.argv:
        render_og(posts)
    (ROOT / "blog").mkdir(exist_ok=True)
    (ROOT / "blog" / "index.html").write_text(render_index(posts), encoding="utf-8")
    (ROOT / "blog" / "feed.xml").write_text(render_feed(posts), encoding="utf-8")
    for post in posts:
        page = ROOT / "blog" / post["slug"] / "index.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(render_post(post, posts), encoding="utf-8")
    update_sitemap(posts)
    update_llms(posts)
    update_home(posts)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "header.py")], check=True)
    print(f"Built {len(posts)} posts.")


if __name__ == "__main__":
    main()

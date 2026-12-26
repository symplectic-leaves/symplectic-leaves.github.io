#!/usr/bin/env python3
"""Builds the site into _site/ from the texts, episodes and photographs of this repository."""
import datetime as dt
import hashlib
import html
import json
import math
import re
import shutil
import sys
from email.utils import format_datetime
from pathlib import Path

import markdown
import yaml
from PIL import Image, ImageOps

try:  # photographs of an iPhone (.heic)
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent
SEASONS = ["autumn", "winter", "spring", "summer"]
PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
esc = html.escape


# ---------- sources ----------
def front_matter(path):
    """Returns the fields at the top of a Markdown file, and the text under them."""
    raw = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", raw, re.S)
    if not m:
        raise ValueError(f"{path.name}: the file must start with a block between two lines ---")
    return yaml.safe_load(m[1]) or {}, m[2]


def to_html(text):
    """Markdown to HTML. Formulas are set aside first, so that Markdown does not touch them."""
    kept = []

    def keep(m):
        kept.append(m[0])
        return f"\ue000{len(kept) - 1}\ue001"

    code = r"```.*?```|`[^`\n]+`"
    text = re.sub(rf"({code})|\$\$.+?\$\$|(?<![\\$\w])\$(?!\s)[^$\n]+?(?<!\s)\$(?!\d)",
                  lambda m: m[0] if m[1] else keep(m), text, flags=re.S)
    out = markdown.markdown(text, extensions=["extra", "sane_lists", "smarty"])
    out = re.sub(r"<li>(\s*(?:<p>)?)\[ \] ?(.*?)(?=(?:</p>)?\s*</li>)", r'<li class="task"><label>\1<input type="checkbox"> <span>\2</span></label>', out, flags=re.S)
    return re.sub("\ue000(\\d+)\ue001", lambda m: esc(kept[int(m[1])], quote=False), out), bool(kept)


def slug_of(name):
    return re.sub(r"[^\w-]+", "-", name.lower()).strip("-")


def read_date(value, path):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"{path.name}: the date must be written like 2027-01-31") from None


def read_entries(folder, dated_names):
    out = []
    for p in sorted((ROOT / folder).glob("*.md")):
        if p.name.startswith("_") or p.name.lower() == "readme.md":
            continue
        meta, body = front_matter(p)
        if meta.get("draft"):
            continue
        m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)", p.stem)
        if not m and "date" not in meta:
            raise ValueError(f"{p.name}: " + ("name the file like 2027-01-31-my-text.md" if dated_names else "a line date: is missing"))
        if "title" not in meta:
            raise ValueError(f"{p.name}: a line title: is missing")
        content, has_math = to_html(body)
        out.append({**meta, "date": read_date(meta.get("date") or m[1], p), "slug": slug_of(m[2] if m else p.stem),
                    "html": content, "math": has_math, "minutes_read": max(1, round(len(body.split()) / 220))})
    slugs = [e["slug"] for e in out]
    twice = {s for s in slugs if slugs.count(s) > 1}
    if twice:
        raise ValueError(f"{folder}: two files give the same address: {', '.join(twice)}")
    return sorted(out, key=lambda e: e["date"], reverse=True)


def season_of(date):
    return ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn", "autumn", "winter"][date.month - 1]


def caption_of(stem):
    s = re.sub(r"^\d{4}-\d{2}-\d{2}[ _-]*", "", stem)
    s = re.sub(r"[_-]+", " ", s)
    s = re.sub(r"[ (]*\d{1,2}\)?$", "", s).strip()
    return "" if re.fullmatch(r"(?i)(img|dsc|dscn|dscf|pxl|photo|image|mvi|p|whatsapp image)?[ \d.]*(at [ \d.]+)?", s) else s


def read_photos(out):
    """Makes two sizes of each photograph. The copies carry no metadata, so no place or camera."""
    photos, dest = [], out / "photos"
    names = yaml.safe_load((ROOT / "photos.yml").read_text(encoding="utf-8")) or {} if (ROOT / "photos.yml").exists() else {}
    for p in sorted((ROOT / "photos").rglob("*")):
        if p.suffix.lower() not in PHOTO_TYPES or p.name.startswith("."):
            continue
        try:
            im = Image.open(p)
            taken = im.getexif().get_ifd(0x8769).get(0x9003) or im.getexif().get(0x0132)
            im = ImageOps.exif_transpose(im)
            profile = im.info.get("icc_profile")
            im = im.convert("RGB")
        except Exception as e:  # one bad file must not stop the site
            print(f"warning: {p.name} was left out ({e})")
            continue
        date = None
        m = re.match(r"(\d{4}-\d{2}-\d{2})", p.stem)
        try:
            date = dt.date.fromisoformat(m[1]) if m else dt.datetime.strptime(str(taken)[:10], "%Y:%m:%d").date() if taken else None
        except ValueError:
            pass
        folder = p.relative_to(ROOT / "photos").parts[0].lower()
        season = folder if folder in SEASONS else season_of(date) if date else ""
        name = slug_of(f"{season}-{p.stem}-{p.suffix[1:]}")
        dest.mkdir(parents=True, exist_ok=True)
        sizes = {}
        for kind, side, quality in (("large", 2000, 86), ("small", 900, 80)):
            q = im.copy()
            q.thumbnail((side, side), Image.LANCZOS)
            q.save(dest / f"{name}-{kind}.jpg", quality=quality, progressive=True, **({"icc_profile": profile} if profile else {}))
            sizes[kind] = q.size
        photos.append({"name": name, "season": season, "date": date, "caption": names.get(p.name) or caption_of(p.stem), "w": sizes["small"][0], "h": sizes["small"][1]})
    return sorted(photos, key=lambda q: (q["date"] or dt.date.min, q["name"]), reverse=True)


# ---------- the mark of the site: a leaf cut by level curves ----------
def leaf_svg(cls, n, colours=None):
    lines = ""
    for k in range(n):
        t, pts = 1 - k / n, []
        for i in range(80):
            u = i / 40 * math.pi
            y = 56 * math.sin(u) * (1 - 0.2 * math.cos(u)) * t * abs(math.sin(u)) ** (0.55 + 0.45 * math.cos(u))
            pts.append(f"{118 * math.cos(u) * t ** 0.9 + 6 * (1 - t):.1f} {y:.1f}")
        lines += f'<path d="M{"L".join(pts)}Z"/>'
    return (f'<svg class="{cls}" viewBox="-134 -80 268 160" aria-hidden="true"><g transform="rotate(-24)" fill="none" stroke="{colours or "currentColor"}" stroke-width="9">'
            f'{lines}<path d="M-150 0H-118"/></g></svg>')


# ---------- languages ----------
class Language:
    """The words of one language, from lang/<code>.yml. English is the text of the site itself."""
    def __init__(self, code="en"):
        self.code, self.data = code, {}
        if code != "en":
            self.data = self.clean(yaml.safe_load((ROOT / "lang" / f"{code}.yml").read_text(encoding="utf-8")))
        self.name, self.folder = self.data.get("name", "English"), "" if code == "en" else code + "/"

    def clean(self, x):
        if isinstance(x, dict):
            return {k: self.clean(v) for k, v in x.items()}
        if isinstance(x, list):
            return [self.clean(v) for v in x]
        return self.space(x) if isinstance(x, str) else x

    def space(self, x):
        """French puts a space that does not break before : ; ! ? and inside the quotation marks."""
        return re.sub("« ", "«\u00a0", re.sub(r" (?=[:;!?»](?:\s|[*.,]|$))", "\u00a0", x.replace("'", "’"))) if self.code == "fr" else x

    def __call__(self, text):
        if self.code == "en":
            return ENGLISH.get(text, text)
        return self.data["words"].get(text, text)

    def pair(self, kind, key, default):
        return self.data.get(kind, {}).get(key, default)

    def file(self, *parts):
        p = ROOT / "lang" / self.code / Path(*parts)
        return p if self.code != "en" and p.exists() else None

    def day(self, d):
        if self.code == "fr":
            months = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
            return f"{d.day}{'er' if d.day == 1 else ''} {months[d.month - 1]} {d.year}"
        return f"{d.day} {d.strftime('%B %Y')}"

    def guides(self, n):
        return f"{n} guide{'' if n == 1 or (self.code == 'fr' and n == 0) else 's'}"


ENGLISH = {
    "title:": ":",
    "Writing ": "Writing",
    "up": "Spheres are the symplectic leaves of <i>so</i>(3)*. The light follows a free rigid body turning in space.",
    "zero": "Cylinders are the leaves of <i>e</i>(2)*, the dual of the motions of the plane.",
    "down": "Hyperboloids and cones are made of the leaves of <i>sl</i>(2,<b>R</b>)*.",
    "no guide": "No guide has these words. Try a single word, such as journal.",
}
L = Language()  # the language of the page that is being written
LANGUAGES = [L] + [Language(p.stem) for k in ("fr",) for p in [ROOT / "lang" / f"{k}.yml"] if p.exists()]


# ---------- pages ----------
NAV = [("guides/", "Guides"), ("writing/", "Writing"), ("software/", "Software"), ("podcast/", "Podcast"), ("gallery/", "Gallery")]
KATEX = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9/katex.min.css">\n'
         '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9/katex.min.js"></script>\n'
         '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9/contrib/auto-render.min.js" '
         "onload=\"renderMathInElement(document.querySelector('main'),{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],throwOnError:false})\"></script>\n")


def day(d):
    return L.day(d)


SEASON_NAMES = {"winter": "Winter", "spring": "Spring", "summer": "Summer", "autumn": "Autumn"}
# the colours follow the season of the visit, before anything is drawn
SEASON_JS = ("(()=>{let s;try{s=sessionStorage.getItem('season')}catch(e){}"
             "const m=new Date().getMonth();document.documentElement.dataset.season=/^(winter|spring|summer|autumn)$/.test(s)?s:m<2||m>10?'winter':m<5?'spring':m<8?'summer':'autumn'})()")


def stamp(m):
    """A new address for a style or a script when its content changes, so that no browser keeps an old copy."""
    return f'{m[1]}?v={hashlib.sha256((ROOT / m[1][m[1].index("static/"):]).read_bytes()).hexdigest()[:8]}{m[2]}'


class Site:
    def __init__(self, out):
        self.out, self.cfg = out, yaml.safe_load((ROOT / "site.yml").read_text(encoding="utf-8"))
        self.paths, self.written = [], set()

    def speak(self, language):
        """From here on, the pages are written in this language."""
        global L
        L = language
        base = yaml.safe_load((ROOT / "site.yml").read_text(encoding="utf-8"))
        self.cfg = {**base, **language.data.get("site", {})}

    def person(self):
        c = self.cfg
        return {"@type": "Person", "name": c["author"], "url": c["academic"]}

    def page(self, path, title, body, active="", description="", math_=False, image="", lang="en", hero="", shape=1, lead="", data=None, crumbs=(), changed=None, narrow=False):
        """Writes one page. hero replaces the band with the title, shape is the family of leaves drawn in the band."""
        c, here, path = self.cfg, path, L.folder + path
        up = "../" * path.count("/") or "./"
        if path == "404.html":  # served at any address
            up = c["url"]
        home = up + L.folder
        if L.folder:  # the styles, scripts and pictures are shared by all the languages
            body, hero = (re.sub(r'((?:src|href)=")((?:\.\./)*)(?=(?:static|photos|guides/diagrams|writing/files|podcast/audio)/)', r"\1../\2", x) for x in (body, hero))
        langs = "".join(f'<a href="{up}{k.folder}{here.replace("index.html", "")}" lang="{k.code}" hreflang="{k.code}" data-lang="{k.code}"{' aria-current="true"' if k is L else ""}>{k.name}</a>' for k in LANGUAGES)
        alternates = "".join(f'<link rel="alternate" hreflang="{k.code}" href="{c["url"]}{k.folder}{here.replace("index.html", "")}">\n' for k in LANGUAGES) + f'<link rel="alternate" hreflang="x-default" href="{c["url"]}{here.replace("index.html", "")}">'
        full = f'{title} | {c["title"]}' if title else f'{c["title"]}{L("title:")} {c["tagline"]}'
        address = c["url"] + path.replace("index.html", "")
        text = description or c["description"]
        nav = "".join(f'<a href="{home}{h}"{' aria-current="page"' if h == active else ""}>{L(t)}</a>' for h, t in NAV)
        image = c["url"] + (image or "static/card.jpg")
        graph = [{"@type": "WebSite", "@id": c["url"] + "#site", "name": c["title"], "url": c["url"], "description": c["description"], "inLanguage": L.code, "author": self.person()}]
        graph += data or [{"@type": "WebPage", "name": title or c["title"], "url": address, "description": text, "isPartOf": {"@id": c["url"] + "#site"}}]
        if crumbs:
            graph.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": c["url"] + (h if h.startswith(L.folder) else L.folder + h)} for i, (n, h) in enumerate((*crumbs, (title, path.replace("index.html", ""))))]})
        ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
        band = hero or f'<div class="band"><div class="scene" data-leaves data-side="band" data-e="{shape}" data-orbits="200"></div><div class="wide"><h1>{esc(title)}</h1>{f"<p>{esc(lead)}</p>" if lead else ""}</div></div>'
        doc = f"""<!DOCTYPE html>
<html lang="{esc(lang if L.code == "en" else L.code)}" data-season="winter">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(text)}">
<meta name="author" content="{esc(c['author'])}">
<meta name="robots" content="{'noindex' if path == '404.html' else 'index, follow, max-image-preview:large'}">
<link rel="canonical" href="{address}">
{alternates if path != "404.html" else ""}
<meta property="og:type" content="{'article' if crumbs else 'website'}">
<meta property="og:site_name" content="{esc(c['title'])}">
<meta property="og:title" content="{esc(title or full)}">
<meta property="og:description" content="{esc(text)}">
<meta property="og:url" content="{address}">
<meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image">
<script>{SEASON_JS}</script>
<script type="application/ld+json">{ld}</script>
<link rel="icon" type="image/svg+xml" href="{up}static/leaf.svg">
<link rel="alternate" type="application/atom+xml" title="{esc(c['title'])}" href="{up}feed.xml">
<link rel="preload" href="{up}static/fonts/InriaSerif-Light.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{up}static/fonts/InriaSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}static/style.css">
{KATEX if math_ else ''}<script defer src="{up}static/leaves.js"></script>
</head>
<body class="{'home' if hero else 'inner'}">
<a class="skip" href="#main">{L("Skip to the text")}</a>
<header><a class="brand" href="{home}">{leaf_svg('mark', 2)}<span lang="en">{esc(c['title'])}</span></a><nav aria-label="{L("Main")}">{nav}</nav><nav class="langs" aria-label="{L("Language")}">{langs}</nav></header>
{band}
<main id="main" class="wide{' narrow' if narrow else ''}">
{body}
</main>
<footer><div class="wide"><span>{esc(c['author'])}</span><a href="{c['academic']}">{L("Research page")}</a><a href="{up}feed.xml">{L("Feed")}</a><span class="seasons" role="group" aria-label="{L("Colours of the site")}">{"".join(f'<button data-season-to="{k}">{L(v)}</button>' for k, v in SEASON_NAMES.items())}</span></div></footer>
</body>
</html>
"""
        doc = re.sub(r'((?:href|src)="[^"]*static/(?:[\w-]+\.(?:css|js)|figures\.svg))(["#])', stamp, doc)
        f = self.out / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8")
        if path != "404.html":
            self.paths.append((address, changed))


FIGURES = {"chalk": "0 0 706 220", "foliation": "0 0 1920 1920", "stacks": "0 -24 540 200", "sphere": "0 0 420 370", "lam": "0 0 499 56", "torus": "0 0 530 380", "irr": "0 0 509 55", "spheres": "0 0 552 262", "Xa": "0 0 438 48", "quiver": "0 0 430 270"}


def figure(name, up=""):
    """A formula or a drawing of the papers, from static/figures.svg, in the colours of the season."""
    return f'<svg class="fig {name}" viewBox="{FIGURES[name]}" aria-hidden="true"><use href="{up}static/figures.svg#{name}"/></svg>'


def read_guides():
    """The guides, in the order of the learning paths of guides.yml."""
    paths = yaml.safe_load((ROOT / "guides.yml").read_text(encoding="utf-8")) if (ROOT / "guides.yml").exists() else []
    files = {p.stem: p for p in (ROOT / "guides").glob("*.md") if not p.name.startswith("_") and p.name.lower() != "readme.md"}
    out, seen = [], set()
    for path in paths:
        group = []
        for slug in path["guides"]:
            if slug not in files:
                raise ValueError(f"guides.yml: there is no file guides/{slug}.md")
            if slug in seen:
                raise ValueError(f"guides.yml: {slug} appears twice")
            seen.add(slug)
            meta, text = front_matter(files[slug])
            for k in ("title", "description"):
                if k not in meta:
                    raise ValueError(f"guides/{slug}.md: a line {k}: is missing")
            if meta.get("diagram") and not (ROOT / "guides" / "diagrams" / meta["diagram"]).exists():
                raise ValueError(f'guides/{slug}.md: there is no image guides/diagrams/{meta["diagram"]}')
            other = L.file("guides", slug + ".md")
            if L.code != "en":
                meta["title"], meta["description"] = L.pair("guides", slug, [meta["title"], meta["description"]])
                meta["foreign"] = not other
                text = L.space(other.read_text(encoding="utf-8")) if other else text
                if other and meta.get("diagram") and (ROOT / "guides" / "diagrams" / L.code / meta["diagram"]).exists():
                    meta["diagram"] = f'{L.code}/{meta["diagram"]}'
            content, has_math = to_html(text)
            group.append({**meta, "slug": slug, "html": content, "math": has_math, "minutes": max(1, round(len(text.split()) / 220)), "path": path["title"],
                          "heads": re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', content)})
        title, words = L.pair("paths", path["title"], [path["title"], path["text"]])
        out.append({**path, "id": slug_of(path["title"]), "title": title, "text": words, "guides": group})
    lost = set(files) - seen
    if lost:
        raise ValueError(f"guides.yml: add {', '.join(sorted(lost))} to one of the paths")
    return out


CHECKER = {"en": """<section class="checker" aria-labelledby="ac-h"><h2 id="ac-h">Check your abstract</h2>
<p>Paste an abstract. The checker applies the rules of this guide: it flags the openings, verbs, symbols and lengths discussed above. It is a first filter, not a referee, and nothing leaves your browser.</p>
<label for="ac-in">Your abstract</label><textarea id="ac-in" rows="7" placeholder="We prove that ..."></textarea>
<p><span id="ac-count">0 words</span> <button type="button" id="ac-demo">Try the “before” example</button></p><ul id="ac-out" aria-live="polite"></ul></section>""", "fr": """<section class="checker" aria-labelledby="ac-h"><h2 id="ac-h">Vérifier votre résumé</h2>
<p>Collez un résumé rédigé en anglais. L’outil applique les règles de ce guide : il signale les ouvertures, les verbes, les symboles et les longueurs dont il est question plus haut. C’est un premier filtre, pas un rapporteur, et rien ne quitte votre navigateur.</p>
<label for="ac-in">Votre résumé</label><textarea id="ac-in" rows="7" placeholder="We prove that ..." lang="en"></textarea>
<p><span id="ac-count">0 mot</span> <button type="button" id="ac-demo">Essayer l’exemple « avant »</button></p><ul id="ac-out" aria-live="polite"></ul></section>"""}


def write_guides(site, paths, out):
    c = site.cfg
    total = sum(len(p["guides"]) for p in paths)
    body = f'<div class="find"><label for="find">{L("Find a guide")}</label><input id="find" type="search" placeholder="{L("referee, scholarship, abstract")}" autocomplete="off"><p id="found" role="status" data-many="{"|".join(L.guides(k).replace(str(k), "#") for k in range(3))}" data-none="{L("no guide")}"></p></div>'
    for p in paths:
        body += (f'<section class="row path" id="{p["id"]}"><div class="side"><h2>{esc(p["title"])}</h2><p>{esc(p["text"])}</p></div><ol class="guides">'
                 + "".join(f'<li data-words="{esc((g["title"] + " " + g["description"] + " " + " ".join(re.sub("<[^>]+>", "", h) for _, h in g["heads"])).lower())}"><a href="{g["slug"]}/">{esc(g["title"])}</a><p>{esc(g["description"])}</p></li>' for g in p["guides"]) + "</ol></section>")
    flat = [g for p in paths for g in p["guides"]]
    data = [{"@type": "CollectionPage", "name": "Guides for research", "url": c["url"] + "guides/", "description": c["guides_intro"].strip(), "isPartOf": {"@id": c["url"] + "#site"},
             "mainEntity": {"@type": "ItemList", "numberOfItems": total, "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": g["title"], "url": f'{c["url"]}guides/{g["slug"]}/'} for i, g in enumerate(flat)]}}]
    site.page("guides/index.html", L("Guides for research"), body + '<script defer src="../static/guides.js"></script>', "guides/", c["guides_intro"].strip() if L.code != "en" else f"{total} practical guides for researchers: reading papers, writing the abstract and the introduction, choosing a journal, peer review, finding a PhD and a postdoc, mental health.",
              lead=c["guides_intro"].strip(), data=data, shape=1)
    if (ROOT / "guides" / "diagrams").exists() and L.code == "en":
        shutil.copytree(ROOT / "guides" / "diagrams", out / "guides" / "diagrams", ignore=shutil.ignore_patterns("*.md"))
    for p in paths:
        for i, g in enumerate(p["guides"]):
            content = g["html"].replace("<p>ABSTRACTCHECKER</p>", CHECKER.get(L.code, CHECKER["en"]))
            toc = "".join(f'<li><a href="#{k}">{h}</a></li>' for k, h in g["heads"])
            step = "".join(f'<li{" class=here" if q is g else ""}><a href="../{q["slug"]}/">{esc(q["title"])}</a></li>' for q in p["guides"])
            figure = f'<figure><img src="../../guides/diagrams/{g["diagram"]}" alt="{L("Diagram of the guide:")} {esc(g["title"])}" loading="lazy"></figure>' if g.get("diagram") else ""
            note = f'<p class="untranslated">{L("untranslated")}</p>' if g.get("foreign") else ""
            after = p["guides"][i + 1] if i + 1 < len(p["guides"]) else None
            body = (f'<div class="reading"><aside><nav aria-label="{L("On this page")}"><h2>{L("On this page")}</h2><ol>{toc}</ol></nav></aside>'
                    f'<article class="text" data-guide="{g["slug"]}">{note}<div{' lang="en"' if g.get("foreign") else ""}>{figure}{content}</div></article></div>'
                    f'<section class="row next"><div class="side"><h2>{esc(p["title"])}</h2><p>{esc(p["text"])}</p></div><ol class="steps">{step}</ol></section>')
            data = [{"@type": "Article", "headline": g["title"], "description": g["description"], "url": f'{c["url"]}guides/{g["slug"]}/', "inLanguage": L.code, "author": site.person(), "articleSection": p["title"],
                     "image": c["url"] + "static/card.jpg", "isPartOf": {"@id": c["url"] + "#site"}}]
            site.page(f'guides/{g["slug"]}/index.html', g["title"], body + '<script defer src="../../static/guides.js"></script>', "guides/", g["description"], g["math"], lead=g["description"], data=data, crumbs=((L("Guides"), "guides/"),), shape=[1, 0, -1][i % 3])
    return total


def translated(p):
    """A text of the page Writing in the language of the moment, or the English one when there is no translation."""
    other = L.file("posts", p["slug"] + ".md")
    if not other:
        return p
    meta, text = front_matter(other)
    content, has_math = to_html(L.space(text))
    return {**p, "title": L.space(meta["title"]), "description": L.space(meta.get("description", "")), "html": content, "math": has_math, "lang": L.code}


def post_list(posts, up):
    return '<ul class="posts">' + "".join(
        f'<li><a href="{up}writing/{p["slug"]}/"><b>{esc(p["title"])}</b></a><p>{esc(p.get("description", ""))}</p>'
        f'<small>{day(p["date"])}{", " + esc(p["topic"]) if p.get("topic") else ""}</small></li>' for p in posts) + "</ul>"


def tool_card(t, up):
    first = t.get("open") or t["code"]
    links = (f'<a href="{t["open"]}">{L("Open")}</a> ' if t.get("open") else "") + f'<a href="{t["code"]}">{L("Code")}</a>'
    return (f'<article><a class="shot" href="{first}"><img src="{up}static/tools/{t["image"]}" alt="{esc(t["name"])}, screenshot" width="960" height="600" loading="lazy"></a>'
            f'<h3 id="{slug_of(t["name"])}">{esc(t["name"])}</h3><p>{esc(t["text"])}</p><p class="links">{links}</p></article>')


def photo_grid(photos, up, sizes="(max-width: 700px) 50vw, 420px"):
    out = []
    for q in photos:
        alt = q["caption"] or (f'Photograph, {q["season"]}' if q["season"] else "Photograph")
        note = ", ".join(x for x in (q["caption"], q["date"].strftime("%B %Y") if q["date"] else "") if x)
        out.append(f'<a href="{up}photos/{q["name"]}-large.jpg" data-season="{q["season"]}" data-note="{esc(note)}" style="--r:{q["w"] / q["h"]:.3f}">'
                   f'<img src="{up}photos/{q["name"]}-small.jpg" alt="{esc(alt)}" width="{q["w"]}" height="{q["h"]}" loading="lazy" sizes="{sizes}"></a>')
    return '<div class="photos">' + "".join(out) + "</div>"


def atom(site, posts):
    c = site.cfg
    stamp = lambda d: f"{d.isoformat()}T12:00:00Z"
    items = "".join(f'<entry><title>{esc(p["title"])}</title><link href="{c["url"]}writing/{p["slug"]}/"/><id>{c["url"]}writing/{p["slug"]}/</id>'
                    f'<updated>{stamp(p["date"])}</updated><content type="html">{esc(p["html"])}</content></entry>' for p in posts[:20])
    newest = posts[0]["date"] if posts else dt.date(2026, 12, 24)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>{esc(c["title"])}</title><link href="{c["url"]}"/>'
            f'<link rel="self" href="{c["url"]}feed.xml"/><id>{c["url"]}</id><updated>{stamp(newest)}</updated><author><name>{esc(c["author"])}</name></author>{items}</feed>\n')


def podcast_feed(site, episodes):
    c = site.cfg
    items = ""
    for e in episodes:
        size = (ROOT / "podcast" / e["audio"]).stat().st_size if not e["audio"].startswith("http") else 0
        url = e["audio"] if e["audio"].startswith("http") else f'{c["url"]}podcast/{e["audio"]}'
        kind = "audio/mp4" if url.lower().endswith((".m4a", ".mp4")) else "audio/mpeg"
        when = format_datetime(dt.datetime.combine(e["date"], dt.time(12), dt.timezone.utc))
        length = f'<itunes:duration>{int(e["minutes"]) * 60}</itunes:duration>' if e.get("minutes") else ""
        items += (f'<item><title>{esc(e["title"])}</title><description>{esc(e.get("description", ""))}</description><pubDate>{when}</pubDate>'
                  f'<guid isPermaLink="false">{esc(e["slug"])}</guid><enclosure url="{esc(url)}" length="{size}" type="{kind}"/>{length}</item>')
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel><title>{esc(c["title"])}</title>'
            f'<link>{c["url"]}podcast/</link><language>en</language><description>{esc(c["description"])}</description><itunes:author>{esc(c["author"])}</itunes:author>{items}</channel></rss>\n')


def build(out):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    site = Site(out)
    c = site.cfg
    shutil.copytree(ROOT / "static", out / "static")
    for f in ROOT.glob("google*.html"):  # proves to Google Search Console who owns the site
        shutil.copy(f, out)
    (out / "static" / "leaf.svg").write_text(leaf_svg("", 2, "#c25a2f").replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" '), encoding="utf-8")
    posts, episodes, photos = read_entries("posts", True), read_entries("podcast", False), read_photos(out)
    tools = yaml.safe_load((ROOT / "software.yml").read_text(encoding="utf-8"))
    for e in episodes:
        if "audio" not in e:
            raise ValueError(f'{e["title"]}: a line audio: is missing')
        if not e["audio"].startswith("http") and not (ROOT / "podcast" / e["audio"]).exists():
            raise ValueError(f'{e["title"]}: the file podcast/{e["audio"]} does not exist')
    if any(not e["audio"].startswith("http") for e in episodes):
        shutil.copytree(ROOT / "podcast" / "audio", out / "podcast" / "audio", ignore=shutil.ignore_patterns("*.md"))
    for p in (ROOT / "posts").iterdir():
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".pdf"}:
            (out / "writing" / "files").mkdir(parents=True, exist_ok=True)
            shutil.copy(p, out / "writing" / "files" / p.name)

    texts, programs = posts, tools
    for language in LANGUAGES:
        site.speak(language)
        c = site.cfg
        posts = [translated(p) for p in texts]
        tools = [{**t, "text": language.pair("tools", t["name"], t["text"])} for t in programs]
        paths = read_guides()
        count = sum(len(p["guides"]) for p in paths)

        # home
        hero = f"""<div class="hero"><div class="scene" id="hero" data-leaves data-e="1"></div>{figure("chalk")}
    <div class="wide"><div class="name"><h1 lang="en">{esc(c['title'])}</h1><p>{esc(c['intro'].strip())}</p></div>
    <div class="controls"><div id="shape-words" aria-live="polite"><p data-k="up">{L("up")}</p><p data-k="zero" hidden>{L("zero")}</p><p data-k="down" hidden>{L("down")}</p></div>
    <input id="shape" type="range" min="-1" max="1" step="0.01" value="1" aria-label="{L("Value of epsilon in the bracket")}">
    <div class="stops"><button data-e-to="-1">{L("Hyperboloids")}</button><button data-e-to="0">{L("Cylinders")}</button><button data-e-to="1">{L("Spheres")}</button><button id="pause" data-play="{L("Play")}">{L("Pause")}</button></div>
    <p class="formula">{{<i>x</i>, <i>y</i>}} = <i>εz</i>, &ensp;{{<i>y</i>, <i>z</i>}} = <i>x</i>, &ensp;{{<i>z</i>, <i>x</i>}} = <i>y</i></p></div></div></div>"""
        row = lambda name, link, text, content: f'<section class="row row-{name.lower()}"><div class="side"><h2><a href="{link}">{L(name)}</a></h2>{f"<p>{esc(text)}</p>" if text else ""}{beside.get(name, "")}</div>{content}{edge.get(name, "")}</section>'
        beside = {k: '<div class="drawn">' + "".join(map(figure, v)) + "</div>" for k, v in {"Guides": ["stacks"], "Writing": ["sphere", "lam"], "Software": ["quiver"]}.items()}
        edge = {"Writing": '<div class="edge">' + "".join(map(figure, ["torus", "irr", "spheres", "Xa"])) + "</div>"}
        body = figure("foliation").replace("<svg ", '<svg preserveAspectRatio="none" ')
        if paths:
            body += row("Guides", "guides/", c["guides_intro"].strip(), '<ul class="paths">' + "".join(f'<li><a href="guides/#{p["id"]}">{esc(p["title"])}</a><span>{L.guides(len(p["guides"]))}</span></li>' for p in paths) + "</ul>")
        if posts:
            body += row("Writing", "writing/", "", post_list(posts[:4], ""))
        body += row("Software", "software/", L("Free programs for mathematicians."), '<ul class="tools">' + "".join(
            f'<li><a href="{t.get("open") or t["code"]}">{esc(t["name"])}</a><p>{esc(t["text"])}</p></li>' for t in tools) + "</ul>")
        body += row("Podcast", "podcast/", "", "<div>" + ("".join(f'<p><a href="podcast/#{e["slug"]}">{esc(e["title"])}</a> {esc(e.get("description", ""))}</p>' for e in episodes[:2]) or f'<p>{esc(c["podcast_soon"].strip())}</p>') + "</div>")
        body += row("Gallery", "gallery/", "", photo_grid(photos[:6], "") if photos else "")
        if photos:
            body += '<script src="static/gallery.js"></script>'
        site.page("index.html", "", body, hero=hero, data=[{"@type": "Blog", "name": c["title"], "url": c["url"], "description": c["description"], "author": site.person(), "inLanguage": L.code}])

        if paths:
            write_guides(site, paths, out)

        # writing
        topics = sorted({p["topic"] for p in posts if p.get("topic")})
        body = ("".join(f'<section class="row"><div class="side"><h2>{esc(t)}</h2></div>' + post_list([p for p in posts if p.get("topic") == t], "../") + "</section>" for t in topics)
                + (post_list([p for p in posts if not p.get("topic")], "../") if any(not p.get("topic") for p in posts) else "")
                if posts else f'<p>{esc(c["writing_soon"].strip())} Meanwhile, there are <a href="../guides/">{count} guides for research</a>.</p>')
        site.page("writing/index.html", L("Writing"), body, "writing/", f'Texts by {c["author"]} on mathematics, research and other subjects.', shape=0)
        for p in posts:
            text = re.sub(r'(src|href)="(?!https?:|/|#|mailto:|\.)([^"]+)"', r'\1="../files/\2"', p["html"])
            body = f'<article class="text alone"><p class="meta">{day(p["date"])}, {p["minutes_read"]} min</p>{text}</article>'
            data = [{"@type": "BlogPosting", "headline": p["title"], "description": p.get("description", ""), "url": f'{c["url"]}writing/{p["slug"]}/', "datePublished": p["date"].isoformat(), "inLanguage": p.get("lang", "en"), "author": site.person(), "isPartOf": {"@id": c["url"] + "#site"}}]
            site.page(f'writing/{p["slug"]}/index.html', p["title"], body, "writing/", p.get("description", ""), p["math"], lang=p.get("lang", "en"), lead=p.get("description", ""), data=data, crumbs=((L("Writing"), "writing/"),), changed=p["date"], shape=0)

        # software
        groups = list(dict.fromkeys(t["group"] for t in tools))
        body = "".join(f'<section class="row"><div class="side"><h2>{esc(L("Writing " if g == "Writing" else g))}</h2></div><div class="cards">' + "".join(tool_card(t, "../") for t in tools if t["group"] == g) + "</div></section>" for g in groups)
        data = [{"@type": "SoftwareApplication", "name": t["name"], "description": t["text"], "url": t.get("open") or t["code"], "applicationCategory": "EducationalApplication", "operatingSystem": "Any", "isAccessibleForFree": True,
                 "offers": {"@type": "Offer", "price": 0, "priceCurrency": "CAD"}, "author": site.person(), "image": f'{c["url"]}static/tools/{t["image"]}'} for t in tools]
        site.page("software/index.html", L("Software"), body, "software/", L("Free programs for mathematicians: #. Draw TikZ figures, read arXiv papers, write in LaTeX and organize research.").replace("#", ", ".join(t["name"] for t in tools)),
                  image="static/tools/" + tools[0]["image"], lead=L("Free programs for mathematicians that I have developed and continue to develop."), data=data, shape=-1)

        # podcast
        body = ""
        if episodes:
            body += f'<p><a href="{"../" if L.code != "en" else ""}../podcast/feed.xml">{L("Podcast feed")}</a>{L(", to follow the podcast in any application.")}</p>' + "".join(
                f'<article class="episode" id="{e["slug"]}"><h2>{esc(e["title"])}</h2><p class="meta">{day(e["date"])}{", " + str(e["minutes"]) + " min" if e.get("minutes") else ""}</p>'
                f'<audio controls preload="none" src="{esc(e["audio"])}"></audio>{e["html"]}</article>' for e in episodes)
            if L.code == "en":
                (out / "podcast").mkdir(exist_ok=True)
                (out / "podcast" / "feed.xml").write_text(podcast_feed(site, episodes), encoding="utf-8")
        else:
            body += f'<p>{esc(c["podcast_soon"].strip())}</p>'
        site.page("podcast/index.html", L("Podcast"), body, "podcast/", f'The podcast of {c["author"]}.', math_=any(e["math"] for e in episodes), shape=1)

        # gallery
        seasons = [s for s in SEASONS if any(q["season"] == s for q in photos)]
        body = ""
        if photos:
            if len(seasons) > 1:
                body += '<div class="filter" role="group" aria-label="Season"><button data-s="" aria-pressed="true">All</button>' + "".join(f'<button data-s="{s}" aria-pressed="false">{s.capitalize()}</button>' for s in seasons) + "</div>"
            body += photo_grid(photos, "../") + '<script src="../static/gallery.js"></script>'
        site.page("gallery/index.html", L("Gallery"), body, "gallery/", f'Photographs of Sherbrooke in every season, by {c["author"]}.', image=f"photos/{photos[0]['name']}-large.jpg" if photos else "", shape=0)

    site.speak(LANGUAGES[0])
    posts, c = texts, site.cfg
    site.page("404.html", "Page not found", f'<p>The address may have changed. <a href="{c["url"]}">Go to the first page</a> or look in the <a href="{c["url"]}guides/">guides</a>.</p>')
    (out / "feed.xml").write_text(atom(site, posts), encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {c['url']}sitemap.xml\n", encoding="utf-8")
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>" for u, d in site.paths) + "</urlset>\n", encoding="utf-8")
    (out / ".nojekyll").touch()
    print(json.dumps({"texts": len(posts), "episodes": len(episodes), "photographs": len(photos), "programs": len(tools), "guides": count}))


if __name__ == "__main__":
    try:
        build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site")
    except ValueError as error:
        sys.exit(f"The site was not changed. {error}")

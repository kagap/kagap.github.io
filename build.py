"""Build the portfolio pages from projects.json.

    python build.py

projects.json holds one entry for every project; the script sorts them by date. From it this script writes
index.html (all projects) and powerbi.html, python.html and sql.html (the same page with one tool chosen), the small WebP thumbnails in
images/thumbs/, the picture for link previews (images/og.png) and, in the notebook pages, a proper title and a bar that leads back to the portfolio.

To add a project: put its picture in images/, add an entry to projects.json and run the script. "keywords" are extra words (English and Polish) that the
search box should find the project by; they are not shown. "pick": true puts a project first on the home page. Needs Pillow.

A project with a date in the future is in the pages already, but hidden: assets/js/site.js shows its card, and counts it, from that day on (the date of the
visitor's computer). So nothing has to run for a new project to appear. Run the script again now and then, for the numbers that visitors without JavaScript see.
"""
import colorsys
import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SITE = "https://kagap.github.io/"
EMAIL = "k.molasy.km@gmail.com"
GMAIL = f"https://mail.google.com/mail/?view=cm&fs=1&to={EMAIL}"
LINKEDIN = "https://www.linkedin.com/in/kamil-molasy-5b8445165/"
GITHUB = "https://github.com/kagap"
THUMB = (720, 405)
TODAY = date.today().isoformat()
FIRST = 12                                                   # cards shown before "Show more" (site.js uses the same number)
# tool: (page, label of the main button, label of the source link)
TOOLS = {
    "Power BI": ("powerbi.html", "Open dashboard", "Source files"),
    "SQL": ("sql.html", "Open notebook", "SQL queries"),
    "Python": ("python.html", "Open notebook", "Source files"),
}
TOPICS = ["Economy", "Society", "Cities & travel", "Nature & energy", "Space", "Health & food", "Sport & culture", "Machine learning"]

e = html.escape


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def thumb(p):
    """A 16:9 WebP of the project's picture: wide charts keep their whole width on a plain background, tall pictures keep their top."""
    src = ROOT / p["image"]
    out = ROOT / "images" / "thumbs" / (src.stem + ".webp")
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        out.parent.mkdir(exist_ok=True)
        im = Image.open(src).convert("RGB")
        w, h = im.size
        if w / h > 2.0:
            nh = round(h * THUMB[0] / w)
            canvas = Image.new("RGB", THUMB, im.getpixel((2, 2)))
            canvas.paste(im.resize((THUMB[0], nh), Image.LANCZOS), (0, (THUMB[1] - nh) // 2))
        else:
            nh = max(THUMB[1], round(h * THUMB[0] / w))
            nw = round(w * nh / h)
            left = (nw - THUMB[0]) // 2
            canvas = im.resize((nw, nh), Image.LANCZOS).crop((left, 0, left + THUMB[0], THUMB[1]))
        canvas.save(out, "WEBP", quality=80, method=6)
    return out


def stripe(path):
    """The colour that stands for a project in the strip under the header: the most common strong colour of its thumbnail."""
    im = Image.open(path).convert("RGB").resize((80, 45)).quantize(24).convert("RGB")
    best, score = (120, 132, 142), 0
    for n, (r, g, b) in im.getcolors(4000):
        _, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        sc = n ** 0.5 * s * max(0, 1 - abs(l - 0.5) * 2.4)      # pale page colours and near-black headers do not count
        if sc > score:
            best, score = (r, g, b), sc
    return "#%02x%02x%02x" % best


def card(p, page_tool, pos):
    page, cta, src_label = TOOLS[p["tool"]]
    if "github.com" in p["url"]:
        cta = "View on GitHub"
    d = date.fromisoformat(p["date"])
    tags = "".join(f"<li>{e(t)}</li>" for t in p["topics"])
    source = f'<a class="source" href="{e(p["source"])}" target="_blank" rel="noopener">{src_label}<span class="vh"> of {e(p["title"])} (opens in a new tab)</span></a>' if "source" in p else ""
    off = page_tool and p["tool"] != page_tool
    lazy = "" if pos < 3 else ' loading="lazy"'
    later = p["date"] > TODAY
    return f"""<li class="card" data-tool="{e(p["tool"])}" data-topics="{e("|".join(p["topics"]))}" data-order="{p["order"]}" data-words="{e(p.get("keywords", ""))}"{' data-pick' if p.get("pick") else ''}{f' data-from="{p["date"]}"' if later else ''}{' hidden' if off or later else ''}>
<div class="shot"><img src="images/thumbs/{Path(p["image"]).stem}.webp" width="{THUMB[0]}" height="{THUMB[1]}" alt="{e(p["alt"])}"{lazy} decoding="async"></div>
<div class="body">
<p class="meta"><span>{e(p["tool"])}</span><time datetime="{p["date"]}">{d.strftime("%b %Y")}</time><span class="start">Good place to start</span></p>
<h3><a href="{e(p["url"])}" target="_blank" rel="noopener">{e(p["title"])}<span class="vh"> (opens in a new tab)</span></a></h3>
<p class="text">{e(p["text"])}</p>
<ul class="tags" aria-label="Topics">{tags}</ul>
<div class="go"><span class="cta" aria-hidden="true">{cta}<svg><use href="#i-out"/></svg></span>{source}</div>
</div>
</li>"""


def page(projects, tool):
    """One page: tool is None for the home page."""
    out = [p for p in projects if p["date"] <= TODAY]            # the ones that visitors see today
    counts = {t: sum(p["tool"] == t for p in out) for t in TOOLS}
    name = tool or "All"
    if tool:
        title = f"{tool} projects | Kamil Molasy"
        desc = f"{counts[tool]} {tool} projects by Kamil Molasy, built from public datasets."
        ordered = [p for p in projects if p["tool"] == tool] + [p for p in projects if p["tool"] != tool]
    else:
        title = "Kamil Molasy | Data portfolio"
        desc = f"{len(out)} data projects by Kamil Molasy: Power BI dashboards, Python and SQL notebooks, built from public datasets."
        ordered = [p for p in projects if p.get("pick")] + [p for p in projects if not p.get("pick")]
    url = SITE + (TOOLS[tool][0] if tool else "")
    ver = lambda f: hashlib.md5((ROOT / f).read_bytes()).hexdigest()[:8]
    chips = "".join(
        f'<li><a href="{TOOLS[t][0] if t else "./"}" data-tool="{e(t)}"{" aria-current=\"page\"" if (t or None) == tool else ""}>{e(t or "All")} <span class="n">{counts[t] if t else len(out)}</span></a></li>'
        for t in ["", *TOOLS])
    topics = "".join(f'<li><button type="button" data-topic="{e(t)}" data-key="{slug(t)}" aria-pressed="false">{e(t)} <span class="n"></span></button></li>' for t in TOPICS)
    stripes = "".join(f'<i style="background:{p["stripe"]}"></i>' for p in reversed(out))
    cards = "\n".join(card(p, tool, i) for i, p in enumerate(ordered))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}images/og.png?v={ver("images/og.png")}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1f272e">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📊</text></svg>">
<script>document.documentElement.classList.add("js");try{{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700;900&display=swap">
<link rel="stylesheet" href="assets/css/site.css?v={ver("assets/css/site.css")}">
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "37a950c07b5b42839cd71343d2604747"}}'></script><!-- End Cloudflare Web Analytics -->
</head>
<body>
<svg hidden xmlns="http://www.w3.org/2000/svg">
<symbol id="i-out" viewBox="0 0 16 16"><path d="M6 3.5H3.5v9h9V10M9.5 2.5h4v4M13.2 2.8 7.5 8.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-find" viewBox="0 0 20 20"><circle cx="8.7" cy="8.7" r="5.7" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m13 13 4.5 4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></symbol>
<symbol id="i-x" viewBox="0 0 16 16"><path d="m4 4 8 8m0-8-8 8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></symbol>
<symbol id="i-theme" viewBox="0 0 20 20"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10 3a7 7 0 0 1 0 14z" fill="currentColor"/></symbol>
<symbol id="i-up" viewBox="0 0 16 16"><path d="M8 13V3.5M3.8 7.5 8 3.3l4.2 4.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</svg>
<a class="skip" href="#projects">Skip to the projects</a>

<header class="top">
<div class="wrap">
<nav class="bar" aria-label="Main">
<a class="brand" href="./">KM</a>
<ul><li><a href="#projects">Projects</a></li><li><a href="#about">About</a></li><li><a href="#contact">Contact</a></li></ul>
<button class="theme" type="button" id="theme" aria-label="Switch between light and dark"><svg><use href="#i-theme"/></svg></button>
</nav>
<div class="hero">
<h1>Kamil Molasy</h1>
<p>I build dashboards and visualisations in Power BI and Python, and query the data behind them in SQL, to turn public datasets into stories worth a second look.</p>
<ul class="acts">
<li><details class="write" id="write"><summary class="btn main">Email me</summary><div class="ways">
<strong class="addr">{EMAIL}</strong>
<button type="button" class="btn main" data-copy="{EMAIL}" aria-live="polite">Copy address</button>
<a class="btn" href="{e(GMAIL)}" target="_blank" rel="noopener">Write in Gmail</a>
<a class="btn" href="mailto:{EMAIL}">Open my email app</a>
</div></details></li>
<li><a class="btn" href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn</a></li>
<li><a class="btn" href="{GITHUB}" target="_blank" rel="noopener">GitHub</a></li>
</ul>
</div>
</div>
<div class="stripes" aria-hidden="true">{stripes}</div>
</header>

<main id="projects" class="wrap" tabindex="-1">
<h2 id="heading">{e(tool) + " projects" if tool else "All projects"}</h2>
<div class="tools" id="tools" role="search">
<div class="find">
<svg><use href="#i-find"/></svg>
<label class="vh" for="q">Search the projects</label>
<input id="q" type="search" placeholder="Search {len(out)} projects: prices, weather, football…" autocomplete="off" enterkeyhint="search">
<button type="button" id="clear" aria-label="Clear the search" hidden><svg><use href="#i-x"/></svg></button>
</div>
<ul class="chips" id="by-tool" aria-label="Filter by tool">{chips}</ul>
</div>
<ul class="chips topics" id="by-topic" aria-label="Filter by topic">{topics}</ul>
<div class="status"><p id="status" aria-live="polite"></p><button type="button" class="link" id="reset" hidden>Clear filters</button></div>
<p class="phone">Projects open in a new tab. Dashboards read best on a larger screen or with the phone turned sideways.</p>
<ul class="grid" id="grid">
{cards}
</ul>
<div class="none" id="none" hidden>
<p>No project matches that. Try a shorter word, or look through all of them.</p>
<button type="button" class="btn solid" id="reset2">Show all projects</button>
</div>
<div class="more" id="more" hidden><button type="button" class="btn solid" id="more-btn"></button></div>
</main>

<section class="about" id="about">
<div class="wrap two">
<div>
<h2>About me</h2>
<p>I'm a data enthusiast who likes turning spreadsheets and public datasets into something people actually want to look at. Right now my toolkit is Power BI for dashboards, Python (pandas, matplotlib, Jupyter) for one-off data stories, and SQL for digging into relational data. This site is basically a running log of that.</p>
<p>Based in Bytom, Poland, always happy to talk data over email.</p>
</div>
<div id="contact">
<h2>Contact</h2>
<p class="addr">{EMAIL}</p>
<p class="mail"><button type="button" class="link" data-copy="{EMAIL}" aria-live="polite">Copy address</button><a href="{e(GMAIL)}" target="_blank" rel="noopener">Write in Gmail</a><a href="mailto:{EMAIL}">Email app</a></p>
<p><a href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn</a></p>
<p><a href="{GITHUB}" target="_blank" rel="noopener">GitHub: kagap</a></p>
</div>
</div>
</section>

<footer class="foot"><div class="wrap"><p>&copy; Kamil Molasy</p><ul>{"".join(f'<li><a href="{v[0]}">{e(t)}</a></li>' for t, v in TOOLS.items())}</ul></div></footer>
<a class="totop" id="totop" href="#tools" hidden><svg><use href="#i-up"/></svg>Search and filters</a>
<script src="assets/js/site.js?v={ver("assets/js/site.js")}"></script>
</body>
</html>
"""


def link_preview(projects):
    """images/og.png: the picture that LinkedIn and others show for a link to the site."""
    out = ROOT / "images" / "og.png"
    if out.exists():
        return
    im = Image.new("RGB", (1200, 630), "#1f272e")
    bi = [p for p in projects if p["tool"] == "Power BI"]
    pick = ([p for p in bi if p.get("pick")] + [p for p in bi if not p.get("pick")])[:6]      # two rows of three fit
    w, h, gap = 392, 220, 12
    for i, p in enumerate(pick):
        t = Image.open(ROOT / "images" / "thumbs" / (Path(p["image"]).stem + ".webp")).resize((w, h), Image.LANCZOS)
        im.paste(t, ((i % 3) * (w + gap), 210 + (i // 3) * (h + gap)))
    d = ImageDraw.Draw(im)
    d.text((48, 34), "Kamil Molasy", font=ImageFont.truetype("C:/Windows/Fonts/seguibl.ttf", 72), fill="#ffffff")
    d.text((50, 134), "Power BI, SQL and Python projects", font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 34), fill="#c4ced6")
    for i, p in enumerate(reversed(projects)):
        x = 1200 / len(projects)
        d.rectangle([i * x, 196, (i + 1) * x, 206], fill=p["stripe"])
    im.save(out, optimize=True)


BAR = ('<!-- portfolio bar --><nav style="position:sticky;top:0;z-index:99;background:#1f272e;color:#fff;font:600 16px/1.4 \'Segoe UI\',system-ui,sans-serif;padding:12px 20px">'
       '<a href="../{back}" style="color:#fff;text-decoration:underline;text-underline-offset:3px">&larr; {tool} projects by Kamil Molasy</a></nav><!-- /portfolio bar -->')


def notebooks(projects):
    """The notebook pages come from nbconvert: give them the project's title and a way back to the portfolio (safe to repeat)."""
    n = 0
    for p in projects:
        if not p["url"].startswith("notebooks/"):
            continue
        f = ROOT / p["url"]
        old = f.read_bytes().decode("utf-8")
        s = re.sub(r"<!-- portfolio bar -->.*?<!-- /portfolio bar -->", "", old, flags=re.S)
        s = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(p['title'])} | Kamil Molasy</title>", s, count=1, flags=re.S)
        s = re.sub(r"<body[^>]*>", lambda m: m.group(0) + BAR.format(back=TOOLS[p["tool"]][0], tool=p["tool"]), s, count=1)
        if s != old:
            f.write_bytes(s.encode("utf-8"))
            n += 1
    return n


def main():
    projects = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))
    projects.sort(key=lambda p: p["date"], reverse=True)      # stable: the order of the file decides inside one day
    for i, p in enumerate(projects):
        assert p["tool"] in TOOLS and p["topics"] and set(p["topics"]) <= set(TOPICS), p["title"]
        p["order"] = i
        p["stripe"] = stripe(thumb(p))
    link_preview([p for p in projects if p["date"] <= TODAY])
    for tool in [None, *TOOLS]:
        (ROOT / (TOOLS[tool][0] if tool else "index.html")).write_text(page(projects, tool), encoding="utf-8", newline="\n")
    size = sum(f.stat().st_size for f in (ROOT / "images" / "thumbs").glob("*.webp"))
    print(f"{len(projects)} projects ({sum(p['date'] > TODAY for p in projects)} with a later date), {len(TOOLS) + 1} pages, thumbnails {size / 1024:.0f} KB, notebook pages changed: {notebooks(projects)}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build the FluxDM website into a folder of static files.

usage: build.py [output folder]     (default: ../target/site)

Every page is written here so the header, footer, metadata and structured data
stay the same everywhere. Links between pages are relative, so the site works
under a project path today and at a custom domain later; only SITE changes.
"""
import html, json, os, shutil, sys

SITE = "https://solankiyogesh.github.io/fluxdm"
REPO = "https://github.com/SolankiYogesh/fluxdm"
RELEASES = REPO + "/releases/latest"
VERSION = "0.1.3"
TODAY = "2026-12-06"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "target", "site"))

NAV = [("features/", "Features"), ("download/", "Download"), ("faq/", "FAQ"), ("compare/idm-alternative/", "Compare")]
E = html.escape


def rel(depth):
    return "../" * depth if depth else "./"


def head(p, depth):
    url = f"{SITE}/{p['path']}"
    image = f"{SITE}/assets/main.png"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(b, separators=(",", ":"))}</script>\n' for b in p.get("ld", []))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(p['title'])}</title>
<meta name="description" content="{E(p['desc'])}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#09090b">
<link rel="icon" href="{rel(depth)}assets/icon.png" type="image/png">
<link rel="apple-touch-icon" href="{rel(depth)}assets/icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="FluxDM">
<meta property="og:title" content="{E(p['title'])}">
<meta property="og:description" content="{E(p['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1180">
<meta property="og:image:height" content="720">
<meta property="og:image:alt" content="FluxDM main window with active downloads and per-connection progress">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(p['title'])}">
<meta name="twitter:description" content="{E(p['desc'])}">
<meta name="twitter:image" content="{image}">
<link rel="stylesheet" href="{rel(depth)}assets/style.css">
{ld}</head>
"""


def chrome(p, body, depth):
    r = rel(depth)
    nav = "".join(
        f'<a href="{r}{href}"{" aria-current=\"page\"" if p["path"].startswith(href) else ""}>{label}</a>' for href, label in NAV
    )
    return head(p, depth) + f"""<body>
<a class="skip" href="#content">Skip to content</a>
<header class="site"><div class="wrap">
<a class="brand" href="{r}"><img src="{r}assets/icon.png" width="32" height="32" alt="">FluxDM</a>
<nav class="main" aria-label="Main">{nav}</nav>
</div></header>
<main id="content"><div class="wrap">
{body}
</div></main>
<footer class="site"><div class="wrap">
<ul>
<li><a href="{r}features/">Features</a></li>
<li><a href="{r}download/">Download</a></li>
<li><a href="{r}faq/">FAQ</a></li>
<li><a href="{r}compare/idm-alternative/">FluxDM and IDM</a></li>
<li><a href="{REPO}">Source on GitHub</a></li>
<li><a href="{REPO}/issues">Report a problem</a></li>
</ul>
<p>FluxDM is an independent project. Other product names on this site belong to their owners.</p>
</div></footer>
</body>
</html>
"""


def crumbs(items, depth):
    r = rel(depth)
    shown = " / ".join(f'<a href="{r}{h}">{E(n)}</a>' if h is not None else E(n) for n, h in items)
    return f'<p class="crumbs">{shown}</p>'


def breadcrumb_ld(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE}/{h}" if h is not None else None}
            for i, (n, h) in enumerate(items)
        ],
    }


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    return obj


APP = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "FluxDM",
    "url": SITE + "/",
    "description": "A free download manager for Windows, macOS and Linux with segmented downloads, resume, a scheduler and browser capture.",
    "applicationCategory": "UtilitiesApplication",
    "operatingSystem": "Windows, macOS, Linux",
    "softwareVersion": VERSION,
    "downloadUrl": RELEASES,
    "image": SITE + "/assets/icon.png",
    "screenshot": SITE + "/assets/main.png",
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
}
WEBSITE = {"@context": "https://schema.org", "@type": "WebSite", "name": "FluxDM", "url": SITE + "/"}

FAQ = [
    ("Is FluxDM free?",
     "Yes. FluxDM is free to download and use. It has no accounts, trial period, licence keys, adverts or telemetry."),
    ("Which operating systems does FluxDM run on?",
     "FluxDM is built for Windows, macOS and Linux. The macOS app has been tested by hand on Apple silicon. The Windows and Linux builds are tested in automated builds, and have not yet been tried by hand. The download page lists the status of each package."),
    ("How does FluxDM speed up downloads?",
     "FluxDM splits a file into pieces and downloads them over up to 32 connections at once, 16 by default. When one connection finishes early it takes over half of the largest piece still left. This helps most when a server limits the speed of each connection. It cannot go faster than your own internet connection."),
    ("Can FluxDM resume an interrupted download?",
     "Yes. A download can be resumed after you pause it, after the network drops, after a crash or after a restart. If the file changed on the server in the meantime, FluxDM will not join two different versions together. It shows whether a server supports resuming before you start."),
    ("Which browsers does FluxDM work with?",
     "FluxDM includes an extension for Chromium-based browsers. Installation is registered for Chrome, Edge, Brave, Chromium and Vivaldi. The extension takes over file downloads, adds a Download with FluxDM item to the right-click menu, and lets you pick links from the current page."),
    ("Can FluxDM download video?",
     "FluxDM can download HLS video streams. It picks the best quality, handles standard AES-128 encryption, and joins separate audio when ffmpeg is installed. Video protected by DRM is not supported."),
    ("Which download protocols are supported?",
     "HTTP, HTTPS and FTP, with HTTP and SOCKS5 proxies and Basic and Digest sign-in."),
    ("Does FluxDM collect any data about me?",
     "No. FluxDM has no telemetry and no accounts. Cookies and passwords that an unfinished download needs are stored on your own computer."),
    ("Why does my computer warn me when I open FluxDM?",
     "The apps are not code signed or notarised yet, so macOS and Windows show a warning the first time you open them. On macOS, allow the app under System Settings, Privacy and Security."),
    ("How is FluxDM different from Internet Download Manager?",
     "IDM is a long-established Windows download manager with a 30-day trial and a paid licence. FluxDM is free and also runs on macOS and Linux. The comparison page sets out the differences that can be checked."),
]


def faq_html(items, tag="h2"):
    return "\n".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in items)


def img(name, alt, w, h, eager=False):
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img src="{{r}}assets/{name}" width="{w}" height="{h}" alt="{E(alt)}" {loading}>'


PAGES = []


def add(path, title, desc, body, ld=None, depth=0, priority=None):
    PAGES.append(dict(path=path, title=title, desc=desc, body=body, ld=ld or [], depth=depth))


# ---------------------------------------------------------------- home
add(
    "",
    "FluxDM: free download manager for Windows, macOS and Linux",
    "FluxDM is a free download manager with up to 32 connections per file, resume, a scheduler and browser capture, for Windows, macOS and Linux.",
    f"""<h1>A free download manager for Windows, macOS and Linux</h1>
<p class="lead">FluxDM splits every file over up to 32 connections, resumes downloads that stop, and takes over downloads from Chrome, Edge, Brave and Vivaldi. There is no account, trial, advert or telemetry.</p>
<div class="actions">
<a class="btn primary" href="download/">Download FluxDM</a>
<a class="btn" href="{REPO}">View the source</a>
</div>
<p class="note">Version {VERSION}. Free for Windows, macOS and Linux.</p>
<div class="shot">{img("main.png", "FluxDM main window with active downloads, speed and per-connection progress", 1180, 720, True).replace("{r}", "")}</div>

<h2>What FluxDM does</h2>
<p class="answer">FluxDM is a desktop download manager. It downloads a file in several pieces at once, keeps the pieces on disk so the download can be resumed, and sorts finished files into folders by type.</p>
<div class="grid">
<div class="card"><h3>Segmented downloads</h3><p>Up to 32 connections per file, 16 by default. A connection that finishes early takes over half of the largest piece left, so none sits idle.</p></div>
<div class="card"><h3>Resume that is safe</h3><p>Continue after a pause, a dropped network, a crash or a restart. FluxDM will not join two versions of a file that changed on the server.</p></div>
<div class="card"><h3>Browser capture</h3><p>Click a file link and FluxDM opens a New download window with the file name, size and folder. Copy a link and it offers to download that too.</p></div>
<div class="card"><h3>Queue and scheduler</h3><p>Limit simultaneous downloads, set a daily or weekly schedule, and cap speed for everything or for a single download.</p></div>
</div>
<p><a href="features/">See every feature</a></p>

<h2>Know the file before you download</h2>
<p>Paste a link and FluxDM looks up the file name, size and destination folder, and tells you whether the download can be resumed. The same details appear when a download arrives from your browser or clipboard.</p>
<figure>{img("browser.png", "The New download window showing file name, size, category and folder for a file captured from the browser", 1080, 680).replace("{r}", "")}<figcaption>The New download window, shown for browser and clipboard downloads.</figcaption></figure>

<h2>Runs where you do</h2>
<p>FluxDM is built for Windows, macOS and Linux from one codebase written in Rust. It starts at login if you want it to, and waits quietly in the menu bar or system tray on macOS and Windows.</p>
<div class="actions"><a class="btn primary" href="download/">Choose your platform</a><a class="btn" href="compare/idm-alternative/">FluxDM and Internet Download Manager</a></div>

<h2>Common questions</h2>
{faq_html(FAQ[:4])}
<p><a href="faq/">More questions and answers</a></p>
""",
    ld=[clean(APP), WEBSITE],
)

# ---------------------------------------------------------------- features
add(
    "features/",
    "FluxDM features: segmented downloads, resume and scheduler",
    "Everything FluxDM does: up to 32 connections, safe resume, checksums, HLS video, bulk link grabbing, browser capture, queue, scheduler and notifications.",
    crumbs([("Home", ""), ("Features", None)], 1)
    + f"""<h1>FluxDM features</h1>
<p class="lead">What FluxDM can do today, grouped by the job it does.</p>

<h2>Download engine</h2>
<p class="answer">FluxDM downloads one file over several connections at once and keeps enough state on disk to continue after any interruption.</p>
<ul class="plain">
<li><strong>Up to 32 connections per file</strong>, 16 by default. When a connection finishes early, it takes over half of the largest remaining piece.</li>
<li><strong>Resume</strong> after pausing, a dropped network, a crash or a restart.</li>
<li><strong>File safety.</strong> FluxDM will not stitch together two versions of a file that changed on the server.</li>
<li><strong>Retries with back-off</strong>, using fewer connections when a server limits them.</li>
<li><strong>Checksums.</strong> Verify a finished file with SHA-256, SHA-1 or MD5.</li>
<li><strong>Expired links.</strong> Paste a new address and continue the same download.</li>
<li><strong>HTTP, HTTPS and FTP</strong>, HTTP and SOCKS5 proxies, and Basic and Digest sign-in.</li>
<li><strong>HLS video.</strong> Picks the best quality, handles standard AES-128, and joins separate audio when ffmpeg is installed. DRM is not supported.</li>
</ul>

<h2>Know before you download</h2>
<p>Paste a link and FluxDM looks up the <strong>file name, size and destination folder</strong> and shows whether the download can be resumed. You can change the name and folder before you start.</p>

<h2>Bulk downloads and capture</h2>
<ul class="plain">
<li>Grab all the links on a web page, find them in pasted text, or import a file of addresses.</li>
<li>Expand numbered series such as <code>file[001-100].jpg</code>.</li>
<li>Filter by name or type, then download only what you tick.</li>
<li>Copy a file address and FluxDM offers to download it.</li>
<li>Take over browser downloads, or pick links from the page you are on.</li>
</ul>
<figure>{img("bulk.png", "The bulk download dialog listing links found on a page with filters", 1180, 720).replace("{r}", "../")}<figcaption>Bulk download: filter the links found on a page, then download the ones you tick.</figcaption></figure>
<figure>{img("link-picker.png", "The browser link picker listing the downloadable links on the current page", 1280, 720).replace("{r}", "../")}<figcaption>The browser link picker.</figcaption></figure>

<h2>Organisation</h2>
<ul class="plain">
<li>Automatic categories: Video, Music, Documents, Compressed, Programs and General.</li>
<li>A queue with a limit on simultaneous downloads.</li>
<li>A daily or weekly schedule.</li>
<li>Speed limits for everything or for a single download.</li>
<li>Search, filters, a context menu on every download and a dark interface.</li>
</ul>
<figure>{img("settings.png", "The Settings dialog with the download scheduler and speed limits", 1180, 720).replace("{r}", "../")}<figcaption>Settings and the scheduler.</figcaption></figure>

<h2>Notifications and background use</h2>
<ul class="plain">
<li>A system notification when downloads finish or fail, however they were added. Downloads that finish close together share one notification.</li>
<li>FluxDM can start when you log in and wait in the menu bar or system tray on macOS and Windows.</li>
<li>Each kind of notification, and the sound, can be switched off in Settings.</li>
</ul>

<h2>Privacy</h2>
<p>FluxDM has no accounts, trials, licence keys, adverts or telemetry. Cookies and passwords that an unfinished download needs are stored on your computer.</p>
<div class="actions"><a class="btn primary" href="../download/">Download FluxDM</a></div>
""",
    ld=[breadcrumb_ld([("Home", ""), ("Features", "features/")])],
    depth=1,
)

# ---------------------------------------------------------------- download
add(
    "download/",
    "Download FluxDM for Windows, macOS and Linux",
    "Get FluxDM, the free download manager, for macOS, Windows and Linux, plus the browser extension for Chrome, Edge, Brave and Vivaldi. See what is tested.",
    crumbs([("Home", ""), ("Download", None)], 1)
    + f"""<h1>Download FluxDM</h1>
<p class="lead">FluxDM is free. Pick the package for your computer from the latest release on GitHub.</p>
<div class="actions"><a class="btn primary" href="{RELEASES}">Open the latest release</a></div>
<p class="note">Current version {VERSION}.</p>

<h2>Packages and what has been tested</h2>
<p>This table says plainly how far each package has been tried, so you know what to expect.</p>
<div class="table-wrap"><table>
<thead><tr><th>Platform</th><th>Package</th><th>Tested so far</th></tr></thead>
<tbody>
<tr><td>macOS, Apple silicon and Intel</td><td>Universal <code>.dmg</code></td><td>Developed and tested on Apple silicon. Intel has not been run.</td></tr>
<tr><td>Windows x64</td><td>Portable <code>.zip</code></td><td>Built and engine-tested in automated builds. The app has not yet been tried by hand.</td></tr>
<tr><td>Windows ARM64</td><td>Portable <code>.zip</code></td><td>Built in automated builds. Not yet run.</td></tr>
<tr><td>Linux x64 and ARM64</td><td><code>.deb</code> and <code>.tar.gz</code></td><td>Built in automated builds with an install check for the <code>.deb</code>. The app has not yet been tried by hand.</td></tr>
<tr><td>Chromium browsers</td><td>Extension <code>.zip</code></td><td>Tested in Chromium.</td></tr>
</tbody></table></div>

<h2>First launch</h2>
<p>The apps are not code signed or notarised yet, so macOS and Windows show a warning the first time you open FluxDM. On macOS, allow the app under System Settings, Privacy and Security. The packages include setup help for each platform.</p>

<h2>Browser extension</h2>
<p>The extension works in Chromium-based browsers: Chrome, Edge, Brave, Chromium and Vivaldi. Once it is on, clicking a file link opens FluxDM's New download window. Hold <kbd>Alt</kbd> and click to let the browser keep that download. You can also right-click a link and choose Download with FluxDM, or pick links from the current page.</p>

<h2>Build from source</h2>
<p>You need a recent stable Rust toolchain. The steps for each platform are in the <a href="{REPO}#from-source">README on GitHub</a>.</p>
""",
    ld=[clean(APP), breadcrumb_ld([("Home", ""), ("Download", "download/")])],
    depth=1,
)

# ---------------------------------------------------------------- faq
add(
    "faq/",
    "FluxDM FAQ: price, platforms, resume, browsers and video",
    "Answers about FluxDM: is it free, which systems it runs on, how segmented downloads work, resume, browser support, HLS video and privacy.",
    crumbs([("Home", ""), ("FAQ", None)], 1)
    + f"""<h1>Frequently asked questions</h1>
<p class="lead">Short answers about what FluxDM is and how it behaves.</p>
{faq_html(FAQ)}
<p>Something missing? <a href="{REPO}/issues">Ask on GitHub</a>.</p>
""",
    ld=[breadcrumb_ld([("Home", ""), ("FAQ", "faq/")])],
    depth=1,
)

# ---------------------------------------------------------------- compare
add(
    "compare/idm-alternative/",
    "FluxDM and Internet Download Manager: an IDM alternative",
    "A fair comparison of FluxDM and Internet Download Manager (IDM): platforms, price, trial and features. FluxDM is free and runs on Windows, macOS and Linux.",
    crumbs([("Home", ""), ("Compare", None), ("FluxDM and IDM", None)], 2)
    + f"""<h1>FluxDM and Internet Download Manager</h1>
<p class="lead">If you are looking for a free alternative to Internet Download Manager, or one that runs on macOS or Linux, this page sets out what differs.</p>
<p class="answer">Internet Download Manager (IDM) is a Windows download manager that you try for 30 days and then buy. FluxDM is a free download manager for Windows, macOS and Linux. Both split downloads over several connections, resume them and capture downloads from the browser.</p>

<h2>Side by side</h2>
<div class="table-wrap"><table>
<thead><tr><th></th><th>FluxDM</th><th>Internet Download Manager</th></tr></thead>
<tbody>
<tr><th scope="row">Operating systems</th><td>Windows, macOS and Linux</td><td>Windows 7 to Windows 11</td></tr>
<tr><th scope="row">Price</th><td>Free. No trial, no licence key.</td><td>30-day free trial, then a purchase</td></tr>
<tr><th scope="row">Segmented downloads</th><td>Up to 32 connections per file</td><td>Yes, which it calls dynamic segmentation</td></tr>
<tr><th scope="row">Resume</th><td>Yes</td><td>Yes</td></tr>
<tr><th scope="row">Scheduler</th><td>Daily or weekly</td><td>Yes</td></tr>
<tr><th scope="row">Browser capture</th><td>Chromium browsers: Chrome, Edge, Brave, Vivaldi</td><td>Chrome, Firefox, Edge, Opera, Safari and others</td></tr>
<tr><th scope="row">Telemetry and adverts</th><td>None</td><td>Not stated on its site</td></tr>
</tbody></table></div>
<p class="note">IDM details are taken from its public website, checked on 6 December 2026. Check <a href="https://www.internetdownloadmanager.com/" rel="nofollow noopener">the IDM site</a> for current information. FluxDM is not affiliated with Tonec FZE, and Internet Download Manager and IDM belong to their owner.</p>

<h2>When FluxDM fits</h2>
<ul class="plain">
<li>You use macOS or Linux, or more than one operating system.</li>
<li>You want a download manager with no trial period or licence key.</li>
<li>You use a Chromium-based browser.</li>
</ul>

<h2>When IDM may fit better</h2>
<ul class="plain">
<li>You only use Windows and want a long-established product.</li>
<li>You use Firefox or Safari, which FluxDM does not support yet.</li>
</ul>

<h2>Be aware of FluxDM's stage</h2>
<p>FluxDM is a young project. Only the macOS app has been tried by hand so far, and the apps are not yet code signed. The <a href="../../download/">download page</a> lists what has been tested.</p>
<div class="actions"><a class="btn primary" href="../../download/">Download FluxDM</a><a class="btn" href="../../features/">See the features</a></div>
""",
    ld=[breadcrumb_ld([("Home", ""), ("Compare", None), ("FluxDM and IDM", "compare/idm-alternative/")])],
    depth=2,
)


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    shutil.copy(os.path.join(HERE, "style.css"), os.path.join(OUT, "assets", "style.css"))
    shutil.copy(os.path.join(ROOT, "assets", "icon-512.png"), os.path.join(OUT, "assets", "icon.png"))
    for n in ["main.png", "browser.png", "bulk.png", "link-picker.png", "settings.png"]:
        shutil.copy(os.path.join(ROOT, "docs", "images", n), os.path.join(OUT, "assets", n))
    for p in PAGES:
        body = p["body"].replace("{r}", rel(p["depth"]))
        folder = os.path.join(OUT, p["path"])
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "index.html"), "w") as f:
            f.write(chrome(p, body, p["depth"]))
    # 404 sits at the site root but can be served from any path, so it uses absolute links.
    nf = dict(path="404.html", title="Page not found - FluxDM", desc="This page does not exist.", ld=[], depth=0)
    page = chrome(nf, '<h1>Page not found</h1><p class="lead">That address does not exist. Try the <a href="' + SITE + '/">FluxDM home page</a> or the <a href="' + SITE + '/download/">download page</a>.</p>', 0)
    page = page.replace('href="./assets', f'href="{SITE}/assets').replace('src="./assets', f'src="{SITE}/assets')
    page = page.replace('<meta name="robots" content="index, follow, max-image-preview:large">', '<meta name="robots" content="noindex">')
    page = page.replace(f'<link rel="canonical" href="{SITE}/404.html">\n', "")
    page = page.replace('href="./"', f'href="{SITE}/"')
    for href, _ in NAV:
        page = page.replace(f'href="./{href}"', f'href="{SITE}/{href}"')
    with open(os.path.join(OUT, "404.html"), "w") as f:
        f.write(page)
    urls = "".join(f"  <url><loc>{SITE}/{p['path']}</loc><lastmod>{TODAY}</lastmod></url>\n" for p in PAGES)
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    print(f"built {len(PAGES)} pages into {OUT}")


build()

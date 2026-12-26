import csv
import datetime
import html
import json
import os
import re
import shutil
import sys
import urllib.request

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT_DIR, "data", "cms_backup.csv")
ASSETS_SRC = os.path.join(ROOT_DIR, "assets")
OUT_SITE = os.path.join(ROOT_DIR, "dist")

SITE_URL = os.environ.get("SITE_URL", "https://cytobrief.pages.dev").rstrip("/")
SHEET_ID = "1N7oCNrOeLT3sZCynZdF5iphJZlX-scyZATy-rfjR1-k"
SHEET_CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid=0"
GA4_ID = "G-MB1TL2D2YQ"
GSC_TOKEN = "w8OZTVAmH4ZIcjfDMJHfaPwY492-0ObbGkllqIyYrcc"
BEEHIIV_FORM_ID = "44eaf52a-0788-4144-9656-98d88a9446fe"
FOUNDER_EMAIL = "benchbrief.bio@gmail.com"
BUILD_DATE = datetime.date.today().isoformat()
USE_STATIC_CSS = ("--use-static-css" in sys.argv) and os.path.exists(os.path.join(OUT_SITE, "assets", "styles.css"))

def style_head_block() -> str:
    if USE_STATIC_CSS:
        return '  <link rel="stylesheet" href="/assets/styles.css" />\n  <script>if (localStorage.getItem("bb_theme") === "dark") document.documentElement.classList.add("dark");</script>'
    return """  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <script>
    tailwind.config = { darkMode: 'class', theme: { extend: { fontFamily: { sans: ['Plus Jakarta Sans', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'], serif: ['Newsreader', 'Georgia', 'serif'], mono: ['IBM Plex Mono', 'monospace'] } } } };
    if (localStorage.getItem('bb_theme') === 'dark') document.documentElement.classList.add('dark');
  </script>
  <style>
    body { font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif; -webkit-font-smoothing: antialiased; }
    .font-editorial { font-family: 'Newsreader', Georgia, serif; letter-spacing: -0.022em; font-optical-sizing: auto; }
    html:not(.dark) body { background-color: #f7f4ee; color: #171614; }
    html.dark body { background-color: #111110; color: #f5f2eb; }
    .no-scrollbar::-webkit-scrollbar { display: none; }
    .no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
    article.bb-card { content-visibility: auto; contain-intrinsic-size: 560px; }
  </style>"""

def fetch_live_csv():
    if os.environ.get("SKIP_FETCH") == "1":
        return
    try:
        req = urllib.request.Request(SHEET_CSV_URL, headers={"User-Agent": "CytoBriefBuilder/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
        if b"title" in data[:300].lower():
            os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
            with open(CSV_PATH, "wb") as f:
                f.write(data)
            print("Fetched live CytoBrief CMS CSV from Google Sheets.")
    except Exception as e:
        print(f"Live sheet fetch skipped ({e}); using local data/cms_backup.csv.")

ALL_DOMAINS = [
    "AI in Bio",
    "Cancer & Immuno",
    "Cell & Molecular",
    "Pharmacology",
    "Neuroscience",
    "Microbiology",
    "Longevity & Aging",
    "CRISPR",
    "Ecology & Evolution",
    "Plant & Agri",
    "Stem Cells & Regen",
    "Biosensors",
    "Marine & AstroBio",
]

CATEGORY_LABELS = {
    "All": "All Domains",
    "AI in Bio": "AI in Biology",
    "Cancer & Immuno": "Cancer & Immunology",
    "Cell & Molecular": "Cell & Molecular Biology",
    "Pharmacology": "Pharmacology",
    "Neuroscience": "Neuroscience",
    "Microbiology": "Microbiology",
    "Longevity & Aging": "Longevity & Aging",
    "CRISPR": "CRISPR & Gene Editing",
    "Ecology & Evolution": "Ecology & Evolution",
    "Plant & Agri": "Plant & Agriculture",
    "Stem Cells & Regen": "Stem Cells & Regeneration",
    "Biosensors": "Biosensors & Diagnostics",
    "Marine & AstroBio": "Marine & Astrobiology",
}

def display_cat(cat: str) -> str:
    return CATEGORY_LABELS.get(cat, cat)

IF_TIERS = [
    {"id": "50+",   "label": "50+ IF",       "short": "IF 50+",    "rank": 0},
    {"id": "30-50", "label": "30–50 IF",     "short": "IF 30–50",  "rank": 1},
    {"id": "10-30", "label": "10–30 IF",     "short": "IF 10–30",  "rank": 2},
    {"id": "<=10",  "label": "10 & Below",   "short": "IF ≤ 10",   "rank": 3},
]

# Clarivate JCR 2025/2026 Journal Impact Factor tiers (lowercase normalized keys)
JOURNAL_IF_TIERS = {
    # 50+ Impact Factor
    "the lancet": "50+",
    "lancet": "50+",
    "nejm": "50+",
    "new england journal of medicine": "50+",
    "nejm / intellia": "50+",
    "jama": "50+",
    "nature": "50+",
    "nature medicine": "50+",
    "cancer cell": "50+",
    "annals of oncology": "50+",
    "nature reviews microbiology": "50+",
    "nature reviews drug discovery": "50+",
    "nature reviews molecular cell biology": "50+",
    "nature reviews cancer": "50+",
    "nature reviews immunology": "50+",
    "nature reviews genetics": "50+",
    "nature reviews clinical oncology": "50+",
    "nature reviews materials": "50+",
    "chemical reviews": "50+",
    "ca: a cancer journal for clinicians": "50+",
    "signal transduction and targeted therapy": "50+",

    # 30-50 Impact Factor
    "science": "30-50",
    "cell": "30-50",
    "journal of clinical oncology": "30-50",
    "nature biotechnology": "30-50",
    "bmj": "30-50",
    "nature nanotechnology": "30-50",
    "cell metabolism": "30-50",
    "nature genetics": "30-50",
    "the lancet oncology": "30-50",
    "lancet oncology": "30-50",
    "immunity": "30-50",
    "nature materials": "30-50",
    "nature immunology": "30-50",
    "nature cancer": "30-50",
    "molecular cancer": "30-50",

    # 10-30 Impact Factor
    "nature methods": "10-30",
    "nature neuroscience": "10-30",
    "nature chemistry": "10-30",
    "matter": "10-30",
    "nature communications": "10-30",
    "advanced science": "10-30",
    "nucleic acids research": "10-30",
    "nature structural & molecular biology": "10-30",
    "science advances": "10-30",
    "gut microbes": "10-30",
    "genome biology": "10-30",
    "carbohydrate polymers": "10-30",
    "nature cell biology": "10-30",
    "nature chemical biology": "10-30",
    "nature microbiology": "10-30",
    "nature biomedical engineering": "10-30",
    "nature aging": "10-30",
    "nature metabolism": "10-30",
    "molecular cell": "10-30",
    "science translational medicine": "10-30",
    "pnas": "10-30",
    "cell stem cell": "10-30",
    "cancer discovery": "10-30",
    "cancer research": "10-30",
    "clinical cancer research": "10-30",
    "journal of clinical investigation": "10-30",
}

def normalize_if_override(raw_val) -> str:
    v = str(raw_val or "").strip().lower().replace("–", "-").replace(" ", "")
    if not v:
        return ""
    if v in ("50+", ">50", ">=50"):
        return "50+"
    if v in ("30-50", "30to50"):
        return "30-50"
    if v in ("10-30", "10to30"):
        return "10-30"
    if v in ("<=10", "<10", "10&below", "10andbelow", "below10", "0-10"):
        return "<=10"
    try:
        num = float(v.replace("+", ""))
        if num >= 50:
            return "50+"
        if num >= 30:
            return "30-50"
        if num > 10:
            return "10-30"
        return "<=10"
    except Exception:
        return ""

def classify_if_tier(source: str, raw_override: str = "") -> str:
    ov = normalize_if_override(raw_override)
    if ov:
        return ov
    s = (source or "").strip().lower()
    if s in JOURNAL_IF_TIERS:
        return JOURNAL_IF_TIERS[s]
    # Prefix/keyword fallbacks for composite source strings
    if "nature reviews" in s or s.startswith("nejm") or "the lancet" in s:
        return "50+"
    return "<=10"

IF_BADGE_MAP = {
    "50+":   ("IF 50+",   "bg-amber-400/20 text-amber-200 border-amber-300/35"),
    "30-50": ("IF 30–50", "bg-emerald-400/20 text-emerald-200 border-emerald-300/35"),
    "10-30": ("IF 10–30", "bg-sky-400/20 text-sky-200 border-sky-300/35"),
    "<=10":  ("IF ≤ 10",  "bg-stone-400/20 text-stone-200 border-stone-300/30"),
}


DOMAIN_COVER_KEY = {
    "CRISPR": "genomics",
    "Longevity & Aging": "genomics",
    "Cancer & Immuno": "immuno",
    "Stem Cells & Regen": "immuno",
    "AI in Bio": "aibio",
    "Biosensors": "aibio",
    "Neuroscience": "neuro",
    "Cell & Molecular": "organelle",
    "Microbiology": "organelle",
    "Marine & AstroBio": "organelle",
    "Pharmacology": "pharma",
    "Plant & Agri": "pharma",
    "Ecology & Evolution": "pharma",
}

DOMAIN_ACCENT = {
    "AI in Bio": "#1d4ed8",
    "Cancer & Immuno": "#be123c",
    "CRISPR": "#0f5132",
    "Biosensors": "#0f766e",
    "Neuroscience": "#6d28d9",
    "Microbiology": "#047857",
    "Cell & Molecular": "#0369a1",
    "Stem Cells & Regen": "#b45309",
    "Longevity & Aging": "#9a3412",
    "Pharmacology": "#4338ca",
    "Plant & Agri": "#15803d",
    "Ecology & Evolution": "#3f6212",
    "Marine & AstroBio": "#0e7490",
}

STAGE_STYLES = {
    "Human Trial": ("bg-emerald-500/15 text-emerald-800 dark:text-emerald-300 border-emerald-600/25", "#10b981"),
    "Mouse Model": ("bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-600/25", "#f59e0b"),
    "In Vitro": ("bg-sky-500/15 text-sky-800 dark:text-sky-300 border-sky-600/25", "#0ea5e9"),
    "In Silico": ("bg-violet-500/15 text-violet-800 dark:text-violet-300 border-violet-600/25", "#8b5cf6"),
}


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")
    return s[:72].rstrip("-") or "brief"


def estimate_read_sec(paper: dict) -> int:
    words = len(" ".join([paper["title"], paper["f1"], paper["f2"], paper["f3"], paper["caveat"]]).split())
    return max(40, min(75, round(words / 2.6 / 5) * 5))


def load_papers():
    papers = []
    seen_slugs = set()
    with open(CSV_PATH, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        raw_rows = list(reader)

    # Reverse so the most recently appended rows appear first!
    for idx, r in enumerate(reversed(raw_rows), 1):
        status = (r.get("status") or "").strip().lower()
        title = (r.get("title") or "").strip()
        if not title or status != "published":
            continue
        base_slug = slugify(title)
        slug = base_slug
        n = 2
        while slug in seen_slugs:
            slug = f"{base_slug}-{n}"
            n += 1
        seen_slugs.add(slug)

        try:
            q_ans = int(str(r.get("quiz_ans", "0")).strip())
            if q_ans not in (0, 1, 2):
                q_ans = 0
        except Exception:
            q_ans = 0

        cat = (r.get("category") or "Cell & Molecular").strip()
        stage = (r.get("stage") or "In Vitro").strip()
        paper = {
            "id": f"bb-{idx:03d}",
            "slug": slug,
            "title": title,
            "category": cat,
            "stage": stage,
            "source": (r.get("source") or "Peer-Reviewed Journal").strip(),
            "date": (r.get("date") or "2026").strip(),
            "f1": (r.get("f1") or "").strip(),
            "f2": (r.get("f2") or "").strip(),
            "f3": (r.get("f3") or "").strip(),
            "caveat": (r.get("caveat") or "").strip(),
            "url": (r.get("url") or "").strip(),
            "quiz_q": (r.get("quiz_q") or "").strip(),
            "opts": [
                (r.get("opt1") or "").strip(),
                (r.get("opt2") or "").strip(),
                (r.get("opt3") or "").strip(),
            ],
            "quiz_ans": q_ans,
            "image_url": (r.get("image_url") or "").strip(),
        }
        paper["read_sec"] = estimate_read_sec(paper)
        paper["if_tier"] = classify_if_tier(paper["source"], r.get("impact_factor", ""))
        papers.append(paper)
    return papers


def prepare_assets():
    dst_assets = os.path.join(OUT_SITE, "assets")
    os.makedirs(os.path.join(dst_assets, "covers"), exist_ok=True)
    for fname in os.listdir(os.path.join(ASSETS_SRC, "covers")):
        shutil.copy2(os.path.join(ASSETS_SRC, "covers", fname), os.path.join(dst_assets, "covers", fname))
    og_src = os.path.join(ASSETS_SRC, "og-cover.jpg")
    if os.path.exists(og_src):
        shutil.copy2(og_src, os.path.join(dst_assets, "og-cover.jpg"))


def render_paper_page(paper: dict, all_papers: list) -> str:
    esc = html.escape
    slug = paper["slug"]
    canonical = f"{SITE_URL}/brief/{slug}.html"
    desc = f"{paper['f1']} ({paper['source']}, {paper['date']} · {paper['stage']})"
    if len(desc) > 158:
        desc = desc[:155].rstrip() + "..."
    cover_key = DOMAIN_COVER_KEY.get(paper["category"], "genomics")
    cover_src = paper["image_url"] if paper["image_url"] else f"/assets/covers/{cover_key}.jpg"
    stage_cls, stage_dot = STAGE_STYLES.get(paper["stage"], STAGE_STYLES["In Vitro"])
    accent = DOMAIN_ACCENT.get(paper["category"], "#0f5132")

    # 3 related papers in same category (fallback to latest)
    related = [p for p in all_papers if p["category"] == paper["category"] and p["slug"] != slug][:3]
    if len(related) < 3:
        for p in all_papers:
            if p["slug"] != slug and p not in related:
                related.append(p)
            if len(related) == 3:
                break

    related_html = "\n".join(
        f"""<a href="/brief/{esc(rp['slug'])}.html" class="group block p-4 rounded-xl bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 hover:border-[#0f5132] dark:hover:border-emerald-400 transition-all">
          <div class="flex items-center gap-2 text-[11px] font-mono uppercase tracking-wider text-[#0f5132] dark:text-emerald-400 mb-1.5">
            <span>{esc(display_cat(rp['category']))}</span>
            <span class="text-stone-400">·</span>
            <span class="text-stone-500 dark:text-stone-400">{esc(rp['stage'])}</span>
          </div>
          <h3 class="font-editorial text-base font-medium leading-snug text-[#171614] dark:text-[#f5f2eb] group-hover:text-[#0f5132] dark:group-hover:text-emerald-300 transition-colors">{esc(rp['title'])}</h3>
          <p class="text-xs text-stone-500 dark:text-stone-400 mt-2">{esc(rp['source'])} · {esc(rp['date'])} · <span class="whitespace-nowrap">{rp['read_sec']} sec</span></p>
        </a>"""
        for rp in related
    )

    quiz_buttons = "\n".join(
        f"""<button type="button" data-opt="{i}" class="quiz-opt w-full text-left px-4 py-3 rounded-xl border border-[#e2dcd0] dark:border-stone-700 bg-[#faf8f4] dark:bg-stone-900 hover:border-[#0f5132] dark:hover:border-emerald-400 text-sm text-[#171614] dark:text-stone-100 transition-all flex items-center gap-3">
          <span class="w-6 h-6 rounded-full border border-stone-300 dark:border-stone-600 flex items-center justify-center text-xs font-mono shrink-0">{chr(65+i)}</span>
          <span>{esc(opt)}</span>
        </button>"""
        for i, opt in enumerate(paper["opts"]) if opt
    )

    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": paper["title"],
        "description": desc,
        "datePublished": BUILD_DATE,
        "author": {"@type": "Person", "name": "Shivam Saini"},
        "publisher": {
            "@type": "Organization",
            "name": "CytoBrief",
            "url": SITE_URL,
        },
        "mainEntityOfPage": canonical,
        "image": f"{SITE_URL}/assets/og-cover.jpg",
        "articleSection": display_cat(paper["category"]),
        "citation": paper["url"],
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(paper['title'])} — CytoBrief</title>
  <meta name="google-site-verification" content="{GSC_TOKEN}" />
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA4_ID}');
  </script>
  <meta name="description" content="{esc(desc)}" />
  <meta name="author" content="Shivam Saini" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="CytoBrief" />
  <meta property="og:title" content="{esc(paper['title'])} — CytoBrief" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{SITE_URL}/assets/og-cover.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(paper['title'])} — CytoBrief" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_URL}/assets/og-cover.jpg" />
  <script type="application/ld+json">{json_ld}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
{style_head_block()}
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-30 bg-[#f7f4ee] dark:bg-[#111110] border-b border-[#e5dfd3] dark:border-stone-800">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
      <a href="/" class="flex items-center gap-2.5 group">
        <div class="w-8 h-8 rounded-lg bg-[#0f5132] flex items-center justify-center text-[#f7f4ee] font-bold text-sm">
          <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
        </div>
        <div>
          <span class="font-editorial text-xl font-semibold tracking-tight text-[#171614] dark:text-[#f5f2eb] group-hover:text-[#0f5132] dark:group-hover:text-emerald-400">CytoBrief</span>
          <span class="hidden sm:inline text-xs text-stone-500 dark:text-stone-400 ml-2">60-sec biology</span>
        </div>
      </a>
      <div class="flex items-center gap-2">
        <a href="/" class="px-3 py-1.5 rounded-lg text-xs font-semibold text-stone-700 dark:text-stone-300 border border-[#e2dcd0] dark:border-stone-700 hover:border-[#0f5132] transition-colors">← All Briefs</a>
        <a href="/#subscribe" class="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 hover:opacity-90 transition-opacity">Weekly Digest</a>
      </div>
    </div>
  </header>

  <main class="flex-1 max-w-4xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10">
    <article class="bg-white dark:bg-[#191816] rounded-2xl border border-[#e5dfd3] dark:border-stone-800 overflow-hidden shadow-sm">
      <div class="h-1 w-full bg-[#0f5132] dark:bg-emerald-400"></div>
      <div class="relative aspect-[16/10] sm:aspect-[16/7] w-full bg-stone-950 overflow-hidden">
        <img src="{esc(cover_src)}" alt="{esc(paper['title'])}" class="w-full h-full object-cover opacity-90" />
        <div class="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent"></div>
        <div class="absolute top-4 left-4 flex flex-wrap items-center gap-2">
          <span class="px-3 py-1 rounded-md text-xs font-mono font-semibold uppercase tracking-wider bg-[#f7f4ee]/95 text-[#171614]">{esc(display_cat(paper['category']))}</span>
          <span class="px-2.5 py-1 rounded-md text-[11px] font-mono font-semibold bg-black/75 text-white border border-white/15 flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full" style="background-color:{stage_dot}"></span>{esc(paper['stage'])}
          </span>
          <span class="px-2.5 py-1 rounded-md text-[11px] font-mono font-semibold bg-black/75 border {IF_BADGE_MAP.get(paper['if_tier'], IF_BADGE_MAP['<=10'])[1]}">{IF_BADGE_MAP.get(paper['if_tier'], IF_BADGE_MAP['<=10'])[0]}</span>
        </div>
        <div class="absolute bottom-3 left-4 right-4 flex items-center justify-between text-xs font-mono text-stone-200">
          <span>{esc(paper['source'])} · {esc(paper['date'])}</span>
          <span>{paper['read_sec']} sec read</span>
        </div>
      </div>

      <div class="p-6 sm:p-8 space-y-6">
        <h1 class="font-editorial text-2xl sm:text-4xl font-medium leading-[1.15] text-[#171614] dark:text-[#f5f2eb]">{esc(paper['title'])}</h1>

        <div class="space-y-3.5 text-[15px] sm:text-base leading-relaxed text-stone-800 dark:text-stone-200">
          <div class="flex gap-3"><span class="mt-2 w-2 h-2 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><p>{esc(paper['f1'])}</p></div>
          <div class="flex gap-3"><span class="mt-2 w-2 h-2 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><p>{esc(paper['f2'])}</p></div>
          <div class="flex gap-3"><span class="mt-2 w-2 h-2 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><p>{esc(paper['f3'])}</p></div>
        </div>

        <div class="rounded-xl p-4 sm:p-5 bg-amber-50/80 dark:bg-amber-950/25 border border-amber-300/60 dark:border-amber-700/40">
          <div class="text-[11px] font-mono font-semibold uppercase tracking-wider text-amber-900 dark:text-amber-300 mb-1">Wet-Lab Caveat &amp; Limitation</div>
          <p class="text-sm leading-relaxed text-amber-950 dark:text-amber-100/90">{esc(paper['caveat'])}</p>
        </div>

        <div class="rounded-xl p-5 bg-[#faf8f4] dark:bg-stone-900/60 border border-[#e5dfd3] dark:border-stone-800 space-y-3" id="quizBox" data-ans="{paper['quiz_ans']}">
          <div class="flex items-center justify-between">
            <span class="text-[11px] font-mono font-semibold uppercase tracking-wider text-[#0f5132] dark:text-emerald-400">1-Tap Comprehension Check</span>
            <span id="quizStatus" class="text-xs font-mono text-stone-500">Pick 1 answer</span>
          </div>
          <p class="font-medium text-sm sm:text-base text-[#171614] dark:text-[#f5f2eb]">{esc(paper['quiz_q'])}</p>
          <div class="space-y-2">{quiz_buttons}</div>
        </div>

        <div class="pt-2 flex flex-wrap items-center justify-between gap-3 border-t border-[#e5dfd3] dark:border-stone-800">
          <a href="{esc(paper['url'])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 hover:opacity-90 transition-opacity">Read Primary Paper ↗</a>
          <div class="flex items-center gap-2">
            <button id="copyBriefLink" type="button" class="px-3.5 py-2.5 rounded-xl text-xs font-semibold border border-[#e2dcd0] dark:border-stone-700 text-stone-700 dark:text-stone-300 hover:border-[#0f5132] transition-colors">Copy Share Link</button>
            <a href="/" class="px-3.5 py-2.5 rounded-xl text-xs font-semibold border border-[#e2dcd0] dark:border-stone-700 text-stone-700 dark:text-stone-300 hover:border-[#0f5132] transition-colors">Explore All Briefs</a>
          </div>
        </div>
      </div>
    </article>

    <section class="mt-10 space-y-4">
      <div class="flex items-center justify-between">
        <h2 class="text-xs font-mono font-semibold uppercase tracking-wider text-stone-500 dark:text-stone-400">Related 60-Second Briefs</h2>
        <a href="/" class="text-xs font-semibold text-[#0f5132] dark:text-emerald-400 hover:underline">View full archive →</a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">{related_html}</div>
    </section>
  </main>

  <footer class="mt-12 border-t border-[#e5dfd3] dark:border-stone-800 py-6">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 flex flex-wrap items-center justify-between gap-3 text-xs text-stone-500 dark:text-stone-400">
      <span>CytoBrief · Curated by Shivam Saini · Founder &amp; Editor</span>
      <div class="flex items-center gap-4">
        <a href="mailto:{FOUNDER_EMAIL}" class="hover:underline">Contact</a>
        <a href="/sitemap.html" class="hover:underline">All Briefs Index</a>
        <a href="/" class="hover:underline">Front Page</a>
      </div>
    </div>
  </footer>

  <script>
    const quizBox = document.getElementById('quizBox');
    const correctIdx = Number(quizBox.dataset.ans || 0);
    let answered = false;
    quizBox.querySelectorAll('.quiz-opt').forEach(btn => {{
      btn.addEventListener('click', () => {{
        if (answered) return;
        answered = true;
        const picked = Number(btn.dataset.opt);
        const status = document.getElementById('quizStatus');
        quizBox.querySelectorAll('.quiz-opt').forEach(b => {{
          const idx = Number(b.dataset.opt);
          if (idx === correctIdx) {{
            b.classList.add('border-emerald-600', 'bg-emerald-50', 'dark:bg-emerald-950/40', 'font-semibold');
          }} else if (idx === picked && picked !== correctIdx) {{
            b.classList.add('border-rose-500', 'bg-rose-50', 'dark:bg-rose-950/40');
          }}
        }});
        status.textContent = picked === correctIdx ? '✓ Correct!' : 'Review highlighted answer';
        if (typeof gtag === 'function') gtag('event', 'brief_page_quiz', {{ slug: '{esc(slug)}', correct: picked === correctIdx }});
      }});
    }});

    document.getElementById('copyBriefLink').addEventListener('click', async function() {{
      try {{
        await navigator.clipboard.writeText(window.location.href);
        this.textContent = '✓ Link Copied';
        setTimeout(() => {{ this.textContent = 'Copy Share Link'; }}, 2000);
      }} catch (e) {{}}
    }});
  </script>
</body>
</html>"""


def render_index_html(papers: list) -> str:
    # Include top 12 papers in ItemList JSON-LD for strong homepage SEO
    item_list = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "CytoBrief",
        "alternateName": "CytoBrief — 60-Second Biology Research",
        "url": f"{SITE_URL}/",
        "description": "60-second peer-reviewed biology and biotech research briefs curated by Shivam Saini across 13 life-science domains.",
        "publisher": {"@type": "Person", "name": "Shivam Saini"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(papers),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "url": f"{SITE_URL}/brief/{p['slug']}.html",
                    "name": p["title"],
                }
                for i, p in enumerate(papers[:12])
            ],
        },
    }

    # Noscript static links for crawlers
    noscript_links = "\n".join(
        f'<li><a href="/brief/{html.escape(p["slug"])}.html">{html.escape(p["title"])}</a> — {html.escape(p["category"])} ({html.escape(p["stage"])}, {html.escape(p["source"])} {html.escape(p["date"])})</li>'
        for p in papers[:40]
    )

    # Embed full papers JSON directly in index.html so it works both standalone (Canvas/file preview) AND live on Netlify with zero fetch failure!
    papers_json = json.dumps(papers, ensure_ascii=False).replace("</script>", "<\\/script>")
    domains_json = json.dumps(ALL_DOMAINS, ensure_ascii=False)
    cat_labels_json = json.dumps(CATEGORY_LABELS, ensure_ascii=False)
    if_tiers_json = json.dumps(IF_TIERS, ensure_ascii=False)
    journal_if_json = json.dumps(JOURNAL_IF_TIERS, ensure_ascii=False)
    cover_map_json = json.dumps(DOMAIN_COVER_KEY, ensure_ascii=False)
    accent_map_json = json.dumps(DOMAIN_ACCENT, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CytoBrief — 60-Second Biology &amp; Biotech Research</title>
  <meta name="google-site-verification" content="{GSC_TOKEN}" />
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA4_ID}');
    window.trackBenchEvent = function(eventName, params) {{
      if (typeof window.gtag === 'function') window.gtag('event', eventName, params || {{}});
    }};
  </script>
  <meta name="description" content="CytoBrief delivers {len(papers)}+ peer-reviewed biology and biotech research briefs in 60 seconds across AI in Bio, Cancer &amp; Immunology, CRISPR, Neuroscience, Pharmacology, and more — curated by Shivam Saini." />
  <meta name="keywords" content="CytoBrief, biology research summaries, 60-second biology, biotech news, CRISPR, AI in biology, cancer immunology, neuroscience, pharmacology, life sciences brief" />
  <meta name="author" content="Shivam Saini" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{SITE_URL}/" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="CytoBrief" />
  <meta property="og:title" content="CytoBrief — 60-Second Biology &amp; Biotech Research" />
  <meta property="og:description" content="{len(papers)}+ peer-reviewed biology and biotech papers distilled into 60-second briefs with key findings, wet-lab caveats, and evidence stages." />
  <meta property="og:url" content="{SITE_URL}/" />
  <meta property="og:image" content="{SITE_URL}/assets/og-cover.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="CytoBrief — 60-Second Biology &amp; Biotech Research" />
  <meta name="twitter:description" content="{len(papers)}+ peer-reviewed biology and biotech papers distilled into 60-second briefs with key findings and wet-lab caveats." />
  <meta name="twitter:image" content="{SITE_URL}/assets/og-cover.jpg" />
  <script type="application/ld+json">{json.dumps(item_list, ensure_ascii=False)}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
{style_head_block()}
</head>
<body class="min-h-screen flex flex-col">
  <!-- TOP MASTHEAD -->
  <header class="sticky top-0 z-30 bg-[#f7f4ee] dark:bg-[#111110] border-b border-[#e5dfd3] dark:border-stone-800">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
      <button id="brandResetBtn" type="button" class="flex items-center gap-2.5 text-left group">
        <div class="w-9 h-9 rounded-xl bg-[#0f5132] flex items-center justify-center text-[#f7f4ee] shadow-sm shrink-0">
          <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <span class="font-editorial text-2xl font-semibold leading-none text-[#171614] dark:text-[#f5f2eb]">CytoBrief</span>
            <span id="briefCountBadge" class="px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold uppercase tracking-wider bg-[#0f5132]/12 dark:bg-emerald-400/15 text-[#0f5132] dark:text-emerald-300">• {len(papers)} BRIEFS</span>
          </div>
          <p class="hidden sm:block text-[11px] text-stone-500 dark:text-stone-400 mt-0.5">Curated by Shivam Saini · 60-sec biology</p>
        </div>
      </button>

      <div class="flex items-center gap-2">
        <div id="hudPill" class="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 text-xs font-medium">
          <span class="text-amber-600 dark:text-amber-400 font-semibold">🔥 <span id="streakVal">1</span>d</span>
          <span class="text-stone-300 dark:text-stone-700">·</span>
          <span class="font-mono font-semibold text-[#171614] dark:text-[#f5f2eb]"><span id="xpVal">0</span> XP</span>
          <span class="text-stone-300 dark:text-stone-700">·</span>
          <span id="rankVal" class="text-stone-500 dark:text-stone-400">Lab Intern</span>
        </div>

        <button id="themeToggleBtn" type="button" aria-label="Toggle theme" class="p-2 rounded-xl bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 text-stone-600 dark:text-stone-300 hover:border-[#0f5132] transition-colors">
          <svg class="w-4 h-4 dark:hidden" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
          <svg class="w-4 h-4 hidden dark:block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
        </button>

        <button id="savedFilterBtn" type="button" class="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 text-xs font-semibold text-stone-700 dark:text-stone-200 hover:border-[#0f5132] transition-colors">
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>
          <span class="hidden sm:inline">Saved</span>
          <span id="savedCount" class="px-1.5 py-0.5 rounded-md bg-stone-100 dark:bg-stone-800 text-[10px] font-mono">0</span>
        </button>

        <button id="openSubscribeBtn" type="button" class="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 text-xs font-semibold hover:opacity-95 transition-opacity shadow-sm">
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>
          <span class="hidden sm:inline">Weekly Digest</span>
        </button>
      </div>
    </div>

  </header>

  <!-- DOMAIN & CONTROL RIBBON (Scrolls naturally so mobile screen stays open) -->
  <section aria-label="Filters" class="border-b border-[#e5dfd3] dark:border-stone-800 bg-[#f7f4ee] dark:bg-[#111110]">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 py-2.5">
        <div id="domainBar" class="flex flex-nowrap overflow-x-auto no-scrollbar sm:flex-wrap items-center gap-2 pb-0.5 sm:pb-0"></div>
      </div>

      <!-- Expandable extra domains drawer (never reorders top row) -->
      <div id="moreDomainsDrawer" class="hidden border-t border-[#e5dfd3]/70 dark:border-stone-800/70 bg-[#f2eee4]/80 dark:bg-[#161513]">
        <div id="moreDomainsList" class="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center gap-2"></div>
      </div>

      <!-- Journal Impact Factor Filter + Search & Mode Ribbon -->
      <div class="border-t border-[#e5dfd3]/65 dark:border-stone-800/70 bg-[#f3efe6]/75 dark:bg-[#141311]">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 py-2 flex flex-col lg:flex-row lg:items-center justify-between gap-2.5">
          <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-0.5 lg:pb-0">
            <span class="shrink-0 text-[11px] font-mono font-semibold uppercase tracking-wider text-stone-500 dark:text-stone-400">Impact Factor</span>
            <div id="ifBar" class="flex items-center gap-1.5"></div>
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <div class="relative flex-1 sm:flex-none">
              <svg class="w-3.5 h-3.5 text-stone-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
              <input id="searchInput" type="search" placeholder="Search papers, genes..." class="w-full sm:w-60 pl-8 pr-3 py-1.5 rounded-xl text-xs bg-white dark:bg-[#191816] border border-[#e2dcd0] dark:border-stone-700 text-[#171614] dark:text-white focus:outline-none focus:border-[#0f5132]" />
            </div>

            <div class="inline-flex rounded-xl bg-[#ede8dd] dark:bg-stone-900 p-0.5 border border-[#e2dcd0] dark:border-stone-800 shrink-0">
              <button id="modeFrontBtn" type="button" class="px-2.5 py-1 rounded-lg text-xs font-semibold transition-all">Front Page</button>
              <button id="modeFocusBtn" type="button" class="px-2.5 py-1 rounded-lg text-xs font-semibold transition-all">60s Focus</button>
            </div>
          </div>
        </div>
      </div>
  </section>

  <!-- MAIN CONTENT -->
  <main id="appMain" class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8"></main>

  <!-- FOOTER -->
  <footer class="mt-14 border-t border-[#e5dfd3] dark:border-stone-800 bg-[#f2eee4]/60 dark:bg-[#151412]">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
      <div>
        <div class="flex items-center gap-2">
          <span class="font-editorial text-lg font-semibold text-[#171614] dark:text-[#f5f2eb]">CytoBrief</span>
          <span class="text-xs text-stone-400">·</span>
          <span class="text-xs text-stone-600 dark:text-stone-400">Curated by Shivam Saini · Founder &amp; Editor</span>
        </div>
        <p class="text-xs text-stone-500 dark:text-stone-400 mt-1">Peer-reviewed biology &amp; biotech papers distilled into 60-second briefs with real evidence stages and wet-lab caveats.</p>
      </div>
      <div class="flex flex-wrap items-center gap-3 text-xs">
        <a href="/sitemap.html" class="px-3 py-1.5 rounded-lg border border-[#e2dcd0] dark:border-stone-700 font-semibold text-stone-700 dark:text-stone-300 hover:border-[#0f5132] transition-colors">All Briefs Index</a>
        <button id="footerSponsorBtn" type="button" class="px-3 py-1.5 rounded-lg border border-[#e2dcd0] dark:border-stone-700 font-semibold text-stone-700 dark:text-stone-300 hover:border-[#0f5132] transition-colors">Partner / Sponsor</button>
        <button id="footerSubscribeBtn" type="button" class="px-3 py-1.5 rounded-lg bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 font-semibold hover:opacity-90 transition-opacity">Free Weekly Digest</button>
      </div>
    </div>
  </footer>

  <!-- MODAL 1: Brief Reader Modal -->
  <div id="readerModal" class="hidden fixed inset-0 z-50 bg-stone-950/75 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-white dark:bg-[#191816] rounded-2xl shadow-2xl border border-[#e5dfd3] dark:border-stone-800 w-full max-w-2xl max-h-[90vh] overflow-y-auto">
      <div id="readerModalBody" class="p-6 sm:p-7"></div>
    </div>
  </div>

  <!-- MODAL 2: Free Weekly Digest (Live beehiiv Embed with Loading State) -->
  <div id="subscribeModal" class="hidden fixed inset-0 z-50 bg-stone-950/75 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-white dark:bg-[#191816] rounded-2xl shadow-2xl border border-[#e5dfd3] dark:border-stone-800 w-full max-w-lg max-h-[90vh] overflow-y-auto">
      <div class="p-5 border-b border-[#e5dfd3] dark:border-stone-800 flex items-center justify-between">
        <div>
          <h2 class="font-editorial text-xl font-medium text-[#171614] dark:text-[#f5f2eb]">Free Monday 8 AM Digest</h2>
          <p class="text-xs text-stone-500 dark:text-stone-400 mt-0.5">Top 5 biology breakthroughs in 3 minutes. Zero press-release hype.</p>
        </div>
        <button id="closeSubscribeBtn" type="button" class="p-1.5 rounded-lg text-stone-400 hover:text-stone-600 dark:hover:text-stone-200 hover:bg-stone-100 dark:hover:bg-stone-800">
          <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
        </button>
      </div>

      <div class="p-5 space-y-4">
        <div class="rounded-xl p-3.5 border border-[#0f5132]/20 dark:border-emerald-400/25 bg-[#0f5132]/[0.06] dark:bg-emerald-400/10 space-y-1">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-[#171614] dark:text-[#f5f2eb]">CytoBrief Weekly</span>
            <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold uppercase tracking-wider bg-[#0f5132]/15 dark:bg-emerald-400/20 text-[#0f5132] dark:text-emerald-300">100% Free</span>
          </div>
          <p class="text-xs text-stone-600 dark:text-stone-300 leading-relaxed">
            5 bench-checked papers every Monday morning with evidence-stage tags and wet-lab caveats. Unsubscribe anytime.
          </p>
        </div>

        <div id="beehiivEmbedContainer" class="relative w-full min-h-[170px] rounded-xl overflow-hidden bg-[#faf8f4] dark:bg-stone-900/50 border border-[#e5dfd3] dark:border-stone-800">
          <div id="beehiivLoader" class="absolute inset-0 flex flex-col items-center justify-center gap-2 text-xs text-stone-500 dark:text-stone-400 pointer-events-none">
            <div class="w-5 h-5 rounded-full border-2 border-[#0f5132] border-t-transparent animate-spin"></div>
            <span>Loading subscribe form...</span>
          </div>
          <script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="{BEEHIIV_FORM_ID}"></script>
        </div>
      </div>
    </div>
  </div>

  <!-- MODAL 3: Sponsor Inquiry -->
  <div id="sponsorModal" class="hidden fixed inset-0 z-50 bg-stone-950/75 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-white dark:bg-[#191816] rounded-2xl shadow-2xl border border-[#e5dfd3] dark:border-stone-800 w-full max-w-md overflow-hidden">
      <div class="p-5 border-b border-[#e5dfd3] dark:border-stone-800 flex items-center justify-between">
        <div>
          <h2 class="font-editorial text-xl font-medium text-[#171614] dark:text-[#f5f2eb]">Partner with CytoBrief</h2>
          <p class="text-xs text-stone-500 dark:text-stone-400 mt-0.5">Reach PhD researchers, biotech founders &amp; R&amp;D scientists.</p>
        </div>
        <button id="closeSponsorBtn" type="button" class="p-1.5 rounded-lg text-stone-400 hover:text-stone-600 dark:hover:text-stone-200 hover:bg-stone-100 dark:hover:bg-stone-800">
          <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
        </button>
      </div>
      <div class="p-5 space-y-4">
        <p class="text-sm text-stone-600 dark:text-stone-300 leading-relaxed">
          Sponsor a weekly digest slot, feature a biotech tool or lab kit, or list open R&amp;D roles directly in front of life-science readers.
        </p>
        <div class="flex items-center justify-between p-3 rounded-xl bg-[#faf8f4] dark:bg-stone-900 border border-[#e5dfd3] dark:border-stone-800">
          <span class="text-xs font-mono font-semibold text-[#171614] dark:text-stone-200">{FOUNDER_EMAIL}</span>
          <button id="copyEmailBtn" type="button" class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[#0f5132]/12 text-[#0f5132] dark:text-emerald-300 hover:bg-[#0f5132]/20">Copy</button>
        </div>
        <a href="mailto:{FOUNDER_EMAIL}?subject=CytoBrief%20Sponsorship%20Inquiry" class="block w-full text-center py-2.5 px-4 rounded-xl text-sm font-semibold bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 hover:opacity-95 transition-opacity">Email Founder Directly ↗</a>
      </div>
    </div>
  </div>

  <!-- TOAST -->
  <div id="toastEl" class="hidden fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-[#171614] dark:bg-[#f5f2eb] text-[#f7f4ee] dark:text-[#171614] text-xs font-semibold shadow-xl"></div>

  <noscript>
    <div style="max-width:800px;margin:2rem auto;padding:1rem;">
      <h1>CytoBrief — 60-Second Biology &amp; Biotech Research</h1>
      <ul>{noscript_links}</ul>
    </div>
  </noscript>

  <script>
    const SHEET_ID = '{SHEET_ID}';
    const ALL_DOMAINS = {domains_json};
    const CATEGORY_LABELS = {cat_labels_json};
    const IF_TIERS = {if_tiers_json};
    const JOURNAL_IF_TIERS = {journal_if_json};
    const IF_BADGE = {{
      '50+':   {{ short: 'IF 50+',   cls: 'bg-amber-400/20 text-amber-200 border-amber-300/35' }},
      '30-50': {{ short: 'IF 30–50', cls: 'bg-emerald-400/20 text-emerald-200 border-emerald-300/35' }},
      '10-30': {{ short: 'IF 10–30', cls: 'bg-sky-400/20 text-sky-200 border-sky-300/35' }},
      '<=10':  {{ short: 'IF ≤ 10',  cls: 'bg-stone-400/20 text-stone-200 border-stone-300/30' }}
    }};
    function displayCat(cat) {{ return CATEGORY_LABELS[cat] || cat; }}
    function normalizeIfOverride(rawVal) {{
      const v = String(rawVal || '').trim().toLowerCase().replace(/–/g, '-').replace(/\s+/g, '');
      if (!v) return '';
      if (v === '50+' || v === '>50' || v === '>=50') return '50+';
      if (v === '30-50' || v === '30to50') return '30-50';
      if (v === '10-30' || v === '10to30') return '10-30';
      if (v === '<=10' || v === '<10' || v === '10&below' || v === '10andbelow' || v === 'below10' || v === '0-10') return '<=10';
      const num = parseFloat(v.replace('+', ''));
      if (!Number.isNaN(num)) {{
        if (num >= 50) return '50+';
        if (num >= 30) return '30-50';
        if (num > 10) return '10-30';
        return '<=10';
      }}
      return '';
    }}
    function classifyIfTier(source, rawOverride) {{
      const ov = normalizeIfOverride(rawOverride);
      if (ov) return ov;
      const s = String(source || '').trim().toLowerCase();
      if (JOURNAL_IF_TIERS[s]) return JOURNAL_IF_TIERS[s];
      if (s.includes('nature reviews') || s.startsWith('nejm') || s.includes('the lancet')) return '50+';
      return '<=10';
    }}
    const DOMAIN_COVER_KEY = {cover_map_json};
    const DOMAIN_ACCENT = {accent_map_json};
    const INITIAL_PAPERS = {papers_json};
    const PAGE_SIZE = 12;

    const STAGE_META = {{
      'Human Trial': {{ dot: '#10b981', pill: 'bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border-emerald-600/20' }},
      'Mouse Model': {{ dot: '#f59e0b', pill: 'bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-600/20' }},
      'In Vitro':    {{ dot: '#0ea5e9', pill: 'bg-sky-500/12 text-sky-800 dark:text-sky-300 border-sky-600/20' }},
      'In Silico':   {{ dot: '#8b5cf6', pill: 'bg-violet-500/12 text-violet-800 dark:text-violet-300 border-violet-600/20' }}
    }};

    const state = {{
      papers: INITIAL_PAPERS.slice(),
      category: 'All',
      stage: 'All',
      ifTier: 'All',
      sort: 'newest',
      search: '',
      savedOnly: false,
      mode: 'front', // 'front' | 'focus'
      focusIdx: 0,
      visibleCount: PAGE_SIZE,
      moreDomainsOpen: false,
      openDrawerIds: new Set(),
      readIds: new Set(JSON.parse(localStorage.getItem('bb_read') || '[]')),
      savedIds: new Set(JSON.parse(localStorage.getItem('bb_saved') || '[]')),
      quizAnswers: JSON.parse(localStorage.getItem('bb_quiz') || '{{}}'),
      votes: JSON.parse(localStorage.getItem('bb_votes') || '{{}}'),
      xp: Number(localStorage.getItem('bb_xp') || '0'),
      streak: Number(localStorage.getItem('bb_streak') || '1')
    }};

    function esc(s) {{
      return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    }}

    function slugify(t) {{
      return String(t || '').toLowerCase().trim().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,72).replace(/-+$/,'') || 'brief';
    }}

    function persist() {{
      localStorage.setItem('bb_read', JSON.stringify([...state.readIds]));
      localStorage.setItem('bb_saved', JSON.stringify([...state.savedIds]));
      localStorage.setItem('bb_quiz', JSON.stringify(state.quizAnswers));
      localStorage.setItem('bb_votes', JSON.stringify(state.votes));
      localStorage.setItem('bb_xp', String(state.xp));
      localStorage.setItem('bb_streak', String(state.streak));
    }}

    function getRank(xp) {{
      if (xp >= 400) return 'Principal Investigator';
      if (xp >= 200) return 'Postdoc Fellow';
      if (xp >= 80) return 'PhD Candidate';
      return 'Lab Intern';
    }}

    function showToast(msg) {{
      const el = document.getElementById('toastEl');
      el.textContent = msg;
      el.classList.remove('hidden');
      clearTimeout(el._t);
      el._t = setTimeout(() => el.classList.add('hidden'), 2400);
    }}

    function awardXp(pts, label) {{
      const prevRead = state.readIds.size;
      state.xp += pts;
      persist();
      renderHud();
      if (window.trackBenchEvent) window.trackBenchEvent('xp_action', {{ action_label: label || '', xp_amount: pts }});
      if (prevRead === 3 && typeof confetti === 'function') {{
        confetti({{ particleCount: 55, spread: 60, origin: {{ y: 0.7 }} }});
      }}
    }}

    function markRead(id) {{
      if (state.readIds.has(id)) return;
      state.readIds.add(id);
      awardXp(15, 'read_brief');
      if (window.trackBenchEvent) window.trackBenchEvent('read_brief', {{ card_id: id }});
      showToast('+15 XP · Brief marked read');
      render();
    }}

    function toggleSave(id) {{
      if (state.savedIds.has(id)) {{
        state.savedIds.delete(id);
        showToast('Removed from Saved');
      }} else {{
        state.savedIds.add(id);
        showToast('Saved for later');
      }}
      persist();
      renderHud();
      render();
    }}

    function getCoverFor(paper) {{
      if (paper.image_url) return paper.image_url;
      const key = DOMAIN_COVER_KEY[paper.category] || 'genomics';
      return '/assets/covers/' + key + '.jpg';
    }}

    function getFilteredPapers() {{
      let list = state.papers.slice();
      if (state.savedOnly) list = list.filter(p => state.savedIds.has(p.id));
      if (state.category !== 'All') list = list.filter(p => p.category === state.category);
      if (state.stage !== 'All') list = list.filter(p => p.stage === state.stage);
      if (state.ifTier !== 'All') list = list.filter(p => (p.if_tier || classifyIfTier(p.source)) === state.ifTier);
      if (state.search.trim()) {{
        const q = state.search.trim().toLowerCase();
        list = list.filter(p =>
          p.title.toLowerCase().includes(q) ||
          p.category.toLowerCase().includes(q) ||
          displayCat(p.category).toLowerCase().includes(q) ||
          p.source.toLowerCase().includes(q) ||
          p.f1.toLowerCase().includes(q) ||
          p.f2.toLowerCase().includes(q) ||
          p.f3.toLowerCase().includes(q)
        );
      }}
      if (state.sort === 'if_desc') {{
        const ifOrder = {{ '50+': 0, '30-50': 1, '10-30': 2, '<=10': 3 }};
        list.sort((a, b) => (ifOrder[a.if_tier || classifyIfTier(a.source)] ?? 9) - (ifOrder[b.if_tier || classifyIfTier(b.source)] ?? 9));
      }} else if (state.sort === 'human') {{
        const order = {{ 'Human Trial': 0, 'Mouse Model': 1, 'In Vitro': 2, 'In Silico': 3 }};
        list.sort((a, b) => (order[a.stage] ?? 9) - (order[b.stage] ?? 9));
      }} else if (state.sort === 'az') {{
        list.sort((a, b) => a.title.localeCompare(b.title));
      }}
      return list;
    }}

    function renderHud() {{
      document.getElementById('briefCountBadge').textContent = '• ' + state.papers.length + ' BRIEFS';
      document.getElementById('streakVal').textContent = state.streak;
      document.getElementById('xpVal').textContent = state.xp;
      document.getElementById('rankVal').textContent = getRank(state.xp);
      document.getElementById('savedCount').textContent = state.savedIds.size;
      const savedBtn = document.getElementById('savedFilterBtn');
      savedBtn.classList.toggle('border-[#0f5132]', state.savedOnly);
      savedBtn.classList.toggle('bg-[#0f5132]/10', state.savedOnly);

      const fBtn = document.getElementById('modeFrontBtn');
      const sBtn = document.getElementById('modeFocusBtn');
      const activeCls = 'bg-white dark:bg-[#191816] text-[#171614] dark:text-white shadow-sm';
      const idleCls = 'text-stone-600 dark:text-stone-400 hover:text-[#171614] dark:hover:text-white';
      fBtn.className = 'px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ' + (state.mode === 'front' ? activeCls : idleCls);
      sBtn.className = 'px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ' + (state.mode === 'focus' ? activeCls : idleCls);
    }}

    function renderDomains() {{
      const counts = {{}};
      state.papers.forEach(p => {{ counts[p.category] = (counts[p.category] || 0) + 1; }});
      const primary = ALL_DOMAINS.slice(0, 4);
      const extra = ALL_DOMAINS.slice(4).filter(d => (counts[d] || 0) > 0 || state.category === d);

      const pillHtml = (name, count) => {{
        const active = state.category === name && !state.savedOnly;
        const label = name === 'All' ? 'All Domains' : displayCat(name);
        const cls = active
          ? 'bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 border-[#0f5132] dark:border-emerald-400 shadow-sm'
          : 'bg-white dark:bg-[#191816] text-stone-800 dark:text-stone-200 border-[#ded7c8] dark:border-stone-800 hover:border-[#0f5132] hover:text-[#0f5132] dark:hover:text-emerald-300';
        const cntCls = active
          ? 'bg-white/20 dark:bg-black/15 text-current'
          : 'bg-[#f2ede2] dark:bg-stone-800 text-stone-600 dark:text-stone-400';
        return `<button type="button" data-cat="${{esc(name)}}" class="cat-pill shrink-0 px-3 sm:px-4 py-1.5 sm:py-2 rounded-full text-xs sm:text-[13.5px] font-semibold border transition-all flex items-center gap-1.5 sm:gap-2 ${{cls}}">
          <span>${{esc(label)}}</span>
          <span class="px-1.5 py-0.5 rounded-full text-[11px] font-mono font-semibold leading-none ${{cntCls}}">${{count}}</span>
        </button>`;
      }};

      const bar = document.getElementById('domainBar');
      bar.innerHTML =
        pillHtml('All', state.papers.length) +
        primary.map(d => pillHtml(d, counts[d] || 0)).join('') +
        `<button id="toggleMoreDomainsBtn" type="button" class="shrink-0 px-3 sm:px-4 py-1.5 sm:py-2 rounded-full text-xs sm:text-[13.5px] font-semibold border border-amber-600/35 bg-amber-500/10 text-amber-900 dark:text-amber-300 hover:bg-amber-500/20 transition-all">
          ${{state.moreDomainsOpen ? '− Fewer Domains' : '+ ' + extra.length + ' More Domains'}}
        </button>`;

      const drawer = document.getElementById('moreDomainsDrawer');
      drawer.classList.toggle('hidden', !state.moreDomainsOpen);
      document.getElementById('moreDomainsList').innerHTML = extra.map(d => pillHtml(d, counts[d] || 0)).join('');

      document.querySelectorAll('.cat-pill').forEach(btn => {{
        btn.addEventListener('click', () => {{
          state.category = btn.dataset.cat;
          state.savedOnly = false;
          state.visibleCount = PAGE_SIZE;
          state.focusIdx = 0;
          renderDomains();
          renderImpactBar();
          renderHud();
          render();
        }});
      }});

      document.getElementById('toggleMoreDomainsBtn').addEventListener('click', () => {{
        state.moreDomainsOpen = !state.moreDomainsOpen;
        renderDomains();
      }});
    }}

    function renderImpactBar() {{
      const base = state.category === 'All'
        ? state.papers
        : state.papers.filter(p => p.category === state.category);
      const counts = {{ '50+': 0, '30-50': 0, '10-30': 0, '<=10': 0 }};
      base.forEach(p => {{
        const t = p.if_tier || classifyIfTier(p.source);
        if (counts[t] !== undefined) counts[t]++;
      }});

      const ifPill = (id, label, count) => {{
        const active = state.ifTier === id;
        const cls = active
          ? 'bg-[#171614] dark:bg-[#f5f2eb] text-[#f7f4ee] dark:text-[#171614] border-[#171614] dark:border-[#f5f2eb] shadow-sm'
          : 'bg-white dark:bg-[#191816] text-stone-700 dark:text-stone-300 border-[#e2dcd0] dark:border-stone-800 hover:border-[#0f5132]';
        const cntCls = active
          ? 'bg-white/20 dark:bg-black/15 text-current'
          : 'bg-[#f2ede2] dark:bg-stone-800 text-stone-500 dark:text-stone-400';
        return `<button type="button" data-if="${{esc(id)}}" class="if-pill shrink-0 px-3 py-1.5 rounded-full text-xs font-semibold border transition-all flex items-center gap-1.5 ${{cls}}">
          <span>${{esc(label)}}</span>
          <span class="px-1.5 py-0.5 rounded-full text-[10px] font-mono leading-none ${{cntCls}}">${{count}}</span>
        </button>`;
      }};

      const ifBar = document.getElementById('ifBar');
      if (!ifBar) return;
      ifBar.innerHTML =
        ifPill('All', 'All Journals', base.length) +
        IF_TIERS.map(t => ifPill(t.id, t.label, counts[t.id] || 0)).join('');

      document.querySelectorAll('.if-pill').forEach(btn => {{
        btn.addEventListener('click', () => {{
          state.ifTier = btn.dataset.if;
          state.visibleCount = PAGE_SIZE;
          state.focusIdx = 0;
          renderImpactBar();
          render();
        }});
      }});
    }}

    function buildDrawerHtml(p) {{
      const answered = state.quizAnswers[p.id];
      const voted = state.votes[p.id];
      return `<div class="mt-4 pt-4 border-t border-[#e5dfd3] dark:border-stone-800 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-[11px] font-mono font-semibold uppercase tracking-wider text-stone-500">Quick Verdict</span>
          <div class="flex items-center gap-1.5">
            ${{['Breakthrough', 'Solid Step', 'Needs Human Data'].map(v => `
              <button type="button" data-vote="${{v}}" data-id="${{p.id}}" class="vote-btn px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-all ${{voted === v ? 'bg-[#0f5132] text-white border-[#0f5132]' : 'border-[#e2dcd0] dark:border-stone-700 text-stone-600 dark:text-stone-300 hover:border-[#0f5132]'}}">${{v}}</button>
            `).join('')}}
          </div>
        </div>
        <div class="space-y-2">
          <div class="text-[11px] font-mono font-semibold uppercase tracking-wider text-[#0f5132] dark:text-emerald-400">1-Tap Quiz (+20 XP)</div>
          <p class="text-xs font-semibold text-[#171614] dark:text-[#f5f2eb]">${{esc(p.quiz_q)}}</p>
          <div class="space-y-1.5">
            ${{(p.opts || []).map((opt, idx) => {{
              if (!opt) return '';
              let cls = 'border-[#e2dcd0] dark:border-stone-700 bg-[#faf8f4] dark:bg-stone-900 hover:border-[#0f5132]';
              if (answered !== undefined) {{
                if (idx === p.quiz_ans) cls = 'border-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 font-semibold';
                else if (idx === answered) cls = 'border-rose-500 bg-rose-50 dark:bg-rose-950/40';
              }}
              return `<button type="button" data-quiz-id="${{p.id}}" data-opt="${{idx}}" class="quiz-btn w-full text-left px-3 py-2 rounded-lg border text-xs transition-all ${{cls}}">${{String.fromCharCode(65+idx)}}. ${{esc(opt)}}</button>`;
            }}).join('')}}
          </div>
        </div>
      </div>`;
    }}

    function buildGridCardHtml(p) {{
      const st = STAGE_META[p.stage] || STAGE_META['In Vitro'];
      const isRead = state.readIds.has(p.id);
      const isSaved = state.savedIds.has(p.id);
      const drawerOpen = state.openDrawerIds.has(p.id);
      const briefHref = '/brief/' + encodeURIComponent(p.slug) + '.html';

      return `<article class="bb-card group bg-[#fdfcf9] dark:bg-[#181715] rounded-2xl border border-[#e4ddd0] dark:border-stone-800/90 overflow-hidden flex flex-col transition-all duration-300 hover:-translate-y-0.5 hover:border-[#0f5132]/45 dark:hover:border-emerald-400/40 hover:shadow-[0_14px_34px_-14px_rgba(23,22,20,0.14)]">
        <a href="${{briefHref}}" class="relative block aspect-[16/9] sm:aspect-[16/7] w-full bg-stone-950 overflow-hidden">
          <img src="${{esc(getCoverFor(p))}}" alt="${{esc(p.title)}}" loading="lazy" class="w-full h-full object-cover opacity-95 group-hover:scale-[1.03] transition-transform duration-500" />
          <div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-black/10"></div>
          <div class="absolute top-3.5 left-4 right-4 flex items-center justify-between gap-2">
            <span class="px-2.5 py-1 rounded-md text-[11px] font-mono font-semibold uppercase tracking-wider bg-[#f7f4ee]/95 text-[#171614] shadow-sm">${{esc(displayCat(p.category))}}</span>
            <span class="px-2.5 py-1 rounded-md text-[10.5px] font-mono font-semibold bg-black/70 backdrop-blur-sm text-stone-100 border border-white/15 flex items-center gap-1.5 shrink-0">
              <span class="w-1.5 h-1.5 rounded-full" style="background-color:${{st.dot}}"></span>${{esc(p.stage)}}
            </span>
          </div>
          <div class="absolute bottom-3 left-4 right-4 flex items-center justify-between gap-2 text-[11px] font-mono text-stone-200/95">
            <div class="flex items-center gap-2 min-w-0">
              <span class="truncate">${{esc(p.source)}} · ${{esc(p.date)}}</span>
              <span class="shrink-0 px-1.5 py-0.5 rounded text-[10px] font-semibold border ${{(IF_BADGE[p.if_tier || classifyIfTier(p.source)] || IF_BADGE['<=10']).cls}}">${{(IF_BADGE[p.if_tier || classifyIfTier(p.source)] || IF_BADGE['<=10']).short}}</span>
            </div>
            <span class="shrink-0 opacity-90">${{p.read_sec || 50}} sec</span>
          </div>
        </a>

        <div class="p-6 sm:p-7 flex-1 flex flex-col">
          <a href="${{briefHref}}" class="font-editorial text-[22px] sm:text-[24px] font-medium leading-[1.2] text-[#171614] dark:text-[#f5f2eb] group-hover:text-[#0f5132] dark:group-hover:text-emerald-300 transition-colors">${{esc(p.title)}}</a>

          <ul class="mt-4 space-y-2.5 text-[14px] leading-[1.6] text-stone-700 dark:text-stone-300 flex-1">
            <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(p.f1)}}</span></li>
            <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(p.f2)}}</span></li>
            <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(p.f3)}}</span></li>
          </ul>

          <div class="mt-4 pl-3.5 py-1.5 border-l-2 border-amber-700/55 dark:border-amber-500/50 bg-[#f6f1e4]/65 dark:bg-amber-950/15 rounded-r-lg text-[12.5px] leading-relaxed text-stone-700 dark:text-stone-300">
            <span class="font-mono font-semibold uppercase text-[10px] tracking-widest text-amber-900 dark:text-amber-300 mr-1.5">Caveat</span><span class="italic">${{esc(p.caveat)}}</span>
          </div>

          ${{drawerOpen ? buildDrawerHtml(p) : ''}}

          <div class="mt-5 pt-4 border-t border-[#e8e2d6] dark:border-stone-800 flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <button type="button" data-drawer-id="${{p.id}}" class="drawer-btn px-3 py-1.5 rounded-lg text-[11px] font-semibold bg-[#f4efe4] dark:bg-stone-900 border border-[#e2dcd0] dark:border-stone-700 text-[#171614] dark:text-stone-200 hover:border-[#0f5132] transition-colors">
                ${{drawerOpen ? 'Hide Quiz' : 'Verdict & Quiz (+20 XP)'}}
              </button>
              <button type="button" data-read-id="${{p.id}}" class="read-btn px-2.5 py-1.5 rounded-lg text-[11px] font-semibold border transition-colors ${{isRead ? 'bg-[#0f5132]/12 text-[#0f5132] dark:text-emerald-300 border-[#0f5132]/25' : 'border-[#e2dcd0] dark:border-stone-700 text-stone-600 dark:text-stone-300 hover:border-[#0f5132]'}}">
                ${{isRead ? '✓ Read' : 'Mark Read'}}
              </button>
            </div>
            <div class="flex items-center gap-1.5">
              <button type="button" data-save-id="${{p.id}}" aria-label="Save brief" class="save-btn p-1.5 rounded-lg border transition-colors ${{isSaved ? 'border-[#0f5132] text-[#0f5132] bg-[#0f5132]/10' : 'border-[#e2dcd0] dark:border-stone-700 text-stone-500 hover:border-[#0f5132]'}}">
                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>
              </button>
              <button type="button" data-share-slug="${{esc(p.slug)}}" aria-label="Copy link" class="share-btn p-1.5 rounded-lg border border-[#e2dcd0] dark:border-stone-700 text-stone-500 hover:border-[#0f5132] transition-colors">
                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 17H7A5 5 0 0 1 7 7h2"/><path d="M15 7h2a5 5 0 1 1 0 10h-2"/><line x1="8" x2="16" y1="12" y2="12"/></svg>
              </button>
              <a href="${{esc(p.url)}}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold text-[#0f5132] dark:text-emerald-400 hover:underline">Primary Paper ↗</a>
            </div>
          </div>
        </div>
      </article>`;
    }}

    function renderFrontPage(filtered) {{
      const main = document.getElementById('appMain');
      if (!filtered.length) {{
        const msg = state.savedOnly
          ? 'You haven’t saved any briefs yet. Click the bookmark icon on any paper to build your reading list.'
          : (state.category !== 'All' && !state.search && state.stage === 'All'
            ? `No ${{esc(state.category)}} briefs published yet. Check back soon or explore all ${{state.papers.length}} curated briefs.`
            : 'No briefs match your current search or evidence-stage filter.');
        main.innerHTML = `<div class="max-w-lg mx-auto my-14 p-8 rounded-2xl bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 text-center space-y-3">
          <h2 class="font-editorial text-2xl font-medium">Nothing here yet</h2>
          <p class="text-sm text-stone-600 dark:text-stone-400">${{msg}}</p>
          <button id="clearFiltersBtn" type="button" class="mt-2 px-4 py-2 rounded-xl text-xs font-semibold bg-[#0f5132] text-white">View All ${{state.papers.length}} Briefs</button>
        </div>`;
        document.getElementById('clearFiltersBtn').addEventListener('click', () => {{
          state.category = 'All'; state.stage = 'All'; state.ifTier = 'All'; state.search = ''; state.savedOnly = false;
          document.getElementById('searchInput').value = '';
          renderDomains(); renderImpactBar(); renderHud(); render();
        }});
        return;
      }}

      const showHero = state.category === 'All' && state.stage === 'All' && state.ifTier === 'All' && !state.search.trim() && !state.savedOnly && state.sort === 'newest';
      let htmlOut = '';

      let gridPapers = filtered;
      if (showHero && filtered.length >= 6) {{
        const lead = filtered[0];
        const wire = filtered.slice(1, 6);
        gridPapers = filtered.slice(6);
        const leadSt = STAGE_META[lead.stage] || STAGE_META['In Vitro'];
        const stageCounts = {{ 'Human Trial': 0, 'Mouse Model': 0, 'In Vitro': 0, 'In Silico': 0 }};
        state.papers.forEach(p => {{ if (stageCounts[p.stage] !== undefined) stageCounts[p.stage]++; }});
        const goalPct = Math.min(100, Math.round((Math.min(state.readIds.size, 3) / 3) * 100));

        htmlOut += `<section class="grid grid-cols-1 lg:grid-cols-12 gap-7 pb-9 border-b border-[#e5dfd3] dark:border-stone-800">
          <!-- LEFT 7 COLS: LEAD BRIEF -->
          <div class="lg:col-span-7 flex flex-col">
            <a href="/brief/${{esc(lead.slug)}}.html" class="group relative block aspect-[16/9] rounded-2xl overflow-hidden bg-stone-950 shadow-sm">
              <img src="${{esc(getCoverFor(lead))}}" alt="${{esc(lead.title)}}" class="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-500" />
              <div class="absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-transparent"></div>
              <div class="absolute top-3.5 left-3.5 flex items-center gap-2">
                <span class="px-2.5 py-1 rounded-md text-[10px] font-mono font-semibold uppercase tracking-wider bg-[#f7f4ee] text-[#171614]">Lead Brief</span>
                <span class="px-2.5 py-1 rounded-md text-[10px] font-mono font-semibold bg-black/75 text-white border border-white/15 flex items-center gap-1.5">
                  <span class="w-1.5 h-1.5 rounded-full" style="background-color:${{leadSt.dot}}"></span>${{esc(lead.stage)}}
                </span>
              </div>
              <div class="absolute bottom-3 left-4 right-4 flex items-center justify-between gap-2 text-xs font-mono text-stone-200">
                <div class="flex items-center gap-2 min-w-0">
                  <span class="truncate">${{esc(lead.source)}} · ${{esc(lead.date)}}</span>
                  <span class="shrink-0 px-1.5 py-0.5 rounded text-[10px] font-semibold border ${{(IF_BADGE[lead.if_tier || classifyIfTier(lead.source)] || IF_BADGE['<=10']).cls}}">${{(IF_BADGE[lead.if_tier || classifyIfTier(lead.source)] || IF_BADGE['<=10']).short}}</span>
                </div>
                <span class="shrink-0">${{lead.read_sec || 50}} sec</span>
              </div>
            </a>

            <div class="mt-4 space-y-3">
              <div class="text-[11px] font-mono font-semibold uppercase tracking-wider text-[#0f5132] dark:text-emerald-400">${{esc(displayCat(lead.category))}}</div>
              <a href="/brief/${{esc(lead.slug)}}.html" class="block font-editorial text-2xl sm:text-[32px] font-medium leading-[1.15] text-[#171614] dark:text-[#f5f2eb] hover:text-[#0f5132] dark:hover:text-emerald-300 transition-colors">${{esc(lead.title)}}</a>
              <ul class="space-y-2 text-sm leading-relaxed text-stone-700 dark:text-stone-300">
                <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(lead.f1)}}</span></li>
                <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(lead.f2)}}</span></li>
                <li class="flex gap-2.5"><span class="mt-2 w-1.5 h-1.5 rounded-full bg-[#0f5132] dark:bg-emerald-400 shrink-0"></span><span>${{esc(lead.f3)}}</span></li>
              </ul>
              <div class="pl-3.5 py-2 border-l-2 border-amber-700/60 dark:border-amber-500/50 bg-[#f2ecdf]/70 dark:bg-amber-950/15 rounded-r-lg text-[13px] leading-relaxed text-stone-700 dark:text-stone-300">
                <span class="font-mono font-semibold uppercase text-[10px] tracking-widest text-amber-900 dark:text-amber-300 mr-1.5">Caveat</span><span class="italic">${{esc(lead.caveat)}}</span>
              </div>
              <div class="pt-1 flex flex-wrap items-center gap-2.5">
                <a href="/brief/${{esc(lead.slug)}}.html" class="px-3.5 py-2 rounded-xl text-xs font-semibold bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 hover:opacity-95">Read Brief &amp; Quiz →</a>
                <button type="button" data-read-id="${{lead.id}}" class="read-btn px-3 py-2 rounded-xl text-xs font-semibold border border-[#e2dcd0] dark:border-stone-700 text-stone-700 dark:text-stone-200 hover:border-[#0f5132]">${{state.readIds.has(lead.id) ? '✓ Read' : 'Mark Read'}}</button>
                <a href="${{esc(lead.url)}}" target="_blank" rel="noopener noreferrer" class="px-2 py-2 text-xs font-semibold text-[#0f5132] dark:text-emerald-400 hover:underline">Primary Paper ↗</a>
              </div>
            </div>
          </div>

          <!-- RIGHT 5 COLS: LATEST RESEARCH WIRE + EVIDENCE PULSE + DAILY SPRINT -->
          <aside class="lg:col-span-5 lg:border-l lg:border-[#e5dfd3] dark:lg:border-stone-800 lg:pl-7 flex flex-col justify-between gap-6">
            <div>
              <div class="flex items-center justify-between pb-2.5 border-b border-[#171614] dark:border-stone-700">
                <h2 class="text-[11px] font-mono font-semibold uppercase tracking-widest text-[#171614] dark:text-[#f5f2eb]">Latest Research Wire</h2>
                <span class="text-[11px] font-mono text-stone-500">60-sec reads</span>
              </div>
              <div class="divide-y divide-[#e5dfd3] dark:divide-stone-800">
                ${{wire.map((w, idx) => {{
                  const ws = STAGE_META[w.stage] || STAGE_META['In Vitro'];
                  return `<a href="/brief/${{esc(w.slug)}}.html" class="group py-3.5 flex gap-3.5 items-start">
                    <span class="font-mono text-sm text-stone-400 pt-0.5">0${{idx+1}}</span>
                    <div class="min-w-0">
                      <div class="flex items-center gap-2 text-[10px] font-mono uppercase tracking-wider">
                        <span class="font-semibold text-[#0f5132] dark:text-emerald-400">${{esc(displayCat(w.category))}}</span>
                        <span class="flex items-center gap-1 text-stone-500"><span class="w-1.5 h-1.5 rounded-full" style="background-color:${{ws.dot}}"></span>${{esc(w.stage)}}</span>
                      </div>
                      <h3 class="font-editorial text-[17px] font-medium leading-snug text-[#171614] dark:text-[#f5f2eb] group-hover:text-[#0f5132] dark:group-hover:text-emerald-300 mt-1">${{esc(w.title)}}</h3>
                      <p class="text-[11px] text-stone-500 dark:text-stone-400 mt-1">${{esc(w.source)}} · ${{esc(w.date)}} · ${{w.read_sec || 50}} sec</p>
                    </div>
                  </a>`;
                }}).join('')}}
              </div>
            </div>

            <div class="space-y-3">
              <!-- Compact Evidence Mix -->
              <div class="p-4 rounded-xl bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800">
                <div class="flex items-center justify-between text-[11px] font-mono uppercase tracking-wider text-stone-500 mb-2">
                  <span>Archive Evidence Mix</span>
                  <span>${{state.papers.length}} verified</span>
                </div>
                <div class="grid grid-cols-2 gap-2 text-xs">
                  ${{Object.entries(stageCounts).map(([stName, cnt]) => {{
                    const dot = (STAGE_META[stName] || STAGE_META['In Vitro']).dot;
                    return `<button type="button" data-stage-jump="${{stName}}" class="stage-jump flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-[#faf8f4] dark:bg-stone-900 hover:border-[#0f5132] border border-transparent transition-colors">
                      <span class="flex items-center gap-1.5 text-stone-700 dark:text-stone-300"><span class="w-2 h-2 rounded-full" style="background-color:${{dot}}"></span>${{stName}}</span>
                      <span class="font-mono font-semibold text-[#171614] dark:text-white">${{cnt}}</span>
                    </button>`;
                  }}).join('')}}
                </div>
              </div>

              <!-- Compact Daily Sprint Box -->
              <div class="p-4 rounded-xl bg-[#0f5132]/[0.07] dark:bg-emerald-400/10 border border-[#0f5132]/20 dark:border-emerald-400/20 flex items-center justify-between gap-3">
                <div class="min-w-0 flex-1">
                  <div class="text-xs font-bold text-[#171614] dark:text-[#f5f2eb]">Daily 3-Paper Sprint · ${{Math.min(state.readIds.size,3)}}/3</div>
                  <div class="w-full h-1.5 rounded-full bg-[#e5dfd3] dark:bg-stone-800 mt-1.5 overflow-hidden">
                    <div class="h-full bg-[#0f5132] dark:bg-emerald-400 transition-all" style="width:${{goalPct}}%"></div>
                  </div>
                </div>
                <button id="launchFocusBtn" type="button" class="shrink-0 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#0f5132] dark:bg-emerald-400 text-[#faf8f5] dark:text-stone-950 hover:opacity-95">60s Focus →</button>
              </div>
            </div>
          </aside>
        </section>`;
      }}

      // ARCHIVE TOOLBAR + PAGINATED GRID
      const slice = gridPapers.slice(0, state.visibleCount);
      htmlOut += `<section class="mt-8">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
          <div>
            <h2 class="font-editorial text-2xl font-medium text-[#171614] dark:text-[#f5f2eb]">${{showHero ? 'Research Archive' : (state.savedOnly ? 'Saved Reading List' : (state.category === 'All' ? (state.ifTier === 'All' ? 'Matching Briefs' : esc((IF_TIERS.find(t=>t.id===state.ifTier)||{{}}).label || 'Matching Briefs')) : esc(displayCat(state.category))))}}</h2>
            <p class="text-xs text-stone-500 dark:text-stone-400 mt-0.5">Showing ${{slice.length}} of ${{gridPapers.length}} briefs</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <div class="flex items-center gap-1 bg-white dark:bg-[#191816] p-1 rounded-xl border border-[#e5dfd3] dark:border-stone-800">
              ${{['All', 'Human Trial', 'Mouse Model', 'In Vitro', 'In Silico'].map(st => `
                <button type="button" data-stage="${{st}}" class="stage-btn px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${{state.stage === st ? 'bg-[#0f5132] dark:bg-emerald-400 text-white dark:text-stone-950' : 'text-stone-600 dark:text-stone-400 hover:text-[#171614]'}}">${{st}}</button>
              `).join('')}}
            </div>
            <select id="sortSelect" class="px-2.5 py-1.5 rounded-xl text-xs font-semibold bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 text-stone-700 dark:text-stone-200 focus:outline-none">
              <option value="newest" ${{state.sort==='newest'?'selected':''}}>Newest First</option>
              <option value="if_desc" ${{state.sort==='if_desc'?'selected':''}}>Highest Impact Factor</option>
              <option value="human" ${{state.sort==='human'?'selected':''}}>Human Trials First</option>
              <option value="az" ${{state.sort==='az'?'selected':''}}>Title A–Z</option>
            </select>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-7">
          ${{slice.map(buildGridCardHtml).join('')}}
        </div>

        ${{gridPapers.length > state.visibleCount ? `
          <div class="mt-8 text-center">
            <button id="loadMoreBtn" type="button" class="px-6 py-2.5 rounded-xl text-sm font-semibold bg-white dark:bg-[#191816] border border-[#0f5132] text-[#0f5132] dark:text-emerald-400 hover:bg-[#0f5132] hover:text-white dark:hover:bg-emerald-400 dark:hover:text-stone-950 transition-all">
              Load More Briefs (${{gridPapers.length - state.visibleCount}} remaining)
            </button>
          </div>` : ''}}
      </section>`;

      // HORIZONTAL PARTNER & DIGEST BANNER
      htmlOut += `<section class="mt-12 rounded-2xl p-6 sm:p-8 bg-[#171614] dark:bg-[#1c1a17] text-[#f7f4ee] flex flex-col md:flex-row items-start md:items-center justify-between gap-5">
        <div class="space-y-1.5 max-w-xl">
          <span class="text-[10px] font-mono uppercase tracking-widest text-emerald-400">CytoBrief Weekly · Free</span>
          <h3 class="font-editorial text-2xl font-medium">Never miss a breakthrough across 13 biology domains.</h3>
          <p class="text-xs sm:text-sm text-stone-300">Every Monday at 8:00 AM, get the 5 highest-signal papers of the week with real evidence stages and wet-lab caveats.</p>
        </div>
        <div class="flex flex-wrap items-center gap-2.5 shrink-0">
          <button type="button" id="bannerSubscribeBtn" class="px-5 py-2.5 rounded-xl text-xs font-semibold bg-emerald-400 text-stone-950 hover:bg-emerald-300 transition-colors">Join Free Digest</button>
          <button type="button" id="bannerSponsorBtn" class="px-4 py-2.5 rounded-xl text-xs font-semibold border border-stone-600 text-stone-200 hover:border-stone-400 transition-colors">Partner / Sponsor</button>
        </div>
      </section>`;

      main.innerHTML = htmlOut;
      bindInteractiveHandlers();
    }}

    function renderFocusMode(filtered) {{
      const main = document.getElementById('appMain');
      if (!filtered.length) return renderFrontPage(filtered);
      if (state.focusIdx >= filtered.length) state.focusIdx = 0;
      if (state.focusIdx < 0) state.focusIdx = filtered.length - 1;
      const p = filtered[state.focusIdx];

      main.innerHTML = `<div class="max-w-2xl mx-auto space-y-4">
        <div class="flex items-center justify-between text-xs font-mono text-stone-500">
          <span>60s Focus Mode · Card ${{state.focusIdx + 1}} of ${{filtered.length}}</span>
          <span>Use ← / → arrow keys</span>
        </div>
        ${{buildGridCardHtml(p)}}
        <div class="flex items-center justify-between pt-2">
          <button id="prevFocusBtn" type="button" class="px-4 py-2 rounded-xl text-xs font-semibold bg-white dark:bg-[#191816] border border-[#e5dfd3] dark:border-stone-800 hover:border-[#0f5132]">← Previous</button>
          <button id="nextFocusBtn" type="button" class="px-4 py-2 rounded-xl text-xs font-semibold bg-[#0f5132] text-white hover:opacity-95">Next Brief →</button>
        </div>
      </div>`;

      document.getElementById('prevFocusBtn').addEventListener('click', () => {{ state.focusIdx--; render(); }});
      document.getElementById('nextFocusBtn').addEventListener('click', () => {{ state.focusIdx++; render(); }});
      bindInteractiveHandlers();
    }}

    function bindInteractiveHandlers() {{
      document.querySelectorAll('.stage-btn').forEach(b => b.addEventListener('click', () => {{
        state.stage = b.dataset.stage;
        state.visibleCount = PAGE_SIZE;
        render();
      }}));
      document.querySelectorAll('.stage-jump').forEach(b => b.addEventListener('click', () => {{
        state.stage = b.dataset.stageJump;
        state.visibleCount = PAGE_SIZE;
        render();
      }}));
      const sortEl = document.getElementById('sortSelect');
      if (sortEl) sortEl.addEventListener('change', () => {{ state.sort = sortEl.value; state.visibleCount = PAGE_SIZE; render(); }});
      const loadMore = document.getElementById('loadMoreBtn');
      if (loadMore) loadMore.addEventListener('click', () => {{ state.visibleCount += PAGE_SIZE; render(); }});
      const launchFocus = document.getElementById('launchFocusBtn');
      if (launchFocus) launchFocus.addEventListener('click', () => {{ state.mode = 'focus'; state.focusIdx = 0; renderHud(); render(); }});
      const bSub = document.getElementById('bannerSubscribeBtn');
      if (bSub) bSub.addEventListener('click', () => openModal('subscribeModal'));
      const bSpon = document.getElementById('bannerSponsorBtn');
      if (bSpon) bSpon.addEventListener('click', () => openModal('sponsorModal'));

      document.querySelectorAll('.drawer-btn').forEach(b => b.addEventListener('click', () => {{
        const id = b.dataset.drawerId;
        if (state.openDrawerIds.has(id)) state.openDrawerIds.delete(id);
        else state.openDrawerIds.add(id);
        render();
      }}));
      document.querySelectorAll('.read-btn').forEach(b => b.addEventListener('click', () => markRead(b.dataset.readId)));
      document.querySelectorAll('.save-btn').forEach(b => b.addEventListener('click', () => toggleSave(b.dataset.saveId)));
      document.querySelectorAll('.share-btn').forEach(b => b.addEventListener('click', async () => {{
        const url = window.location.origin + '/brief/' + b.dataset.shareSlug + '.html';
        try {{ await navigator.clipboard.writeText(url); showToast('Direct brief link copied!'); }} catch(e) {{}}
      }}));
      document.querySelectorAll('.vote-btn').forEach(b => b.addEventListener('click', () => {{
        state.votes[b.dataset.id] = b.dataset.vote;
        awardXp(5, 'verdict_vote');
        showToast('Verdict recorded (+5 XP)');
        render();
      }}));
      document.querySelectorAll('.quiz-btn').forEach(b => b.addEventListener('click', () => {{
        const id = b.dataset.quizId;
        if (state.quizAnswers[id] !== undefined) return;
        const opt = Number(b.dataset.opt);
        const paper = state.papers.find(x => x.id === id);
        state.quizAnswers[id] = opt;
        if (paper && opt === paper.quiz_ans) {{
          awardXp(20, 'quiz_correct');
          showToast('✓ Spot on! +20 XP');
        }} else {{
          persist();
          showToast('Good try — check the highlighted answer');
        }}
        render();
      }}));
      
    }}

    function render() {{
      const filtered = getFilteredPapers();
      if (state.mode === 'focus') renderFocusMode(filtered);
      else renderFrontPage(filtered);
    }}

    function openModal(id) {{
      document.getElementById(id).classList.remove('hidden');
      if (window.trackBenchEvent) window.trackBenchEvent('open_modal', {{ modal_id: id }});
      if (id === 'subscribeModal') {{
        setTimeout(() => {{
          const loader = document.getElementById('beehiivLoader');
          const container = document.getElementById('beehiivEmbedContainer');
          if (loader && container && container.querySelector('iframe')) loader.classList.add('hidden');
        }}, 1200);
      }}
    }}
    function closeModal(id) {{ document.getElementById(id).classList.add('hidden'); }}

    // Live Google Sheet GViz JSONP Sync (picks up newly published rows beyond the 196 bundled papers!)
    function syncLiveSheet() {{
      const cbName = '__bbGvizCb_' + Date.now();
      window[cbName] = function(resp) {{
        try {{
          if (!resp || !resp.table || !resp.table.rows) return;
          const existing = new Set(state.papers.map(p => p.title.toLowerCase().trim()));
          const fresh = [];
          resp.table.rows.forEach((row, i) => {{
            const c = row.c || [];
            const val = idx => (c[idx] && c[idx].v != null) ? String(c[idx].v).trim() : '';
            const status = val(0).toLowerCase();
            const title = val(1);
            if (status !== 'published' || !title || existing.has(title.toLowerCase())) return;
            existing.add(title.toLowerCase());
            fresh.push({{
              id: 'bb-live-' + i,
              slug: slugify(title),
              title,
              category: val(2) || 'Cell & Molecular',
              stage: val(3) || 'In Vitro',
              source: val(4) || 'Peer-Reviewed Journal',
              date: val(5) || '2026',
              f1: val(6), f2: val(7), f3: val(8), caveat: val(9), url: val(10),
              quiz_q: val(11),
              opts: [val(12), val(13), val(14)],
              quiz_ans: Math.min(2, Math.max(0, parseInt(val(15), 10) || 0)),
              image_url: val(16),
              read_sec: 50,
              if_tier: classifyIfTier(val(4), val(17))
            }});
          }});
          if (fresh.length) {{
            state.papers = fresh.reverse().concat(state.papers);
            renderDomains();
            renderImpactBar();
            renderHud();
            render();
          }}
        }} catch (e) {{}}
        finally {{ delete window[cbName]; }}
      }};
      const s = document.createElement('script');
      s.src = `https://docs.google.com/spreadsheets/d/${{SHEET_ID}}/gviz/tq?sheet=Papers&tqx=responseHandler:${{cbName}}`;
      s.async = true;
      document.head.appendChild(s);
    }}

    // Wire top controls
    document.getElementById('themeToggleBtn').addEventListener('click', () => {{
      const isDark = document.documentElement.classList.toggle('dark');
      localStorage.setItem('bb_theme', isDark ? 'dark' : 'light');
    }});
    document.getElementById('brandResetBtn').addEventListener('click', () => {{
      state.category = 'All'; state.stage = 'All'; state.ifTier = 'All'; state.search = ''; state.savedOnly = false; state.mode = 'front'; state.visibleCount = PAGE_SIZE;
      document.getElementById('searchInput').value = '';
      renderDomains(); renderImpactBar(); renderHud(); render();
    }});
    document.getElementById('savedFilterBtn').addEventListener('click', () => {{
      state.savedOnly = !state.savedOnly;
      state.visibleCount = PAGE_SIZE;
      renderHud(); render();
    }});
    let searchTimer = null;
    document.getElementById('searchInput').addEventListener('input', e => {{
      const val = e.target.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {{
        state.search = val;
        state.visibleCount = PAGE_SIZE;
        render();
      }}, 140);
    }});
    document.getElementById('modeFrontBtn').addEventListener('click', () => {{ state.mode = 'front'; renderHud(); render(); }});
    document.getElementById('modeFocusBtn').addEventListener('click', () => {{ state.mode = 'focus'; state.focusIdx = 0; renderHud(); render(); }});
    document.getElementById('openSubscribeBtn').addEventListener('click', () => openModal('subscribeModal'));
    document.getElementById('footerSubscribeBtn').addEventListener('click', () => openModal('subscribeModal'));
    document.getElementById('closeSubscribeBtn').addEventListener('click', () => closeModal('subscribeModal'));
    document.getElementById('footerSponsorBtn').addEventListener('click', () => openModal('sponsorModal'));
    document.getElementById('closeSponsorBtn').addEventListener('click', () => closeModal('sponsorModal'));
    document.getElementById('copyEmailBtn').addEventListener('click', async () => {{
      try {{ await navigator.clipboard.writeText('{FOUNDER_EMAIL}'); showToast('Copied {FOUNDER_EMAIL}'); }} catch(e) {{}}
    }});
    ['subscribeModal', 'sponsorModal', 'readerModal'].forEach(id => {{
      document.getElementById(id).addEventListener('click', e => {{ if (e.target.id === id) closeModal(id); }});
    }});
    document.addEventListener('keydown', e => {{
      if (e.key === 'Escape') ['subscribeModal', 'sponsorModal', 'readerModal'].forEach(closeModal);
      if (state.mode === 'focus' && e.key === 'ArrowRight') {{ state.focusIdx++; render(); }}
      if (state.mode === 'focus' && e.key === 'ArrowLeft') {{ state.focusIdx--; render(); }}
    }});

    // Hide beehiiv spinner once iframe appears
    const bhObs = new MutationObserver(() => {{
      const c = document.getElementById('beehiivEmbedContainer');
      const l = document.getElementById('beehiivLoader');
      if (c && l && c.querySelector('iframe')) l.classList.add('hidden');
    }});
    bhObs.observe(document.getElementById('beehiivEmbedContainer'), {{ childList: true, subtree: true }});

    if (window.location.hash === '#subscribe') openModal('subscribeModal');
    renderDomains();
    renderImpactBar();
    renderHud();
    render();
    syncLiveSheet();
  </script>
</body>
</html>"""


def render_html_sitemap(papers):
    """Render a clean static HTML archive of all published briefs for readers and search engines."""
    esc = lambda s: html.escape(str(s or ""), quote=True)
    rows = []
    for p in papers:
        rows.append(
            f"""<li class="py-3 border-b border-[#e5dfd3] dark:border-stone-800 flex flex-col sm:flex-row sm:items-baseline justify-between gap-1">
          <a href="/brief/{esc(p['slug'])}.html" class="font-editorial text-base sm:text-lg font-medium text-[#171614] dark:text-[#f5f2eb] hover:text-[#0f5132] dark:hover:text-emerald-400 transition-colors">{esc(p['title'])}</a>
          <span class="shrink-0 text-xs font-mono text-stone-500 dark:text-stone-400">{esc(display_cat(p['category']))} · {esc(p['source'])} · {esc(p['date'])}</span>
        </li>"""
        )
    list_html = "\n".join(rows)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>All Briefs Archive — CytoBrief</title>
  <meta name="description" content="Complete index of all {len(papers)} peer-reviewed biology and biotech 60-second briefs on CytoBrief." />
  <link rel="canonical" href="{SITE_URL}/sitemap.html" />
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA4_ID}');
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
{style_head_block()}
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-30 bg-[#f7f4ee] dark:bg-[#111110] border-b border-[#e5dfd3] dark:border-stone-800">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
      <a href="/" class="flex items-center gap-2.5 group">
        <div class="w-8 h-8 rounded-lg bg-[#0f5132] flex items-center justify-center text-[#f7f4ee] font-bold text-sm">
          <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
        </div>
        <span class="font-editorial text-xl font-semibold tracking-tight text-[#171614] dark:text-[#f5f2eb] group-hover:text-[#0f5132]">CytoBrief</span>
      </a>
      <a href="/" class="px-3 py-1.5 rounded-lg text-xs font-semibold text-stone-700 dark:text-stone-300 border border-[#e2dcd0] dark:border-stone-700 hover:border-[#0f5132] transition-colors">← Front Page</a>
    </div>
  </header>
  <main class="flex-1 max-w-4xl w-full mx-auto px-4 sm:px-6 py-8">
    <h1 class="font-editorial text-3xl font-semibold text-[#171614] dark:text-[#f5f2eb]">Complete Briefs Archive</h1>
    <p class="text-sm text-stone-600 dark:text-stone-400 mt-1.5">{len(papers)} peer-reviewed biology and biotech briefs, updated daily.</p>
    <ul class="mt-6">{list_html}</ul>
  </main>
  <footer class="mt-12 border-t border-[#e5dfd3] dark:border-stone-800 py-6">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 flex flex-wrap items-center justify-between gap-3 text-xs text-stone-500 dark:text-stone-400">
      <span>CytoBrief · Curated by Shivam Saini · Founder &amp; Editor</span>
      <a href="/" class="hover:underline">Front Page</a>
    </div>
  </footer>
</body>
</html>"""


def main():
    fetch_live_csv()
    existing_css = None
    css_path = os.path.join(OUT_SITE, "assets", "styles.css")
    if USE_STATIC_CSS and os.path.exists(css_path):
        with open(css_path, "rb") as f:
            existing_css = f.read()

    if os.path.exists(OUT_SITE):
        shutil.rmtree(OUT_SITE)
    os.makedirs(os.path.join(OUT_SITE, "brief"), exist_ok=True)
    os.makedirs(os.path.join(OUT_SITE, "data"), exist_ok=True)

    papers = load_papers()
    print(f"Loaded {len(papers)} published papers (static_css={USE_STATIC_CSS}).")
    prepare_assets()
    if existing_css is not None:
        with open(css_path, "wb") as f:
            f.write(existing_css)

    with open(os.path.join(OUT_SITE, "data", "papers.json"), "w", encoding="utf-8") as f:
        json.dump(papers, f, ensure_ascii=False, indent=2)

    for p in papers:
        page_html = render_paper_page(p, papers)
        with open(os.path.join(OUT_SITE, "brief", f"{p['slug']}.html"), "w", encoding="utf-8") as f:
            f.write(page_html)

    index_html = render_index_html(papers)
    with open(os.path.join(OUT_SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    html_sitemap = render_html_sitemap(papers)
    with open(os.path.join(OUT_SITE, "sitemap.html"), "w", encoding="utf-8") as f:
        f.write(html_sitemap)

    robots_txt = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    with open(os.path.join(OUT_SITE, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots_txt)

    urls = [
        f"""  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{BUILD_DATE}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>"""
    ]
    for p in papers:
        urls.append(
            f"""  <url>
    <loc>{SITE_URL}/brief/{p['slug']}.html</loc>
    <lastmod>{BUILD_DATE}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>"""
        )
    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open(os.path.join(OUT_SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    print(f"Built {len(papers)} paper pages + index.html + sitemap.xml into {OUT_SITE}")


if __name__ == "__main__":
    main()

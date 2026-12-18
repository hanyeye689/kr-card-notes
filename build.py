import re
import json
import html
import shutil
import random
import hashlib
from pathlib import Path
from datetime import datetime
from urllib.parse import quote

SITE_NAME = "카지노 가이드"
SITE_TITLE = "카지노 가이드 | 온라인 카지노 추천 · 안전 검증 및 이용 팁"
SITE_DESC = "초보자부터 숙련자까지 한눈에 보는 카지노 가이드. 안전 검증된 온라인 카지노 정보, 슬롯 및 라이브 카지노 규칙, 자금 관리 전략, 용어 사전을 제공합니다."
SITE_KEYWORDS = "카지노 가이드, 온라인 카지노 가이드, 안전 카지노, 슬롯 가이드, 라이브 카지노, 카지노 이용 방법, 카지노 용어 사전"
BASE_URL = "https://hanyeye689.github.io/kr-card-notes"
TARGET_LINK = "https://pjqczy.com"
EXTERNAL_LINK_RATIO = 0.75

ANCHOR_TEXTS = [
    "카지노 가이드",
    "안전 카지노 검증 정보",
    "온라인 카지노 추천",
    "카지노 이용 기준 확인",
    "실전 카지노 전략 보기",
    "카지노 핵심 정보 안내",
]

CATEGORIES = [
    {"slug": "guide", "name": "카지노 가이드", "short": "가이드", "desc": "입문자를 위한 기본 이용 절차, 안전 체크리스트 및 운영 기준을 정리합니다."},
    {"slug": "slot", "name": "슬롯 가이드", "short": "슬롯", "desc": "릴, 페이라인, RTP, 변동성 등 슬롯 정보 해석에 필요한 핵심 요소를 안내합니다."},
    {"slug": "live", "name": "라이브 카지노", "short": "라이브", "desc": "테이블 게임 규칙, 베팅 구조, 자금 관리 원칙을 체계적으로 설명합니다."},
    {"slug": "safety", "name": "안전 검증", "short": "검증", "desc": "라이선스, 이용 약관, 보안 기준, 책임감 있는 이용 수칙을 점검합니다."},
    {"slug": "glossary", "name": "용어 사전", "short": "용어", "desc": "게임 화면과 규정집에서 자주 등장하는 전문 표현을 쉽게 풀어드립니다."},
]

ROOT = Path(__file__).parent.resolve()
ARTICLES_DIR = ROOT / "posts"
IMAGES_DIR = ROOT / "images"
DIST_DIR = ROOT / "dist"
DIST_ARTICLES = DIST_DIR / "articles"
DIST_CATS = DIST_DIR / "category"
IMAGE_MAP_FILE = ROOT / "image_map.json"
IMAGE_EXTS = {".webp", ".jpg", ".jpeg", ".png", ".gif"}

def load_image_pool():
    if not IMAGES_DIR.exists():
        return []
    return [p.name for p in IMAGES_DIR.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]

def get_image_assigner(pool):
    if IMAGE_MAP_FILE.exists():
        try:
            mapping = json.loads(IMAGE_MAP_FILE.read_text(encoding="utf-8"))
        except Exception:
            mapping = {}
    else:
        mapping = {}

    used = set(mapping.values())
    available = [img for img in pool if img not in used]
    random.shuffle(available)

    def assign(key: str) -> str:
        nonlocal available
        if key in mapping and mapping[key] in pool:
            return mapping[key]
        if not pool:
            return ""
        if not available:
            available = list(pool)
            random.shuffle(available)
        chosen = available.pop()
        mapping[key] = chosen
        return chosen

    def save():
        IMAGE_MAP_FILE.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")

    return assign, save

def should_insert_ext_link(slug: str) -> bool:
    h = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:8], 16)
    return (h % 100) < int(EXTERNAL_LINK_RATIO * 100)

def pick_anchor(slug: str) -> str:
    h = int(hashlib.sha1(slug.encode("utf-8")).hexdigest()[:8], 16)
    return ANCHOR_TEXTS[h % len(ANCHOR_TEXTS)]

def detect_category(title: str, body: str) -> str:
    text = f"{title} {body}".lower()
    if any(k in text for k in ["슬롯", "slot", "rtp", "페이라인", "변동성", "잭팟"]):
        return "slot"
    if any(k in text for k in ["라이브", "바카라", "블랙잭", "룰렛", "live", "테이블"]):
        return "live"
    if any(k in text for k in ["검증", "보안", "라이선스", "먹튀", "안전", "책임"]):
        return "safety"
    if any(k in text for k in ["용어", "사전", "뜻", "정의"]):
        return "glossary"
    return "guide"

def read_articles():
    items = []
    if not ARTICLES_DIR.exists():
        return items
    files = sorted(
        [p for p in ARTICLES_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".txt", ".md"}],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    for f in files:
        raw = f.read_text(encoding="utf-8", errors="ignore").strip()
        if not raw:
            continue
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        title = re.sub(r"^#+\s*", "", lines[0]) if lines else f.stem
        paragraphs = lines[1:] if len(lines) > 1 else [raw]
        joined = " ".join(paragraphs)
        excerpt = re.sub(r"\s+", " ", joined)[:90] + ("..." if len(joined) > 90 else "")
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", f.stem).strip("-").lower()
        if not slug:
            slug = f"post-{hashlib.md5(f.stem.encode('utf-8')).hexdigest()[:8]}"
        mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d")
        cat = detect_category(title, raw)
        items.append({
            "slug": slug,
            "filename": f.name,
            "title": title,
            "paragraphs": paragraphs,
            "excerpt": excerpt,
            "date": mtime,
            "category": cat,
        })
    return items

CSS = """
:root {
  --bg: #ffffff;
  --soft: #f6f7f9;
  --text: #111827;
  --muted: #5b6472;
  --line: #e5e7eb;
  --accent: #f97316;
  --accent-dark: #ea580c;
  --dark-footer: #130f22;
  --radius: 16px;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.65;
}
a { color: inherit; text-decoration: none; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 20px; }
.site-header { border-bottom: 1px solid var(--line); background: #fff; position: sticky; top: 0; z-index: 50; }
.header-inner { display: flex; align-items: center; justify-content: space-between; height: 70px; gap: 20px; }
.brand { display: flex; flex-direction: column; line-height: 1.1; }
.brand strong { font-size: 22px; font-weight: 900; letter-spacing: -0.5px; color: var(--text); }
.brand strong span { color: var(--accent); }
.brand small { font-size: 11px; color: var(--muted); }
.nav { display: flex; gap: 22px; align-items: center; flex-wrap: wrap; }
.nav a { font-size: 14px; font-weight: 700; color: #374151; padding: 6px 0; border-bottom: 2px solid transparent; }
.nav a:hover, .nav a.active { color: var(--accent); border-bottom-color: var(--accent); }
.notice-bar { background: #fff7ed; border-bottom: 1px solid #fed7aa; padding: 14px 0; }
.notice-inner { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.notice-text strong { display: block; font-size: 15px; color: var(--text); }
.notice-text span { font-size: 13px; color: var(--muted); }
.btn-orange { display: inline-block; background: var(--accent); color: #fff; font-weight: 700; font-size: 13px; padding: 10px 18px; border-radius: 999px; transition: background 0.2s; white-space: nowrap; }
.btn-orange:hover { background: var(--accent-dark); }
.hero { padding: 28px 0 18px; }
.hero-card { position: relative; border-radius: 22px; overflow: hidden; min-height: 360px; background: #1f2937; display: flex; align-items: center; }
.hero-card img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; filter: brightness(0.45); }
.hero-content { position: relative; z-index: 2; padding: 48px 54px; max-width: 720px; color: #fff; }
.hero-badge { display: inline-block; background: rgba(249,115,22,0.2); border: 1px solid var(--accent); color: #fdba74; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 999px; margin-bottom: 14px; }
.hero-content h1 { font-size: 36px; line-height: 1.25; font-weight: 900; margin-bottom: 14px; }
.hero-content p { font-size: 15px; color: #e5e7eb; margin-bottom: 24px; }
.quick-strip { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin: 18px 0 36px; }
.quick-card { position: relative; border-radius: 12px; overflow: hidden; height: 92px; background: #111827; }
.quick-card img { width: 100%; height: 100%; object-fit: cover; filter: brightness(0.55); transition: transform .25s; }
.quick-card:hover img { transform: scale(1.05); }
.quick-card span { position: absolute; left: 12px; bottom: 10px; color: #fff; font-size: 13px; font-weight: 800; }
.section { padding: 34px 0; }
.section-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 20px; }
.section-num { font-size: 28px; font-weight: 900; color: #d1d5db; }
.section-title { font-size: 24px; font-weight: 900; color: var(--text); }
.section-sub { font-size: 14px; color: var(--muted); margin-bottom: 22px; }
.intro-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 24px; }
.card { background: #fff; border: 1px solid var(--line); border-radius: var(--radius); padding: 24px; }
.step-item { display: flex; gap: 16px; align-items: flex-start; margin-bottom: 14px; }
.step-badge { min-width: 38px; height: 38px; border-radius: 10px; background: var(--soft); font-weight: 900; color: var(--text); display: flex; align-items: center; justify-content: center; }
.cat-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
.cat-card { border: 1px solid var(--line); border-radius: 14px; padding: 18px; background: #fff; transition: border-color .2s, transform .2s; }
.cat-card:hover { border-color: var(--accent); transform: translateY(-2px); }
.cat-tag { display: inline-block; font-size: 11px; font-weight: 800; color: var(--accent); background: #fff7ed; padding: 2px 8px; border-radius: 6px; margin-bottom: 8px; }
.cat-card h3 { font-size: 16px; font-weight: 800; margin-bottom: 6px; }
.cat-card p { font-size: 13px; color: var(--muted); }
.article-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
.post-card { border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; background: #fff; display: flex; flex-direction: column; }
.post-card img { width: 100%; height: 170px; object-fit: cover; background: #f3f4f6; }
.post-body { padding: 16px; flex: 1; display: flex; flex-direction: column; }
.post-meta { font-size: 12px; color: var(--muted); margin-bottom: 6px; display: flex; justify-content: space-between; }
.post-body h3 { font-size: 16px; font-weight: 800; line-height: 1.4; margin-bottom: 8px; }
.post-body p { font-size: 13px; color: var(--muted); margin-bottom: 12px; }
.list-rows { border-top: 1px solid var(--line); }
.list-row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 8px; border-bottom: 1px solid var(--line); }
.list-row:hover { background: #fafafa; }
.list-row-left { display: flex; align-items: center; gap: 18px; }
.list-num { font-size: 20px; font-weight: 900; color: #cbd5e1; width: 32px; }
.list-row h4 { font-size: 16px; font-weight: 800; margin-bottom: 2px; }
.list-row p { font-size: 13px; color: var(--muted); }
.list-cat { font-size: 12px; font-weight: 700; color: #374151; white-space: nowrap; }
.faq-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.article-wrap { max-width: 820px; margin: 32px auto; padding: 0 20px; }
.breadcrumb { font-size: 13px; color: var(--muted); margin-bottom: 16px; }
.article-title { font-size: 32px; line-height: 1.3; font-weight: 900; margin-bottom: 12px; }
.article-meta { font-size: 13px; color: var(--muted); margin-bottom: 20px; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.article-hero { width: 100%; max-height: 440px; object-fit: cover; border-radius: 16px; margin-bottom: 24px; }
.article-content p { font-size: 16px; line-height: 1.85; color: #1f2937; margin-bottom: 18px; }
.article-content a.ext-link { color: var(--accent-dark); font-weight: 700; text-decoration: underline; }
.ext-box { margin: 26px 0; padding: 18px 20px; border-radius: 14px; background: #fff7ed; border: 1px solid #fed7aa; font-size: 14px; }
.ext-box a { color: var(--accent-dark); font-weight: 800; text-decoration: underline; }
.site-footer { background: var(--dark-footer); color: #cbd5e1; padding: 46px 0 28px; margin-top: 56px; text-align: center; }
.footer-brand { font-size: 24px; font-weight: 900; color: #fff; margin-bottom: 8px; }
.footer-brand span { color: var(--accent); }
.footer-nav { display: flex; justify-content: center; gap: 20px; margin: 20px 0; flex-wrap: wrap; font-size: 14px; font-weight: 700; }
.footer-note { max-width: 720px; margin: 0 auto 22px; padding: 14px 18px; border: 1px solid rgba(255,255,255,0.12); border-radius: 12px; font-size: 12px; color: #94a3b8; }
.footer-bottom { border-top: 1px solid rgba(255,255,255,0.08); padding-top: 18px; display: flex; justify-content: space-between; font-size: 12px; color: #64748b; flex-wrap: wrap; gap: 10px; }
@media (max-width: 900px) {
  .quick-strip { grid-template-columns: repeat(3, 1fr); }
  .cat-grid { grid-template-columns: repeat(2, 1fr); }
  .article-grid { grid-template-columns: 1fr; }
  .intro-grid, .faq-grid { grid-template-columns: 1fr; }
  .hero-content { padding: 32px 24px; }
  .hero-content h1 { font-size: 26px; }
}
"""

def cat_name(slug):
    for c in CATEGORIES:
        if c["slug"] == slug:
            return c["name"]
    return "카지노 가이드"

def render_header(prefix: str, active: str = ""):
    links = [f'<a href="{prefix}index.html" class="{"active" if active=="home" else ""}">홈</a>']
    for c in CATEGORIES:
        cls = "active" if active == c["slug"] else ""
        links.append(f'<a href="{prefix}category/{c["slug"]}.html" class="{cls}">{c["name"]}</a>')
    return (
        f'<header class="site-header"><div class="wrap header-inner">'
        f'<a class="brand" href="{prefix}index.html"><strong>카지노<span>가이드.</span></strong><small>실전 카지노 정보 플랫폼</small></a>'
        f'<nav class="nav" aria-label="주요 메뉴">{"".join(links)}</nav>'
        f'</div></header>'
    )

def render_footer(prefix: str):
    links = [f'<a href="{prefix}index.html">홈</a>'] + [
        f'<a href="{prefix}category/{c["slug"]}.html">{c["name"]}</a>' for c in CATEGORIES
    ]
    year = datetime.now().year
    return (
        f'<footer class="site-footer"><div class="wrap">'
        f'<div class="footer-brand">카지노<span>가이드.</span></div>'
        f'<p style="font-size:13px;color:#94a3b8;">온라인 카지노, 슬롯, 라이브 카지노, 안전 검증 및 용어 정보를 한눈에 정리한 종합 가이드 플랫폼입니다.</p>'
        f'<div class="footer-nav">{"".join(links)}</div>'
        f'<div class="footer-note">본 사이트는 정보 제공 목적의 가이드 플랫폼이며, 관련 정보는 참고용으로만 활용하시기 바랍니다. '
        f'최신 검증 기준 및 상세 가이드는 <a href="{TARGET_LINK}" target="_blank" rel="noopener" style="color:#fdba74;text-decoration:underline;">공식 안내 페이지</a>에서 확인하실 수 있습니다.</div>'
        f'<div class="footer-bottom"><span>© {year} 카지노 가이드. All rights reserved.</span>'
        f'<span><a href="{TARGET_LINK}" target="_blank" rel="noopener">이용 안내</a> · <a href="{prefix}sitemap.xml">Sitemap</a></span></div>'
        f'</div></footer>'
    )

def wrap_html(title, desc, keywords, canonical, body_html, prefix="./", page_type="WebSite"):
    schema = {
        "@context": "https://schema.org",
        "@type": page_type,
        "name": title,
        "description": desc,
        "url": canonical,
        "inLanguage": "ko-KR",
    }
    schema_json = json.dumps(schema, ensure_ascii=False)
    return (
        f'<!DOCTYPE html>\n<html lang="ko-KR">\n<head>\n'
        f'  <meta charset="UTF-8">\n'
        f'  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f'  <title>{html.escape(title)}</title>\n'
        f'  <meta name="description" content="{html.escape(desc)}">\n'
        f'  <meta name="keywords" content="{html.escape(keywords)}">\n'
        f'  <meta name="robots" content="index, follow">\n'
        f'  <meta name="language" content="Korean">\n'
        f'  <link rel="canonical" href="{canonical}">\n'
        f'  <meta property="og:locale" content="ko_KR">\n'
        f'  <meta property="og:type" content="website">\n'
        f'  <meta property="og:title" content="{html.escape(title)}">\n'
        f'  <meta property="og:description" content="{html.escape(desc)}">\n'
        f'  <meta property="og:url" content="{canonical}">\n'
        f'  <script type="application/ld+json">{schema_json}</script>\n'
        f'  <link rel="stylesheet" href="{prefix}assets/style.css">\n'
        f'</head>\n<body>\n{body_html}\n</body>\n</html>\n'
    )

def build():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    DIST_ARTICLES.mkdir(parents=True, exist_ok=True)
    DIST_CATS.mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "assets").mkdir(parents=True, exist_ok=True)

    (DIST_DIR / "assets" / "style.css").write_text(CSS.strip(), encoding="utf-8")

    dist_images = DIST_DIR / "images"
    if IMAGES_DIR.exists():
        if dist_images.exists():
            shutil.rmtree(dist_images)
        shutil.copytree(IMAGES_DIR, dist_images)

    pool = load_image_pool()
    assign_img, save_img_map = get_image_assigner(pool)
    articles = read_articles()

    urls = [f"{BASE_URL}/"]
    for a in articles:
        img_name = assign_img(f"article:{a['slug']}")
        a["image"] = img_name
        img_src = f"../images/{quote(img_name)}" if img_name else ""
        has_ext = should_insert_ext_link(a["slug"])
        anchor = pick_anchor(a["slug"])

        paras_html = []
        for idx, p in enumerate(a["paragraphs"]):
            safe_p = html.escape(p)
            if has_ext and idx == min(1, len(a["paragraphs"]) - 1):
                safe_p += f' 더 자세한 기준은 <a class="ext-link" href="{TARGET_LINK}" target="_blank" rel="noopener">{anchor}</a>에서 확인하실 수 있습니다.'
            paras_html.append(f"<p>{safe_p}</p>")

        ext_box = ""
        if has_ext:
            ext_box = (
                f'<div class="ext-box"><strong>참고 안내:</strong> 안전 검증 절차 및 최신 {html.escape(cat_name(a["category"]))} 정보는 '
                f'<a href="{TARGET_LINK}" target="_blank" rel="noopener">{anchor}</a> 페이지를 통해 함께 확인해 보세요.</div>'
            )

        img_tag = f'<img class="article-hero" src="{img_src}" alt="{html.escape(a["title"])}" fetchpriority="high">' if img_src else ""
        canonical = f"{BASE_URL}/articles/{a['slug']}.html"
        body = (
            f'{render_header("../", a["category"])}'
            f'<main class="article-wrap">'
            f'<div class="breadcrumb"><a href="../index.html">홈</a> > <a href="../category/{a["category"]}.html">{cat_name(a["category"])}</a> > 본문</div>'
            f'<h1 class="article-title">{html.escape(a["title"])}</h1>'
            f'<div class="article-meta">분류: {cat_name(a["category"])} · 작성일: {a["date"]}</div>'
            f'{img_tag}'
            f'<article class="article-content">{"".join(paras_html)}{ext_box}</article>'
            f'</main>{render_footer("../")}'
        )
        (DIST_ARTICLES / f"{a['slug']}.html").write_text(
            wrap_html(f"{a['title']} | {SITE_NAME}", a["excerpt"], SITE_KEYWORDS, canonical, body, "../", "Article"),
            encoding="utf-8",
        )
        urls.append(canonical)

    for c in CATEGORIES:
        cat_posts = [a for a in articles if a["category"] == c["slug"]]
        cards = []
        for a in cat_posts:
            img_tag = f'<img src="../images/{quote(a["image"])}" alt="{html.escape(a["title"])}" loading="lazy">' if a["image"] else ""
            cards.append(
                f'<a class="post-card" href="../articles/{a["slug"]}.html">{img_tag}'
                f'<div class="post-body"><div class="post-meta"><span>{c["name"]}</span><span>{a["date"]}</span></div>'
                f'<h3>{html.escape(a["title"])}</h3><p>{html.escape(a["excerpt"])}</p></div></a>'
            )
        empty_msg = '<p style="color:#6b7280;padding:24px 0;">등록된 글이 없습니다.</p>'
        canonical = f"{BASE_URL}/category/{c['slug']}.html"
        body = (
            f'{render_header("../", c["slug"])}'
            f'<main class="wrap section"><div class="section-head"><span class="section-num">CATEGORY</span><h1 class="section-title">{c["name"]}</h1></div>'
            f'<p class="section-sub">{c["desc"]}</p>'
            f'<div class="article-grid">{"".join(cards) if cards else empty_msg}</div></main>'
            f'{render_footer("../")}'
        )
        (DIST_CATS / f"{c['slug']}.html").write_text(
            wrap_html(f"{c['name']} | {SITE_NAME}", c["desc"], SITE_KEYWORDS, canonical, body, "../", "CollectionPage"),
            encoding="utf-8",
        )
        urls.append(canonical)

    hero_img = assign_img("home:hero")
    hero_img_tag = f'<img src="./images/{quote(hero_img)}" alt="카지노 가이드 메인 배너" fetchpriority="high">' if hero_img else ""

    quick_items = [{"name": "종합 가이드", "href": "./index.html"}] + [
        {"name": c["name"], "href": f"./category/{c['slug']}.html"} for c in CATEGORIES
    ]
    quick_html = []
    for idx, q in enumerate(quick_items):
        qimg = assign_img(f"home:quick:{idx}")
        qtag = f'<img src="./images/{quote(qimg)}" alt="{html.escape(q["name"])}" loading="lazy">' if qimg else ""
        quick_html.append(f'<a class="quick-card" href="{q["href"]}">{qtag}<span>{q["name"]}</span></a>')

    cat_cards_html = "".join(
        f'<a class="cat-card" href="./category/{c["slug"]}.html"><span class="cat-tag">{c["short"]}</span><h3>{c["name"]}</h3><p>{c["desc"]}</p></a>'
        for c in CATEGORIES
    )

    latest_cards = []
    for a in articles[:6]:
        img_tag = f'<img src="./images/{quote(a["image"])}" alt="{html.escape(a["title"])}" loading="lazy">' if a["image"] else ""
        latest_cards.append(
            f'<a class="post-card" href="./articles/{a["slug"]}.html">{img_tag}'
            f'<div class="post-body"><div class="post-meta"><span>{cat_name(a["category"])}</span><span>{a["date"]}</span></div>'
            f'<h3>{html.escape(a["title"])}</h3><p>{html.escape(a["excerpt"])}</p></div></a>'
        )

    list_rows = []
    for i, a in enumerate(articles[:5], start=1):
        list_rows.append(
            f'<a class="list-row" href="./articles/{a["slug"]}.html"><div class="list-row-left">'
            f'<span class="list-num">{i:02d}</span><div><h4>{html.escape(a["title"])}</h4><p>{html.escape(a["excerpt"])}</p></div></div>'
            f'<span class="list-cat">{cat_name(a["category"])}</span></a>'
        )

    home_body = (
        f'{render_header("./", "home")}'
        f'<div class="notice-bar"><div class="wrap notice-inner"><div class="notice-text">'
        f'<strong>온라인 카지노 검증 및 핵심 이용 기준 확인</strong>'
        f'<span>안전 기준, 슬롯 RTP 구조, 라이브 테이블 규칙을 한 번에 점검하세요.</span></div>'
        f'<a class="btn-orange" href="{TARGET_LINK}" target="_blank" rel="noopener">카지노 정보 바로가기 ></a></div></div>'
        f'<main class="wrap"><section class="hero"><div class="hero-card">{hero_img_tag}<div class="hero-content">'
        f'<span class="hero-badge">카지노 종합 정보</span><h1>카지노 가이드에서 검증 기준과 핵심 전략을 한눈에</h1>'
        f'<p>입문자가 반드시 알아야 할 이용 절차부터 슬롯 용어, 라이브 카지노 규칙, 자금 관리 원칙까지 체계적으로 정리했습니다.</p>'
        f'<a class="btn-orange" href="{TARGET_LINK}" target="_blank" rel="noopener">최신 가이드 보기</a></div></div>'
        f'<div class="quick-strip">{"".join(quick_html)}</div></section>'
        f'<section class="section"><div class="intro-grid"><div>'
        f'<p style="font-size:12px;font-weight:800;color:var(--accent);margin-bottom:6px;">핵심 안내</p>'
        f'<h2 style="font-size:30px;line-height:1.3;font-weight:900;margin-bottom:14px;">필요한 카지노 정보를 빠르게 찾고<br>안전 기준부터 확인하세요</h2>'
        f'<p style="color:var(--muted);font-size:14px;">카지노 가이드, 슬롯 구조, 라이브 게임, 검증 기준 및 용어 사전을 주제별로 정리해 처음 방문한 사용자도 흐름에 따라 쉽게 읽을 수 있습니다.</p></div>'
        f'<div><div class="card" style="margin-bottom:14px;"><div class="step-item" style="margin-bottom:0;">'
        f'<div class="step-badge">01</div><div><strong>카테고리별 핵심 정리</strong><p style="font-size:13px;color:var(--muted);">가이드, 슬롯, 라이브, 안전 검증, 용어 사전으로 원하는 주제를 바로 선택할 수 있습니다.</p></div></div></div>'
        f'<div class="card"><div class="step-item" style="margin-bottom:0;"><div class="step-badge">02</div>'
        f'<div><strong>실전 용어 요약</strong><p style="font-size:13px;color:var(--muted);">RTP, 변동성, 하우스 엣지 등 낯선 표현을 실제 맥락에 맞게 쉽게 풀어드립니다.</p></div></div></div></div></div></section>'
        f'<section class="section"><div class="section-head"><span class="section-num">01</span><h2 class="section-title">가이드 주요 카테고리</h2></div>'
        f'<p class="section-sub">주제별 핵심 기준을 먼저 살펴보고 상세 글을 확인하세요.</p><div class="cat-grid">{cat_cards_html}</div></section>'
        f'<section class="section"><div class="section-head"><span class="section-num">02</span><h2 class="section-title">최신 업데이트 가이드</h2></div>'
        f'<p class="section-sub">새로 추가된 글은 홈과 카테고리 메뉴에 자동으로 반영됩니다. (총 {len(articles)}편)</p>'
        f'<div class="article-grid">{"".join(latest_cards) if latest_cards else "<p style='color:#6b7280;'>등록된 글이 없습니다.</p>"}</div></section>'
        f'<section class="section"><div class="section-head"><span class="section-num">03</span><h2 class="section-title">자주 찾는 가이드 주제</h2></div>'
        f'<div class="list-rows">{"".join(list_rows) if list_rows else "<p style='color:#6b7280;padding:18px 0;'>등록된 글이 없습니다.</p>"}</div></section>'
        f'<section class="section"><div class="faq-grid">'
        f'<div class="card"><strong>이곳에서 어떤 정보를 확인할 수 있나요?</strong><p style="font-size:13px;color:var(--muted);margin-top:6px;">카지노 가이드, 슬롯 구조, 라이브 게임 규칙, 안전 검증 기준 및 핵심 용어 사전을 제공합니다.</p></div>'
        f'<div class="card"><strong>처음 방문했다면 어디부터 보면 좋나요?</strong><p style="font-size:13px;color:var(--muted);margin-top:6px;">카지노 가이드와 안전 검증 카테고리를 먼저 확인한 뒤 세부 게임 가이드를 읽는 것을 권장합니다.</p></div>'
        f'</div></section></main>{render_footer("./")}'
    )
    (DIST_DIR / "index.html").write_text(
        wrap_html(SITE_TITLE, SITE_DESC, SITE_KEYWORDS, f"{BASE_URL}/", home_body, "./", "WebSite"),
        encoding="utf-8",
    )

    today = datetime.now().strftime("%Y-%m-%d")
    sm_entries = [
        f"  <url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq></url>"
        for u in urls
    ]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(sm_entries) + "\n</urlset>\n"
    (DIST_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    robots = f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"
    (DIST_DIR / "robots.txt").write_text(robots, encoding="utf-8")

    save_img_map()
    print(f"OK: articles={len(articles)}, images={len(pool)}, urls={len(urls)}")

if __name__ == "__main__":
    build()

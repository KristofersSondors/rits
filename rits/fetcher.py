"""Concurrent RSS news fetcher, cover image extraction, clustering, and article reader."""

import calendar
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

import feedparser
import httpx
from bs4 import BeautifulSoup

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "into", "over", "after", "about", "new",
    "says", "said", "will", "more", "than", "its", "their", "they", "you", "your",
    "how", "why", "what", "when", "where", "who", "could", "would", "should",
    "un", "par", "kas", "vai", "pie", "ar", "no", "uz", "ir", "nav", "būs", "tiek",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}


def _clean_html(raw: str, max_len: int = 280) -> str:
    if not raw:
        return ""
    text = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    short = " ".join(sentences[:2]).strip()
    if len(short) > max_len:
        short = short[: max_len - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return short


def _extract_image(entry: Any, raw_html: str = "") -> str:
    """Pull the best available cover image URL from RSS media tags, enclosures, or HTML."""
    # 1. media:content (often highest resolution)
    media_content = entry.get("media_content") or []
    best_url = ""
    best_width = -1
    for m in media_content:
        url = (m.get("url") or "").strip()
        mtype = (m.get("type") or "").lower()
        medium = (m.get("medium") or "").lower()
        if url and (not mtype or "image" in mtype or medium == "image" or re.search(r"\.(jpg|jpeg|png|webp)", url, re.I)):
            try:
                w = int(m.get("width") or 0)
            except Exception:
                w = 0
            if w >= best_width:
                best_width = w
                best_url = url
    if best_url:
        return best_url

    # 2. media:thumbnail
    thumbs = entry.get("media_thumbnail") or []
    for t in thumbs:
        url = (t.get("url") or "").strip()
        if url:
            return url

    # 3. enclosures / links with image type
    for enc in entry.get("enclosures") or []:
        url = (enc.get("href") or enc.get("url") or "").strip()
        etype = (enc.get("type") or "").lower()
        if url and ("image" in etype or re.search(r"\.(jpg|jpeg|png|webp)", url, re.I)):
            return url

    for lnk in entry.get("links") or []:
        if (lnk.get("rel") == "enclosure") and "image" in (lnk.get("type") or "").lower():
            url = (lnk.get("href") or "").strip()
            if url:
                return url

    # 4. Inline <img> inside summary/content HTML
    html_sources = [raw_html]
    for content_block in entry.get("content") or []:
        html_sources.append(content_block.get("value") or "")
    for html in html_sources:
        if not html or "<img" not in html.lower():
            continue
        soup = BeautifulSoup(html, "html.parser")
        img = soup.find("img", src=True)
        if img:
            src = (img.get("src") or "").strip()
            if src.startswith("http") and "pixel" not in src.lower() and "1x1" not in src.lower():
                return src

    return ""


def _tokenize(title: str) -> Set[str]:
    words = re.findall(r"[A-Za-zĀ-ž0-9]{3,}", title.lower())
    return {w for w in words if w not in STOPWORDS}


def _parse_timestamp(entry: Any) -> float:
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return float(calendar.timegm(parsed))
            except Exception:
                pass
    return time.time() - 3600


def _relative_time(ts: float) -> str:
    diff = max(0, int(time.time() - ts))
    if diff < 60:
        return "Just now"
    if diff < 3600:
        return f"{diff // 60}m ago"
    if diff < 86400:
        return f"{diff // 3600}h ago"
    return f"{diff // 86400}d ago"


def _fetch_single_feed(feed: Dict[str, Any]) -> List[Dict[str, Any]]:
    url = feed["url"]
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True, headers=HEADERS) as client:
            resp = client.get(url)
            resp.raise_for_status()
            parsed = feedparser.parse(resp.text)
    except Exception:
        return []

    for entry in parsed.entries[:14]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        if not title or not link:
            continue
        raw_summary = entry.get("summary") or entry.get("description") or ""
        summary = _clean_html(raw_summary)
        image = _extract_image(entry, raw_summary)
        ts = _parse_timestamp(entry)
        items.append(
            {
                "title": title,
                "url": link,
                "summary": summary,
                "image": image,
                "source": feed["name"],
                "category": feed["category"],
                "timestamp": ts,
                "published": _relative_time(ts),
                "tokens": _tokenize(title),
            }
        )
    return items


def _cluster_stories(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Group overlapping headlines across outlets so the biggest events rise to the top."""
    articles.sort(key=lambda a: a["timestamp"], reverse=True)
    clusters: List[Dict[str, Any]] = []

    for art in articles:
        matched_cluster = None
        art_tokens = art["tokens"]
        if len(art_tokens) >= 2:
            for cl in clusters:
                if cl["category"] != art["category"]:
                    continue
                inter = len(art_tokens & cl["tokens"])
                union = len(art_tokens | cl["tokens"])
                if union > 0 and (inter / union >= 0.34 or inter >= 3):
                    matched_cluster = cl
                    break

        if matched_cluster:
            if art["source"] not in matched_cluster["sources"]:
                matched_cluster["sources"].append(art["source"])
                matched_cluster["related"].append({"source": art["source"], "url": art["url"], "title": art["title"]})
            if len(art["summary"]) > len(matched_cluster["summary"]):
                matched_cluster["summary"] = art["summary"]
            if not matched_cluster["image"] and art["image"]:
                matched_cluster["image"] = art["image"]
            matched_cluster["timestamp"] = max(matched_cluster["timestamp"], art["timestamp"])
        else:
            clusters.append(
                {
                    "title": art["title"],
                    "url": art["url"],
                    "summary": art["summary"],
                    "image": art["image"],
                    "source": art["source"],
                    "sources": [art["source"]],
                    "related": [],
                    "category": art["category"],
                    "timestamp": art["timestamp"],
                    "published": art["published"],
                    "tokens": set(art_tokens),
                }
            )

    now = time.time()
    result = []
    for cl in clusters:
        age_hours = max(0.5, (now - cl["timestamp"]) / 3600.0)
        source_count = len(cl["sources"])
        img_bonus = 1.2 if cl["image"] else 0.0
        score = (source_count * 3.5) + (12.0 / (age_hours + 2.0)) + img_bonus
        cl.pop("tokens", None)
        cl["source_count"] = source_count
        cl["score"] = round(score, 2)
        cl["published"] = _relative_time(cl["timestamp"])
        result.append(cl)

    result.sort(key=lambda x: x["score"], reverse=True)
    return result


def _generate_gemini_brief(stories: List[Dict[str, Any]], api_key: str) -> Optional[List[str]]:
    if not api_key or not stories:
        return None
    top = stories[:20]
    lines = [
        f"- [{s['category'].upper()}] ({s['source']}) {s['title']}: {s['summary']}"
        for s in top
    ]
    prompt = (
        "You are a concise morning news editor. Summarize the 6 biggest things that happened today "
        "across Tech & AI, Latvia, and World News from these headlines. Return ONLY 6 crisp, "
        "plain-text bullet points (one per line, starting with '- '), each 1-2 short sentences, no markdown bolding:\n\n"
        + "\n".join(lines)
    )
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(endpoint, json={"contents": [{"parts": [{"text": prompt}]}]})
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            bullets = [
                line.lstrip("-•* ").strip()
                for line in text.splitlines()
                if line.strip() and len(line.strip()) > 15
            ]
            return bullets[:6] if bullets else None
    except Exception:
        return None


def _build_top_bento(stories: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Select the 5 highest-impact stories (balanced across Tech, Latvia, World) for the Top Hero Bento."""
    picks: List[Dict[str, Any]] = []
    seen = set()

    # #1 Lead story: highest scoring story that has a cover image
    lead = next((s for s in stories if s.get("image")), stories[0] if stories else None)
    if lead:
        picks.append(lead)
        seen.add(lead["url"])

    # Fill next slots balancing all 3 categories
    for cat in ("tech", "latvia", "world", "tech", "world", "latvia"):
        if len(picks) >= 5:
            break
        cand = next((s for s in stories if s["category"] == cat and s["url"] not in seen), None)
        if cand:
            picks.append(cand)
            seen.add(cand["url"])

    return picks


def fetch_article_preview(url: str) -> Dict[str, Any]:
    """Fetch deeper readable paragraphs + og:image when the user clicks an article."""
    try:
        with httpx.Client(timeout=9.0, follow_redirects=True, headers=HEADERS) as client:
            resp = client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

        og_image = ""
        meta_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
        if meta_img and meta_img.get("content"):
            og_image = str(meta_img["content"]).strip()

        meta_desc = ""
        md = soup.find("meta", property="og:description") or soup.find("meta", attrs={"name": "description"})
        if md and md.get("content"):
            meta_desc = str(md["content"]).strip()

        # Remove clutter tags
        for bad in soup(["script", "style", "nav", "header", "footer", "aside", "noscript", "form"]):
            bad.decompose()

        container = soup.find("article") or soup.find("main") or soup.body or soup
        paragraphs: List[str] = []
        seen_p = set()
        for p in container.find_all("p"):
            txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
            if len(txt) < 55:
                continue
            low = txt.lower()
            if any(skip in low for skip in ("cookie", "subscribe", "sign up for", "all rights reserved", "privacy policy")):
                continue
            if txt not in seen_p:
                seen_p.add(txt)
                paragraphs.append(txt)
            if len(paragraphs) >= 6:
                break

        if not paragraphs and meta_desc:
            paragraphs = [meta_desc]

        return {
            "ok": True,
            "image": og_image,
            "paragraphs": paragraphs,
        }
    except Exception as exc:
        return {
            "ok": False,
            "image": "",
            "paragraphs": [],
            "error": str(exc),
        }


def fetch_daily_brief(feeds: List[Dict[str, Any]], gemini_api_key: str = "") -> Dict[str, Any]:
    enabled_feeds = [f for f in feeds if f.get("enabled", True)]
    all_articles: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(_fetch_single_feed, f) for f in enabled_feeds]
        for fut in as_completed(futures):
            try:
                all_articles.extend(fut.result())
            except Exception:
                continue

    clustered = _cluster_stories(all_articles)
    ai_bullets = _generate_gemini_brief(clustered, gemini_api_key) if gemini_api_key else None
    hero_stories = _build_top_bento(clustered)

    return {
        "updated_at": datetime.now().strftime("%H:%M"),
        "date_label": datetime.now().strftime("%A, %B %d"),
        "total_stories": len(clustered),
        "ai_bullets": ai_bullets,
        "hero": hero_stories,
        "stories": clustered[:120],
    }

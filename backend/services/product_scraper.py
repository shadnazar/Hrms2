"""Product scraper service.
Extracts product data + reviews from any product URL.

Strategy:
1. Fetch URL with browser-like headers
2. Look for JSON-LD structured data (most sites have it)
3. Try site-specific selectors for Amazon/Flipkart/Nykaa/Myntra/Meesho
4. AI fallback (Claude via emergentintegrations) for any unstructured page

Returns a normalized dict that maps directly to our product model.
"""
import os
import re
import json
import logging
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept-Language": "en-IN,en-US;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

PRICE_RE = re.compile(r"₹\s*([\d,]+(?:\.\d+)?)|Rs\.?\s*([\d,]+(?:\.\d+)?)|\$\s*([\d,]+(?:\.\d+)?)")


def _fetch(url: str, timeout: int = 15) -> Optional[str]:
    try:
        r = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout, allow_redirects=True)
        if r.status_code == 200 and r.text:
            return r.text
        logging.warning(f"[scraper] {url} returned status={r.status_code}")
    except Exception as e:
        logging.warning(f"[scraper] fetch error for {url}: {e}")
    return None


def _parse_price(s: Any) -> Optional[float]:
    if s is None:
        return None
    s = str(s).replace(",", "")
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else None


def _domain(url: str) -> str:
    return (urlparse(url).hostname or "").lower().replace("www.", "")


def _extract_ld_json(soup: BeautifulSoup) -> Dict:
    """Extract product data from JSON-LD (most modern sites use this)."""
    out = {}
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except Exception:
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            t = node.get("@type", "")
            if isinstance(t, list):
                t = next((x for x in t if "Product" in x), "")
            if "Product" in str(t):
                out["name"] = node.get("name") or out.get("name")
                out["description"] = node.get("description") or out.get("description")
                imgs = node.get("image") or []
                if isinstance(imgs, str):
                    imgs = [imgs]
                if imgs:
                    out["images"] = imgs
                offers = node.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                if isinstance(offers, dict):
                    p = offers.get("price") or offers.get("lowPrice")
                    if p is not None:
                        out["price"] = _parse_price(p)
                    hp = offers.get("highPrice") or offers.get("priceSpecification", {}).get("price")
                    if hp:
                        out["mrp"] = _parse_price(hp)
                rating = node.get("aggregateRating") or {}
                if isinstance(rating, dict):
                    if rating.get("ratingValue"):
                        out["rating"] = float(rating["ratingValue"])
                    if rating.get("reviewCount") or rating.get("ratingCount"):
                        out["reviews_count"] = int(rating.get("reviewCount") or rating.get("ratingCount"))
                brand = node.get("brand")
                if isinstance(brand, dict):
                    out["brand"] = brand.get("name")
                elif isinstance(brand, str):
                    out["brand"] = brand
                # Reviews
                reviews = node.get("review") or []
                if isinstance(reviews, dict):
                    reviews = [reviews]
                if reviews:
                    out.setdefault("reviews", [])
                    for rv in reviews[:20]:
                        if not isinstance(rv, dict):
                            continue
                        author = rv.get("author")
                        if isinstance(author, dict):
                            author = author.get("name")
                        body = rv.get("reviewBody") or rv.get("description")
                        rating_v = rv.get("reviewRating", {})
                        if isinstance(rating_v, dict):
                            rating_v = rating_v.get("ratingValue")
                        if body:
                            out["reviews"].append({
                                "author": str(author or "Verified Buyer"),
                                "text": str(body),
                                "rating": float(rating_v) if rating_v else None,
                            })
    return out


def _extract_amazon(soup: BeautifulSoup) -> Dict:
    out = {}
    title = soup.find(id="productTitle")
    if title:
        out["name"] = title.get_text(strip=True)
    # Price
    price_node = soup.select_one(".a-price .a-offscreen")
    if price_node:
        out["price"] = _parse_price(price_node.get_text())
    mrp_node = soup.select_one(".basisPrice .a-offscreen, .priceBlockStrikePriceString")
    if mrp_node:
        out["mrp"] = _parse_price(mrp_node.get_text())
    # Image
    img = soup.select_one("#landingImage")
    if img and img.get("src"):
        out["images"] = [img["src"]]
    # Rating
    rating_node = soup.select_one("span.a-icon-alt")
    if rating_node:
        m = re.search(r"(\d+(?:\.\d+)?)", rating_node.get_text())
        if m:
            out["rating"] = float(m.group(1))
    # Description bullets
    feats = []
    for li in soup.select("#feature-bullets li span.a-list-item"):
        t = li.get_text(strip=True)
        if t and len(t) > 8:
            feats.append(t)
    if feats:
        out["benefits"] = feats[:8]
    # Reviews
    reviews = []
    for rv in soup.select('div[data-hook="review"]')[:15]:
        author = rv.select_one("span.a-profile-name")
        body = rv.select_one('span[data-hook="review-body"] span')
        rating = rv.select_one('i[data-hook="review-star-rating"] span, i[data-hook="cmps-review-star-rating"] span')
        if body:
            rating_val = None
            if rating:
                m = re.search(r"(\d+(?:\.\d+)?)", rating.get_text())
                if m:
                    rating_val = float(m.group(1))
            reviews.append({
                "author": author.get_text(strip=True) if author else "Verified Buyer",
                "text": body.get_text(strip=True),
                "rating": rating_val,
            })
    if reviews:
        out["reviews"] = reviews
    return out


def _extract_flipkart(soup: BeautifulSoup) -> Dict:
    out = {}
    # Product title
    title = soup.select_one("span.B_NuCI, h1._6EBuvT span.VU-ZEz, h1 span")
    if title:
        out["name"] = title.get_text(strip=True)
    # Price
    price = soup.select_one("div._30jeq3, div.Nx9bqj")
    if price:
        out["price"] = _parse_price(price.get_text())
    mrp = soup.select_one("div._3I9_wc, div.yRaY8j")
    if mrp:
        out["mrp"] = _parse_price(mrp.get_text())
    # Image
    img = soup.select_one("img._396cs4, img._53J4C-, img.DByuf4")
    if img and img.get("src"):
        out["images"] = [img["src"]]
    # Rating
    rating_node = soup.select_one("div._3LWZlK, div.XQDdHH")
    if rating_node:
        m = re.search(r"(\d+(?:\.\d+)?)", rating_node.get_text())
        if m:
            out["rating"] = float(m.group(1))
    # Reviews
    reviews = []
    for rv in soup.select("div._16PBlm, div.col.EPCmJX")[:15]:
        author = rv.select_one("p._2NsDsF, p._2sc7ZR")
        body = rv.select_one("div.t-ZTKy div, div.ZmyHeo div")
        if body:
            reviews.append({
                "author": author.get_text(strip=True) if author else "Flipkart Customer",
                "text": body.get_text(strip=True)[:600],
                "rating": None,
            })
    if reviews:
        out["reviews"] = reviews
    return out


def _extract_nykaa(soup: BeautifulSoup) -> Dict:
    out = {}
    title = soup.select_one("h1.css-1gc4x7i, h1[class*='product-title']")
    if title:
        out["name"] = title.get_text(strip=True)
    price = soup.select_one("span.css-1jczs19, span[class*='product-price']")
    if price:
        out["price"] = _parse_price(price.get_text())
    img = soup.select_one("img[class*='css-1q9hg33'], img[alt*='Nykaa']")
    if img and img.get("src"):
        out["images"] = [img["src"]]
    return out


def _extract_with_ai(html: str, source_url: str) -> Optional[Dict]:
    """Final fallback: use Claude to extract structured product data from HTML."""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
    except ImportError:
        logging.warning("[scraper] emergentintegrations not available")
        return None
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return None
    # Strip HTML to fit context (keep text + structure)
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "iframe", "svg"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)[:18000]
    prompt = f"""Extract product details from this e-commerce page.
URL: {source_url}

Return ONLY a JSON object with these keys (omit unknown ones):
{{
  "name": "product name (string)",
  "description": "1-2 sentence description",
  "price": numeric current selling price (no currency symbol, just number),
  "mrp": numeric MRP / strikethrough price,
  "rating": numeric rating like 4.5,
  "reviews_count": numeric review count,
  "images": ["image url 1"],
  "benefits": ["bullet 1", "bullet 2"],
  "key_ingredients": "comma separated ingredients summary",
  "size": "size like 30ml",
  "brand": "brand name"
}}

Page content:
{text}

Reply with ONLY the JSON object, no markdown, no explanation."""
    try:
        chat = LlmChat(
            api_key=api_key,
            session_id=f"scrape-{abs(hash(source_url))}",
            system_message="You are a product data extraction assistant. Reply with only valid JSON.",
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        resp = chat.send_message_sync(UserMessage(text=prompt))
        # Strip code fences
        clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.strip(), flags=re.MULTILINE)
        return json.loads(clean)
    except Exception as e:
        logging.warning(f"[scraper] AI extraction failed: {e}")
        return None


def scrape_product(url: str) -> Dict:
    """Main entry: scrape any product URL into a normalized dict."""
    html = _fetch(url)
    if not html:
        return {"success": False, "error": "Could not fetch URL (network error or blocked)"}
    soup = BeautifulSoup(html, "lxml")
    # 1. JSON-LD always first (most reliable)
    out = _extract_ld_json(soup)
    domain = _domain(url)
    # 2. Site-specific selectors fill gaps
    site_extracted = {}
    if "amazon" in domain:
        site_extracted = _extract_amazon(soup)
    elif "flipkart" in domain:
        site_extracted = _extract_flipkart(soup)
    elif "nykaa" in domain:
        site_extracted = _extract_nykaa(soup)
    # Merge site extracted (without overwriting good ld+json data)
    for k, v in site_extracted.items():
        if v and not out.get(k):
            out[k] = v
        elif k == "reviews" and v:
            out.setdefault("reviews", []).extend(v)
    # 3. AI fallback if name still missing OR very sparse
    needs_ai = not out.get("name") or not out.get("price") or len(out) < 4
    if needs_ai:
        ai_data = _extract_with_ai(html, url)
        if ai_data:
            for k, v in ai_data.items():
                if v and not out.get(k):
                    out[k] = v
    if not out.get("name"):
        return {"success": False, "error": "Could not extract product name from page"}
    out["source_url"] = url
    out["source_domain"] = domain
    out["success"] = True
    return out


def scrape_reviews(url: str, max_reviews: int = 20) -> Dict:
    """Scrape ONLY the reviews from a product URL."""
    data = scrape_product(url)
    if not data.get("success"):
        return data
    reviews = data.get("reviews", [])[:max_reviews]
    return {
        "success": True,
        "source_url": url,
        "source_domain": _domain(url),
        "count": len(reviews),
        "reviews": reviews,
    }

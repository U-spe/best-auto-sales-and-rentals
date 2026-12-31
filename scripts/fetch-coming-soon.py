#!/usr/bin/env python3
"""Fetch public vehicle listings from CSO Japan's Guyana stock page.

Respects robots.txt and fails closed on access challenges or uncertain markup.
Images remain hosted by CSO Japan and are referenced by URL; no embeds are used.
"""
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

SOURCE_URL = "https://www.csojapan.com/stock-location/guyana.html"
SOURCE_NAME = "CSO Japan"
USER_AGENT = "BestAutoInventoryBot/1.0 (+https://github.com/U-spe/best-auto-sales-and-rentals)"
OUT = "data/coming-soon.json"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"}

def allowed_by_robots(url):
    robots_url = urljoin(url, "/robots.txt")
    response = requests.get(robots_url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    parser = RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, url)

def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()

def get_image(img):
    raw = img.get("data-src") or img.get("data-lazy-src") or img.get("data-original") or img.get("src")
    if not raw and img.get("srcset"):
        raw = img["srcset"].split(",")[0].strip().split(" ")[0]
    if not raw:
        return ""
    url = urljoin(SOURCE_URL, raw.strip())
    if urlparse(url).scheme not in ("http", "https"):
        return ""
    if any(x in url.lower() for x in ("logo", "icon", "flag", "placeholder", "blank.gif", "avatar")):
        return ""
    return url

def first_match(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return clean(match.group(1)).strip(" :-|,")
    return ""

def parse_card(node):
    text = clean(node.get_text(" ", strip=True))
    if len(text) < 12:
        return None
    images = []
    for img in node.find_all("img"):
        url = get_image(img)
        if url and url not in images:
            images.append(url)
    if not images:
        return None

    title = ""
    for element in node.find_all(["h1", "h2", "h3", "h4", "a", "strong"]):
        candidate = clean(element.get_text(" ", strip=True))
        if 5 <= len(candidate) <= 180 and candidate.lower() not in ("details", "view more", "read more", "contact"):
            if len(candidate) > len(title):
                title = candidate
    if not title:
        title = text[:160]
    title = re.sub(r"\s*[|•].*$", "", title).strip()

    year = first_match(text, [r"(?:Year|Model Year)\s*[:：-]?\s*((?:19|20)\d{2})", r"\b((?:19|20)\d{2})\s+(?=[A-Z])"])
    mileage = first_match(text, [r"(?:Mileage|Odometer)\s*[:：-]?\s*([\d,]+\s*(?:km|kms|mi|miles)?)", r"\b([\d,]+\s*(?:km|kms|mi|miles))\b"])
    color = first_match(text, [r"(?:Color|Colour|Exterior)\s*[:：-]?\s*([A-Za-z][A-Za-z /-]{1,24})"])

    make, model = "Vehicle", title
    title_match = re.search(r"(?:(?:19|20)\d{2}\s+)?([A-Z][A-Za-z-]+)\s+([A-Z0-9][A-Za-z0-9 /-]{1,60})", title)
    if title_match:
        make, model = title_match.group(1), title_match.group(2).strip(" -")

    source_link = ""
    for anchor in node.find_all("a", href=True):
        absolute = urljoin(SOURCE_URL, anchor["href"].strip())
        if urlparse(absolute).netloc.endswith("csojapan.com") and not absolute.endswith("#"):
            source_link = absolute
            break

    return {
        "ref": source_link.rstrip("/").split("/")[-1] if source_link else "",
        "make": make,
        "model": model or "View source listing",
        "year": year or "Not listed",
        "mileage": mileage or "Not listed",
        "color": color or "Not listed",
        "images": images,
        "image": images[0],
        "sourceUrl": source_link or SOURCE_URL
    }

def main():
    if not allowed_by_robots(SOURCE_URL):
        print("CSO Japan robots.txt does not permit automated fetching. Existing feed left unchanged.")
        return
    response = requests.get(SOURCE_URL, headers=HEADERS, timeout=40)
    if response.status_code == 202 or "awsWafCookieDomainList" in response.text:
        print("CSO Japan returned a browser challenge. No challenge bypass will be attempted; existing feed left unchanged.")
        return
    response.raise_for_status()
    if len(response.text) < 5000:
        raise RuntimeError(f"Source returned an unexpectedly small page ({len(response.text)} bytes); existing feed left unchanged.")

    soup = BeautifulSoup(response.text, "html.parser")
    candidates = []
    for img in soup.find_all("img"):
        node = img
        chosen = None
        for _ in range(9):
            if not getattr(node, "parent", None):
                break
            node = node.parent
            if node.name not in ("article", "li", "div", "section"):
                continue
            card_text = clean(node.get_text(" ", strip=True))
            has_link = node.find("a", href=True) is not None
            if has_link and 30 <= len(card_text) <= 900:
                chosen = node
                break
        if chosen is not None and chosen not in candidates:
            candidates.append(chosen)

    vehicles, seen = [], set()
    for node in candidates:
        item = parse_card(node)
        if not item:
            continue
        identity = item["sourceUrl"] if item["sourceUrl"] != SOURCE_URL else item["image"]
        if identity in seen:
            continue
        seen.add(identity)
        vehicles.append(item)

    if len(vehicles) < 3:
        preview = clean(soup.get_text(" ", strip=True)[:700])
        print("DEBUG STOCK LINKS:", [(a.get("href"), clean(a.get_text(" ", strip=True)), a.get("title"), [(im.get("src"), im.get("alt")) for im in a.find_all("img")]) for a in soup.find_all("a", href=True) if "/stock-specs/" in a.get("href", "")][:40])
        print("DEBUG STOCK IMAGES:", [img.attrs for img in soup.find_all("img") if "/stock_images/" in (img.get("src") or "")][:40])
        print("DEBUG IMAGE COUNT:", len(soup.find_all("img")))
        print("DEBUG IMAGE EXAMPLES:", [(img.attrs, clean(img.parent.get_text(" ", strip=True))[:250]) for img in soup.find_all("img")[:15]])
        detail_anchor = next((a for a in soup.find_all("a", href=True) if "/stock-specs/" in a.get("href", "")), None)
        if detail_anchor:
            detail_url = urljoin(SOURCE_URL, detail_anchor["href"])
            print("DEBUG DETAIL URL:", detail_url, "ROBOTS:", allowed_by_robots(detail_url))
            if allowed_by_robots(detail_url):
                detail_response = requests.get(detail_url, headers=HEADERS, timeout=30)
                detail_soup = BeautifulSoup(detail_response.text, "html.parser")
                print("DEBUG DETAIL TEXT:", clean(detail_soup.get_text(" ", strip=True))[:2500])
                detail_imgs = detail_soup.find_all("img")
                print("DEBUG DETAIL IMAGE COUNT:", len(detail_imgs))
                print("DEBUG DETAIL IMAGES:", [img.attrs for img in detail_imgs])
                print("DEBUG DETAIL TABLES:", [[clean(cell.get_text(" ", strip=True)) for cell in row.find_all(["th", "td"])] for table in detail_soup.find_all("table") for row in table.find_all("tr")][:100])
                print("DEBUG DETAIL SPECS:", [(node.name, node.get("id"), node.get("class"), clean(node.get_text(" ", strip=True))[:300]) for node in detail_soup.find_all(["div", "li", "p", "span"]) if any(term in clean(node.get_text(" ", strip=True)).lower() for term in ("mileage", "odometer", "colour", "color", "year", "grade"))][:80])
        print("DEBUG FORMS:", [(form.get("action"), form.get("method"), [(x.get("name"), x.get("value")) for x in form.find_all(["input", "select"])]) for form in soup.find_all("form")])
        print("DEBUG LINKS:", [urljoin(SOURCE_URL, a.get("href", "")) for a in soup.find_all("a", href=True) if any(term in a.get("href", "").lower() for term in ("stock", "search", ".php", "location"))][:100])
        for script_tag in soup.find_all("script", src=True):
            script_url = urljoin(SOURCE_URL, script_tag.get("src"))
            if "csojapan.com" in urlparse(script_url).netloc and allowed_by_robots(script_url):
                script_response = requests.get(script_url, headers=HEADERS, timeout=25)
                print("DEBUG EXTERNAL SCRIPT:", script_url, script_response.text[:10000])
        print("DEBUG SCRIPT SOURCES:", [urljoin(SOURCE_URL, s.get("src")) for s in soup.find_all("script", src=True)])
        for script in soup.find_all("script"):
            body = script.string or script.get_text(" ", strip=True)
            if body and any(term in body.lower() for term in ("ajax", "stock", "vehicle", "inventory", "api")):
                print("DEBUG INLINE SCRIPT:", body[:5000])
        for node in soup.find_all(["div", "section", "ul", "table"]):
            ident = " ".join([node.get("id", ""), " ".join(node.get("class", []))]).lower()
            if any(term in ident for term in ("stock", "vehicle", "inventory", "car", "product")):
                print("DEBUG INVENTORY NODE:", ident, clean(node.get_text(" ", strip=True))[:1000])
        raise RuntimeError(f"Only {len(vehicles)} vehicle cards identified; refusing to publish uncertain data. Page preview: {preview}")

    payload = {
        "source": SOURCE_URL,
        "sourceName": SOURCE_NAME,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(vehicles),
        "vehicles": vehicles
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(f"Saved {len(vehicles)} vehicle listings from {SOURCE_NAME}.")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Fetch public BE FORWARD stocklist metadata for the Best Auto coming-soon feed.

Images are referenced by their original source URLs and are not copied/re-hosted.
The script checks robots.txt, uses a descriptive user agent, and fails closed on
blocking/markup changes so an empty feed never replaces a valid previous feed.
"""
import json, os, re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

SOURCE_URL = "https://www.beforward.jp/stocklist/steering=Right/view_cnt=25/page=1/sortkey=a/from_stocklist=1/kmode=and/"
USER_AGENT = "BestAutoInventoryBot/1.0 (+https://github.com/U-spe/best-auto-sales-and-rentals)"
OUT = "data/coming-soon.json"

def allowed_by_robots(url):
    robots_url = urljoin(url, "/robots.txt")
    response = requests.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=25)
    response.raise_for_status()
    parser = RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, url)

def clean_text(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()

def parse_listing(container):
    text = clean_text(container)
    ref_match = re.search(r"Ref\s*No\.?\s*([A-Z0-9]+)", text, re.I)
    if not ref_match:
        return None
    ref = ref_match.group(1)
    mileage = re.search(r"Mileage\s*([0-9,]+\s*km)", text, re.I)
    year = re.search(r"Year\s*(\d{4})(?:/\d{1,2})?", text, re.I)
    color = re.search(r"Color\s*([A-Za-z][A-Za-z /-]{1,24}?)(?=\s+(?:Drive|Doors|Auction|Engine|Location|$))", text, re.I)
    title_node = None
    for node in container.find_all(["a", "h2", "h3", "strong"]):
        candidate = clean_text(node)
        if re.search(r"\b(19|20)\d{2}\s+[A-Z]", candidate) and len(candidate) > 12:
            title_node = node
            break
    title = clean_text(title_node) if title_node else ""
    if not title:
        match = re.search(r"((?:19|20)\d{2}\s+[A-Z][A-Z0-9 &-]{3,100})", text)
        title = match.group(1).strip() if match else ""
    title = re.sub(r"\s+(?:Check out the VIDEO.*|Already at .*|Mombasa Local Stock.*)$", "", title, flags=re.I).strip()
    title_match = re.match(r"((?:19|20)\d{2})\s+([A-Z][A-Z0-9-]*)\s*(.*)", title, re.I)
    if title_match:
        listing_year, make, model = title_match.groups()
        model = model.strip(" -") or "Model details on source listing"
        year_value = year.group(1) if year else listing_year
    else:
        make, model, year_value = "Vehicle", title or "View source listing", year.group(1) if year else "Not listed"
    images = []
    for img in container.find_all("img"):
        src = img.get("data-src") or img.get("data-original") or img.get("data-lazy-src") or img.get("src")
        if not src:
            continue
        src = urljoin(SOURCE_URL, src.strip())
        if urlparse(src).netloc and any(x in src.lower() for x in ("logo", "icon", "flag", "placeholder", "blank.gif")):
            continue
        if src.startswith("https://") and src not in images:
            images.append(src)
    if not images:
        return None
    href = ""
    if title_node and title_node.name == "a":
        href = title_node.get("href", "")
    if not href:
        for a in container.find_all("a", href=True):
            if re.search(r"/car/", a["href"]) or ref.lower() in a["href"].lower():
                href = a["href"]
                break
    source_listing = urljoin(SOURCE_URL, href) if href else SOURCE_URL
    return {
        "ref": ref,
        "make": make.title() if make.isupper() else make,
        "model": model.title() if model.isupper() else model,
        "year": year_value,
        "mileage": mileage.group(1).replace(" ", "") if mileage else "Not listed",
        "color": color.group(1).strip() if color else "Not listed",
        "images": images,
        "image": images[0],
        "sourceUrl": source_listing
    }

def main():
    if not allowed_by_robots(SOURCE_URL):
        raise RuntimeError("robots.txt does not permit this fetch. No feed was changed.")
    response = requests.get(SOURCE_URL, headers={"User-Agent": USER_AGENT, "Accept": "text/html"}, timeout=40)
    response.raise_for_status()
    if response.status_code == 202 or "awsWafCookieDomainList" in response.text:
        print("BE FORWARD returned an AWS WAF browser challenge to GitHub Actions. No challenge bypass will be attempted; keeping the last valid feed unchanged.")
        return
    if len(response.text) < 10000:
        preview = re.sub(r"\\s+", " ", response.text[:600])
        print(f"BE FORWARD response: HTTP {response.status_code}; final URL: {response.url}; body length: {len(response.text)}; preview: {preview}")
        raise RuntimeError("Source returned an unexpectedly small page; refusing to replace feed.")
    soup = BeautifulSoup(response.text, "html.parser")
    found, seen = [], set()
    for marker in soup.find_all(string=re.compile(r"Ref\s*No\.?", re.I)):
        node = marker.parent
        for _ in range(7):
            if not node or not getattr(node, "parent", None):
                break
            candidate = parse_listing(node)
            if candidate:
                if candidate["ref"] not in seen:
                    found.append(candidate)
                    seen.add(candidate["ref"])
                break
            node = node.parent
    if len(found) < 3:
        raise RuntimeError(f"Only {len(found)} valid vehicle cards were parsed; refusing to publish a partial/incorrect feed.")
    payload = {
        "source": SOURCE_URL,
        "sourceName": "BE FORWARD",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(found),
        "vehicles": found
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Saved {len(found)} vehicle listings to {OUT}")

if __name__ == "__main__":
    main()

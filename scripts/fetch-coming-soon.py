#!/usr/bin/env python3
"""Fetch CSO Japan Guyana stock thumbnails and public vehicle details.

The scraper obeys robots.txt, uses the public listing pages only, and never
embeds CSO Japan pages. Vehicle photos are referenced as ordinary image URLs.
"""
import json
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser

SOURCE_URL = "https://www.csojapan.com/stock-location/guyana.html"
SOURCE_NAME = "CSO Japan"
USER_AGENT = "BestAutoInventoryBot/1.0 (+https://github.com/U-spe/best-auto-sales-and-rentals)"
OUT = "data/coming-soon.json"
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()


def load_robots():
    robots_url = urljoin(SOURCE_URL, "/robots.txt")
    response = SESSION.get(robots_url, timeout=25)
    response.raise_for_status()
    parser = RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(response.text.splitlines())
    return parser


def fetch_page(url, robots):
    if not robots.can_fetch(USER_AGENT, url):
        print(f"Robots rules do not permit: {url}")
        return None
    response = SESSION.get(url, timeout=40)
    if response.status_code == 202 or "awsWafCookieDomainList" in response.text:
        print("CSO Japan returned a browser challenge. No challenge bypass attempted.")
        return None
    response.raise_for_status()
    if len(response.text) < 3000:
        print(f"Skipping unexpectedly small response: {url}")
        return None
    return BeautifulSoup(response.text, "html.parser")


def first_match(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return clean(match.group(1)).strip(" :-|,")
    return ""


def listing_pages(first_soup):
    pages = {1}
    for anchor in first_soup.find_all("a", href=True):
        absolute = urljoin(SOURCE_URL, anchor["href"])
        if urlparse(absolute).netloc != urlparse(SOURCE_URL).netloc:
            continue
        if urlparse(absolute).path != urlparse(SOURCE_URL).path:
            continue
        page_value = parse_qs(urlparse(absolute).query).get("page", [""])[0]
        if page_value.isdigit():
            pages.add(int(page_value))
    if len(pages) == 1:
        return [1]
    last_page = min(max(pages), 100)
    return list(range(1, last_page + 1))


def parse_vehicle_images(soup, page_url):
    vehicles = []
    seen = set()

    for img in soup.find_all("img"):
        raw_image = img.get("data-src") or img.get("data-lazy-src") or img.get("src")
        if not raw_image:
            continue
        image_url = urljoin(page_url, raw_image.strip())
        if "/stock_images/" not in urlparse(image_url).path:
            continue

        stock_match = re.search(r"/stock_images/(\d+)/", urlparse(image_url).path)
        if not stock_match:
            continue
        stock_id = stock_match.group(1)
        if stock_id in seen:
            continue

        alt = clean(img.get("alt"))
        if "/" not in alt:
            continue
        make, model_year = [clean(part) for part in alt.split("/", 1)]
        year_match = re.search(r"\b((?:19|20)\d{2})\b", model_year)
        year = year_match.group(1) if year_match else "Not listed"
        model = clean(model_year[:year_match.start()]) if year_match else model_year
        if not make or not model:
            continue

        source_url = ""
        card_text = ""
        node = img
        for _ in range(8):
            if not getattr(node, "parent", None):
                break
            node = node.parent
            if not hasattr(node, "find_all"):
                continue
            for anchor in node.find_all("a", href=True):
                href = urljoin(page_url, anchor["href"].strip())
                if "/stock-specs/" in urlparse(href).path and f"cso{stock_id}" in href.lower():
                    source_url = href
                    break
            candidate_text = clean(node.get_text(" ", strip=True))
            if source_url and 15 <= len(candidate_text) <= 900:
                card_text = candidate_text
                break

        if not source_url:
            for anchor in soup.find_all("a", href=True):
                href = urljoin(page_url, anchor["href"].strip())
                if "/stock-specs/" in urlparse(href).path and f"cso{stock_id}" in href.lower():
                    source_url = href
                    break

        mileage = first_match(card_text, [
            r"(?:Mileage|Odometer)\s*[:：-]?\s*([\d,]+(?:\.\d+)?\s*(?:km|kms|mi|miles)?)",
            r"\b([\d,]+(?:\.\d+)?\s*(?:km|kms|mi|miles))\b",
        ])
        color = first_match(card_text, [
            r"(?:Color|Colour|Exterior)\s*[:：-]?\s*([A-Za-z][A-Za-z /-]{1,24})",
        ])

        seen.add(stock_id)
        vehicles.append({
            "ref": stock_id,
            "make": make,
            "model": model,
            "year": year,
            "mileage": mileage or "Not listed",
            "color": color or "Not listed",
            "images": [image_url],
            "image": image_url,
            "sourceUrl": source_url or SOURCE_URL,
        })

    return vehicles


def main():
    robots = load_robots()
    if not robots.can_fetch(USER_AGENT, SOURCE_URL):
        print("CSO Japan robots.txt does not permit automated fetching. Existing feed left unchanged.")
        return

    first_soup = fetch_page(SOURCE_URL, robots)
    if first_soup is None:
        print("Could not read the CSO Japan stock page. Existing feed left unchanged.")
        return

    pages = listing_pages(first_soup)
    vehicles_by_ref = {}

    for page_number in pages:
        page_url = SOURCE_URL if page_number == 1 else f"{SOURCE_URL}?page={page_number}"
        soup = first_soup if page_number == 1 else fetch_page(page_url, robots)
        if soup is None:
            continue
        for vehicle in parse_vehicle_images(soup, page_url):
            vehicles_by_ref[vehicle["ref"]] = vehicle
        if page_number != pages[-1]:
            time.sleep(1.0)

    vehicles = list(vehicles_by_ref.values())
    if len(vehicles) < 3:
        print(f"Only {len(vehicles)} listings were safely identified. Existing feed left unchanged.")
        return

    payload = {
        "source": SOURCE_URL,
        "sourceName": SOURCE_NAME,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "count": len(vehicles),
        "vehicles": vehicles,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(f"Saved {len(vehicles)} vehicle listings from {SOURCE_NAME}.")


if __name__ == "__main__":
    main()

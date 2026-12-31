#!/usr/bin/env python3
"""Fetch CSO Japan Guyana inventory and read each vehicle's public specs page."""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, parse_qs
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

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
    response = SESSION.get(urljoin(SOURCE_URL, "/robots.txt"), timeout=25)
    response.raise_for_status()
    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    return parser


def fetch_soup(url, robots):
    if not robots.can_fetch(USER_AGENT, url):
        print(f"Robots rules do not permit: {url}")
        return None
    response = requests.get(url, headers=HEADERS, timeout=35)
    if response.status_code == 202 or "awsWafCookieDomainList" in response.text:
        print(f"Browser challenge returned for {url}; not attempting a bypass.")
        return None
    response.raise_for_status()
    if len(response.text) < 1000:
        return None
    return BeautifulSoup(response.text, "html.parser")


def listing_pages(soup):
    pages = {1}
    for anchor in soup.find_all("a", href=True):
        absolute = urljoin(SOURCE_URL, anchor["href"])
        parsed = urlparse(absolute)
        if parsed.netloc != urlparse(SOURCE_URL).netloc or parsed.path != urlparse(SOURCE_URL).path:
            continue
        value = parse_qs(parsed.query).get("page", [""])[0]
        if value.isdigit():
            pages.add(int(value))
    return list(range(1, min(max(pages), 100) + 1))


def parse_listing(soup, page_url):
    vehicles, seen = [], set()
    for img in soup.find_all("img"):
        raw = img.get("data-src") or img.get("data-lazy-src") or img.get("src")
        if not raw:
            continue
        image_url = urljoin(page_url, raw.strip())
        path = urlparse(image_url).path
        match = re.search(r"/stock_images/(\d+)/", path)
        if not match:
            continue
        stock_id = match.group(1)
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

        detail_url = ""
        node = img
        for _ in range(9):
            if not getattr(node, "parent", None):
                break
            node = node.parent
            for anchor in node.find_all("a", href=True):
                href = urljoin(page_url, anchor["href"].strip())
                if "/stock-specs/" in urlparse(href).path and f"cso{stock_id}" in href.lower():
                    detail_url = href
                    break
            if detail_url:
                break
        if not detail_url:
            for anchor in soup.find_all("a", href=True):
                href = urljoin(page_url, anchor["href"].strip())
                if "/stock-specs/" in urlparse(href).path and f"cso{stock_id}" in href.lower():
                    detail_url = href
                    break

        seen.add(stock_id)
        vehicles.append({
            "ref": stock_id,
            "make": make,
            "model": model,
            "year": year,
            "mileage": "Not listed",
            "color": "Not listed",
            "images": [image_url],
            "image": image_url,
            "sourceUrl": detail_url or SOURCE_URL,
        })
    return vehicles


def spec_value(soup, labels):
    wanted = {label.lower() for label in labels}
    # Most CSO spec fields are displayed as table/list label-value pairs.
    for row in soup.find_all(["tr", "li", "div", "section"]):
        cells = row.find_all(["th", "td"], recursive=False)
        if len(cells) >= 2:
            label = clean(cells[0].get_text(" ", strip=True)).rstrip(":").lower()
            if label in wanted:
                value = clean(" ".join(cell.get_text(" ", strip=True) for cell in cells[1:]))
                if value and value not in ("—", "-", "N/A"):
                    return value
        children = row.find_all(["dt", "dd"], recursive=False)
        if len(children) >= 2:
            label = clean(children[0].get_text(" ", strip=True)).rstrip(":").lower()
            if label in wanted:
                value = clean(" ".join(child.get_text(" ", strip=True) for child in children[1:]))
                if value and value not in ("—", "-", "N/A"):
                    return value

    # Fallback for layouts where labels and values are adjacent text nodes.
    lines = [clean(line) for line in soup.get_text("\n", strip=True).splitlines()]
    lines = [line for line in lines if line]
    for index, line in enumerate(lines):
        normalized = line.rstrip(":").lower()
        for label in wanted:
            if normalized == label and index + 1 < len(lines):
                value = lines[index + 1].strip(" :")
                if value and value not in ("—", "-", "N/A"):
                    return value
            match = re.match(r"^" + re.escape(label) + r"\s*[:：]\s*(.+)$", line, re.I)
            if match:
                value = clean(match.group(1))
                if value and value not in ("—", "-", "N/A"):
                    return value
    return "Not listed"


def enrich_vehicle(vehicle, robots):
    url = vehicle.get("sourceUrl", "")
    if "/stock-specs/" not in url:
        return vehicle
    try:
        soup = fetch_soup(url, robots)
        if soup is None:
            return vehicle
        mileage = spec_value(soup, ["Mileage", "Odometer"])
        color = spec_value(soup, ["Colour", "Color", "Exterior Colour", "Exterior Color"])
        if mileage != "Not listed":
            vehicle["mileage"] = mileage
        if color != "Not listed":
            vehicle["color"] = color
        # Read the actual make/model/year fields when the detail page provides them.
        make_model = spec_value(soup, ["Make / Model", "Make/Model"])
        if make_model != "Not listed":
            parts = make_model.split(None, 1)
            if len(parts) == 2:
                vehicle["make"], vehicle["model"] = parts
        detail_year = spec_value(soup, ["Year", "Model Year"])
        if detail_year != "Not listed":
            vehicle["year"] = detail_year
    except Exception as error:
        print(f"Could not read specs for stock {vehicle['ref']}: {error}")
    return vehicle


def main():
    robots = load_robots()
    if not robots.can_fetch(USER_AGENT, SOURCE_URL):
        print("CSO Japan robots.txt does not permit automated fetching. Existing feed left unchanged.")
        return

    first_soup = fetch_soup(SOURCE_URL, robots)
    if first_soup is None:
        print("Could not read the CSO Japan stock page. Existing feed left unchanged.")
        return

    vehicles_by_ref = {}
    pages = listing_pages(first_soup)
    for page_number in pages:
        page_url = SOURCE_URL if page_number == 1 else f"{SOURCE_URL}?page={page_number}"
        soup = first_soup if page_number == 1 else fetch_soup(page_url, robots)
        if soup is None:
            continue
        for vehicle in parse_listing(soup, page_url):
            vehicles_by_ref[vehicle["ref"]] = vehicle
        if page_number != pages[-1]:
            time.sleep(0.5)

    vehicles = list(vehicles_by_ref.values())
    if len(vehicles) < 3:
        print(f"Only {len(vehicles)} listings identified. Existing feed left unchanged.")
        return

    # The public stock-spec pages contain the actual odometer and colour values.
    detail_vehicles = [vehicle for vehicle in vehicles if "/stock-specs/" in vehicle["sourceUrl"]]
    print(f"Reading specifications for {len(detail_vehicles)} vehicles.")
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(enrich_vehicle, vehicle, robots) for vehicle in detail_vehicles]
        for future in as_completed(futures):
            future.result()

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

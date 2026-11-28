#!/usr/bin/env python3
from __future__ import annotations

import html as htmllib
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CATALOG_PATH = Path("/Users/junzhou/Documents/ChatGPT/outdoor/gear-site/dist/catalog.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
TARGET_ADD = 500

PRIORITY_KEYWORDS = [
    "tent", "sleeping-bag", "sleeping-mat", "quilt", "backpack", "hiking-pack",
    "stove", "water-filter", "headlamp", "trekking-pole", "osprey", "nemo",
    "sea-to-summit", "msr", "big-agnes", "exped", "therm-a-rest", "black-diamond",
    "petzl", "mont", "salomon", "hoka", "altra", "patagonia", "arc-teryx",
    "jetboil", "toaks", "katadyn", "sawyer", "platypus", "nalgene", "merino",
]

EXCLUDE_WORDS = [
    "snowboard", "ski", "surf", "wakeboard", "kayak", "canoe", "paddle",
    "gift-card", "voucher", "climbing-shoe", "harness", "carabiner", "wetsuit",
]

CATEGORY_RULES = [
    ("Sleep & Shelter", "tent", ["tent", "tarp", "bivy", "footprint", "groundsheet", "shelter"]),
    ("Sleep & Shelter", "sleeping bag", ["sleeping bag", "quilt", "sleeping mat", "sleeping pad", "mattress", "pillow", "liner"]),
    ("Cooking & Hydration", "stove", ["stove", "cookset", "pot", "mug", "spork", "jetboil", "toaks", "kettle"]),
    ("Cooking & Hydration", "hydration", ["water filter", "purifier", "reservoir", "bladder", "flask", "water bottle", "sawyer", "katadyn", "platypus", "nalgene"]),
    ("Food & Nutrition", "trail meal", ["freeze dried", "meal", "radix", "back country", "ration", "electrolyte"]),
    ("Clothing & Footwear", "boots", ["boot", "shoe", "trail runner", "sandal", "sock", "gaiter"]),
    ("Clothing & Footwear", "jacket", ["jacket", "hoody", "hoodie", "fleece", "down", "rain", "gore-tex", "merino", "pant", "short", "shirt", "glove", "beanie"]),
    ("Packs & Essentials", "backpack", ["backpack", "pack", "daypack", "dry bag", "trekking pole", "hiking pole", "headlamp", "lantern", "compass", "plb", "first aid"]),
    ("Personal Items", "gear", ["towel", "sunglass", "knife", "multitool", "power bank", "trowel", "lighter"]),
]


def norm_key(brand: str, name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", f"{brand} {name}".lower())


def classify(title: str) -> tuple[str, str] | None:
    low = title.lower()
    if any(ex in low for ex in EXCLUDE_WORDS):
        return None
    for cat, itype, kws in CATEGORY_RULES:
        if any(kw in low for kw in kws):
            return cat, itype
    return None


def fetch_product(url: str):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        raw = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", "ignore")

        m_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', raw, re.I)
        if not m_title:
            return None
        title = htmllib.unescape(m_title.group(1)).strip()
        if not title or len(title) < 4:
            return None

        classified = classify(title)
        if not classified:
            return None
        cat, item_type = classified

        m_img = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', raw, re.I)
        img = m_img.group(1).strip() if m_img else ""
        if not img:
            return None
        if img.startswith("/"):
            img = "https://www.wildearth.com.au" + img

        m_brand = re.search(r'itemprop=["\']brand["\'][^>]*>.*?itemprop=["\']name["\'][^>]*content=["\']([^"\']+)["\']', raw, re.S | re.I)
        brand = htmllib.unescape(m_brand.group(1)).strip() if m_brand else "Wild Earth"

        m_price = re.search(r'itemprop=["\']price["\'][^>]*content=["\']([0-9.]+)["\']', raw, re.I)
        if not m_price:
            m_price = re.search(r'\$([0-9]{1,4}(?:\.[0-9]{2})?)', raw)
        price_aud = round(float(m_price.group(1)), 2) if m_price else None

        m_desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', raw, re.I)
        desc = htmllib.unescape(m_desc.group(1)).strip() if m_desc else ""

        weight_g = None
        for pat in [
            r'(?:weight|wt)\s*[:\-–]?\s*(\d+(?:\.\d+)?)\s*(g|grams?|kg|oz)\b',
            r'\b(\d{2,4}(?:\.\d+)?)\s*(g|grams)\b',
        ]:
            mw = re.search(pat, desc + " " + title, re.I)
            if mw:
                v = float(mw.group(1))
                u = mw.group(2).lower()
                g = round(v * 1000) if u.startswith("kg") else (round(v * 28.3495) if u == "oz" else round(v))
                if 5 <= g <= 8000:
                    weight_g = g
                    break

        slug = url.rstrip("/").split("/")[-1]
        item = {
            "id": f"cat-we-{re.sub(r'[^a-zA-Z0-9_-]', '', slug)[:40]}",
            "brand": brand,
            "name": title,
            "category": cat,
            "itemType": item_type,
            "unitWeightG": weight_g,
            "unitPriceAud": price_aud,
            "retailers": ["Wild Earth"],
            "websiteUrl": url,
            "imagePath": img,
            "summary": desc[:220] if desc else f"{brand} {title} — available at Wild Earth Australia.",
        }
        if weight_g:
            item["specs"] = {"Weight": f"{weight_g} g"}
        return item
    except Exception:
        return None


def main():
    existing = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    seen = {}
    for x in existing:
        k = norm_key(x.get("brand", ""), x.get("name", ""))
        if k:
            seen[k] = x

    xml = urllib.request.urlopen(urllib.request.Request("https://www.wildearth.com.au/sitemap.xml", headers=HEADERS), timeout=15).read().decode("utf-8", "ignore")
    buy_urls = re.findall(r"<loc>(https://www\.wildearth\.com\.au/buy/[^<]+)</loc>", xml)
    # Only actual product detail URLs (usually end with /SKU or /numeric-id, 2+ path segments after /buy/)
    product_urls = [u for u in buy_urls if u.count("/") >= 5 and any(kw in u.lower() for kw in PRIORITY_KEYWORDS) and not any(ex in u.lower() for ex in EXCLUDE_WORDS)]
    print(f"Candidate Wild Earth product URLs: {len(product_urls)}")

    added = 0
    merged = 0
    batch = product_urls[:250]
    with ThreadPoolExecutor(max_workers=24) as pool:
        futures = [pool.submit(fetch_product, u) for u in batch]
        for fut in as_completed(futures):
            item = fut.result()
            if not item:
                continue
            k = norm_key(item["brand"], item["name"])
            if k in seen:
                r = seen[k].setdefault("retailers", [])
                if "Wild Earth" not in r:
                    r.append("Wild Earth")
                    merged += 1
                continue
            if added >= TARGET_ADD:
                continue
            existing.append(item)
            seen[k] = item
            added += 1

    CATALOG_PATH.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wild Earth done! Added {added} new items, merged {merged} existing items. Total catalog: {len(existing)} ({CATALOG_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
from __future__ import annotations

"""Expand dist/catalog.json to 3,000 real hiking/ultralight/basic gear items
from Ultralight Gear (ultralightgear.com.au) and K2 Base Camp (k2.com.au),
preserving all existing curated items (including Paddy Pallin & BPL)."""

import html
import json
import re
import urllib.request
from pathlib import Path

CATALOG_PATH = Path("/Users/junzhou/Documents/ChatGPT/outdoor/gear-site/dist/catalog.json")
TARGET_TOTAL = 3000
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

EXCLUDE_KEYWORDS = [
    "snowboard", "ski ", "skis", "skiing", "binding", "goggle", "snowshoe",
    "wetsuit", "surf", "skate", "wakeboard", "paddleboard", "kayak", "canoe",
    "gift card", "voucher", "climbing shoe", "harness", "carabiner", "belay",
    "crampon", "ice axe", "avalanche", "beacon", "shovel", "probe", "helmet",
    "bouldering", "chalk bag", "crash pad", "slackline",
]

CATEGORY_RULES = [
    ("Sleep & Shelter", "tent", [
        "tent", "tarp", "bivy", "bivouac", "footprint", "groundsheet", "shelter",
        "fly", "stake", "peg", "guyline", "bug net", "mesh inner",
    ]),
    ("Sleep & Shelter", "sleeping bag", [
        "sleeping bag", "quilt", "sleeping pad", "sleeping mat", "mattress",
        "pillow", "liner", "cot", "hammock", "r-value",
    ]),
    ("Cooking & Hydration", "stove", [
        "stove", "cookset", "cookware", "pot", "kettle", "pan", "mug", "cup",
        "spork", "spoon", "utensil", "fuel", "canister", "windscreen", "igniter",
    ]),
    ("Cooking & Hydration", "hydration", [
        "water filter", "purifier", "hydration", "reservoir", "bladder",
        "flask", "water bottle", "squeeze", "sawyer", "katadyn", "platypus",
        "nalgene", "befree", "quickdraw", "canteen",
    ]),
    ("Food & Nutrition", "trail meal", [
        "freeze dried", "freeze-dried", "dehydrated", "meal", "ration",
        "radix", "back country cuisine", "strive", "campers pantry", "energy",
        "electrolyte", "gel", "bar ", "granola", "coffee", "tea",
    ]),
    ("Clothing & Footwear", "boots", [
        "boot", "shoe", "trail runner", "sandal", "footwear", "insole",
        "gaiter", "sock", "crampon", "microspike",
    ]),
    ("Clothing & Footwear", "jacket", [
        "jacket", "hoody", "hoodie", "parka", "anorak", "windshirt", "shell",
        "rain", "gore-tex", "fleece", "down", "insulated", "vest", "puffer",
        "base layer", "baselayer", "merino", "pant", "trouser", "short",
        "tight", "legging", "shirt", "tee", "glove", "mitten", "beanie",
        "hat", "cap", "neckwarmer", "balaclava", "underwear", "bra",
    ]),
    ("Packs & Essentials", "backpack", [
        "backpack", "rucksack", "daypack", "pack", "hip pack", "waist pack",
        "dry bag", "dry sack", "stuff sack", "compression sack", "pack cover",
        "pack liner", "trekking pole", "hiking pole", "headlamp", "headtorch",
        "lantern", "torch", "flashlight", "compass", "navigation", "plb",
        "inreach", "satellite", "first aid", "repair", "tape", "paracord",
    ]),
    ("Personal Items", "gear", [
        "towel", "sunscreen", "lip balm", "insect", "repellent", "sunglass",
        "knife", "multitool", "tool", "lighter", "power bank", "powerbank",
        "solar", "charger", "cable", "earplug", "toiletry", "trowel", "soap",
        "tissue", "wipes", "bottle",
    ]),
]


def fetch_shopify_products(base_url: str, max_pages: int = 25):
    items = []
    for page in range(1, max_pages + 1):
        url = f"{base_url}/products.json?limit=250&page={page}"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as resp:
            batch = json.load(resp).get("products", [])
        if not batch:
            break
        items.extend(batch)
        if len(batch) < 250:
            break
    return items


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def extract_weight_g(body_text: str, variant_grams: int | float | None) -> int | None:
    if body_text:
        patterns = [
            r"(?:minimum|trail|packed|total|product|avg|average)?\s*weight\s*[:\-–]?\s*(\d+(?:\.\d+)?)\s*(g|grams?|kg|oz)\b",
            r"\b(\d{2,4}(?:\.\d+)?)\s*(g|grams)\b",
            r"\b(\d+(?:\.\d+)?)\s*(kg)\b",
        ]
        for pat in patterns:
            m = re.search(pat, body_text, re.IGNORECASE)
            if m:
                val = float(m.group(1))
                unit = m.group(2).lower()
                if unit.startswith("kg"):
                    g = round(val * 1000)
                elif unit == "oz":
                    g = round(val * 28.3495)
                else:
                    g = round(val)
                if 5 <= g <= 8000:
                    return g
    if isinstance(variant_grams, (int, float)) and 5 <= variant_grams <= 8000 and variant_grams != 1000:
        return int(round(variant_grams))
    return None


def classify_product(title: str, ptype: str, tags: list[str]) -> tuple[str, str] | None:
    hay = f"{title} {ptype} {' '.join(tags)}".lower()
    if any(ex in hay for ex in EXCLUDE_KEYWORDS):
        return None
    for cat, item_type, kws in CATEGORY_RULES:
        if any(kw in hay for kw in kws):
            return cat, item_type
    return None


def norm_key(brand: str, name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", f"{brand} {name}".lower())


def main():
    existing = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    print(f"Existing curated catalog items: {len(existing)}")

    seen = {}
    for item in existing:
        k = norm_key(item.get("brand", ""), item.get("name", ""))
        if k:
            seen[k] = item

    sources = [
        ("Ultralight Gear", "https://www.ultralightgear.com.au", "cat-ug"),
        ("K2 Base Camp", "https://k2.com.au", "cat-k2"),
    ]

    added_by_retailer = {}
    per_source_cap = (TARGET_TOTAL - len(existing)) // len(sources) + 100

    for retailer_name, base_url, id_prefix in sources:
        if len(existing) >= TARGET_TOTAL:
            break
        print(f"Fetching {retailer_name} from {base_url} ...")
        raw_products = fetch_shopify_products(base_url)
        print(f"  Fetched {len(raw_products)} raw products from {retailer_name}")
        added_this_source = 0

        for prod in raw_products:
            if len(existing) >= TARGET_TOTAL or added_this_source >= per_source_cap:
                break
            title = (prod.get("title") or "").strip()
            brand = (prod.get("vendor") or "").strip() or retailer_name
            handle = (prod.get("handle") or "").strip()
            ptype = (prod.get("product_type") or "").strip()
            tags = prod.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",")]

            if not title or not handle:
                continue

            classified = classify_product(title, ptype, tags)
            if not classified:
                continue
            cat, item_type = classified

            k = norm_key(brand, title)
            if k in seen:
                # Merge retailer attribution if same item exists
                prev = seen[k]
                retailers = prev.setdefault("retailers", [])
                if retailer_name not in retailers:
                    retailers.append(retailer_name)
                continue

            variants = prod.get("variants") or []
            v0 = variants[0] if variants else {}
            try:
                price_aud = round(float(v0.get("price")), 2) if v0.get("price") else None
            except (TypeError, ValueError):
                price_aud = None

            body_text = strip_html(prod.get("body_html") or "")
            weight_g = extract_weight_g(body_text, v0.get("grams"))
            images = prod.get("images") or []
            img_src = images[0].get("src") if images else None
            if not img_src:
                continue  # Prefer real product photos

            summary = body_text[:220].rsplit(" ", 1)[0] + ("..." if len(body_text) > 220 else "") if body_text else f"{brand} {title} — available at {retailer_name}."

            new_item = {
                "id": f"{id_prefix}-{prod.get('id')}",
                "brand": brand,
                "name": title,
                "category": cat,
                "itemType": item_type,
                "unitWeightG": weight_g,
                "unitPriceAud": price_aud,
                "retailers": [retailer_name],
                "websiteUrl": f"{base_url}/products/{handle}",
                "imagePath": img_src,
                "summary": summary,
            }
            if weight_g:
                new_item["specs"] = {"Weight": f"{weight_g} g"}

            existing.append(new_item)
            seen[k] = new_item
            added_this_source += 1
            added_by_retailer[retailer_name] = added_this_source

            if len(existing) >= TARGET_TOTAL:
                break

    CATALOG_PATH.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = CATALOG_PATH.stat().st_size / 1024
    print(f"Done! Added by retailer: {added_by_retailer}. Total catalog items: {len(existing)} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()

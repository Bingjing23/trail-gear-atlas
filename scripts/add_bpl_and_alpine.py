#!/usr/bin/env python3
from __future__ import annotations

import html as htmllib
import json
import re
import urllib.request
from pathlib import Path

CATALOG_PATH = Path("/Users/junzhou/Documents/ChatGPT/outdoor/gear-site/dist/catalog.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

ALPINE_EXCLUDE = [
    "snowboard", "ski ", "skis", "skiing", "wetsuit", "surf", "skate",
    "wakeboard", "paddleboard", "kayak", "canoe", "gift card", "voucher",
]

ALPINE_KEYWORDS = [
    "ice axe", "crampon", "harness", "carabiner", "belay", "helmet",
    "ascender", "pulley", "ice screw", "picket", "quickdraw", "sling",
    "daisy chain", "approach", "alpine", "mountaineering", "bivy",
]

BPL_RULES = [
    ("Sleep & Shelter", "tent", ["tent", "tarp", "bivy", "footprint", "groundsheet", "shelter", "sleeping bag", "quilt", "sleeping pad", "mattress", "pillow", "liner"]),
    ("Cooking & Hydration", "stove", ["stove", "cookset", "pot", "mug", "spork", "water filter", "purifier", "reservoir", "bladder", "flask", "bottle"]),
    ("Food & Nutrition", "trail meal", ["freeze dried", "meal", "radix", "ration", "electrolyte"]),
    ("Clothing & Footwear", "boots", ["boot", "shoe", "gaiter", "sock", "jacket", "hoody", "fleece", "down", "rain", "merino", "pant", "glove", "beanie", "crampon"]),
    ("Packs & Essentials", "alpine gear", ["ice axe", "harness", "carabiner", "belay", "helmet", "ascender", "pulley", "ice screw", "quickdraw", "sling", "backpack", "pack", "dry bag", "trekking pole", "headlamp", "compass", "plb", "first aid"]),
    ("Personal Items", "gear", ["towel", "sunglass", "knife", "multitool", "power bank", "trowel", "lighter"]),
]


def fetch_shopify(base_url: str, max_pages: int = 25):
    out = []
    for page in range(1, max_pages + 1):
        url = f"{base_url}/products.json?limit=250&page={page}"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as r:
            batch = json.load(r).get("products", [])
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 250:
            break
    return out


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", htmllib.unescape(text)).strip()


def extract_weight_g(body_text: str, variant_grams) -> int | None:
    if body_text:
        for pat in [
            r"(?:minimum|trail|packed|total|product|avg|average)?\s*weight\s*[:\-–]?\s*(\d+(?:\.\d+)?)\s*(g|grams?|kg|oz)\b",
            r"\b(\d{2,4}(?:\.\d+)?)\s*(g|grams)\b",
        ]:
            m = re.search(pat, body_text, re.I)
            if m:
                val = float(m.group(1))
                u = m.group(2).lower()
                g = round(val * 1000) if u.startswith("kg") else (round(val * 28.3495) if u == "oz" else round(val))
                if 5 <= g <= 8000:
                    return g
    if isinstance(variant_grams, (int, float)) and 5 <= variant_grams <= 8000 and variant_grams != 1000:
        return int(round(variant_grams))
    return None


def norm_key(brand: str, name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", f"{brand} {name}".lower())


def classify(hay: str) -> tuple[str, str] | None:
    low = hay.lower()
    if any(ex in low for ex in ALPINE_EXCLUDE):
        return None
    for cat, itype, kws in BPL_RULES:
        if any(kw in low for kw in kws):
            return cat, itype
    return None


def main():
    existing = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    seen = {norm_key(x.get("brand", ""), x.get("name", "")): x for x in existing}

    added_bpl = 0
    added_alpine = 0

    # 1. Backpacking Light Australia (UL Hiking)
    bpl_prods = fetch_shopify("https://www.backpackinglight.com.au", max_pages=10)
    print(f"Fetched {len(bpl_prods)} products from Backpacking Light AU")
    for p in bpl_prods:
        title = (p.get("title") or "").strip()
        brand = (p.get("vendor") or "").strip() or "Backpacking Light"
        handle = (p.get("handle") or "").strip()
        if not title or not handle:
            continue
        cls = classify(f"{title} {p.get('product_type','')} {' '.join(p.get('tags') or [])}")
        if not cls:
            continue
        k = norm_key(brand, title)
        if k in seen:
            r = seen[k].setdefault("retailers", [])
            if "Backpacking Light" not in r:
                r.append("Backpacking Light")
            continue
        imgs = p.get("images") or []
        if not imgs:
            continue
        v0 = (p.get("variants") or [{}])[0]
        try:
            price = round(float(v0.get("price")), 2) if v0.get("price") else None
        except Exception:
            price = None
        body = strip_html(p.get("body_html") or "")
        wt = extract_weight_g(body, v0.get("grams"))
        item = {
            "id": f"cat-bpl-{p.get('id')}",
            "brand": brand,
            "name": title,
            "category": cls[0],
            "itemType": cls[1],
            "unitWeightG": wt,
            "unitPriceAud": price,
            "retailers": ["Backpacking Light"],
            "websiteUrl": f"https://www.backpackinglight.com.au/products/{handle}",
            "imagePath": imgs[0].get("src"),
            "summary": body[:220] if body else f"{brand} {title} — available at Backpacking Light Australia.",
        }
        if wt:
            item["specs"] = {"Weight": f"{wt} g"}
        existing.append(item)
        seen[k] = item
        added_bpl += 1

    # 2. K2 Base Camp Alpine Climbing (阿攀) gear
    k2_prods = fetch_shopify("https://k2.com.au", max_pages=25)
    print(f"Scanning {len(k2_prods)} K2 Base Camp products for Alpine Climbing gear...")
    for p in k2_prods:
        title = (p.get("title") or "").strip()
        brand = (p.get("vendor") or "").strip() or "K2 Base Camp"
        handle = (p.get("handle") or "").strip()
        hay = f"{title} {p.get('product_type','')} {' '.join(p.get('tags') or [])}".lower()
        if not title or not handle or not any(ak in hay for ak in ALPINE_KEYWORDS):
            continue
        cls = classify(hay)
        if not cls:
            continue
        k = norm_key(brand, title)
        if k in seen:
            continue
        imgs = p.get("images") or []
        if not imgs:
            continue
        v0 = (p.get("variants") or [{}])[0]
        try:
            price = round(float(v0.get("price")), 2) if v0.get("price") else None
        except Exception:
            price = None
        body = strip_html(p.get("body_html") or "")
        wt = extract_weight_g(body, v0.get("grams"))
        item = {
            "id": f"cat-k2-alp-{p.get('id')}",
            "brand": brand,
            "name": title,
            "category": cls[0],
            "itemType": cls[1],
            "unitWeightG": wt,
            "unitPriceAud": price,
            "retailers": ["K2 Base Camp"],
            "websiteUrl": f"https://k2.com.au/products/{handle}",
            "imagePath": imgs[0].get("src"),
            "summary": body[:220] if body else f"{brand} {title} — Alpine & mountaineering gear at K2 Base Camp.",
        }
        if wt:
            item["specs"] = {"Weight": f"{wt} g"}
        existing.append(item)
        seen[k] = item
        added_alpine += 1

    CATALOG_PATH.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Done! Added BPL: {added_bpl}, Added K2 Alpine Climbing: {added_alpine}. Total catalog: {len(existing)} ({CATALOG_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

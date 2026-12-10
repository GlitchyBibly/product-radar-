"""Weekly Google Trends pull for Product Radar. Writes data.json.
Edit PRODUCTS to track different things: (display name, search phrase, category)."""
import json, random, sys, time
from datetime import datetime, timezone
from pytrends.request import TrendReq

ANCHOR = "kitchen gadgets"   # included in every batch so batches can be compared
GEO = "US"
PRODUCTS = [
    ("Pet holiday sweaters", "dog christmas sweater", "Pets"),
    ("Dog harnesses", "dog harness", "Pets"),
    ("Insulated tumblers", "insulated tumbler", "Home & Kitchen"),
    ("Vegetable choppers", "vegetable chopper", "Home & Kitchen"),
    ("Star projectors", "star projector", "Home & Kitchen"),
    ("LED strip lights", "led strip lights", "Home & Kitchen"),
    ("Portable power stations", "portable power station", "Home & Kitchen"),
    ("Weighted blankets", "weighted blanket", "Home & Kitchen"),
    ("Pimple patches", "pimple patches", "Beauty"),
    ("Hair oil", "hair oil", "Beauty"),
    ("Press-on nails", "press on nails", "Beauty"),
    ("Open-ear earbuds", "open ear earbuds", "Tech"),
    ("Bluetooth trackers", "bluetooth tracker", "Tech"),
    ("Power banks", "power bank", "Tech"),
    ("Phone stands", "phone stand", "Tech"),
    ("Massage guns", "massage gun", "Wellness"),
    ("Neck massagers", "neck massager", "Wellness"),
    ("Mushroom coffee", "mushroom coffee", "Wellness"),
    ("Air purifiers", "air purifier", "Wellness"),
    ("Windshield covers", "windshield frost cover", "Car"),
    ("Car LED lights", "car led lights", "Car"),
    ("STEM kits", "stem kit", "Toys"),
    ("Oversized hoodies", "oversized hoodie", "Apparel"),
    ("Ugly Christmas sweaters", "ugly christmas sweater", "Apparel"),
]

def fetch_batch(py, kws):
    for attempt in range(1, 4):
        try:
            py.build_payload(kws, timeframe="today 12-m", geo=GEO)
            df = py.interest_over_time()
            if df.empty:
                raise ValueError("empty result")
            if "isPartial" in df.columns:
                df = df[df["isPartial"] == False]
            return df
        except Exception as e:
            print(f"  attempt {attempt} failed: {e}", file=sys.stderr)
            time.sleep(30 * attempt + random.uniform(0, 10))
    return None

def clamp(x, lo=0, hi=100):
    return max(lo, min(hi, x))

def main():
    py = TrendReq(hl="en-US", tz=360)
    ref = None
    rows = []
    for i in range(0, len(PRODUCTS), 4):
        chunk = PRODUCTS[i:i + 4]
        print("Batch", i // 4 + 1, [c[1] for c in chunk])
        df = fetch_batch(py, [ANCHOR] + [c[1] for c in chunk])
        time.sleep(10 + random.uniform(0, 5))
        if df is None:
            continue
        a = df[ANCHOR].astype(float)
        if ref is None:
            ref = a
        if a.mean() == 0:
            continue
        factor = ref.mean() / a.mean()
        for name, kw, cat in chunk:
            if kw not in df.columns:
                continue
            s = (df[kw].astype(float) * factor).tolist()
            if len(s) < 16:
                continue
            recent = sum(s[-4:]) / 4
            prior = sum(s[-12:-4]) / 8
            mom = (recent - prior) / prior * 100 if prior > 0 else (100 if recent > 0 else 0)
            rows.append({"name": name, "kw": kw, "category": cat, "recent": recent,
                         "momentum": mom, "spark": [round(v, 1) for v in s[-26:]]})
    if len(rows) < len(PRODUCTS) // 2:
        print("Too few results; keeping the previous data.json", file=sys.stderr)
        sys.exit(1)
    top = max(r["recent"] for r in rows) or 1
    for r in rows:
        level = r["recent"] / top * 100
        r["score"] = round(0.5 * level + 0.5 * clamp(50 + r["momentum"] / 2))
        r["momentum"] = round(r["momentum"], 1)
        r["recent"] = round(r["recent"], 1)
    rows.sort(key=lambda r: r["score"], reverse=True)
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "source": f"Google Trends search interest, {GEO}", "items": rows}
    with open("data.json", "w") as f:
        json.dump(out, f, indent=1)
    print("Wrote", len(rows), "items")

if __name__ == "__main__":
    main()

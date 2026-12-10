#!/usr/bin/env python3
"""海しるAPI v2から全国の漁業権（共同・区画・定置）を取得し、簡略化GeoJSONを生成する。

使い方:
  MSIL_SUBSCRIPTION_KEY=<キー> python3 tools/fetch_national.py
"""
import json, math, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINTS = {
    "共同": "common-fishery-right2024",
    "区画": "demarcated-fishery-right2024",
    "定置": "fixed-gear-fishery-right2024",
}
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "japan.geojson"
TOL = 0.0002  # 簡略化許容差（度、約20m）。概略図形である前提

def fetch_all(name, key):
    feats, offset = [], 0
    while True:
        q = urllib.parse.urlencode({
            "f": "geojson", "where": "1=1", "outSR": 4326,
            "resultRecordCount": 1000, "resultOffset": offset,
            "orderByFields": "OBJECTID",
        })
        req = urllib.request.Request(
            f"https://api.msil.go.jp/{name}/v2/MapServer/3/query?{q}",
            headers={"Ocp-Apim-Subscription-Key": key})
        with urllib.request.urlopen(req, timeout=120) as r:
            page = json.load(r)["features"]
        feats += page
        print(name, len(feats), flush=True)
        if len(page) < 1000:
            return feats
        offset += 1000

def dp(points, tol):
    """Douglas-Peucker（開いた折れ線用）"""
    if len(points) <= 2:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]; bx, by = points[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy) or 1e-12
        dmax, idx = 0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs(dy * px - dx * py + bx * ay - by * ax) / norm
            if d > dmax:
                dmax, idx = d, i
        if dmax > tol and idx > 0:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]

def simplify_ring(ring):
    pts = [[round(x, 5), round(y, 5)] for x, y in ring]
    # 重複点除去
    dedup = [pts[0]]
    for p in pts[1:]:
        if p != dedup[-1]:
            dedup.append(p)
    if len(dedup) < 4:
        return dedup
    closed = dedup[0] == dedup[-1]
    core = dedup[:-1] if closed else dedup
    if len(core) > 3:
        # 最遠点で分割してから簡略化し、閉環を保つ
        x0, y0 = core[0]
        far = max(range(len(core)), key=lambda i: (core[i][0]-x0)**2 + (core[i][1]-y0)**2)
        if 0 < far < len(core):
            part1 = dp(core[:far+1], TOL)
            part2 = dp(core[far:] + [core[0]], TOL)
            core = part1[:-1] + part2[:-1]
    if len(core) < 3:
        core = dedup[:-1] if closed else dedup
    return core + [core[0]]

def simplify(geom):
    if geom["type"] == "Polygon":
        coords = [simplify_ring(r) for r in geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        coords = [[simplify_ring(r) for r in poly] for poly in geom["coordinates"]]
    else:
        return geom
    return {"type": geom["type"], "coordinates": coords}

def bbox_of(geom):
    xs, ys = [], []
    def walk(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for x in c: walk(x)
    walk(geom["coordinates"])
    return [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]

PREFS = ["北海道","青森県","岩手県","宮城県","秋田県","山形県","福島県","茨城県","栃木県","群馬県",
"埼玉県","千葉県","東京都","神奈川県","新潟県","富山県","石川県","福井県","山梨県","長野県","岐阜県",
"静岡県","愛知県","三重県","滋賀県","京都府","大阪府","兵庫県","奈良県","和歌山県","鳥取県","島根県",
"岡山県","広島県","山口県","徳島県","香川県","愛媛県","高知県","福岡県","佐賀県","長崎県","熊本県",
"大分県","宮崎県","鹿児島県","沖縄県"]

def normalize(kind, f):
    p = f["properties"]
    src = p.get("出典_情報提供者") or ""
    m = re.search(r'href="([^"]+)"', src)
    pref = next((x for x in PREFS if x in src), None)
    if pref is None and (p.get("免許番号") or "").startswith("農"):
        pref = "農林水産大臣（有明海）"  # 福岡・佐賀地先は大臣免許
    if kind == "共同":
        parts = []
        for i, label in enumerate(["第一種", "第二種", "第三種", "第四種"], 1):
            v = p.get(f"{label}共同漁業権")
            if v:
                season = p.get(f"漁期{i}")
                parts.append(f"{label}: {v}" + (f"（{season}）" if season else ""))
        fishery, subtype, season = " / ".join(parts), "共同漁業", None
    else:
        fishery = p.get("営む漁業種類")
        subtype = p.get("漁業権の種類")
        season = p.get("操業_養殖_時期")
    geom = simplify(f["geometry"])
    return {"type": "Feature", "geometry": geom, "properties": {
        "right_type": kind,
        "prefecture": pref,
        "license_no": p.get("免許番号"),
        "location": p.get("所在地"),
        "subtype": subtype,
        "fishery": fishery,
        "season": season,
        "validity": p.get("免許有効期間"),
        "area_ha": p.get("面積_ha"),
        "remarks": p.get("備考"),
        "source_url": m.group(1) if m else None,
        "data_year": p.get("データ年度"),
        "bbox": bbox_of(geom),
    }}

def main():
    key = os.environ.get("MSIL_SUBSCRIPTION_KEY")
    if not key:
        sys.exit("MSIL_SUBSCRIPTION_KEY を設定すること")
    out = []
    for kind, name in ENDPOINTS.items():
        raw = fetch_all(name, key)
        out += [normalize(kind, f) for f in raw]
        print(kind, len(raw))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "type": "FeatureCollection",
        "metadata": {
            "source": "海洋状況表示システム（海しる）API",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "geometry_accuracy": "概略（簡略化許容差 約20m）",
        },
        "features": out,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("wrote", OUT, len(out), "features", OUT.stat().st_size, "bytes")

if __name__ == "__main__":
    main()
